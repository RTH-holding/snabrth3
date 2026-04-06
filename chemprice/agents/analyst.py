import json
from chemprice.agents.base import BaseAgent


class AnalystAgent(BaseAgent):
    def __init__(self, db=None):
        super().__init__(name="analyst", db=db)

    def get_prompt_template(self) -> str:
        return self.load_prompt_from_file()

    def build_prompt(self, context: dict) -> str:
        base = self.get_base_prompt()
        template = self.get_prompt_template()
        verified_data = context.get("verified_data", {})
        benchmarks = context.get("benchmarks", {})

        prompt = f"{base}\n\n{template}\n\n"
        if verified_data:
            prompt += f"## Verified Data\n{json.dumps(verified_data, ensure_ascii=False)}\n\n"
        if benchmarks:
            prompt += f"## Benchmarks\n{json.dumps(benchmarks, ensure_ascii=False)}\n\n"
        prompt += "Respond with valid JSON only."
        return prompt

    def parse_response(self, raw_response: str) -> dict:
        return self.parse_json_response(raw_response)
