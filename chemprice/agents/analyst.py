import json
import statistics
from chemprice.agents.base import BaseAgent
from chemprice.core.scoring import (
    calculate_offer_score,
    calculate_benchmark_alignment,
    calculate_price_freshness,
    calculate_document_coverage,
    calculate_completeness,
    should_hard_reject,
)


class AnalystAgent(BaseAgent):
    def __init__(self, db=None):
        super().__init__(name="analyst", db=db)

    def get_prompt_template(self) -> str:
        return self.load_prompt_from_file()

    def build_prompt(self, context: dict) -> str:
        base = self.get_base_prompt()
        template = self.get_prompt_template()
        verified_data = context.get("verified_data", {})
        benchmarks = context.get("benchmarks", [])

        prompt = f"{base}\n\n{template}\n\n"
        if verified_data:
            prompt += f"## Verified Data\n{json.dumps(verified_data, ensure_ascii=False)}\n\n"
        if benchmarks:
            prompt += f"## Benchmarks\n{json.dumps(benchmarks, ensure_ascii=False)}\n\n"
        prompt += "Respond with valid JSON only."
        return prompt

    def parse_response(self, raw_response: str) -> dict:
        return self.parse_json_response(raw_response)

    def process_locally(self, context: dict) -> dict:
        """
        Локальный анализ без вызова Claude.
        Используется для скоринга и ранжирования когда данные уже получены.
        """
        verified_data = context.get("verified_data", {})
        benchmarks = context.get("benchmarks", [])
        verifier_result = verified_data.get("verifier_result", {})

        # Получить offers
        offers = verified_data.get("payload", {}).get("offers", [])
        offer_verdicts = verifier_result.get("payload", {}).get("offer_verdicts", [])

        # Построить map verdict по supplier_ref
        verdict_map = {}
        for v in offer_verdicts:
            verdict_map[v.get("supplier_ref", "")] = v

        # Benchmark range для alignment
        bm_low, bm_high = self._get_benchmark_range(benchmarks)

        # Score и фильтрация
        scored_offers = []
        for offer in offers:
            supplier_ref = offer.get("supplier_name_en", offer.get("supplier_name", ""))
            verdict = verdict_map.get(supplier_ref, {})

            # Hard reject check
            if verdict.get("decision") == "reject":
                continue

            # Рассчитать компоненты
            relevance = verdict.get("relevance_score", offer.get("relevance_score", 0.5))
            trust = offer.get("trust_score", 0.5)
            price = offer.get("price_usd_per_ton")
            alignment = calculate_benchmark_alignment(price, bm_low, bm_high) if price and bm_low else 0.5
            doc_coverage = calculate_document_coverage(offer.get("has_coa", False), offer.get("has_msds", False))
            freshness = calculate_price_freshness(offer.get("quote_date"))
            completeness = calculate_completeness(offer)

            score = calculate_offer_score(relevance, trust, alignment, doc_coverage, freshness, completeness)

            scored_offer = dict(offer)
            scored_offer["offer_score"] = round(score, 3)
            scored_offer["relevance_score"] = relevance
            scored_offers.append(scored_offer)

        # Разделить на manufacturers / traders
        manufacturers = sorted(
            [o for o in scored_offers if o.get("supplier_type") == "manufacturer"],
            key=lambda x: x["offer_score"], reverse=True
        )[:5]
        traders = sorted(
            [o for o in scored_offers if o.get("supplier_type") != "manufacturer"],
            key=lambda x: x["offer_score"], reverse=True
        )[:5]

        # Price band
        all_prices = [o["price_usd_per_ton"] for o in scored_offers if o.get("price_usd_per_ton")]
        mfr_prices = [o["price_usd_per_ton"] for o in manufacturers if o.get("price_usd_per_ton")]
        price_band = self._calculate_price_band(all_prices, mfr_prices)

        # Recommendation
        best = manufacturers[0] if manufacturers else (traders[0] if traders else None)
        recommendation = ""
        if best:
            recommendation = f"{best.get('supplier_name_en', best.get('supplier_name', 'Unknown'))}: best balance of price, trust, and documentation (score: {best['offer_score']})"

        # Warnings from verifier
        warnings = verifier_result.get("payload", {}).get("warnings", [])
        gaps = []

        # Add numbered ranks
        for i, o in enumerate(manufacturers, 1):
            o["rank"] = i
        for i, o in enumerate(traders, 1):
            o["rank"] = i

        return {
            "status": "success",
            "confidence": verified_data.get("confidence", 0.5),
            "explanation": [f"{len(scored_offers)} offers scored", f"Price band ${price_band['low']}-${price_band['high']}"],
            "payload": {
                "manufacturers_shortlist": manufacturers,
                "traders_shortlist": traders,
                "price_band": price_band,
                "recommendation": recommendation,
                "warnings": warnings,
                "gaps": gaps,
            },
            "errors": []
        }

    def _get_benchmark_range(self, benchmarks: list) -> tuple:
        prices = [b.get("price_usd_per_ton") for b in benchmarks if b.get("price_usd_per_ton")]
        if not prices:
            return (None, None)
        return (min(prices), max(prices))

    def _calculate_price_band(self, all_prices: list, mfr_prices: list) -> dict:
        if not all_prices:
            return {"low": 0, "high": 0, "working": 0, "currency": "USD", "unit": "metric ton", "basis": "FOB China ports"}

        all_sorted = sorted(all_prices)
        n = len(all_sorted)
        low_idx = max(0, int(n * 0.10))
        high_idx = min(n - 1, int(n * 0.90))
        low = round(all_sorted[low_idx])
        high = round(all_sorted[high_idx])
        working = round(statistics.median(mfr_prices)) if mfr_prices else round(statistics.median(all_prices))

        return {
            "low": low,
            "high": high,
            "working": working,
            "currency": "USD",
            "unit": "metric ton",
            "basis": "FOB China ports"
        }
