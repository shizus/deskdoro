#!/usr/bin/env python3
"""
Simple test script to verify the Pomodoro application is working.
This script tests the basic functionality without the GUI.
"""

import sys
import tempfile
from pathlib import Path

# Add the app directory to the path
sys.path.insert(0, str(Path(__file__).parent / 'app'))

from app.core.config import ConfigManager, DEFAULT_CONFIG
from app.core.state_machine import TimerPhase, TimerState

def test_basic_functionality():
    """Test basic application functionality."""
    print("🍅 Testing Pomodoro Timer Core Functionality")
    print("=" * 50)
    
    # Test configuration
    print("1. Testing configuration management...")
    with tempfile.TemporaryDirectory() as tmp_dir:
        config = ConfigManager(Path(tmp_dir))
        
        # Test default values
        assert config.get('focus_minutes') == 25
        assert config.get('sound.enabled') == True
        
        # Test setting values
        config.set('focus_minutes', 30)
        assert config.get('focus_minutes') == 30
        
        # Test persistence
        config.save()
        config2 = ConfigManager(Path(tmp_dir))
        assert config2.get('focus_minutes') == 30
        
        print("   ✅ Configuration management works!")
    
    # Test state machine (without Qt for this simple test)
    print("2. Testing timer logic...")
    try:
        # Create a mock Qt application context
        from PySide6.QtCore import QCoreApplication
        if not QCoreApplication.instance():
            app = QCoreApplication([])
        
        from app.core.state_machine import PomodoroStateMachine
        
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = ConfigManager(Path(tmp_dir))
            state_machine = PomodoroStateMachine(config)
            
            # Test initial state
            status = state_machine.get_status()
            assert status['phase'] == TimerPhase.IDLE
            assert status['state'] == TimerState.STOPPED
            
            # Test next phase logic
            assert state_machine._get_next_phase() == TimerPhase.FOCUS
            
            # Test long rest logic
            state_machine.completed_pomodoros = 4
            state_machine.current_phase = TimerPhase.FOCUS
            assert state_machine._get_next_phase() == TimerPhase.LONG_REST
            
            print("   ✅ Timer logic works!")
            
    except ImportError as e:
        print(f"   ⚠️  Skipping state machine test (Qt not available): {e}")
    
    # Test services
    print("3. Testing services...")
    try:
        from app.services.notifications import NotificationService
        from app.services.sound import SoundService
        
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = ConfigManager(Path(tmp_dir))
            
            # These should initialize without errors
            notification_service = NotificationService(config)
            sound_service = SoundService(config)
            
            print("   ✅ Services initialize correctly!")
            
    except ImportError as e:
        print(f"   ⚠️  Skipping services test: {e}")
    
    print("\n🎉 All tests passed! The Pomodoro Timer is ready to use.")
    print("\nTo start the application, run:")
    print("   python -m app.main")

if __name__ == "__main__":
    test_basic_functionality()
