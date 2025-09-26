"""Tests for configuration management."""

import pytest
import tempfile
import json
from pathlib import Path

from app.core.config import ConfigManager, DEFAULT_CONFIG


class TestConfigManager:
    """Test the ConfigManager class."""
    
    def test_default_config_creation(self):
        """Test that default configuration is created correctly."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config_dir = Path(tmp_dir)
            config = ConfigManager(config_dir)
            
            assert config.get('focus_minutes') == 25
            assert config.get('short_rest_minutes') == 5
            assert config.get('long_rest_minutes') == 15
            assert config.get('long_rest_interval') == 4
            assert config.get('auto_start_next') == False
            assert config.get('sound.enabled') == True
            assert config.get('sound.use_system_default') == True
    
    def test_config_persistence(self):
        """Test that configuration is saved and loaded correctly."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config_dir = Path(tmp_dir)
            
            # Create and modify configuration
            config1 = ConfigManager(config_dir)
            config1.set('focus_minutes', 30)
            config1.set('sound.volume', 0.8)
            config1.save()
            
            # Load configuration in new instance
            config2 = ConfigManager(config_dir)
            assert config2.get('focus_minutes') == 30
            assert config2.get('sound.volume') == 0.8
            assert config2.get('short_rest_minutes') == 5  # Default should be preserved
    
    def test_nested_config_access(self):
        """Test nested configuration access with dot notation."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config_dir = Path(tmp_dir)
            config = ConfigManager(config_dir)
            
            config.set('sound.volume', 0.7)
            config.set('notifications.enabled', False)
            
            assert config.get('sound.volume') == 0.7
            assert config.get('notifications.enabled') == False
            assert config.get('sound.enabled') == True  # Should not be affected
    
    def test_config_validation(self):
        """Test configuration validation."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config_dir = Path(tmp_dir)
            config = ConfigManager(config_dir)
            
            # Valid configuration
            assert config.validate() == True
            
            # Invalid configuration
            config.set('focus_minutes', -5)
            assert config.validate() == False
            
            # Restore valid value
            config.set('focus_minutes', 25)
            assert config.validate() == True
    
    def test_config_merge(self):
        """Test configuration merging with loaded files."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config_dir = Path(tmp_dir)
            config_file = config_dir / 'config.json'
            
            # Create partial config file
            partial_config = {
                'focus_minutes': 45,
                'sound': {
                    'volume': 0.5
                }
            }
            
            config_dir.mkdir(parents=True, exist_ok=True)
            with open(config_file, 'w') as f:
                json.dump(partial_config, f)
            
            # Load configuration
            config = ConfigManager(config_dir)
            
            # Check merged values
            assert config.get('focus_minutes') == 45  # From file
            assert config.get('sound.volume') == 0.5  # From file
            assert config.get('sound.enabled') == True  # From defaults
            assert config.get('short_rest_minutes') == 5  # From defaults
    
    def test_reset_to_defaults(self):
        """Test resetting configuration to defaults."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config_dir = Path(tmp_dir)
            config = ConfigManager(config_dir)
            
            # Modify configuration
            config.set('focus_minutes', 50)
            config.set('sound.volume', 0.3)
            assert config.get('focus_minutes') == 50
            
            # Reset to defaults
            config.reset_to_defaults()
            assert config.get('focus_minutes') == 25
            assert config.get('sound.volume') == 1.0
            assert config.get('sound.enabled') == True
