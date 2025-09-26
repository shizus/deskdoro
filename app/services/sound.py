"""Sound service for playing notification sounds."""

import logging
import threading
from pathlib import Path
from typing import Optional
import sys

# Try to import sound libraries
try:
    import winsound
    WINSOUND_AVAILABLE = True
except ImportError:
    WINSOUND_AVAILABLE = False

try:
    from playsound import playsound
    PLAYSOUND_AVAILABLE = True
except ImportError:
    PLAYSOUND_AVAILABLE = False

from PySide6.QtCore import QObject
from PySide6.QtMultimedia import QSoundEffect, QMediaPlayer, QAudioOutput
from PySide6.QtCore import QUrl

logger = logging.getLogger(__name__)

class SoundService(QObject):
    """Service for playing notification sounds."""
    
    def __init__(self, config_manager):
        super().__init__()
        self.config = config_manager
        
        # Qt sound effects
        self.sound_effect = QSoundEffect()
        self.media_player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.media_player.setAudioOutput(self.audio_output)
        
        # Available sound methods
        self.available_methods = []
        if WINSOUND_AVAILABLE:
            self.available_methods.append('winsound')
        self.available_methods.append('qt_sound')
        if PLAYSOUND_AVAILABLE:
            self.available_methods.append('playsound')
        
        logger.info(f"Sound methods available: {self.available_methods}")
    
    def play_notification_sound(self) -> bool:
        """Play notification sound based on configuration."""
        if not self.config.get('sound.enabled', True):
            logger.debug("Sound disabled in config")
            return False
        
        # Check if custom sound file is specified
        custom_sound = self.config.get('sound.file')
        if custom_sound and Path(custom_sound).exists():
            return self._play_custom_sound(custom_sound)
        
        # Use system default sound
        if self.config.get('sound.use_system_default', True):
            return self._play_system_sound()
        
        # Fallback to console beep
        return self._play_console_beep()
    
    def _play_system_sound(self) -> bool:
        """Play Windows system sound."""
        try:
            if WINSOUND_AVAILABLE:
                # Use Windows system sound in a separate thread to avoid blocking
                def play():
                    try:
                        winsound.PlaySound("SystemExit", winsound.SND_ALIAS | winsound.SND_ASYNC)
                    except Exception as e:
                        logger.error(f"Failed to play system sound: {e}")
                
                threading.Thread(target=play, daemon=True).start()
                logger.info("Playing Windows system sound")
                return True
            
        except Exception as e:
            logger.error(f"Failed to play system sound: {e}")
        
        return self._play_console_beep()
    
    def _play_custom_sound(self, file_path: str) -> bool:
        """Play a custom sound file."""
        try:
            file_path_obj = Path(file_path)
            if not file_path_obj.exists():
                logger.warning(f"Sound file not found: {file_path}")
                return self._play_system_sound()
            
            # Try Qt sound first
            if self._play_with_qt(file_path_obj):
                return True
            
            # Try playsound as fallback
            if PLAYSOUND_AVAILABLE:
                def play():
                    try:
                        playsound(str(file_path_obj))
                    except Exception as e:
                        logger.error(f"Failed to play sound with playsound: {e}")
                
                threading.Thread(target=play, daemon=True).start()
                logger.info(f"Playing custom sound: {file_path}")
                return True
            
        except Exception as e:
            logger.error(f"Failed to play custom sound: {e}")
        
        return self._play_system_sound()
    
    def _play_with_qt(self, file_path: Path) -> bool:
        """Play sound using Qt."""
        try:
            # Set volume
            volume = self.config.get('sound.volume', 1.0)
            self.audio_output.setVolume(volume)
            
            # Try QSoundEffect for WAV files
            if file_path.suffix.lower() == '.wav':
                url = QUrl.fromLocalFile(str(file_path.absolute()))
                self.sound_effect.setSource(url)
                self.sound_effect.setVolume(volume)
                self.sound_effect.play()
                logger.info(f"Playing sound with QSoundEffect: {file_path}")
                return True
            
            # Try QMediaPlayer for other formats
            else:
                url = QUrl.fromLocalFile(str(file_path.absolute()))
                self.media_player.setSource(url)
                self.media_player.play()
                logger.info(f"Playing sound with QMediaPlayer: {file_path}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to play sound with Qt: {e}")
            return False
    
    def _play_console_beep(self) -> bool:
        """Play a simple console beep as fallback."""
        try:
            if sys.platform == "win32" and WINSOUND_AVAILABLE:
                winsound.Beep(800, 500)  # 800 Hz for 500ms
            else:
                print("\a")  # Bell character
            logger.info("Playing console beep")
            return True
        except Exception as e:
            logger.error(f"Failed to play console beep: {e}")
            return False
    
    def test_sound(self) -> bool:
        """Test the sound system."""
        logger.info("Testing sound system...")
        return self.play_notification_sound()
    
    def set_custom_sound(self, file_path: str) -> bool:
        """Set a custom sound file."""
        file_path_obj = Path(file_path)
        if not file_path_obj.exists():
            logger.error(f"Sound file not found: {file_path}")
            return False
        
        # Verify file is readable
        try:
            with open(file_path_obj, 'rb') as f:
                f.read(1024)  # Read first KB to verify
        except Exception as e:
            logger.error(f"Cannot read sound file: {e}")
            return False
        
        self.config.set('sound.file', str(file_path_obj.absolute()))
        self.config.set('sound.use_system_default', False)
        logger.info(f"Custom sound set: {file_path}")
        return True
    
    def clear_custom_sound(self) -> None:
        """Clear custom sound and revert to system default."""
        self.config.set('sound.file', None)
        self.config.set('sound.use_system_default', True)
        logger.info("Cleared custom sound, using system default")
