"""Configuration management for Chrysalis."""

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class ChrysalisConfig:
    """Configuration for Chrysalis CLI tool."""

    # Git settings
    repo_path: str = "."
    snapshot_branch_prefix: str = "chrysalis/snapshot"

    # LSP settings
    language_servers: dict = None
    
    # UI settings
    preview_mode: bool = True
    interactive_mode: bool = True

    def __post_init__(self):
        if self.language_servers is None:
            self.language_servers = {}

    @classmethod
    def from_file(cls, config_path: Optional[str] = None) -> "ChrysalisConfig":
        """Load configuration from a TOML file."""
        # Placeholder for future implementation of loading from file
        # For now, return default config
        return cls()
    
    def get_language_server(self, language: str) -> Optional[str]:
        """Get the language server command for a given language."""
        return self.language_servers.get(language)

# Global config instance
CONFIG = ChrysalisConfig.from_file()
