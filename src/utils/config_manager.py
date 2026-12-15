"""
Configuration Management Module

Handles loading and accessing configuration from YAML files with
environment variable override support.
"""

import os
import yaml
from typing import Any, Optional, Dict
from pathlib import Path


class ConfigManager:
    """
    Manages application configuration from YAML files.
    
    Supports:
    - Environment variable overrides
    - Nested configuration access
    - Default value handling
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration manager.
        
        Args:
            config_path: Path to configuration file. If None, uses default.
        """
        if config_path is None:
            # Default config path
            project_root = Path(__file__).parent.parent.parent
            config_path = project_root / 'config' / 'config.yaml'
        
        self.config_path = Path(config_path)
        self._config_data = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        if not self.config_path.exists():
            # Try loading example config
            example_config = self.config_path.parent / 'config.example.yaml'
            if example_config.exists():
                print(f"Warning: {self.config_path} not found. Using example config.")
                print(f"Please copy {example_config} to {self.config_path} and configure your settings.")
                self.config_path = example_config
            else:
                raise FileNotFoundError(f"Configuration file not found: {self.config_path}")
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML in config file: {e}")
        except Exception as e:
            raise Exception(f"Error loading config file: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value with support for nested keys.
        
        Args:
            key: Configuration key (supports dot notation for nested access)
            default: Default value if key not found
            
        Returns:
            Configuration value or default
            
        Examples:
            config.get('angel_one.api_key')
            config.get('trading.rsi_period', 14)
        """
        # Check for environment variable override
        env_key = key.upper().replace('.', '_')
        env_value = os.getenv(env_key)
        if env_value is not None:
            # Try to convert to appropriate type
            return self._convert_env_value(env_value)
        
        # Navigate through nested configuration
        keys = key.split('.')
        value = self._config_data
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def _convert_env_value(self, value: str) -> Any:
        """Convert environment variable string to appropriate type."""
        # Boolean conversion
        if value.lower() in ('true', 'false'):
            return value.lower() == 'true'
        
        # Integer conversion
        try:
            return int(value)
        except ValueError:
            pass
        
        # Float conversion
        try:
            return float(value)
        except ValueError:
            pass
        
        # Return as string
        return value
    
    def set(self, key: str, value: Any) -> None:
        """
        Set configuration value (runtime only, not persisted).
        
        Args:
            key: Configuration key (supports dot notation)
            value: Value to set
        """
        keys = key.split('.')
        config = self._config_data
        
        # Navigate to parent key
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        # Set final value
        config[keys[-1]] = value
    
    def reload(self) -> None:
        """Reload configuration from file."""
        self._config_data = self._load_config()
    
    def get_section(self, section: str) -> Dict[str, Any]:
        """
        Get entire configuration section.
        
        Args:
            section: Section name
            
        Returns:
            Dictionary containing section data
        """
        return self.get(section, {})
    
    def has_key(self, key: str) -> bool:
        """
        Check if configuration key exists.
        
        Args:
            key: Configuration key to check
            
        Returns:
            True if key exists, False otherwise
        """
        return self.get(key) is not None
    
    def validate_required_keys(self, required_keys: list) -> None:
        """
        Validate that required configuration keys exist.
        
        Args:
            required_keys: List of required configuration keys
            
        Raises:
            ValueError: If any required key is missing
        """
        missing_keys = []
        
        for key in required_keys:
            if not self.has_key(key):
                missing_keys.append(key)
        
        if missing_keys:
            raise ValueError(f"Missing required configuration keys: {missing_keys}")
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Get complete configuration as dictionary.
        
        Returns:
            Complete configuration dictionary
        """
        return self._config_data.copy()
    
    def __str__(self) -> str:
        """String representation of configuration."""
        return f"ConfigManager(config_path={self.config_path})"
    
    def __repr__(self) -> str:
        """Detailed string representation."""
        return f"ConfigManager(config_path='{self.config_path}', keys={list(self._config_data.keys())})"