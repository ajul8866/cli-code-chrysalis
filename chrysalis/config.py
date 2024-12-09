"""Configuration management for Chrysalis."""

import logging
from pathlib import Path
from typing import Dict, Optional

import yaml

log = logging.getLogger(__name__)

# Define constants for built-in refactoring actions
REFACTOR_RENAME = "rename"
REFACTOR_EXTRACT_METHOD = "extract_method"
REFACTOR_EXTRACT_VARIABLE = "extract_variable"

SUPPORTED_ACTIONS = {
    REFACTOR_RENAME,
    REFACTOR_EXTRACT_METHOD,
    REFACTOR_EXTRACT_VARIABLE,
}

DEFAULT_CONFIG = {
    "git": {
        "snapshot_on_refactor": True,
    },
    "preview": {
        "enabled_by_default": False,
    },
}


class Config:
    """Manages configuration for the Chrysalis tool."""

    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = config_path or Path.cwd() / ".chrysalis.yml"
        self._config: Dict = self._load_config()

    def _load_config(self) -> Dict:
        """Loads configuration from a YAML file, falling back to defaults."""
        if not self.config_path.exists():
            log.debug(
                "Config file not found at %s. Using defaults.", self.config_path
            )
            return DEFAULT_CONFIG

        try:
            with open(self.config_path, "r") as f:
                user_config = yaml.safe_load(f) or {}
            # Merge user config with defaults, giving precedence to user
            merged_config = {**DEFAULT_CONFIG, **user_config}
            log.info("Loaded configuration from %s", self.config_path)
            return merged_config
        except Exception as e:
            log.warning(
                "Error loading config file %s: %s. Using defaults.",
                self.config_path,
                e,
            )
            return DEFAULT_CONFIG

    def get(self, key: str, default: Optional = None):
        """Gets a configuration value using dot notation."""
        keys = key.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value
