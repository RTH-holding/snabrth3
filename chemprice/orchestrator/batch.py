"""Batch поиск по списку продуктов."""
import json
import time
import logging
from chemprice.core.db import Database
from chemprice.core.cache import ResultCache
from chemprice.orchestrator.pipeline import Pipeline

logger = logging.getLogger(__name__)

class BatchProcessor:
    """Обрабатывает список продуктов последовательно."""

    def __init__(self, db: Database = None):
        self.db = db or Database()
        self.db.init_db()
        self.pipeline = Pipeline(db=self.db)
        self.cache = ResultCache(db=self.db)

    def process_batch(
        self,
        queries: list[str],
        skip_verifier: bool = False,
        use_cache: bool = True,
        telegram_chat_id: int = None,
        telegram_user_id: int = None,
    ) -> dict:
        """
        Обрабатывает список запросов последовательно.

        Returns:
        {
            "total": int,
            "completed": int,
            "cached": int,
            "failed": int,
            "results": [dict],
            "duration_seconds": float
        }
        """
        start = time.time()
        results = []
        completed = 0
        cached = 0
        failed = 0

        for i, query in enumerate(queries):
            logger.info(f"Batch [{i+1}/{len(queries)}]: {query}")

            # Проверить кэш
            if use_cache:
                cached_result = self.cache.get_cached_result(query)
                if cached_result:
                    results.append(cached_result)
                    cached += 1
                    logger.info(f"  -> cached (request #{cached_result['request_id']})")
                    continue

            # Запустить pipeline
            try:
                result = self.pipeline.run(
                    query,
                    skip_verifier=skip_verifier,
                    telegram_chat_id=telegram_chat_id,
                    telegram_user_id=telegram_user_id,
                )
                results.append(result)
                if result["status"] == "completed":
                    completed += 1
                else:
                    failed += 1
            except Exception as e:
                logger.error(f"Batch item failed: {query}: {e}")
                results.append({
                    "status": "error",
                    "query": query,
                    "errors": [str(e)],
                })
                failed += 1

        duration = time.time() - start
        return {
            "total": len(queries),
            "completed": completed,
            "cached": cached,
            "failed": failed,
            "results": results,
            "duration_seconds": round(duration, 2),
        }

    def process_batch_from_file(self, filepath: str, **kwargs) -> dict:
        """Загружает список из файла (по одному продукту на строку) и обрабатывает."""
        with open(filepath, "r", encoding="utf-8") as f:
            queries = [line.strip() for line in f if line.strip() and not line.startswith("#")]
        return self.process_batch(queries, **kwargs)
