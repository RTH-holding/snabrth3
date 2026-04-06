import json
from chemprice.agents.base import BaseAgent


class NormalizerAgent(BaseAgent):
    def __init__(self, db=None):
        super().__init__(name="normalizer", db=db)

    def get_prompt_template(self) -> str:
        return self.load_prompt_from_file()

    def build_prompt(self, context: dict) -> str:
        base = self.get_base_prompt()
        template = self.get_prompt_template()
        user_query = context.get("user_query", "")
        known_products = context.get("known_products", [])

        prompt = f"{base}\n\n{template}\n\n"
        prompt += f"## User Request\n{user_query}\n\n"
        if known_products:
            prompt += f"## Known Products from Database\n{json.dumps(known_products, ensure_ascii=False)}\n\n"
        prompt += "Respond with valid JSON only."
        return prompt

    def parse_response(self, raw_response: str) -> dict:
        return self.parse_json_response(raw_response)
