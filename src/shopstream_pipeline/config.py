from __future__ import annotations

import logging
from pathlib import Path
from typing import Any


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("pipeline.log"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


def build_config() -> dict[str, Any]:
    """Return pipeline configuration without executing side effects."""
    return {
        "input_dir": Path("data/raw"),
        "output_dir": Path("data/processed"),
        "crm_api_url": "https://api.shopstream.example.com/v2/customers",
        "crm_api_key": "sk-xxxx",
        "valid_regions": ["US", "EU", "APAC"],
        "email_regex": r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$",
        "quality_threshold": 0.95,
        "source_priority": {"crm": 1, "website": 2, "erp": 3, "marketing": 4},
    }


CONFIG = build_config()


def ensure_directories(config: dict[str, Any] | None = None) -> None:
    """Create input and output directories if they do not exist."""
    cfg = config or CONFIG
    for directory in (cfg["input_dir"], cfg["output_dir"]):
        directory.mkdir(parents=True, exist_ok=True)
