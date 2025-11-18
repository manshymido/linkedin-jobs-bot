"""Configuration loader with YAML and environment variable support."""

import os
import yaml
from pathlib import Path
from typing import Any, Dict
from dotenv import load_dotenv


class ConfigLoader:
    """Loads configuration from YAML file with environment variable substitution."""
    
    def __init__(self, config_path: str = "config/config.yaml", env_path: str = "config/.env"):
        """
        Initialize config loader.
        
        Args:
            config_path: Path to YAML config file
            env_path: Path to .env file
        """
        self.config_path = Path(config_path)
        self.env_path = Path(env_path)
        
        # Load environment variables
        if self.env_path.exists():
            load_dotenv(self.env_path)
        else:
            # Try loading from root directory
            root_env = Path(".env")
            if root_env.exists():
                load_dotenv(root_env)
        
        # Load YAML config
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load and parse YAML configuration file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")
        
        with open(self.config_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Substitute environment variables
        content = self._substitute_env_vars(content)
        
        return yaml.safe_load(content)
    
    def _substitute_env_vars(self, content: str) -> str:
        """Substitute ${VAR} and ${VAR:default} patterns with environment variables."""
        import re
        
        def replace_var(match):
            var_expr = match.group(1)
            if ':' in var_expr:
                var_name, default = var_expr.split(':', 1)
                return os.getenv(var_name.strip(), default.strip())
            else:
                return os.getenv(var_expr.strip(), match.group(0))
        
        pattern = r'\$\{([^}]+)\}'
        return re.sub(pattern, replace_var, content)
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation (e.g., 'database.host').
        
        Args:
            key: Configuration key in dot notation
            default: Default value if key not found
        
        Returns:
            Configuration value
        """
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def get_section(self, section: str) -> Dict[str, Any]:
        """
        Get entire configuration section.
        
        Args:
            section: Section name
        
        Returns:
            Dictionary containing section configuration
        """
        return self.config.get(section, {})
    
    def __getitem__(self, key: str) -> Any:
        """Allow dictionary-like access."""
        return self.get(key)

