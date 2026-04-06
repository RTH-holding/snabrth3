"""Tests for agent modules."""
import pytest
from chemprice.agents.normalizer import NormalizerAgent
from chemprice.agents.researcher import ResearcherAgent
from chemprice.agents.verifier import VerifierAgent
from chemprice.agents.analyst import AnalystAgent


class TestAgentInit:
    def test_normalizer_name(self):
        a = NormalizerAgent()
        assert a.name == "normalizer"

    def test_researcher_name(self):
        a = ResearcherAgent()
        assert a.name == "researcher"

    def test_verifier_name(self):
        a = VerifierAgent()
        assert a.name == "verifier"

    def test_analyst_name(self):
        a = AnalystAgent()
        assert a.name == "analyst"


class TestNormalizerPrompt:
    def test_build_prompt_contains_query(self):
        a = NormalizerAgent()
        prompt = a.build_prompt({"user_query": "sodium sulfate 20t FOB"})
        assert "sodium sulfate" in prompt

    def test_build_prompt_includes_products(self):
        a = NormalizerAgent()
        prompt = a.build_prompt({
            "user_query": "test",
            "known_products": [{"canonical_name": "Test", "cas_number": "123"}]
        })
        assert "123" in prompt


class TestJsonParsing:
    def test_parse_valid_json(self):
        a = NormalizerAgent()
        result = a.parse_json_response('{"status": "success", "payload": {}}')
        assert result["status"] == "success"

    def test_parse_markdown_json(self):
        a = NormalizerAgent()
        result = a.parse_json_response('```json\n{"status": "ok"}\n```')
        assert result["status"] == "ok"

    def test_parse_invalid_json(self):
        a = NormalizerAgent()
        result = a.parse_json_response("not json at all")
        assert result["status"] == "error"

    def test_parse_json_in_text(self):
        a = NormalizerAgent()
        result = a.parse_json_response('Here is the result: {"status": "success", "payload": {}}')
        assert result["status"] == "success"


class TestAnalystProcessLocally:
    def test_process_with_offers(self):
        a = AnalystAgent()
        result = a.process_locally({
            "verified_data": {
                "payload": {"offers": [
                    {"supplier_name_en": "A", "supplier_type": "manufacturer",
                     "price_usd_per_ton": 130, "trust_score": 0.8,
                     "has_coa": True, "has_msds": True, "quote_date": "2026-04-01"},
                    {"supplier_name_en": "B", "supplier_type": "trader",
                     "price_usd_per_ton": 125, "trust_score": 0.5,
                     "has_coa": False, "has_msds": False},
                ]},
                "verifier_result": {"payload": {"offer_verdicts": [], "warnings": []}},
                "confidence": 0.7,
            },
            "benchmarks": [{"price_usd_per_ton": 128}],
        })
        assert result["status"] == "success"
        assert len(result["payload"]["manufacturers_shortlist"]) == 1
        assert len(result["payload"]["traders_shortlist"]) == 1

    def test_process_empty(self):
        a = AnalystAgent()
        result = a.process_locally({"verified_data": {"payload": {"offers": []}}, "benchmarks": []})
        assert result["status"] == "success"
