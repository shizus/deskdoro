"""Configuration management for the Pomodoro app."""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional
import logging
import copy

logger = logging.getLogger(__name__)

DEFAULT_CONFIG = {
    "focus_minutes": 25,
    "short_rest_minutes": 5,
    "long_rest_minutes": 15,
    "long_rest_interval": 4,
    "auto_start_next": False,
    "sound": {
        "enabled": True,
        "file": None,
        "volume": 1.0,
        "use_system_default": True
    },
    "notifications": {
        "enabled": True,
        "show_remaining_time": True
    }
}

class ConfigManager:
    """Manages application configuration with JSON persistence."""
    
    def __init__(self, config_dir: Optional[Path] = None):
        if config_dir is None:
            # Use user's AppData directory on Windows
            config_dir = Path(os.getenv('APPDATA', '.')) / 'PomodoroApp'
        
        self.config_dir = Path(config_dir)
        self.config_file = self.config_dir / 'config.json'
        self.config = copy.deepcopy(DEFAULT_CONFIG)
        
        # Ensure config directory exists
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        self.load()
    
    def load(self) -> None:
        """Load configuration from JSON file."""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)
                    # Merge with defaults to handle missing keys
                    self._merge_config(self.config, loaded_config)
                logger.info(f"Configuration loaded from {self.config_file}")
            else:
                logger.info("No config file found, using defaults")
                self.save()  # Create default config file
        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            logger.info("Using default configuration")
    
    def save(self) -> None:
        """Save current configuration to JSON file."""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            logger.info(f"Configuration saved to {self.config_file}")
        except Exception as e:
            logger.error(f"Failed to save config: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key (supports dot notation)."""
        keys = key.split('.')
        value = self.config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def set(self, key: str, value: Any) -> None:
        """Set configuration value by key (supports dot notation)."""
        keys = key.split('.')
        config = self.config
        
        # Navigate to the parent of the target key
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        # Set the value
        config[keys[-1]] = value
        logger.debug(f"Config updated: {key} = {value}")
    
    def _merge_config(self, base: Dict, overlay: Dict) -> None:
        """Recursively merge overlay config into base config."""
        for key, value in overlay.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge_config(base[key], value)
            else:
                base[key] = value
    
    def reset_to_defaults(self) -> None:
        """Reset configuration to default values."""
        self.config = copy.deepcopy(DEFAULT_CONFIG)
        self.save()
        logger.info("Configuration reset to defaults")
    
    def validate(self) -> bool:
        """Validate current configuration."""
        try:
            # Check required numeric values
            assert self.get('focus_minutes', 0) > 0
            assert self.get('short_rest_minutes', 0) > 0
            assert self.get('long_rest_minutes', 0) > 0
            assert self.get('long_rest_interval', 0) > 0
            assert 0.0 <= self.get('sound.volume', 1.0) <= 1.0
            
            return True
        except (AssertionError, TypeError):
            logger.error("Configuration validation failed")
            return False
