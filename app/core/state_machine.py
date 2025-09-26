"""State machine for Pomodoro timer phases."""

import time
from enum import Enum, auto
from typing import Optional, Callable, Dict, Any
import logging
from PySide6.QtCore import QObject, Signal, QTimer

logger = logging.getLogger(__name__)

class TimerPhase(Enum):
    """Timer phase states."""
    IDLE = auto()
    FOCUS = auto()
    SHORT_REST = auto()
    LONG_REST = auto()

class TimerState(Enum):
    """Timer running states."""
    STOPPED = auto()
    RUNNING = auto()
    PAUSED = auto()

class PomodoroStateMachine(QObject):
    """State machine managing Pomodoro timer phases and transitions."""
    
    # Signals
    phase_changed = Signal(TimerPhase, TimerPhase)  # old_phase, new_phase
    state_changed = Signal(TimerState, TimerState)  # old_state, new_state
    time_updated = Signal(int)  # remaining_seconds
    phase_completed = Signal(TimerPhase)  # completed_phase
    override_requested = Signal(TimerPhase, TimerPhase)  # current_phase, suggested_next
    
    def __init__(self, config_manager):
        super().__init__()
        self.config = config_manager
        
        # State tracking
        self.current_phase = TimerPhase.IDLE
        self.current_state = TimerState.STOPPED
        self.completed_pomodoros = 0
        self.remaining_seconds = 0
        self.phase_start_time = 0
        self.paused_time = 0
        
        # Override system
        self.pending_override: Optional[TimerPhase] = None
        self.override_callback: Optional[Callable] = None
        
        # Timer
        self.timer = QTimer()
        self.timer.timeout.connect(self._on_timer_tick)
        self.timer.setInterval(1000)  # 1 second updates
        
        logger.info("PomodoroStateMachine initialized")
    
    def start_phase(self, phase: Optional[TimerPhase] = None) -> bool:
        """Start a timer phase."""
        if phase is None:
            phase = self._get_next_phase()
        
        if self.current_state == TimerState.RUNNING:
            logger.warning("Timer already running")
            return False
        
        # Check for pending override
        if self.pending_override is not None:
            phase = self.pending_override
            self.pending_override = None
            logger.info(f"Applying override: {phase}")
        
        old_phase = self.current_phase
        self.current_phase = phase
        
        # Set duration based on phase
        duration_minutes = self._get_phase_duration(phase)
        self.remaining_seconds = duration_minutes * 60
        self.phase_start_time = time.monotonic()
        self.paused_time = 0
        
        # Start timer
        old_state = self.current_state
        self.current_state = TimerState.RUNNING
        self.timer.start()
        
        # Emit signals
        if old_phase != self.current_phase:
            self.phase_changed.emit(old_phase, self.current_phase)
        if old_state != self.current_state:
            self.state_changed.emit(old_state, self.current_state)
        
        logger.info(f"Started {phase.name} phase for {duration_minutes} minutes")
        return True
    
    def pause(self) -> bool:
        """Pause the current timer."""
        if self.current_state != TimerState.RUNNING:
            return False
        
        self.timer.stop()
        self.paused_time = time.monotonic()
        
        old_state = self.current_state
        self.current_state = TimerState.PAUSED
        self.state_changed.emit(old_state, self.current_state)
        
        logger.info("Timer paused")
        return True
    
    def resume(self) -> bool:
        """Resume a paused timer."""
        if self.current_state != TimerState.PAUSED:
            return False
        
        # Adjust start time to account for pause duration
        pause_duration = time.monotonic() - self.paused_time
        self.phase_start_time += pause_duration
        
        self.timer.start()
        old_state = self.current_state
        self.current_state = TimerState.RUNNING
        self.state_changed.emit(old_state, self.current_state)
        
        logger.info("Timer resumed")
        return True
    
    def stop(self) -> bool:
        """Stop the current timer."""
        if self.current_state == TimerState.STOPPED:
            return False
        
        self.timer.stop()
        
        old_state = self.current_state
        old_phase = self.current_phase
        self.current_state = TimerState.STOPPED
        self.current_phase = TimerPhase.IDLE
        self.remaining_seconds = 0
        
        # Emit signals
        self.state_changed.emit(old_state, self.current_state)
        if old_phase != self.current_phase:
            self.phase_changed.emit(old_phase, self.current_phase)
        
        logger.info("Timer stopped")
        return True
    
    def skip_phase(self) -> bool:
        """Skip the current phase and move to next."""
        if self.current_state == TimerState.STOPPED:
            return False
        
        # Complete current phase
        self._complete_current_phase()
        
        # Start next phase if auto-start is enabled
        if self.config.get('auto_start_next', False):
            return self.start_phase()
        else:
            self.stop()
            return True
    
    def set_override(self, next_phase: TimerPhase) -> None:
        """Set an override for the next phase transition."""
        self.pending_override = next_phase
        logger.info(f"Override set: next phase will be {next_phase.name}")
    
    def clear_override(self) -> None:
        """Clear any pending phase override."""
        self.pending_override = None
        logger.info("Override cleared")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current timer status."""
        return {
            'phase': self.current_phase,
            'state': self.current_state,
            'remaining_seconds': self.remaining_seconds,
            'completed_pomodoros': self.completed_pomodoros,
            'next_phase': self._get_next_phase(),
            'has_override': self.pending_override is not None,
            'override_phase': self.pending_override
        }
    
    def _on_timer_tick(self) -> None:
        """Handle timer tick - update remaining time and check for completion."""
        if self.current_state != TimerState.RUNNING:
            return
        
        # Calculate remaining time using monotonic time for accuracy
        elapsed = time.monotonic() - self.phase_start_time
        total_duration = self._get_phase_duration(self.current_phase) * 60
        self.remaining_seconds = max(0, total_duration - int(elapsed))
        
        self.time_updated.emit(self.remaining_seconds)
        
        # Check if phase is complete
        if self.remaining_seconds <= 0:
            self._complete_current_phase()
    
    def _complete_current_phase(self) -> None:
        """Handle phase completion."""
        completed_phase = self.current_phase
        
        # Update counters
        if completed_phase == TimerPhase.FOCUS:
            self.completed_pomodoros += 1
            logger.info(f"Pomodoro #{self.completed_pomodoros} completed")
        
        # Emit completion signal
        self.phase_completed.emit(completed_phase)
        
        # Check for override request
        next_phase = self._get_next_phase()
        if self.pending_override is None:
            # Ask if user wants to override
            self.override_requested.emit(completed_phase, next_phase)
        
        # Stop current timer
        self.timer.stop()
        
        # Auto-start next phase if configured
        if self.config.get('auto_start_next', False):
            self.start_phase()
        else:
            old_state = self.current_state
            self.current_state = TimerState.STOPPED
            if old_state != self.current_state:
                self.state_changed.emit(old_state, self.current_state)
    
    def _get_next_phase(self) -> TimerPhase:
        """Determine the next phase based on current state."""
        if self.current_phase == TimerPhase.IDLE:
            return TimerPhase.FOCUS
        elif self.current_phase == TimerPhase.FOCUS:
            # Check if it's time for long rest
            if self._should_take_long_rest():
                return TimerPhase.LONG_REST
            else:
                return TimerPhase.SHORT_REST
        elif self.current_phase in [TimerPhase.SHORT_REST, TimerPhase.LONG_REST]:
            return TimerPhase.FOCUS
        else:
            return TimerPhase.FOCUS
    
    def _should_take_long_rest(self) -> bool:
        """Check if it's time for a long rest."""
        interval = self.config.get('long_rest_interval', 4)
        return self.completed_pomodoros > 0 and self.completed_pomodoros % interval == 0
    
    def _get_phase_duration(self, phase: TimerPhase) -> int:
        """Get duration in minutes for a phase."""
        if phase == TimerPhase.FOCUS:
            return self.config.get('focus_minutes', 25)
        elif phase == TimerPhase.SHORT_REST:
            return self.config.get('short_rest_minutes', 5)
        elif phase == TimerPhase.LONG_REST:
            return self.config.get('long_rest_minutes', 15)
        else:
            return 0
