"""Tests for core modules."""
import os
import tempfile
import pytest
from chemprice.core.db import Database
from chemprice.core.config import Config
from chemprice.core.currency import CurrencyConverter
from chemprice.core.scoring import (
    calculate_offer_score,
    calculate_benchmark_alignment,
    calculate_price_freshness,
    calculate_document_coverage,
    calculate_completeness,
    should_hard_reject,
)
from chemprice.core.models import AgentResponse, NormalizedProduct, SupplierOffer


@pytest.fixture
def db():
    """Создаёт временную БД для тестов."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    database = Database(db_path)
    database.init_db()
    yield database
    database.close()
    os.unlink(db_path)


class TestDatabase:
    def test_init_creates_tables(self, db):
        tables = db.conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        table_names = [t["name"] for t in tables]
        assert "products" in table_names
        assert "offers" in table_names
        assert "suppliers" in table_names
        assert "feedback" in table_names

    def test_add_and_get_product(self, db):
        pid = db.add_product(canonical_name="Test Chemical", cas_number="123-45-6")
        product = db.get_product_by_cas("123-45-6")
        assert product is not None
        assert product["canonical_name"] == "Test Chemical"
        assert product["id"] == pid

    def test_get_product_by_name(self, db):
        db.add_product(canonical_name="Sodium Chloride", cas_number="7647-14-5")
        product = db.get_product_by_name("sodium chloride")  # case insensitive
        assert product is not None

    def test_search_request_lifecycle(self, db):
        rid = db.create_search_request(product_name="Test Product")
        req = db.get_search_request(rid)
        assert req["status"] == "pending"
        db.update_search_request_status(rid, "completed")
        req = db.get_search_request(rid)
        assert req["status"] == "completed"

    def test_add_supplier_and_offers(self, db):
        sid = db.add_supplier(name_en="Test Corp", supplier_type="manufacturer")
        rid = db.create_search_request(product_name="Test")
        oid = db.add_offer(request_id=rid, supplier_id=sid, price_usd_per_ton=130.0)
        offers = db.get_offers_by_request(rid)
        assert len(offers) == 1
        assert offers[0]["price_usd_per_ton"] == 130.0

    def test_seed_sources(self, db):
        db.seed_sources()
        source = db.get_source_by_domain("alibaba.com")
        assert source is not None
        assert source["source_type"] == "marketplace"

    def test_stats(self, db):
        stats = db.get_stats()
        assert "total_products" in stats
        assert "total_suppliers" in stats

    def test_search_products(self, db):
        db.add_product(canonical_name="Sodium Sulfate", cas_number="7757-82-6")
        db.add_product(canonical_name="Calcium Chloride", cas_number="10043-52-4")
        results = db.search_products("sulfate")
        assert len(results) >= 1
        assert any("Sulfate" in r["canonical_name"] for r in results)


class TestCurrency:
    def test_cny_to_usd(self):
        c = CurrencyConverter()
        assert c.cny_to_usd(1000) == pytest.approx(138.0, abs=1)

    def test_usd_to_cny(self):
        c = CurrencyConverter()
        result = c.usd_to_cny(138)
        assert result == pytest.approx(1000, abs=10)

    def test_kg_to_ton(self):
        c = CurrencyConverter()
        assert c.convert_price_per_kg_to_ton(1.0) == 1000.0

    def test_normalize_price(self):
        c = CurrencyConverter()
        result = c.normalize_price_to_usd_per_ton(1000, "CNY", "ton")
        assert result == pytest.approx(138.0, abs=1)
        result_kg = c.normalize_price_to_usd_per_ton(1.0, "USD", "kg")
        assert result_kg == 1000.0


class TestScoring:
    def test_offer_score_range(self):
        score = calculate_offer_score(1.0, 1.0, 1.0, 1.0, 1.0, 1.0)
        assert 0 <= score <= 1.0
        score_zero = calculate_offer_score(0, 0, 0, 0, 0, 0)
        assert score_zero == 0

    def test_benchmark_alignment(self):
        # Внутри диапазона = 1.0
        assert calculate_benchmark_alignment(130, 120, 140) == 1.0
        # Снаружи = меньше 1.0
        assert calculate_benchmark_alignment(200, 120, 140) < 1.0

    def test_document_coverage(self):
        assert calculate_document_coverage(True, True) == 1.0
        assert calculate_document_coverage(True, False) == pytest.approx(0.6)
        assert calculate_document_coverage(False, False) == 0.0

    def test_price_freshness_no_date(self):
        assert calculate_price_freshness(None) == 0.0

    def test_completeness(self):
        # Используем реальные имена полей из calculate_completeness
        full = {"price_usd_per_ton": 130, "incoterms": "FOB", "port": "Shanghai",
                "moq_tons": 20, "packaging": "bags", "lead_time_days": 7, "quote_date": "2026-01-01"}
        score = calculate_completeness(full)
        assert score == pytest.approx(1.0, abs=0.01)

        empty = {}
        assert calculate_completeness(empty) == 0.0


class TestModels:
    def test_agent_response(self):
        r = AgentResponse(status="success", confidence=0.8, explanation=["ok"], payload={}, errors=[])
        d = r.to_dict()
        assert d["status"] == "success"
        r2 = AgentResponse.from_dict(d)
        assert r2.confidence == 0.8

    def test_normalized_product(self):
        p = NormalizedProduct(
            canonical_name="Test", cas_number="123-45-6",
            synonyms_en=["test"], synonyms_cn=[],
            quality_constraints={}, packaging=None, volume=None,
            delivery_terms=None, application=None,
            ambiguity_flags=[], search_terms_en=[], search_terms_cn=[],
            benchmark_search_terms=[]
        )
        d = p.to_dict()
        assert d["canonical_name"] == "Test"
