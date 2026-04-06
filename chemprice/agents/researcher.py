import json
from chemprice.agents.base import BaseAgent


class ResearcherAgent(BaseAgent):
    def __init__(self, db=None):
        super().__init__(name="researcher", db=db)

    def get_prompt_template(self) -> str:
        return self.load_prompt_from_file()

    def build_prompt(self, context: dict) -> str:
        base = self.get_base_prompt()
        template = self.get_prompt_template()
        normalized_profile = context.get("normalized_profile", {})
        known_suppliers = context.get("known_suppliers", [])
        historical_prices = context.get("historical_prices", [])
        search_strategy = context.get("search_strategy", {})

        prompt = f"{base}\n\n{template}\n\n"
        if normalized_profile:
            prompt += f"## Normalized Product Profile\n{json.dumps(normalized_profile, ensure_ascii=False)}\n\n"
        if known_suppliers:
            prompt += f"## Known Suppliers\n{json.dumps(known_suppliers, ensure_ascii=False)}\n\n"
        if historical_prices:
            prompt += f"## Historical Prices\n{json.dumps(historical_prices, ensure_ascii=False)}\n\n"
        if search_strategy:
            prompt += f"## Search Strategy\n{json.dumps(search_strategy, ensure_ascii=False)}\n\n"
        prompt += "Respond with valid JSON only."
        return prompt

    def parse_response(self, raw_response: str) -> dict:
        return self.parse_json_response(raw_response)
