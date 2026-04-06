from __future__ import annotations
import json
import random
import logging
from chemprice.core.db import Database

logger = logging.getLogger(__name__)

DEFAULT_STRATEGY = {
    "name": "default_balanced",
    "version": 1,
    "config": {
        "min_offers": 5,
        "max_offers": 15,
        "priority_sources": ["alibaba.com", "1688.com", "made-in-china.com"],
        "include_chemical_portals": True,
        "include_benchmarks": True,
        "search_depth": "standard",
        "price_freshness_days": 90,
        "prefer_manufacturers": True,
    },
}


class StrategySelector:
    """Выбирает стратегию поиска: 80% лучшая, 20% exploration."""

    def __init__(self, db: Database):
        self.db = db

    def select_strategy(self, product_category: str = None) -> dict:
        """
        Выбирает стратегию для категории продукта.

        Логика:
        1. Загрузить все активные стратегии для категории
        2. Если нет стратегий — вернуть DEFAULT_STRATEGY
        3. 80% — лучшая по avg_score
        4. 20% — случайная (exploration)
        5. Увеличить times_used для выбранной стратегии
        """
        strategies = self.get_active_strategies(product_category)
        if not strategies:
            logger.info("No active strategies for category=%r, using default", product_category)
            return dict(DEFAULT_STRATEGY)

        if random.random() < 0.20:
            chosen = random.choice(strategies)
            logger.debug("Exploration: picked random strategy id=%s", chosen.get("id"))
        else:
            chosen = max(strategies, key=lambda s: s.get("avg_score") or 0.0)
            logger.debug("Exploitation: picked best strategy id=%s score=%.3f",
                         chosen.get("id"), chosen.get("avg_score") or 0.0)

        self._increment_times_used(chosen["id"])

        config = chosen.get("config")
        if isinstance(config, str):
            try:
                config = json.loads(config)
            except (json.JSONDecodeError, TypeError):
                config = {}

        return {
            "name": chosen.get("strategy_name", "unknown"),
            "version": chosen.get("version", 1),
            "config": config or {},
            "strategy_id": chosen["id"],
        }

    def create_strategy(self, product_category: str, name: str, config: dict) -> int:
        """Создать новую стратегию."""
        return self.db._insert(
            "search_strategies",
            product_category=product_category,
            strategy_name=name,
            version=1,
            config=json.dumps(config),
            times_used=0,
            avg_score=0.0,
            is_active=1,
        )

    def update_strategy_score(self, strategy_id: int, new_score: float):
        """Обновить avg_score стратегии после feedback."""
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE search_strategies SET avg_score = ? WHERE id = ?",
                (new_score, strategy_id),
            )

    def get_active_strategies(self, product_category: str = None) -> list[dict]:
        """Получить все активные стратегии (опционально по категории)."""
        if product_category:
            rows = self.db._get_many(
                "search_strategies",
                "is_active = 1 AND product_category = ?",
                (product_category,),
            )
        else:
            rows = self.db._get_many(
                "search_strategies",
                "is_active = 1",
                (),
            )
        return rows

    def deactivate_strategy(self, strategy_id: int):
        """Деактивировать стратегию."""
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE search_strategies SET is_active = 0 WHERE id = ?",
                (strategy_id,),
            )

    def seed_default_strategies(self) -> int:
        """Создать дефолтные стратегии для основных категорий."""
        strategies = [
            {
                "product_category": "inorganic_salts",
                "name": "inorganic_balanced",
                "config": {
                    "min_offers": 5, "max_offers": 15,
                    "priority_sources": ["alibaba.com", "1688.com", "made-in-china.com"],
                    "include_chemical_portals": True,
                    "include_benchmarks": True,
                    "search_depth": "standard",
                    "price_freshness_days": 90,
                    "prefer_manufacturers": True,
                },
            },
            {
                "product_category": "organic_acids",
                "name": "organic_acids_deep",
                "config": {
                    "min_offers": 5, "max_offers": 10,
                    "priority_sources": ["alibaba.com", "chemnet.com", "lookchem.com"],
                    "include_chemical_portals": True,
                    "include_benchmarks": True,
                    "search_depth": "deep",
                    "price_freshness_days": 60,
                    "prefer_manufacturers": True,
                },
            },
            {
                "product_category": "polymers",
                "name": "polymers_standard",
                "config": {
                    "min_offers": 3, "max_offers": 10,
                    "priority_sources": ["alibaba.com", "1688.com"],
                    "include_chemical_portals": True,
                    "include_benchmarks": True,
                    "search_depth": "standard",
                    "price_freshness_days": 60,
                    "prefer_manufacturers": True,
                },
            },
            {
                "product_category": "food_additives",
                "name": "food_grade_strict",
                "config": {
                    "min_offers": 5, "max_offers": 12,
                    "priority_sources": ["alibaba.com", "made-in-china.com"],
                    "include_chemical_portals": True,
                    "include_benchmarks": True,
                    "search_depth": "deep",
                    "price_freshness_days": 45,
                    "prefer_manufacturers": True,
                    "require_certifications": ["ISO22000", "HACCP", "HALAL"],
                },
            },
            {
                "product_category": "default",
                "name": "default_balanced",
                "config": {
                    "min_offers": 5, "max_offers": 15,
                    "priority_sources": ["alibaba.com", "1688.com", "made-in-china.com"],
                    "include_chemical_portals": True,
                    "include_benchmarks": True,
                    "search_depth": "standard",
                    "price_freshness_days": 90,
                    "prefer_manufacturers": True,
                },
            },
        ]
        created = 0
        for s in strategies:
            existing = self.db.conn.execute(
                "SELECT id FROM search_strategies WHERE product_category = ? AND strategy_name = ? AND is_active = 1",
                (s["product_category"], s["name"]),
            ).fetchone()
            if not existing:
                self.create_strategy(s["product_category"], s["name"], s["config"])
                created += 1
        return created

    def _increment_times_used(self, strategy_id: int):
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE search_strategies SET times_used = times_used + 1 WHERE id = ?",
                (strategy_id,),
            )
