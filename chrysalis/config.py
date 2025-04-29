import os
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from pydantic import BaseModel, Field, validator
except ImportError:
    print("Warning: pydantic not installed. Using a basic config model without validation.")
    BaseModel = object
    Field = lambda default=..., **kwargs: default # type: ignore
    validator = lambda *args, **kwargs: lambda func: func # type: ignore


class LspServerConfig(BaseModel):
    """Configuration for a single language server."""
    command: List[str] = Field(..., description="The command to start the language server.")
    # Add other potential LSP server configurations like initialization_options, etc.
    # initialization_options: Optional[Dict[str, Any]] = None


class Config(BaseModel):
    """Main configuration model for Chrysalis."""
    # General settings can be added here
    # e.g., default_refactor_policy: str = "interactive"
    
    language_servers: Dict[str, LspServerConfig] = Field(
        default_factory=dict,
        description="Mapping of language IDs to their server configurations."
    )

    @validator('language_servers', pre=True, each_item=True)
    def validate_server_config(cls, v: Any):
        if isinstance(v, list):
            return LspServerConfig(command=v)
        if isinstance(v, dict) and 'command' in v:
             return LspServerConfig(**v)
        raise ValueError("LSP server config must be a list of command strings or a dict with a 'command' key.")


def load_config(project_path: str) -> Config:
    """
    Loads configuration from .chrysalis.json or .chrysalis.yaml in the project root.
    
    This function looks for a configuration file (e.g., .chrysalis.json or .chrysalis.yaml)
    in the given project directory. If found, it parses the file and returns a Config
    object. If not found, it returns a default Config object.
    
    Args:
        project_path: The absolute path to the project's root directory.
        
    Returns:
        A populated Config instance.
    """
    path = Path(project_path)
    config_file = None
    
    # Look for JSON config
    if (path / '.chrysalis.json').exists():
        config_file = path / '.chrysalis.json'
    # Look for YAML config
    elif (path / '.chrysalis.yaml').exists():
        config_file = path / '.chrysalis.yaml'

    if config_file:
        print(f"Loading config from {config_file}")
        try:
            if config_file.suffix == '.json':
                import json
                data = json.loads(config_file.read_text())
            elif config_file.suffix in ['.yaml', '.yml']:
                import yaml
                data = yaml.safe_load(config_file.read_text())
            else:
                # Should not happen
                data = {}
            return Config(**data)
        except ImportError as e:
            print(f"Error: Could not import a required dependency for parsing config file: {e}")
            print("Please install 'pyyaml' for YAML support or ensure JSON is valid.")
        except Exception as e:
            print(f"Warning: Could not parse config file {config_file}: {e}. Using defaults.")
            # Fallback to default config

    print("No .chrysalis.json or .chrysalis.yaml found. Using default configuration.")
    return Config()
