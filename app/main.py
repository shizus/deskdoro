"""Main entry point for the Pomodoro Timer application."""

import sys
import logging
from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QDir
from PySide6.QtGui import QIcon

from .core.config import ConfigManager
from .ui.main_window import MainWindow

def setup_logging() -> None:
    """Set up logging configuration."""
    # Create logs directory
    logs_dir = Path.home() / 'AppData' / 'Roaming' / 'PomodoroApp' / 'logs'
    logs_dir.mkdir(parents=True, exist_ok=True)
    
    # Configure logging
    log_file = logs_dir / 'pomodoro.log'
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Reduce noise from Qt
    logging.getLogger('PySide6').setLevel(logging.WARNING)

def main():
    """Main application entry point."""
    # Set up logging first
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("Starting Pomodoro Timer application")
    
    # Create QApplication
    app = QApplication(sys.argv)
    app.setApplicationName("Pomodoro Timer")
    app.setApplicationVersion("0.1.0")
    app.setOrganizationName("Pomodoro App")
    
    # Set application icon (optional)
    try:
        # You can add a custom icon file here
        # app.setWindowIcon(QIcon("path/to/icon.png"))
        pass
    except Exception as e:
        logger.warning(f"Could not set application icon: {e}")
    
    # Prevent application from closing when all windows are closed
    # This allows the system tray icon to keep the app running
    app.setQuitOnLastWindowClosed(False)
    
    try:
        # Initialize configuration
        config_manager = ConfigManager()
        logger.info("Configuration loaded")
        
        # Create and show main window
        main_window = MainWindow(config_manager)
        main_window.show()
        
        logger.info("Main window created and shown")
        
        # Start the event loop
        exit_code = app.exec()
        
        logger.info(f"Application exiting with code: {exit_code}")
        return exit_code
        
    except Exception as e:
        logger.critical(f"Critical error during application startup: {e}", exc_info=True)
        
        # Show error dialog if possible
        try:
            from PySide6.QtWidgets import QMessageBox
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Icon.Critical)
            msg.setWindowTitle("Startup Error")
            msg.setText("A critical error occurred during application startup:")
            msg.setDetailedText(str(e))
            msg.exec()
        except:
            pass
        
        return 1

if __name__ == "__main__":
    sys.exit(main())
