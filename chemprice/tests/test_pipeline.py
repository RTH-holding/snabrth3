"""Tests for pipeline and batch."""
import os
import tempfile
import pytest
from chemprice.core.db import Database
from chemprice.core.cache import ResultCache
from chemprice.core.feedback import FeedbackProcessor
from chemprice.orchestrator.strategy import StrategySelector, DEFAULT_STRATEGY


@pytest.fixture
def db():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    database = Database(db_path)
    database.init_db()
    yield database
    database.close()
    os.unlink(db_path)


class TestCache:
    def test_empty_cache(self, db):
        cache = ResultCache(db)
        result = cache.get_cached_result("nonexistent")
        assert result is None

    def test_invalidate_cache(self, db):
        cache = ResultCache(db)
        cache.invalidate_cache(product_name="test")  # Не должен падать


class TestStrategy:
    def test_default_strategy(self, db):
        s = StrategySelector(db)
        strat = s.select_strategy()
        assert strat["name"] == DEFAULT_STRATEGY["name"]

    def test_seed_strategies(self, db):
        s = StrategySelector(db)
        created = s.seed_default_strategies()
        assert created >= 4
        strats = s.get_active_strategies()
        assert len(strats) >= 4


class TestFeedback:
    def test_submit_feedback(self, db):
        rid = db.create_search_request(product_name="Test")
        fp = FeedbackProcessor(db)
        fid = fp.submit_feedback(
            request_id=rid,
            product_accuracy=4, price_accuracy=3,
            supplier_quality=4, document_quality=3,
            commercial_usefulness=4, overall_score=4,
        )
        assert fid > 0

    def test_invalid_score(self, db):
        rid = db.create_search_request(product_name="Test")
        fp = FeedbackProcessor(db)
        with pytest.raises(ValueError):
            fp.submit_feedback(request_id=rid, product_accuracy=6,
                             price_accuracy=3, supplier_quality=3,
                             document_quality=3, commercial_usefulness=3, overall_score=3)

    def test_invalid_request(self, db):
        fp = FeedbackProcessor(db)
        with pytest.raises(ValueError):
            fp.submit_feedback(request_id=99999, product_accuracy=3,
                             price_accuracy=3, supplier_quality=3,
                             document_quality=3, commercial_usefulness=3, overall_score=3)
