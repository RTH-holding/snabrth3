import os
from dataclasses import dataclass, field


@dataclass
class Config:
    DB_PATH: str = "chemprice/data/chemprice.db"
    TELEGRAM_TOKEN: str = field(default_factory=lambda: os.environ.get("CHEMPRICE_TELEGRAM_TOKEN", ""))
    ALLOWED_USERS: list = field(default_factory=lambda: [
        int(x.strip()) for x in os.environ.get("CHEMPRICE_ALLOWED_USERS", "").split(",") if x.strip()
    ])
    PIPELINE_TIMEOUT_SEC: int = 900
    MAX_REWORK_CYCLES: int = 2
    CLAUDE_MODEL: str = "claude-sonnet-4-20250514"
    CNY_USD_RATE: float = 0.138
    LOG_LEVEL: str = "INFO"
