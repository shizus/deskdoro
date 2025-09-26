# Pomodoro Desktop App

A desktop Pomodoro timer application built with Python and PySide6.

## Features

- Customizable focus and rest durations
- Configurable long rest intervals
- Runtime override of timer phases
- Desktop notifications with sound alerts
- Windows system sound integration
- Persistent settings via JSON

## Installation

```bash
pip install -e .
```

## Development

```bash
pip install -e ".[dev]"
pytest
```

## Usage

```bash
pomodoro
```

Or run directly:
```bash
python -m app.main
```
