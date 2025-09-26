"""Desktop notification service."""

import logging
from typing import Optional
from PySide6.QtCore import QObject

# Try to import Windows-specific notification libraries
try:
    from win10toast import ToastNotifier
    WIN10_TOAST_AVAILABLE = True
except ImportError:
    WIN10_TOAST_AVAILABLE = False
    ToastNotifier = None

try:
    from plyer import notification
    PLYER_AVAILABLE = True
except ImportError:
    PLYER_AVAILABLE = False

logger = logging.getLogger(__name__)

class NotificationService(QObject):
    """Service for sending desktop notifications."""
    
    def __init__(self, config_manager):
        super().__init__()
        self.config = config_manager
        self.toast_notifier = None
        
        # Initialize the best available notification method
        if WIN10_TOAST_AVAILABLE:
            try:
                self.toast_notifier = ToastNotifier()
                self.notification_method = 'win10toast'
                logger.info("Using win10toast for notifications")
            except Exception as e:
                logger.warning(f"Failed to initialize win10toast: {e}")
                self.toast_notifier = None
        
        if self.toast_notifier is None and PLYER_AVAILABLE:
            self.notification_method = 'plyer'
            logger.info("Using plyer for notifications")
        
        if self.toast_notifier is None and not PLYER_AVAILABLE:
            self.notification_method = 'console'
            logger.warning("No notification libraries available, falling back to console")
    
    def send_notification(self, title: str, message: str, duration: int = 5) -> bool:
        """Send a desktop notification."""
        if not self.config.get('notifications.enabled', True):
            logger.debug("Notifications disabled in config")
            return False
        
        try:
            if self.notification_method == 'win10toast' and self.toast_notifier:
                self.toast_notifier.show_toast(
                    title=title,
                    msg=message,
                    duration=duration,
                    threaded=True,
                    icon_path=None  # Use default system icon
                )
                logger.info(f"Win10Toast notification sent: {title}")
                return True
            
            elif self.notification_method == 'plyer':
                notification.notify(
                    title=title,
                    message=message,
                    timeout=duration,
                    app_name="Pomodoro Timer"
                )
                logger.info(f"Plyer notification sent: {title}")
                return True
            
            else:
                # Fallback to console
                self._console_notification(title, message)
                return True
                
        except Exception as e:
            logger.error(f"Failed to send notification: {e}")
            self._console_notification(title, message)
            return False
    
    def send_phase_completion_notification(self, completed_phase: str, next_phase: str) -> bool:
        """Send a notification for phase completion."""
        phase_messages = {
            'FOCUS': "Great work! Time for a break.",
            'SHORT_REST': "Break's over! Ready to focus?",
            'LONG_REST': "Long break complete! Time to get back to work."
        }
        
        title = f"{completed_phase.title().replace('_', ' ')} Complete!"
        base_message = phase_messages.get(completed_phase, "Phase complete!")
        
        if self.config.get('notifications.show_remaining_time', True):
            message = f"{base_message}\nNext: {next_phase.title().replace('_', ' ')}"
        else:
            message = base_message
        
        return self.send_notification(title, message, duration=8)
    
    def _console_notification(self, title: str, message: str) -> None:
        """Fallback console notification."""
        print(f"\n🍅 {title}")
        print(f"   {message}")
        print("-" * 40)
        
    def test_notification(self) -> bool:
        """Send a test notification."""
        return self.send_notification(
            "Pomodoro Timer",
            "Notifications are working correctly!",
            duration=3
        )
