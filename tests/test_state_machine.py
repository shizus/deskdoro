"""Tests for the Pomodoro state machine."""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock

from PySide6.QtCore import QCoreApplication
from app.core.state_machine import PomodoroStateMachine, TimerPhase, TimerState
from app.core.config import ConfigManager


@pytest.fixture
def app():
    """Create QCoreApplication for Qt components."""
    if not QCoreApplication.instance():
        app = QCoreApplication([])
    return QCoreApplication.instance()


@pytest.fixture
def config_manager():
    """Create a test configuration manager."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        config_dir = Path(tmp_dir)
        yield ConfigManager(config_dir)


@pytest.fixture
def state_machine(app, config_manager):
    """Create a test state machine."""
    return PomodoroStateMachine(config_manager)


class TestPomodoroStateMachine:
    """Test the PomodoroStateMachine class."""
    
    def test_initial_state(self, state_machine):
        """Test initial state of the state machine."""
        status = state_machine.get_status()
        
        assert status['phase'] == TimerPhase.IDLE
        assert status['state'] == TimerState.STOPPED
        assert status['remaining_seconds'] == 0
        assert status['completed_pomodoros'] == 0
        assert status['next_phase'] == TimerPhase.FOCUS
        assert status['has_override'] == False
    
    def test_start_focus_phase(self, state_machine):
        """Test starting a focus phase."""
        # Mock the timer to avoid actual timing
        state_machine.timer.start = Mock()
        
        success = state_machine.start_phase(TimerPhase.FOCUS)
        
        assert success == True
        assert state_machine.current_phase == TimerPhase.FOCUS
        assert state_machine.current_state == TimerState.RUNNING
        assert state_machine.remaining_seconds == 25 * 60  # 25 minutes default
        state_machine.timer.start.assert_called_once()
    
    def test_phase_duration_configuration(self, state_machine, config_manager):
        """Test that phase durations respect configuration."""
        # Modify configuration
        config_manager.set('focus_minutes', 30)
        config_manager.set('short_rest_minutes', 10)
        
        # Mock the timer
        state_machine.timer.start = Mock()
        
        # Test focus phase duration
        state_machine.start_phase(TimerPhase.FOCUS)
        assert state_machine.remaining_seconds == 30 * 60
        
        # Stop and test short rest duration
        state_machine.stop()
        state_machine.start_phase(TimerPhase.SHORT_REST)
        assert state_machine.remaining_seconds == 10 * 60
    
    def test_pause_and_resume(self, state_machine):
        """Test pausing and resuming the timer."""
        # Mock the timer
        state_machine.timer.start = Mock()
        state_machine.timer.stop = Mock()
        
        # Start a phase
        state_machine.start_phase(TimerPhase.FOCUS)
        assert state_machine.current_state == TimerState.RUNNING
        
        # Pause
        success = state_machine.pause()
        assert success == True
        assert state_machine.current_state == TimerState.PAUSED
        state_machine.timer.stop.assert_called_once()
        
        # Resume
        success = state_machine.resume()
        assert success == True
        assert state_machine.current_state == TimerState.RUNNING
        assert state_machine.timer.start.call_count == 2  # Called on start and resume
    
    def test_stop_timer(self, state_machine):
        """Test stopping the timer."""
        # Mock the timer
        state_machine.timer.start = Mock()
        state_machine.timer.stop = Mock()
        
        # Start and then stop
        state_machine.start_phase(TimerPhase.FOCUS)
        success = state_machine.stop()
        
        assert success == True
        assert state_machine.current_state == TimerState.STOPPED
        assert state_machine.current_phase == TimerPhase.IDLE
        assert state_machine.remaining_seconds == 0
        state_machine.timer.stop.assert_called_once()
    
    def test_next_phase_logic(self, state_machine):
        """Test the logic for determining the next phase."""
        # From IDLE should go to FOCUS
        assert state_machine._get_next_phase() == TimerPhase.FOCUS
        
        # From FOCUS with no completed pomodoros should go to SHORT_REST
        state_machine.current_phase = TimerPhase.FOCUS
        assert state_machine._get_next_phase() == TimerPhase.SHORT_REST
        
        # From FOCUS with completed pomodoros at long rest interval should go to LONG_REST
        state_machine.completed_pomodoros = 4  # Assuming default interval of 4
        assert state_machine._get_next_phase() == TimerPhase.LONG_REST
        
        # From SHORT_REST should go to FOCUS
        state_machine.current_phase = TimerPhase.SHORT_REST
        assert state_machine._get_next_phase() == TimerPhase.FOCUS
        
        # From LONG_REST should go to FOCUS
        state_machine.current_phase = TimerPhase.LONG_REST
        assert state_machine._get_next_phase() == TimerPhase.FOCUS
    
    def test_long_rest_interval(self, state_machine, config_manager):
        """Test long rest interval logic."""
        # Set custom long rest interval
        config_manager.set('long_rest_interval', 3)
        
        # Test at different pomodoro counts
        state_machine.completed_pomodoros = 2
        assert state_machine._should_take_long_rest() == False
        
        state_machine.completed_pomodoros = 3
        assert state_machine._should_take_long_rest() == True
        
        state_machine.completed_pomodoros = 6
        assert state_machine._should_take_long_rest() == True
        
        state_machine.completed_pomodoros = 7
        assert state_machine._should_take_long_rest() == False
    
    def test_override_system(self, state_machine):
        """Test the phase override system."""
        # Set override
        state_machine.set_override(TimerPhase.LONG_REST)
        
        status = state_machine.get_status()
        assert status['has_override'] == True
        assert status['override_phase'] == TimerPhase.LONG_REST
        
        # Mock timer and start phase
        state_machine.timer.start = Mock()
        
        # Starting should use the override
        state_machine.start_phase()
        assert state_machine.current_phase == TimerPhase.LONG_REST
        
        # Override should be cleared after use
        status = state_machine.get_status()
        assert status['has_override'] == False
        
        # Clear override
        state_machine.set_override(TimerPhase.SHORT_REST)
        state_machine.clear_override()
        
        status = state_machine.get_status()
        assert status['has_override'] == False
    
    def test_skip_phase(self, state_machine):
        """Test skipping a phase."""
        # Mock timer and signals
        state_machine.timer.start = Mock()
        state_machine.timer.stop = Mock()
        state_machine.phase_completed = Mock()
        
        # Start a phase
        state_machine.start_phase(TimerPhase.FOCUS)
        
        # Skip the phase
        success = state_machine.skip_phase()
        assert success == True
        
        # Should emit phase completed signal
        state_machine.phase_completed.emit.assert_called_once_with(TimerPhase.FOCUS)
    
    def test_signal_emissions(self, state_machine):
        """Test that appropriate signals are emitted."""
        # Mock signals
        state_machine.phase_changed = Mock()
        state_machine.state_changed = Mock()
        state_machine.timer.start = Mock()
        
        # Start phase should emit both signals
        state_machine.start_phase(TimerPhase.FOCUS)
        
        state_machine.phase_changed.emit.assert_called_once_with(TimerPhase.IDLE, TimerPhase.FOCUS)
        state_machine.state_changed.emit.assert_called_once_with(TimerState.STOPPED, TimerState.RUNNING)
