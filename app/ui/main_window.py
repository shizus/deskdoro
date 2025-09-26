"""Main window for the Pomodoro application."""

import sys
from pathlib import Path
from typing import Optional
import logging

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QPushButton, QFrame, QProgressBar, QComboBox,
    QMessageBox, QSystemTrayIcon, QMenu, QGroupBox,
    QGridLayout, QSizePolicy
)
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont, QIcon, QPalette, QAction

from ..core.state_machine import PomodoroStateMachine, TimerPhase, TimerState
from ..core.config import ConfigManager
from ..services.notifications import NotificationService
from ..services.sound import SoundService
from .settings_dialog import SettingsDialog

logger = logging.getLogger(__name__)

class MainWindow(QMainWindow):
    """Main application window."""
    
    def __init__(self, config_manager: ConfigManager):
        super().__init__()
        self.config = config_manager
        
        # Initialize services
        self.state_machine = PomodoroStateMachine(self.config)
        self.notification_service = NotificationService(self.config)
        self.sound_service = SoundService(self.config)
        
        # UI components
        self.time_label: Optional[QLabel] = None
        self.phase_label: Optional[QLabel] = None
        self.progress_bar: Optional[QProgressBar] = None
        self.start_button: Optional[QPushButton] = None
        self.pause_button: Optional[QPushButton] = None
        self.stop_button: Optional[QPushButton] = None
        self.skip_button: Optional[QPushButton] = None
        self.settings_button: Optional[QPushButton] = None
        self.pomodoro_counter: Optional[QLabel] = None
        self.next_phase_label: Optional[QLabel] = None
        self.override_combo: Optional[QComboBox] = None
        
        # System tray
        self.tray_icon: Optional[QSystemTrayIcon] = None
        
        self._setup_ui()
        self._setup_connections()
        self._setup_system_tray()
        
        # Initial state
        self._update_display()
        
        logger.info("MainWindow initialized")
    
    def _setup_ui(self) -> None:
        """Set up the user interface."""
        self.setWindowTitle("Pomodoro Timer")
        self.setMinimumSize(400, 500)
        self.resize(450, 550)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)
        
        # Title
        title_label = QLabel("🍅 Pomodoro Timer")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title_label.setFont(title_font)
        layout.addWidget(title_label)
        
        # Current phase display
        phase_frame = QFrame()
        phase_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        phase_layout = QVBoxLayout(phase_frame)
        
        self.phase_label = QLabel("Ready to Start")
        self.phase_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        phase_font = QFont()
        phase_font.setPointSize(14)
        phase_font.setBold(True)
        self.phase_label.setFont(phase_font)
        phase_layout.addWidget(self.phase_label)
        
        # Timer display
        self.time_label = QLabel("25:00")
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        time_font = QFont()
        time_font.setPointSize(48)
        time_font.setBold(True)
        time_font.setFamily("monospace")
        self.time_label.setFont(time_font)
        phase_layout.addWidget(self.time_label)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(15)
        phase_layout.addWidget(self.progress_bar)
        
        layout.addWidget(phase_frame)
        
        # Stats section
        stats_group = QGroupBox("Session Stats")
        stats_layout = QGridLayout(stats_group)
        
        stats_layout.addWidget(QLabel("Pomodoros Completed:"), 0, 0)
        self.pomodoro_counter = QLabel("0")
        self.pomodoro_counter.setAlignment(Qt.AlignmentFlag.AlignRight)
        stats_layout.addWidget(self.pomodoro_counter, 0, 1)
        
        stats_layout.addWidget(QLabel("Next Phase:"), 1, 0)
        self.next_phase_label = QLabel("Focus")
        self.next_phase_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        stats_layout.addWidget(self.next_phase_label, 1, 1)
        
        layout.addWidget(stats_group)
        
        # Override section
        override_group = QGroupBox("Override Next Phase")
        override_layout = QHBoxLayout(override_group)
        
        self.override_combo = QComboBox()
        self.override_combo.addItems(["Auto", "Focus", "Short Rest", "Long Rest"])
        self.override_combo.setCurrentText("Auto")
        override_layout.addWidget(self.override_combo)
        
        layout.addWidget(override_group)
        
        # Control buttons
        button_layout = QHBoxLayout()
        
        self.start_button = QPushButton("Start")
        self.start_button.setFixedHeight(50)
        self.start_button.setStyleSheet("QPushButton { background-color: #4CAF50; color: white; font-weight: bold; }")
        
        self.pause_button = QPushButton("Pause")
        self.pause_button.setFixedHeight(50)
        self.pause_button.setEnabled(False)
        
        self.stop_button = QPushButton("Stop")
        self.stop_button.setFixedHeight(50)
        self.stop_button.setEnabled(False)
        
        self.skip_button = QPushButton("Skip")
        self.skip_button.setFixedHeight(50)
        self.skip_button.setEnabled(False)
        
        button_layout.addWidget(self.start_button)
        button_layout.addWidget(self.pause_button)
        button_layout.addWidget(self.stop_button)
        button_layout.addWidget(self.skip_button)
        
        layout.addLayout(button_layout)
        
        # Settings button
        settings_layout = QHBoxLayout()
        self.settings_button = QPushButton("Settings")
        self.settings_button.setFixedHeight(40)
        settings_layout.addStretch()
        settings_layout.addWidget(self.settings_button)
        settings_layout.addStretch()
        
        layout.addLayout(settings_layout)
    
    def _setup_connections(self) -> None:
        """Set up signal connections."""
        # Button connections
        self.start_button.clicked.connect(self._on_start_clicked)
        self.pause_button.clicked.connect(self._on_pause_clicked)
        self.stop_button.clicked.connect(self._on_stop_clicked)
        self.skip_button.clicked.connect(self._on_skip_clicked)
        self.settings_button.clicked.connect(self._on_settings_clicked)
        
        # Override combo
        self.override_combo.currentTextChanged.connect(self._on_override_changed)
        
        # State machine connections
        self.state_machine.phase_changed.connect(self._on_phase_changed)
        self.state_machine.state_changed.connect(self._on_state_changed)
        self.state_machine.time_updated.connect(self._on_time_updated)
        self.state_machine.phase_completed.connect(self._on_phase_completed)
        self.state_machine.override_requested.connect(self._on_override_requested)
    
    def _setup_system_tray(self) -> None:
        """Set up system tray icon."""
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray_icon = QSystemTrayIcon(self)
            
            # Create tray menu
            tray_menu = QMenu()
            
            show_action = QAction("Show", self)
            show_action.triggered.connect(self.show)
            tray_menu.addAction(show_action)
            
            hide_action = QAction("Hide", self)
            hide_action.triggered.connect(self.hide)
            tray_menu.addAction(hide_action)
            
            tray_menu.addSeparator()
            
            quit_action = QAction("Quit", self)
            quit_action.triggered.connect(self.close)
            tray_menu.addAction(quit_action)
            
            self.tray_icon.setContextMenu(tray_menu)
            self.tray_icon.activated.connect(self._on_tray_activated)
            
            # Set icon (using default for now)
            self.tray_icon.setIcon(self.style().standardIcon(self.style().StandardPixmap.SP_ComputerIcon))
            self.tray_icon.show()
        else:
            logger.warning("System tray not available")
    
    def _update_display(self) -> None:
        """Update the display with current state."""
        status = self.state_machine.get_status()
        
        # Update phase label
        phase = status['phase']
        if phase == TimerPhase.IDLE:
            self.phase_label.setText("Ready to Start")
        elif phase == TimerPhase.FOCUS:
            self.phase_label.setText("🎯 Focus Time")
            self.phase_label.setStyleSheet("color: #d32f2f;")
        elif phase == TimerPhase.SHORT_REST:
            self.phase_label.setText("☕ Short Break")
            self.phase_label.setStyleSheet("color: #388e3c;")
        elif phase == TimerPhase.LONG_REST:
            self.phase_label.setText("🏖️ Long Break")
            self.phase_label.setStyleSheet("color: #1976d2;")
        
        # Update time display
        remaining = status['remaining_seconds']
        if remaining > 0:
            minutes = remaining // 60
            seconds = remaining % 60
            self.time_label.setText(f"{minutes:02d}:{seconds:02d}")
            
            # Update progress bar
            total_duration = self._get_phase_duration(phase) * 60
            if total_duration > 0:
                progress = ((total_duration - remaining) / total_duration) * 100
                self.progress_bar.setValue(int(progress))
        else:
            # Show default time for current phase
            default_duration = self._get_phase_duration(status['next_phase'])
            self.time_label.setText(f"{default_duration:02d}:00")
            self.progress_bar.setValue(0)
        
        # Update stats
        self.pomodoro_counter.setText(str(status['completed_pomodoros']))
        
        # Update next phase
        next_phase = status['next_phase']
        if next_phase == TimerPhase.FOCUS:
            self.next_phase_label.setText("Focus")
        elif next_phase == TimerPhase.SHORT_REST:
            self.next_phase_label.setText("Short Rest")
        elif next_phase == TimerPhase.LONG_REST:
            self.next_phase_label.setText("Long Rest")
        
        # Update button states
        state = status['state']
        if state == TimerState.STOPPED:
            self.start_button.setEnabled(True)
            self.start_button.setText("Start")
            self.pause_button.setEnabled(False)
            self.stop_button.setEnabled(False)
            self.skip_button.setEnabled(False)
        elif state == TimerState.RUNNING:
            self.start_button.setEnabled(False)
            self.pause_button.setEnabled(True)
            self.pause_button.setText("Pause")
            self.stop_button.setEnabled(True)
            self.skip_button.setEnabled(True)
        elif state == TimerState.PAUSED:
            self.start_button.setEnabled(False)
            self.pause_button.setEnabled(True)
            self.pause_button.setText("Resume")
            self.stop_button.setEnabled(True)
            self.skip_button.setEnabled(True)
    
    def _get_phase_duration(self, phase: TimerPhase) -> int:
        """Get duration in minutes for a phase."""
        if phase == TimerPhase.FOCUS:
            return self.config.get('focus_minutes', 25)
        elif phase == TimerPhase.SHORT_REST:
            return self.config.get('short_rest_minutes', 5)
        elif phase == TimerPhase.LONG_REST:
            return self.config.get('long_rest_minutes', 15)
        else:
            return 25
    
    # Event handlers
    def _on_start_clicked(self) -> None:
        """Handle start button click."""
        self.state_machine.start_phase()
    
    def _on_pause_clicked(self) -> None:
        """Handle pause/resume button click."""
        if self.state_machine.current_state == TimerState.RUNNING:
            self.state_machine.pause()
        elif self.state_machine.current_state == TimerState.PAUSED:
            self.state_machine.resume()
    
    def _on_stop_clicked(self) -> None:
        """Handle stop button click."""
        self.state_machine.stop()
    
    def _on_skip_clicked(self) -> None:
        """Handle skip button click."""
        self.state_machine.skip_phase()
    
    def _on_settings_clicked(self) -> None:
        """Handle settings button click."""
        dialog = SettingsDialog(self.config, self.notification_service, self.sound_service, self)
        if dialog.exec() == SettingsDialog.DialogCode.Accepted:
            self.config.save()
            self._update_display()
    
    def _on_override_changed(self, text: str) -> None:
        """Handle override combo change."""
        if text == "Auto":
            self.state_machine.clear_override()
        else:
            phase_map = {
                "Focus": TimerPhase.FOCUS,
                "Short Rest": TimerPhase.SHORT_REST,
                "Long Rest": TimerPhase.LONG_REST
            }
            if text in phase_map:
                self.state_machine.set_override(phase_map[text])
    
    # State machine event handlers
    def _on_phase_changed(self, old_phase: TimerPhase, new_phase: TimerPhase) -> None:
        """Handle phase change."""
        self._update_display()
        
        # Update tray icon tooltip
        if self.tray_icon:
            phase_name = new_phase.name.replace('_', ' ').title()
            self.tray_icon.setToolTip(f"Pomodoro Timer - {phase_name}")
    
    def _on_state_changed(self, old_state: TimerState, new_state: TimerState) -> None:
        """Handle state change."""
        self._update_display()
    
    def _on_time_updated(self, remaining_seconds: int) -> None:
        """Handle time update."""
        self._update_display()
        
        # Update tray icon tooltip with remaining time
        if self.tray_icon:
            minutes = remaining_seconds // 60
            seconds = remaining_seconds % 60
            phase_name = self.state_machine.current_phase.name.replace('_', ' ').title()
            self.tray_icon.setToolTip(f"Pomodoro Timer - {phase_name} ({minutes:02d}:{seconds:02d})")
    
    def _on_phase_completed(self, completed_phase: TimerPhase) -> None:
        """Handle phase completion."""
        # Send notification
        next_phase = self.state_machine._get_next_phase()
        self.notification_service.send_phase_completion_notification(
            completed_phase.name, 
            next_phase.name
        )
        
        # Play sound
        self.sound_service.play_notification_sound()
        
        # Show tray notification if minimized
        if self.tray_icon and not self.isVisible():
            phase_name = completed_phase.name.replace('_', ' ').title()
            next_name = next_phase.name.replace('_', ' ').title()
            self.tray_icon.showMessage(
                f"{phase_name} Complete!",
                f"Next: {next_name}",
                QSystemTrayIcon.MessageIcon.Information,
                5000
            )
    
    def _on_override_requested(self, current_phase: TimerPhase, suggested_next: TimerPhase) -> None:
        """Handle override request."""
        # This could show a dialog for manual override, but for now we'll use the combo box
        pass
    
    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        """Handle tray icon activation."""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            if self.isVisible():
                self.hide()
            else:
                self.show()
                self.raise_()
                self.activateWindow()
    
    # Window events
    def closeEvent(self, event) -> None:
        """Handle window close event."""
        if self.tray_icon and self.tray_icon.isVisible():
            self.hide()
            event.ignore()
        else:
            event.accept()
