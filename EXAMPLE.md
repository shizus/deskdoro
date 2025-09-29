# Example: Running the Deskdoro Timer

This example shows how to run the Deskdoro Timer application.

## Quick Start

1. **Install the application:**
   ```bash
   cd <path-to-deskdoro-project>
   pip install -e .
   ```

2. **Run the application:**
   ```bash
   python -m app.main
   ```

3. **Using the application:**
   - Click "Start" to begin a focus session (25 minutes by default)
   - The timer will automatically suggest short breaks (5 minutes) or long breaks (15 minutes after every 4 focus sessions)
   - You can override the next phase using the dropdown menu
   - Click "Settings" to customize durations, sounds, and notifications
   - The app can run in the system tray when minimized

## Features Demonstrated

- **Timer Management:** Start, pause, stop, and skip phases
- **Phase Override:** Change the next phase before it starts
- **Desktop Notifications:** Get notified when phases complete
- **Sound Alerts:** Hear notification sounds (customizable)
- **System Tray Integration:** Keep running in the background
- **Persistent Settings:** Your preferences are saved automatically

## Configuration

Settings are stored in: `%APPDATA%\DeskdoroApp\config.json`

Example configuration:
```json
{
  "focus_minutes": 25,
  "short_rest_minutes": 5,
  "long_rest_minutes": 15,
  "long_rest_interval": 4,
  "auto_start_next": false,
  "sound": {
    "enabled": true,
    "file": null,
    "volume": 1.0,
    "use_system_default": true
  },
  "notifications": {
    "enabled": true,
    "show_remaining_time": true
  }
}
```

## Testing

Run the test suite:
```bash
pip install pytest pytest-qt
python -m pytest tests/ -v
```
