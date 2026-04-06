"""
Фоновый скрипт обучения ChemPrice AI.
Пересчитывает scores на основе обратной связи.
Запуск: python -m chemprice.learning.recalculate
Или по cron: 0 3 * * * python -m chemprice.learning.recalculate
"""

import json
import logging
import math
from datetime import datetime, timedelta

from chemprice.core.db import Database

logger = logging.getLogger(__name__)


class LearningEngine:
    def __init__(self, db: Database = None):
        self.db = db or Database()
        self.db.init_db()

    def run_all(self) -> dict:
        """Запускает все пересчёты."""
        logger.info("Starting recalculation...")
        updated = {}
        updated["sources"] = self.recalculate_source_reliability()
        updated["suppliers"] = self.recalculate_supplier_trust()
        updated["products"] = self.update_product_price_ranges()
        updated["strategies"] = self.update_strategy_scores()
        logger.info(f"Recalculation complete: {updated}")
        return updated

    def recalculate_source_reliability(self, days: int = 90) -> int:
        """
        Пересчёт sources.reliability_score.
        reliability = useful / total * avg_feedback_score / 5
        """
        cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
        rows = self.db.conn.execute(
            """SELECT s.id, s.domain,
                      COUNT(o.id) as total,
                      SUM(CASE WHEN o.reviewer_verdict != 'reject' OR o.reviewer_verdict IS NULL THEN 1 ELSE 0 END) as not_rejected,
                      AVG(f.overall_score) as avg_fb
               FROM sources s
               LEFT JOIN offers o ON o.source_id = s.id AND o.found_at >= ?
               LEFT JOIN feedback f ON f.offer_id = o.id
               GROUP BY s.id""",
            (cutoff,),
        ).fetchall()

        updated = 0
        for row in rows:
            row = dict(row)
            total = row["total"] or 0
            if total < 3:
                continue

            not_rejected = row["not_rejected"] or 0
            avg_fb = row["avg_fb"] or 3.0
            reliability = (not_rejected / total) * (avg_fb / 5.0)
            reliability = max(0.0, min(1.0, reliability))

            with self.db.transaction() as conn:
                conn.execute(
                    "UPDATE sources SET reliability_score = ?, total_offers = ?, useful_offers = ? WHERE id = ?",
                    (round(reliability, 3), total, not_rejected, row["id"]),
                )
            updated += 1
            logger.debug(f"Source {row['domain']}: reliability={reliability:.3f} ({not_rejected}/{total})")

        logger.info(f"Sources updated: {updated}")
        return updated

    def recalculate_supplier_trust(self, days: int = 90) -> int:
        """
        Пересчёт suppliers.trust_score.
        Взвешенное среднее: feedback(0.3) + deal_rate(0.2) + doc_coverage(0.2)
                           + price_accuracy(0.15) + consistency(0.15)
        """
        cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()

        suppliers = self.db.conn.execute("SELECT id, name_en, total_offers, successful_deals FROM suppliers").fetchall()

        updated = 0
        for sup in suppliers:
            sup = dict(sup)
            sid = sup["id"]

            # Get feedback for this supplier's offers
            fb_rows = self.db.conn.execute(
                """SELECT f.overall_score, f.actual_price_usd, f.deal_completed,
                          o.price_usd_per_ton, o.has_coa, o.has_msds
                   FROM feedback f
                   JOIN offers o ON f.offer_id = o.id
                   WHERE o.supplier_id = ? AND f.rated_at >= ?""",
                (sid, cutoff),
            ).fetchall()

            if len(fb_rows) < 2:
                continue

            fb_rows = [dict(r) for r in fb_rows]

            # 1. feedback_score: avg overall / 5
            scores = [r["overall_score"] for r in fb_rows if r["overall_score"]]
            feedback_component = (sum(scores) / len(scores) / 5.0) if scores else 0.5

            # 2. deal_rate
            total = sup["total_offers"] or len(fb_rows)
            deals = sum(1 for r in fb_rows if r["deal_completed"])
            deal_component = deals / total if total > 0 else 0.0

            # 3. doc_coverage
            docs = sum(1 for r in fb_rows if r["has_coa"] or r["has_msds"])
            doc_component = docs / len(fb_rows)

            # 4. price_accuracy: 1 - avg(|predicted - actual| / actual)
            price_errors = []
            for r in fb_rows:
                if r["actual_price_usd"] and r["price_usd_per_ton"] and r["actual_price_usd"] > 0:
                    error = abs(r["price_usd_per_ton"] - r["actual_price_usd"]) / r["actual_price_usd"]
                    price_errors.append(error)
            if price_errors:
                price_component = max(0, 1.0 - sum(price_errors) / len(price_errors))
            else:
                price_component = 0.5

            # 5. consistency: 1 - stddev/mean (of overall_score)
            if len(scores) >= 2:
                mean = sum(scores) / len(scores)
                variance = sum((s - mean) ** 2 for s in scores) / len(scores)
                stddev = math.sqrt(variance)
                consistency_component = max(0, 1.0 - stddev / mean) if mean > 0 else 0.5
            else:
                consistency_component = 0.5

            trust = (
                0.30 * feedback_component
                + 0.20 * deal_component
                + 0.20 * doc_component
                + 0.15 * price_component
                + 0.15 * consistency_component
            )
            trust = max(0.0, min(1.0, trust))

            with self.db.transaction() as conn:
                conn.execute(
                    "UPDATE suppliers SET trust_score = ?, successful_deals = ?, updated_at = ? WHERE id = ?",
                    (round(trust, 3), deals, datetime.utcnow().isoformat(), sid),
                )
            updated += 1
            logger.debug(f"Supplier {sup['name_en']}: trust={trust:.3f}")

        logger.info(f"Suppliers updated: {updated}")
        return updated

    def update_product_price_ranges(self) -> int:
        """
        Обновление products.typical_price_range_low/high.
        low = 10th percentile, high = 90th percentile за 180 дней.
        """
        cutoff = (datetime.utcnow() - timedelta(days=180)).isoformat()

        products = self.db.conn.execute("SELECT id, cas_number FROM products WHERE cas_number IS NOT NULL").fetchall()

        updated = 0
        for prod in products:
            prod = dict(prod)
            cas = prod["cas_number"]

            # Actual prices from feedback
            prices = []
            rows = self.db.conn.execute(
                """SELECT f.actual_price_usd
                   FROM feedback f
                   JOIN offers o ON f.offer_id = o.id
                   JOIN search_requests sr ON o.request_id = sr.id
                   WHERE sr.cas_number = ? AND f.rated_at >= ? AND f.actual_price_usd > 0""",
                (cas, cutoff),
            ).fetchall()
            prices.extend(r["actual_price_usd"] for r in rows)

            # Also from offers directly
            rows = self.db.conn.execute(
                """SELECT o.price_usd_per_ton
                   FROM offers o
                   JOIN search_requests sr ON o.request_id = sr.id
                   WHERE sr.cas_number = ? AND o.found_at >= ? AND o.price_usd_per_ton > 0""",
                (cas, cutoff),
            ).fetchall()
            prices.extend(r["price_usd_per_ton"] for r in rows)

            if len(prices) < 3:
                continue

            prices.sort()
            n = len(prices)
            low_idx = max(0, int(n * 0.10))
            high_idx = min(n - 1, int(n * 0.90))
            low = prices[low_idx]
            high = prices[high_idx]

            with self.db.transaction() as conn:
                conn.execute(
                    "UPDATE products SET typical_price_range_low = ?, typical_price_range_high = ?, updated_at = ? WHERE id = ?",
                    (round(low, 2), round(high, 2), datetime.utcnow().isoformat(), prod["id"]),
                )
            updated += 1
            logger.debug(f"Product CAS {cas}: range {low:.2f}-{high:.2f}")

        logger.info(f"Products updated: {updated}")
        return updated

    def update_strategy_scores(self) -> int:
        """
        Обновление search_strategies.avg_score.
        Для каждой стратегии — среднее overall_score из feedback.
        """
        strategies = self.db.conn.execute(
            "SELECT id, strategy_name, times_used FROM search_strategies WHERE is_active = 1"
        ).fetchall()

        updated = 0
        for strat in strategies:
            strat = dict(strat)
            sid = strat["id"]

            rows = self.db.conn.execute(
                """SELECT AVG(f.overall_score) as avg_score, COUNT(f.id) as cnt
                   FROM feedback f
                   JOIN offers o ON f.offer_id = o.id
                   JOIN search_requests sr ON o.request_id = sr.id
                   WHERE sr.strategy_id = ?""",
                (sid,),
            ).fetchone()

            if not rows or not rows["cnt"]:
                continue

            avg_score = round(rows["avg_score"], 2)
            times_used = rows["cnt"]

            with self.db.transaction() as conn:
                conn.execute(
                    "UPDATE search_strategies SET avg_score = ?, times_used = ? WHERE id = ?",
                    (avg_score, times_used, sid),
                )
            updated += 1

            # Auto-evolve bad strategies
            if avg_score < 3.0 and times_used > 5:
                new_id = self.create_new_strategy_version(sid)
                if new_id:
                    logger.info(f"Strategy {strat['strategy_name']}: avg={avg_score}, evolved -> #{new_id}")

        logger.info(f"Strategies updated: {updated}")
        return updated

    def create_new_strategy_version(self, strategy_id: int) -> int | None:
        """
        Если avg_score < 3.0 и times_used > 5 — создать улучшенную версию.
        Деактивировать старую, активировать новую.
        """
        old = self.db.conn.execute(
            "SELECT * FROM search_strategies WHERE id = ?", (strategy_id,)
        ).fetchone()
        if not old:
            return None

        old = dict(old)
        if old["avg_score"] >= 3.0 or (old["times_used"] or 0) <= 5:
            return None

        # Parse existing config
        try:
            config = json.loads(old["config"]) if old["config"] else {}
        except (json.JSONDecodeError, TypeError):
            config = {}

        # Tweak config
        config["min_offers"] = max(config.get("min_offers", 3), 5)
        config["search_depth"] = "deep"

        # Ensure chemical portals included
        source_types = config.get("source_types", [])
        if "chemical_portal" not in source_types:
            source_types.append("chemical_portal")
        config["source_types"] = source_types
        config["evolved_from"] = strategy_id

        # Deactivate old
        with self.db.transaction() as conn:
            conn.execute("UPDATE search_strategies SET is_active = 0 WHERE id = ?", (strategy_id,))

        # Create new version
        new_id = self.db._insert(
            "search_strategies",
            product_category=old["product_category"],
            strategy_name=old["strategy_name"],
            version=(old["version"] or 1) + 1,
            config=json.dumps(config, ensure_ascii=False),
            is_active=1,
        )

        logger.info(f"Created strategy v{(old['version'] or 1) + 1} from #{strategy_id} -> #{new_id}")
        return new_id


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    engine = LearningEngine()
    result = engine.run_all()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
