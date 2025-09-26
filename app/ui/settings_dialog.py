"""Settings dialog for the Pomodoro application."""

from pathlib import Path
from typing import Optional
import logging

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QSpinBox, QCheckBox, QPushButton, QGroupBox,
    QFileDialog, QLineEdit, QSlider, QLabel,
    QMessageBox, QTabWidget, QWidget
)
from PySide6.QtCore import Qt

from ..core.config import ConfigManager
from ..services.notifications import NotificationService
from ..services.sound import SoundService

logger = logging.getLogger(__name__)

class SettingsDialog(QDialog):
    """Settings dialog for configuring the Pomodoro timer."""
    
    def __init__(self, config_manager: ConfigManager, 
                 notification_service: NotificationService,
                 sound_service: SoundService,
                 parent=None):
        super().__init__(parent)
        self.config = config_manager
        self.notification_service = notification_service
        self.sound_service = sound_service
        
        # Store original values for cancel operation
        self.original_config = self.config.config.copy()
        
        self._setup_ui()
        self._load_values()
        
        logger.info("Settings dialog opened")
    
    def _setup_ui(self) -> None:
        """Set up the user interface."""
        self.setWindowTitle("Pomodoro Timer Settings")
        self.setModal(True)
        self.resize(500, 600)
        
        layout = QVBoxLayout(self)
        
        # Tab widget for organizing settings
        tab_widget = QTabWidget()
        
        # Timer settings tab
        timer_tab = self._create_timer_tab()
        tab_widget.addTab(timer_tab, "Timer")
        
        # Sound settings tab
        sound_tab = self._create_sound_tab()
        tab_widget.addTab(sound_tab, "Sound")
        
        # Notification settings tab
        notification_tab = self._create_notification_tab()
        tab_widget.addTab(notification_tab, "Notifications")
        
        layout.addWidget(tab_widget)
        
        # Button box
        button_layout = QHBoxLayout()
        
        # Test buttons
        self.test_notification_button = QPushButton("Test Notification")
        self.test_sound_button = QPushButton("Test Sound")
        button_layout.addWidget(self.test_notification_button)
        button_layout.addWidget(self.test_sound_button)
        
        button_layout.addStretch()
        
        # Dialog buttons
        self.reset_button = QPushButton("Reset to Defaults")
        self.cancel_button = QPushButton("Cancel")
        self.ok_button = QPushButton("OK")
        self.ok_button.setDefault(True)
        
        button_layout.addWidget(self.reset_button)
        button_layout.addWidget(self.cancel_button)
        button_layout.addWidget(self.ok_button)
        
        layout.addLayout(button_layout)
        
        # Connect buttons
        self.test_notification_button.clicked.connect(self._test_notification)
        self.test_sound_button.clicked.connect(self._test_sound)
        self.reset_button.clicked.connect(self._reset_to_defaults)
        self.cancel_button.clicked.connect(self.reject)
        self.ok_button.clicked.connect(self._save_and_accept)
    
    def _create_timer_tab(self) -> QWidget:
        """Create the timer settings tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Duration settings
        duration_group = QGroupBox("Phase Durations")
        duration_layout = QFormLayout(duration_group)
        
        self.focus_spin = QSpinBox()
        self.focus_spin.setMinimum(1)
        self.focus_spin.setMaximum(120)
        self.focus_spin.setSuffix(" minutes")
        duration_layout.addRow("Focus Duration:", self.focus_spin)
        
        self.short_rest_spin = QSpinBox()
        self.short_rest_spin.setMinimum(1)
        self.short_rest_spin.setMaximum(60)
        self.short_rest_spin.setSuffix(" minutes")
        duration_layout.addRow("Short Rest Duration:", self.short_rest_spin)
        
        self.long_rest_spin = QSpinBox()
        self.long_rest_spin.setMinimum(1)
        self.long_rest_spin.setMaximum(120)
        self.long_rest_spin.setSuffix(" minutes")
        duration_layout.addRow("Long Rest Duration:", self.long_rest_spin)
        
        self.long_rest_interval_spin = QSpinBox()
        self.long_rest_interval_spin.setMinimum(1)
        self.long_rest_interval_spin.setMaximum(20)
        self.long_rest_interval_spin.setSuffix(" pomodoros")
        duration_layout.addRow("Long Rest Interval:", self.long_rest_interval_spin)
        
        layout.addWidget(duration_group)
        
        # Behavior settings
        behavior_group = QGroupBox("Behavior")
        behavior_layout = QVBoxLayout(behavior_group)
        
        self.auto_start_checkbox = QCheckBox("Automatically start next phase")
        behavior_layout.addWidget(self.auto_start_checkbox)
        
        layout.addWidget(behavior_group)
        
        layout.addStretch()
        return tab
    
    def _create_sound_tab(self) -> QWidget:
        """Create the sound settings tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Sound settings
        sound_group = QGroupBox("Sound Settings")
        sound_layout = QVBoxLayout(sound_group)
        
        self.sound_enabled_checkbox = QCheckBox("Enable sound notifications")
        sound_layout.addWidget(self.sound_enabled_checkbox)
        
        # System sound vs custom sound
        sound_type_layout = QVBoxLayout()
        
        self.system_sound_checkbox = QCheckBox("Use Windows system sound")
        sound_type_layout.addWidget(self.system_sound_checkbox)
        
        # Custom sound file
        custom_sound_layout = QHBoxLayout()
        custom_sound_layout.addWidget(QLabel("Custom sound file:"))
        
        self.sound_file_edit = QLineEdit()
        self.sound_file_edit.setReadOnly(True)
        custom_sound_layout.addWidget(self.sound_file_edit)
        
        self.browse_sound_button = QPushButton("Browse...")
        self.browse_sound_button.clicked.connect(self._browse_sound_file)
        custom_sound_layout.addWidget(self.browse_sound_button)
        
        self.clear_sound_button = QPushButton("Clear")
        self.clear_sound_button.clicked.connect(self._clear_sound_file)
        custom_sound_layout.addWidget(self.clear_sound_button)
        
        sound_type_layout.addLayout(custom_sound_layout)
        sound_layout.addLayout(sound_type_layout)
        
        # Volume control
        volume_layout = QHBoxLayout()
        volume_layout.addWidget(QLabel("Volume:"))
        
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setMinimum(0)
        self.volume_slider.setMaximum(100)
        self.volume_slider.valueChanged.connect(self._update_volume_label)
        volume_layout.addWidget(self.volume_slider)
        
        self.volume_label = QLabel("100%")
        self.volume_label.setMinimumWidth(40)
        volume_layout.addWidget(self.volume_label)
        
        sound_layout.addLayout(volume_layout)
        
        layout.addWidget(sound_group)
        
        # Connect sound type checkboxes
        self.system_sound_checkbox.toggled.connect(self._on_system_sound_toggled)
        self.sound_enabled_checkbox.toggled.connect(self._on_sound_enabled_toggled)
        
        layout.addStretch()
        return tab
    
    def _create_notification_tab(self) -> QWidget:
        """Create the notification settings tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Notification settings
        notification_group = QGroupBox("Notification Settings")
        notification_layout = QVBoxLayout(notification_group)
        
        self.notifications_enabled_checkbox = QCheckBox("Enable desktop notifications")
        notification_layout.addWidget(self.notifications_enabled_checkbox)
        
        self.show_remaining_time_checkbox = QCheckBox("Show remaining time in notifications")
        notification_layout.addWidget(self.show_remaining_time_checkbox)
        
        layout.addWidget(notification_group)
        
        layout.addStretch()
        return tab
    
    def _load_values(self) -> None:
        """Load current configuration values into the UI."""
        # Timer settings
        self.focus_spin.setValue(self.config.get('focus_minutes', 25))
        self.short_rest_spin.setValue(self.config.get('short_rest_minutes', 5))
        self.long_rest_spin.setValue(self.config.get('long_rest_minutes', 15))
        self.long_rest_interval_spin.setValue(self.config.get('long_rest_interval', 4))
        self.auto_start_checkbox.setChecked(self.config.get('auto_start_next', False))
        
        # Sound settings
        self.sound_enabled_checkbox.setChecked(self.config.get('sound.enabled', True))
        self.system_sound_checkbox.setChecked(self.config.get('sound.use_system_default', True))
        
        custom_sound = self.config.get('sound.file')
        if custom_sound:
            self.sound_file_edit.setText(str(custom_sound))
        
        volume = self.config.get('sound.volume', 1.0)
        self.volume_slider.setValue(int(volume * 100))
        self._update_volume_label()
        
        # Notification settings
        self.notifications_enabled_checkbox.setChecked(self.config.get('notifications.enabled', True))
        self.show_remaining_time_checkbox.setChecked(self.config.get('notifications.show_remaining_time', True))
        
        # Update UI state
        self._on_sound_enabled_toggled()
        self._on_system_sound_toggled()
    
    def _save_values(self) -> None:
        """Save UI values to configuration."""
        # Timer settings
        self.config.set('focus_minutes', self.focus_spin.value())
        self.config.set('short_rest_minutes', self.short_rest_spin.value())
        self.config.set('long_rest_minutes', self.long_rest_spin.value())
        self.config.set('long_rest_interval', self.long_rest_interval_spin.value())
        self.config.set('auto_start_next', self.auto_start_checkbox.isChecked())
        
        # Sound settings
        self.config.set('sound.enabled', self.sound_enabled_checkbox.isChecked())
        self.config.set('sound.use_system_default', self.system_sound_checkbox.isChecked())
        self.config.set('sound.volume', self.volume_slider.value() / 100.0)
        
        custom_sound = self.sound_file_edit.text().strip()
        if custom_sound:
            self.config.set('sound.file', custom_sound)
        else:
            self.config.set('sound.file', None)
        
        # Notification settings
        self.config.set('notifications.enabled', self.notifications_enabled_checkbox.isChecked())
        self.config.set('notifications.show_remaining_time', self.show_remaining_time_checkbox.isChecked())
    
    def _browse_sound_file(self) -> None:
        """Browse for a custom sound file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Sound File",
            "",
            "Audio Files (*.wav *.mp3 *.ogg *.m4a);;All Files (*)"
        )
        
        if file_path:
            self.sound_file_edit.setText(file_path)
            self.system_sound_checkbox.setChecked(False)
    
    def _clear_sound_file(self) -> None:
        """Clear the custom sound file."""
        self.sound_file_edit.clear()
        self.system_sound_checkbox.setChecked(True)
    
    def _update_volume_label(self) -> None:
        """Update the volume label."""
        volume = self.volume_slider.value()
        self.volume_label.setText(f"{volume}%")
    
    def _on_sound_enabled_toggled(self) -> None:
        """Handle sound enabled checkbox toggle."""
        enabled = self.sound_enabled_checkbox.isChecked()
        self.system_sound_checkbox.setEnabled(enabled)
        self.sound_file_edit.setEnabled(enabled)
        self.browse_sound_button.setEnabled(enabled)
        self.clear_sound_button.setEnabled(enabled)
        self.volume_slider.setEnabled(enabled)
        self.test_sound_button.setEnabled(enabled)
    
    def _on_system_sound_toggled(self) -> None:
        """Handle system sound checkbox toggle."""
        system_sound = self.system_sound_checkbox.isChecked()
        self.sound_file_edit.setEnabled(not system_sound and self.sound_enabled_checkbox.isChecked())
        self.browse_sound_button.setEnabled(not system_sound and self.sound_enabled_checkbox.isChecked())
        self.clear_sound_button.setEnabled(not system_sound and self.sound_enabled_checkbox.isChecked())
    
    def _test_notification(self) -> None:
        """Test desktop notification."""
        try:
            success = self.notification_service.test_notification()
            if not success:
                QMessageBox.warning(self, "Test Failed", "Failed to send test notification.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error testing notification: {e}")
    
    def _test_sound(self) -> None:
        """Test sound notification."""
        try:
            # Temporarily save current values to test with current settings
            current_config = self.config.config.copy()
            self._save_values()
            
            success = self.sound_service.test_sound()
            if not success:
                QMessageBox.warning(self, "Test Failed", "Failed to play test sound.")
                
            # Restore original config
            self.config.config = current_config
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error testing sound: {e}")
    
    def _reset_to_defaults(self) -> None:
        """Reset all settings to defaults."""
        reply = QMessageBox.question(
            self,
            "Reset Settings",
            "Are you sure you want to reset all settings to their default values?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.config.reset_to_defaults()
            self._load_values()
            logger.info("Settings reset to defaults")
    
    def _save_and_accept(self) -> None:
        """Save settings and accept the dialog."""
        try:
            self._save_values()
            
            if not self.config.validate():
                QMessageBox.warning(
                    self, 
                    "Invalid Settings", 
                    "Some settings are invalid. Please check your values."
                )
                return
            
            self.accept()
            logger.info("Settings saved successfully")
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error saving settings: {e}")
            logger.error(f"Error saving settings: {e}")
    
    def reject(self) -> None:
        """Reject the dialog and restore original configuration."""
        self.config.config = self.original_config
        super().reject()
        logger.info("Settings dialog cancelled")
