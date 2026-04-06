import json
from chemprice.agents.base import BaseAgent


class VerifierAgent(BaseAgent):
    def __init__(self, db=None):
        super().__init__(name="verifier", db=db)

    def get_prompt_template(self) -> str:
        return self.load_prompt_from_file()

    def build_prompt(self, context: dict) -> str:
        base = self.get_base_prompt()
        template = self.get_prompt_template()
        researcher_output = context.get("researcher_output", {})
        normalized_profile = context.get("normalized_profile", {})
        historical_offers = context.get("historical_offers", [])

        prompt = f"{base}\n\n{template}\n\n"
        if researcher_output:
            prompt += f"## Researcher Output\n{json.dumps(researcher_output, ensure_ascii=False)}\n\n"
        if normalized_profile:
            prompt += f"## Normalized Product Profile\n{json.dumps(normalized_profile, ensure_ascii=False)}\n\n"
        if historical_offers:
            prompt += f"## Historical Offers (from previous searches)\n{json.dumps(historical_offers[:10], ensure_ascii=False)}\n\n"

        # Добавить типичный ценовой диапазон если есть в БД
        if self.db:
            cas = normalized_profile.get("cas_number")
            if cas:
                product = self.db.get_product_by_cas(cas)
                if product and product.get("typical_price_range_low"):
                    prompt += f"## Typical Price Range (from database)\n"
                    prompt += f"Low: ${product['typical_price_range_low']}/ton, High: ${product['typical_price_range_high']}/ton\n\n"

                benchmarks = self.db.get_benchmarks_by_cas(cas, limit=5)
                if benchmarks:
                    prompt += f"## Historical Benchmarks\n{json.dumps(benchmarks, ensure_ascii=False)}\n\n"

        prompt += "Respond with valid JSON only."
        return prompt

    def parse_response(self, raw_response: str) -> dict:
        return self.parse_json_response(raw_response)
