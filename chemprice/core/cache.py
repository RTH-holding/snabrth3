"""Кэширование результатов поиска."""
import json
import logging
from datetime import datetime, timedelta
from chemprice.core.db import Database

logger = logging.getLogger(__name__)

class ResultCache:
    """Проверяет кэш перед запуском полного pipeline."""

    def __init__(self, db: Database, cache_hours: int = 24):
        self.db = db
        self.cache_hours = cache_hours

    def get_cached_result(self, product_name: str, cas_number: str = None) -> dict | None:
        """
        Ищет завершённый запрос для того же продукта за последние cache_hours часов.

        Логика:
        1. Поиск в search_requests по product_name или cas_number
        2. status = 'completed'
        3. completed_at > now - cache_hours
        4. Если найден — собрать полный результат из offers, benchmarks, agent_runs

        Returns dict с cached=True flag или None.
        """
        cutoff = (datetime.utcnow() - timedelta(hours=self.cache_hours)).isoformat()

        # Поиск по CAS (точнее) или по имени
        if cas_number:
            row = self.db.conn.execute(
                """SELECT * FROM search_requests
                   WHERE cas_number = ? AND status = 'completed' AND completed_at > ?
                   ORDER BY completed_at DESC LIMIT 1""",
                (cas_number, cutoff),
            ).fetchone()
        else:
            row = self.db.conn.execute(
                """SELECT * FROM search_requests
                   WHERE product_name LIKE ? AND status = 'completed' AND completed_at > ?
                   ORDER BY completed_at DESC LIMIT 1""",
                (f"%{product_name}%", cutoff),
            ).fetchone()

        if not row:
            return None

        request = dict(row)
        request_id = request["id"]

        # Собрать результат
        offers = self.db.get_offers_by_request(request_id)
        agent_runs = self.db.get_agent_runs_by_request(request_id)

        # Найти analyst output
        analyst_run = None
        for run in agent_runs:
            if run.get("agent_name") == "analyst" and run.get("output_data"):
                try:
                    analyst_run = json.loads(run["output_data"]) if isinstance(run["output_data"], str) else run["output_data"]
                except (json.JSONDecodeError, TypeError):
                    pass

        if not analyst_run:
            return None

        logger.info(f"Cache hit for '{product_name}' (request #{request_id})")

        return {
            "request_id": request_id,
            "status": "cached",
            "cached": True,
            "cached_from": request.get("completed_at"),
            "normalized_profile": json.loads(request.get("normalized_profile", "{}")) if request.get("normalized_profile") else {},
            "offers_count": len(offers),
            "report": analyst_run.get("payload", {}).get("telegram_report", ""),
            "analyst_output": analyst_run,
            "duration_seconds": 0,
            "agents_called": 0,
            "errors": [],
        }

    def invalidate_cache(self, product_name: str = None, cas_number: str = None):
        """Инвалидировать кэш для продукта (пометить как stale)."""
        if cas_number:
            with self.db.transaction() as conn:
                conn.execute(
                    "UPDATE search_requests SET status = 'cache_invalidated' WHERE cas_number = ? AND status = 'completed'",
                    (cas_number,),
                )
        elif product_name:
            with self.db.transaction() as conn:
                conn.execute(
                    "UPDATE search_requests SET status = 'cache_invalidated' WHERE product_name LIKE ? AND status = 'completed'",
                    (f"%{product_name}%",),
                )
