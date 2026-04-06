"""Обработка обратной связи."""
from __future__ import annotations
import logging
from chemprice.core.db import Database

logger = logging.getLogger(__name__)


class FeedbackProcessor:
    """Обрабатывает и записывает feedback пользователя."""

    def __init__(self, db: Database):
        self.db = db

    def submit_feedback(
        self,
        request_id: int,
        product_accuracy: int,
        price_accuracy: int,
        supplier_quality: int,
        document_quality: int,
        commercial_usefulness: int,
        overall_score: int,
        actual_price_usd: float = None,
        deal_completed: bool = False,
        comment: str = None,
        offer_id: int = None,
    ) -> int:
        """
        Записывает feedback в БД.
        Валидирует что все оценки 1-5.
        Возвращает feedback_id.
        """
        for name, val in [
            ("product_accuracy", product_accuracy),
            ("price_accuracy", price_accuracy),
            ("supplier_quality", supplier_quality),
            ("document_quality", document_quality),
            ("commercial_usefulness", commercial_usefulness),
            ("overall_score", overall_score),
        ]:
            if not (1 <= val <= 5):
                raise ValueError(f"{name} must be between 1 and 5, got {val}")

        req = self.db.get_search_request(request_id)
        if not req:
            raise ValueError(f"Search request #{request_id} not found")

        feedback_id = self.db.add_feedback(
            request_id=request_id,
            offer_id=offer_id,
            product_accuracy=product_accuracy,
            price_accuracy=price_accuracy,
            supplier_quality=supplier_quality,
            document_quality=document_quality,
            commercial_usefulness=commercial_usefulness,
            overall_score=overall_score,
            actual_price_usd=actual_price_usd,
            deal_completed=deal_completed,
            comment=comment,
        )

        logger.info("Feedback #%d saved for request #%d, overall=%d", feedback_id, request_id, overall_score)

        if actual_price_usd and deal_completed:
            self._update_deal_data(request_id, actual_price_usd)

        return feedback_id

    def _update_deal_data(self, request_id: int, actual_price: float):
        """Обновить supplier successful_deals если сделка завершена."""
        offers = self.db.get_offers_by_request(request_id)
        for offer in offers:
            if offer.get("supplier_id"):
                with self.db.transaction() as conn:
                    conn.execute(
                        "UPDATE suppliers SET successful_deals = successful_deals + 1 WHERE id = ?",
                        (offer["supplier_id"],),
                    )
                break  # Только для первого (лучшего) оффера

    def get_feedback_summary(self, request_id: int) -> dict | None:
        """Возвращает сводку feedback по запросу."""
        feedbacks = self.db.get_feedback_by_request(request_id)
        if not feedbacks:
            return None
        keys = [
            "product_accuracy", "price_accuracy", "supplier_quality",
            "document_quality", "commercial_usefulness", "overall_score",
        ]
        summary = {}
        for k in keys:
            vals = [f[k] for f in feedbacks if f.get(k) is not None]
            summary[k] = round(sum(vals) / len(vals), 2) if vals else None
        summary["total_feedbacks"] = len(feedbacks)
        summary["has_deal"] = any(f.get("deal_completed") for f in feedbacks)
        return summary
