import json
import subprocess
import time
import logging
from datetime import datetime
from urllib.parse import urlparse

from chemprice.core.db import Database
from chemprice.core.config import Config
from chemprice.agents.normalizer import NormalizerAgent
from chemprice.agents.researcher import ResearcherAgent
from chemprice.agents.verifier import VerifierAgent
from chemprice.agents.analyst import AnalystAgent

logger = logging.getLogger(__name__)


class Pipeline:
    """Основной pipeline: запрос -> нормализация -> исследование -> [верификация] -> анализ -> отчёт"""

    def __init__(self, db: Database = None, config: Config = None):
        self.config = config or Config()
        self.db = db or Database(self.config.DB_PATH)
        self.db.init_db()
        self.normalizer = NormalizerAgent(db=self.db)
        self.researcher = ResearcherAgent(db=self.db)
        self.verifier = VerifierAgent(db=self.db)
        self.analyst = AnalystAgent(db=self.db)

    def call_claude(self, prompt: str, use_web_search: bool = False,
                    timeout: int = None) -> str:
        """Вызывает Claude через CLI subprocess."""
        if timeout is None:
            timeout = self.config.PIPELINE_TIMEOUT_SEC // 4

        cmd = ["claude", "-p", prompt, "--output-format", "json"]
        if self.config.CLAUDE_MODEL:
            cmd.extend(["--model", self.config.CLAUDE_MODEL])
        if use_web_search:
            cmd.extend(["--allowedTools", "web_search"])

        logger.info(f"Calling Claude (web_search={use_web_search}, timeout={timeout}s)")

        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=timeout
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"Claude CLI timed out after {timeout}s")

        if result.returncode != 0:
            raise RuntimeError(f"Claude CLI error (rc={result.returncode}): {result.stderr[:500]}")

        try:
            response = json.loads(result.stdout)
            return response.get("result", result.stdout)
        except json.JSONDecodeError:
            return result.stdout

    def run(self, user_query: str, telegram_chat_id: int = None,
            telegram_user_id: int = None, skip_verifier: bool = False) -> dict:
        """
        Полный pipeline.
        Returns dict with request_id, status, report, offers_count, etc.
        """
        start_time = time.time()
        errors = []
        agents_called = 0
        normalized_profile = {}
        researcher_output = {}
        verified_data = {}
        analyst_output = {}
        report = ""
        offers_count = 0

        # 1. Создать search_request
        request_id = self.db.create_search_request(
            product_name=user_query,
            status="pending",
            telegram_chat_id=telegram_chat_id,
            telegram_user_id=telegram_user_id,
        )
        logger.info(f"Created search request #{request_id} for: {user_query}")

        try:
            # 2. Контекст для normalizer
            self.db.update_search_request_status(request_id, "normalizing")
            norm_context = self._load_context_for_normalizer(user_query)

            # 3. Normalizer
            normalized_profile = self._run_agent(
                self.normalizer, norm_context, request_id, use_web_search=False
            )
            agents_called += 1

            # Сохранить normalized_profile в search_request
            with self.db.transaction() as conn:
                conn.execute(
                    "UPDATE search_requests SET normalized_profile = ?, product_name_cn = ?, cas_number = ? WHERE id = ?",
                    (
                        json.dumps(normalized_profile, ensure_ascii=False),
                        normalized_profile.get("payload", {}).get("name_cn", ""),
                        normalized_profile.get("payload", {}).get("cas_number", ""),
                        request_id,
                    ),
                )

            # 4. Researcher
            self.db.update_search_request_status(request_id, "researching")
            res_context = self._load_context_for_researcher(normalized_profile)
            researcher_output = self._run_agent(
                self.researcher, res_context, request_id, use_web_search=True
            )
            agents_called += 1
            self._save_researcher_results(request_id, researcher_output)
            offers_count = len(researcher_output.get("payload", {}).get("offers", []))

            # 5. Verifier (optional, with rework loop)
            if not skip_verifier:
                self.db.update_search_request_status(request_id, "verifying")
                verified_data = self._run_verification_loop(
                    request_id, normalized_profile, researcher_output
                )
                agents_called += 1
                if verified_data.get("agents_extra", 0):
                    agents_called += verified_data["agents_extra"]
            else:
                verified_data = researcher_output

            # 6. Analyst
            self.db.update_search_request_status(request_id, "analyzing")
            benchmarks = researcher_output.get("payload", {}).get("benchmarks", [])
            analyst_context = {
                "verified_data": verified_data,
                "benchmarks": benchmarks,
            }
            analyst_output = self._run_agent(
                self.analyst, analyst_context, request_id, use_web_search=False
            )
            agents_called += 1
            report = analyst_output.get("payload", {}).get("telegram_report", "")

            # 7. Completed
            self.db.update_search_request_status(request_id, "completed")
            with self.db.transaction() as conn:
                conn.execute(
                    "UPDATE search_requests SET completed_at = ? WHERE id = ?",
                    (datetime.utcnow().isoformat(), request_id),
                )
            status = "completed"

        except Exception as e:
            logger.error(f"Pipeline error for request #{request_id}: {e}")
            errors.append(str(e))
            status = "partial" if agents_called > 0 else "error"
            self.db.update_search_request_status(request_id, status)

        duration = time.time() - start_time
        logger.info(f"Pipeline #{request_id} finished: status={status}, agents={agents_called}, duration={duration:.1f}s")

        return {
            "request_id": request_id,
            "status": status,
            "normalized_profile": normalized_profile,
            "offers_count": offers_count,
            "report": report,
            "analyst_output": analyst_output,
            "duration_seconds": round(duration, 2),
            "agents_called": agents_called,
            "errors": errors,
        }

    def _load_context_for_normalizer(self, user_query: str) -> dict:
        """Ищет в products подходящие продукты по ключевым словам."""
        keywords = user_query.lower().split()
        known_products = []
        for kw in keywords:
            if len(kw) < 3:
                continue
            pattern = f"%{kw}%"
            rows = self.db.conn.execute(
                """SELECT id, canonical_name, name_cn, cas_number, category, synonyms_en
                   FROM products
                   WHERE canonical_name LIKE ? COLLATE NOCASE
                      OR synonyms_en LIKE ? COLLATE NOCASE
                      OR cas_number LIKE ?
                      OR name_cn LIKE ?""",
                (pattern, pattern, pattern, pattern),
            ).fetchall()
            for row in rows:
                product = dict(row)
                if product not in known_products:
                    known_products.append(product)
        return {
            "user_query": user_query,
            "known_products": known_products,
        }

    def _load_context_for_researcher(self, normalized_profile: dict) -> dict:
        """Загружает known_suppliers и historical_prices для product."""
        payload = normalized_profile.get("payload", {})
        cas = payload.get("cas_number", "")
        category = payload.get("category", "")

        # Known suppliers by category/specialization
        known_suppliers = []
        if category:
            rows = self.db.conn.execute(
                "SELECT id, name_en, name_cn, supplier_type, trust_score, specialization FROM suppliers WHERE specialization LIKE ? COLLATE NOCASE",
                (f"%{category}%",),
            ).fetchall()
            known_suppliers = [dict(r) for r in rows]

        # Historical prices for this CAS
        historical_prices = []
        if cas:
            rows = self.db.conn.execute(
                """SELECT o.price_usd_per_ton, o.price_original, o.price_currency,
                          o.incoterms, o.found_at, s.name_en as supplier_name
                   FROM offers o
                   LEFT JOIN suppliers s ON o.supplier_id = s.id
                   WHERE o.request_id IN (SELECT id FROM search_requests WHERE cas_number = ?)
                   ORDER BY o.found_at DESC LIMIT 20""",
                (cas,),
            ).fetchall()
            historical_prices = [dict(r) for r in rows]

        return {
            "normalized_profile": payload,
            "known_suppliers": known_suppliers,
            "historical_prices": historical_prices,
        }

    def _save_researcher_results(self, request_id: int, researcher_output: dict):
        """Сохраняет offers, suppliers, benchmarks из researcher output в БД."""
        payload = researcher_output.get("payload", {})

        # Save suppliers and offers
        for offer_data in payload.get("offers", []):
            # Upsert supplier
            supplier_info = offer_data.get("supplier", {})
            supplier_name = supplier_info.get("name_en", "Unknown")
            existing = self.db.get_supplier_by_name(supplier_name)
            if existing:
                supplier_id = existing["id"]
            else:
                supplier_id = self.db.add_supplier(
                    name_en=supplier_name,
                    name_cn=supplier_info.get("name_cn"),
                    supplier_type=supplier_info.get("supplier_type", "unknown"),
                    country=supplier_info.get("country", "CN"),
                    province=supplier_info.get("province"),
                    city=supplier_info.get("city"),
                    website=supplier_info.get("website"),
                    certifications=supplier_info.get("certifications"),
                    specialization=supplier_info.get("specialization"),
                )

            # Resolve source
            source_id = None
            source_url = offer_data.get("source_url", "")
            if source_url:
                try:
                    domain = urlparse(source_url).netloc.lstrip("www.")
                    source = self.db.get_source_by_domain(domain)
                    if source:
                        source_id = source["id"]
                    else:
                        source_id = self.db.add_source(domain=domain, source_type="discovered")
                except Exception:
                    pass

            # Insert offer
            self.db.add_offer(
                request_id=request_id,
                supplier_id=supplier_id,
                source_id=source_id,
                raw_price_text=offer_data.get("raw_price_text"),
                price_usd_per_ton=offer_data.get("price_usd_per_ton"),
                price_original=offer_data.get("price_original"),
                price_currency=offer_data.get("price_currency", "CNY"),
                price_type=offer_data.get("price_type", "indicative"),
                incoterms=offer_data.get("incoterms"),
                port=offer_data.get("port"),
                min_order_tons=offer_data.get("min_order_tons"),
                lead_time_days=offer_data.get("lead_time_days"),
                packaging=offer_data.get("packaging"),
                has_coa=offer_data.get("has_coa", False),
                has_msds=offer_data.get("has_msds", False),
                coa_url=offer_data.get("coa_url"),
                msds_url=offer_data.get("msds_url"),
                relevance_score=offer_data.get("relevance_score"),
                confidence_score=offer_data.get("confidence_score"),
                source_url=source_url,
                quote_date=offer_data.get("quote_date"),
                raw_data=offer_data,
            )

        # Save benchmarks
        for bm in payload.get("benchmarks", []):
            self.db.add_benchmark(
                request_id=request_id,
                cas_number=bm.get("cas_number"),
                source_name=bm.get("source_name"),
                price_cny_per_ton=bm.get("price_cny_per_ton"),
                price_usd_per_ton=bm.get("price_usd_per_ton"),
                trend_30d=bm.get("trend_30d"),
                trend_percent=bm.get("trend_percent"),
                market_notes=bm.get("market_notes"),
                data_date=bm.get("data_date"),
            )

    def _run_verification_loop(self, request_id: int, normalized_profile: dict,
                               researcher_output: dict) -> dict:
        """Запускает верификатор с возможным rework loop."""
        historical_offers = self.db.get_offers_by_request(request_id)
        extra_agents = 0

        ver_context = {
            "researcher_output": researcher_output,
            "normalized_profile": normalized_profile.get("payload", normalized_profile),
            "historical_offers": historical_offers,
        }
        verifier_result = self._run_agent(
            self.verifier, ver_context, request_id, use_web_search=False
        )

        # Rework loop
        for cycle in range(self.config.MAX_REWORK_CYCLES):
            verdict = verifier_result.get("payload", {}).get("verdict", "approved")
            if verdict != "needs_revision":
                break

            logger.info(f"Rework cycle {cycle + 1}: verifier requested revision")
            revision_requests = verifier_result.get("payload", {}).get("revision_requests", [])

            # Re-run researcher with revision context
            res_context = self._load_context_for_researcher(normalized_profile)
            res_context["revision_requests"] = revision_requests
            researcher_output = self._run_agent(
                self.researcher, res_context, request_id, use_web_search=True
            )
            extra_agents += 1
            self._save_researcher_results(request_id, researcher_output)

            # Re-verify
            historical_offers = self.db.get_offers_by_request(request_id)
            ver_context = {
                "researcher_output": researcher_output,
                "normalized_profile": normalized_profile.get("payload", normalized_profile),
                "historical_offers": historical_offers,
            }
            verifier_result = self._run_agent(
                self.verifier, ver_context, request_id, use_web_search=False
            )
            extra_agents += 1

        # Merge verifier annotations into researcher output
        verified = dict(researcher_output)
        verified["verifier_result"] = verifier_result
        verified["agents_extra"] = extra_agents
        return verified

    def _run_agent(self, agent, context: dict, request_id: int,
                   use_web_search: bool = False) -> dict:
        """
        Единый метод запуска агента:
        1. build_prompt -> prompt
        2. call_claude -> raw_response
        3. parse_response -> parsed
        4. log_run -> agent_runs
        """
        start = time.time()
        status = "success"
        errors = []
        parsed = {}

        try:
            prompt = agent.build_prompt(context)
            raw_response = self.call_claude(prompt, use_web_search=use_web_search)
            parsed = agent.parse_response(raw_response)

            if parsed.get("status") == "error":
                status = "parse_error"
                errors = parsed.get("errors", [])

        except Exception as e:
            status = "error"
            errors = [str(e)]
            logger.error(f"Agent {agent.name} failed: {e}")
            parsed = {"status": "error", "confidence": 0, "payload": {}, "errors": errors}

        duration = time.time() - start
        confidence = parsed.get("confidence", 0)

        agent.log_run(
            request_id=request_id,
            status=status,
            confidence=confidence,
            output_data=parsed,
            errors=errors,
            duration=duration,
        )

        logger.info(f"Agent {agent.name}: status={status}, confidence={confidence}, duration={duration:.1f}s")
        return parsed


def run_pipeline(query: str, **kwargs) -> dict:
    """Convenience function для запуска pipeline."""
    pipeline = Pipeline()
    return pipeline.run(query, **kwargs)
