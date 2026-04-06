import json
import time
import logging
from pathlib import Path
from abc import ABC, abstractmethod

class BaseAgent(ABC):
    """Базовый класс для всех агентов ChemPrice."""

    def __init__(self, name: str, db=None):
        self.name = name
        self.db = db
        self.logger = logging.getLogger(f"chemprice.agent.{name}")

    @abstractmethod
    def get_prompt_template(self) -> str:
        """Возвращает шаблон промпта для агента."""
        pass

    @abstractmethod
    def build_prompt(self, context: dict) -> str:
        """Формирует полный промпт с контекстом."""
        pass

    @abstractmethod
    def parse_response(self, raw_response: str) -> dict:
        """Парсит ответ Claude в структурированный dict."""
        pass

    def load_prompt_from_file(self, prompts_dir: str = "chemprice/prompts") -> str:
        """Загружает промпт из файла prompts/{agent_name}.txt"""
        path = Path(prompts_dir) / f"{self.name}.txt"
        if path.exists():
            return path.read_text(encoding="utf-8")
        self.logger.warning(f"Prompt file not found: {path}")
        return self.get_prompt_template()

    def get_base_prompt(self, prompts_dir: str = "chemprice/prompts") -> str:
        """Загружает базовый промпт из base.txt"""
        path = Path(prompts_dir) / "base.txt"
        if path.exists():
            return path.read_text(encoding="utf-8")
        return ""

    def parse_json_response(self, raw: str) -> dict:
        """Извлекает JSON из ответа Claude. Обрабатывает случай markdown code block."""
        text = raw.strip()
        # Убрать markdown code block если есть
        if text.startswith("```"):
            lines = text.split("\n")
            # Убрать первую строку (```json) и последнюю (```)
            lines = [l for l in lines[1:] if l.strip() != "```"]
            text = "\n".join(lines)
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse JSON: {e}")
            # Попробовать найти JSON в тексте
            start = text.find("{")
            end = text.rfind("}") + 1
            if start >= 0 and end > start:
                try:
                    return json.loads(text[start:end])
                except json.JSONDecodeError:
                    pass
            return {
                "status": "error",
                "confidence": 0,
                "explanation": ["Failed to parse agent response as JSON"],
                "payload": {},
                "errors": [str(e), raw[:500]]
            }

    def run(self, context: dict, request_id: int | None = None) -> dict:
        """
        Основной метод запуска агента.
        1. Формирует промпт
        2. (Вызов Claude — будет реализован в pipeline)
        3. Парсит ответ
        4. Записывает в agent_runs
        Возвращает parsed result dict.
        """
        start_time = time.time()
        prompt = self.build_prompt(context)

        # Вызов Claude будет через orchestrator/pipeline.py
        # Здесь возвращаем промпт для дальнейшей обработки
        result = {
            "agent_name": self.name,
            "prompt": prompt,
            "request_id": request_id,
        }

        return result

    def log_run(self, request_id: int, status: str, confidence: float,
                output_data: dict, errors: list, duration: float):
        """Записывает результат запуска в БД."""
        if self.db:
            self.db.add_agent_run(
                request_id=request_id,
                agent_name=self.name,
                status=status,
                confidence=confidence,
                output_data=json.dumps(output_data),
                errors=json.dumps(errors),
                duration_seconds=duration
            )
