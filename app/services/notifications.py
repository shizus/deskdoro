"""Desktop notification service."""

import logging
from PySide6.QtCore import QObject

try:
    from win10toast import ToastNotifier  # type: ignore

    WIN10_TOAST_AVAILABLE = True
except ImportError:
    WIN10_TOAST_AVAILABLE = False
    ToastNotifier = None  # type: ignore

try:
    from plyer import notification  # type: ignore

    PLYER_AVAILABLE = True
except ImportError:
    PLYER_AVAILABLE = False
    notification = None  # type: ignore

logger = logging.getLogger(__name__)


class NotificationService(QObject):
    """Service for sending desktop notifications."""

    def __init__(self, config_manager):
        super().__init__()
        self.config = config_manager
        self.toast_notifier = None
        self.notification_method = "console"
        if WIN10_TOAST_AVAILABLE and ToastNotifier is not None:
            try:
                self.toast_notifier = ToastNotifier()  # type: ignore
                self.notification_method = "win10toast"
                logger.info("Using win10toast for notifications")
            except Exception as e:
                logger.warning(f"Failed to initialize win10toast: {e}")
                self.toast_notifier = None
        if self.toast_notifier is None and PLYER_AVAILABLE:
            self.notification_method = "plyer"
            logger.info("Using plyer for notifications")
        if self.toast_notifier is None and not PLYER_AVAILABLE:
            logger.warning(
                "No notification libraries available, falling back to console"
            )

    def send_notification(self, title: str, message: str, duration: int = 5) -> bool:
        if not self.config.get("notifications.enabled", True):
            logger.debug("Notifications disabled in config")
            return False
        try:
            if self.notification_method == "win10toast" and self.toast_notifier:
                self.toast_notifier.show_toast(
                    title=title,
                    msg=message,
                    duration=duration,
                    threaded=True,
                    icon_path=None,
                )
                logger.info(f"Win10Toast notification sent: {title}")
                return True
            elif self.notification_method == "plyer" and notification is not None:
                notification.notify(  # type: ignore
                    title=title,
                    message=message,
                    timeout=duration,
                    app_name="Deskdoro Timer",
                )
                logger.info(f"Plyer notification sent: {title}")
                return True
            else:
                self._console_notification(title, message)
                return True
        except Exception as e:
            logger.error(f"Failed to send notification: {e}")
            self._console_notification(title, message)
            return False

    def send_phase_completion_notification(
        self, completed_phase: str, next_phase: str
    ) -> bool:
        phase_messages = {
            "FOCUS": "Great work! Time for a break.",
            "SHORT_REST": "Break's over! Ready to focus?",
            "LONG_REST": "Long break complete! Time to get back to work.",
        }
        title = f"{completed_phase.title().replace('_', ' ')} Complete!"
        base_message = phase_messages.get(completed_phase, "Phase complete!")
        if self.config.get("notifications.show_remaining_time", True):
            message = f"{base_message}\nNext: {next_phase.title().replace('_', ' ')}"
        else:
            message = base_message
        return self.send_notification(title, message, duration=8)

    def _console_notification(self, title: str, message: str) -> None:
        print(f"\n🍅 {title}")
        print(f"   {message}")
        print("-" * 40)

    def test_notification(self) -> bool:
        return self.send_notification(
            "Deskdoro Timer", "Notifications are working correctly!", duration=3
        )
