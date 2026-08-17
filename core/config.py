"""
core/config.py — Configuration loader for StartupRadar.
"""

import yaml
from pathlib import Path
from typing import Dict, Any

_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.yaml"
_config_cache: Dict[str, Any] = {}


def load_config() -> Dict[str, Any]:
    """Load and cache config.yaml."""
    global _config_cache
    if not _config_cache:
        try:
            with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
                _config_cache = yaml.safe_load(f) or {}
        except Exception as e:
            print(f"Warning: Could not load config.yaml: {e}")
            _config_cache = {}
    return _config_cache


def get_model(role: str) -> str:
    """Get model for a specific role from config."""
    cfg = load_config()
    return cfg.get("models", {}).get(role, "nvidia/nemotron-3-super-120b-a12b")


def get_schedule() -> Dict[str, Any]:
    """Get schedule settings."""
    cfg = load_config()
    return cfg.get("schedule", {})


def get_market_filters() -> Dict[str, Any]:
    """Get market filter settings."""
    cfg = load_config()
    return cfg.get("market_filters", {})


def get_research_settings() -> Dict[str, Any]:
    """Get research settings."""
    cfg = load_config()
    return cfg.get("research", {})


def get_config() -> Dict[str, Any]:
    """Get full config."""
    return load_config()