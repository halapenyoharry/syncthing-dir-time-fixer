# Syncthing Directory Timestamp Fixer

Automatically fixes directory modification times after Syncthing sync to show when files were actually modified, not when they were synced.

## The Problem

Syncthing doesn't preserve directory modification times. When files sync, directories show the sync time rather than when their content was actually created/modified. This makes it hard to see when work was actually done.

## The Solution  

This tool monitors Syncthing's Event API and automatically fixes directory timestamps after sync completes, setting each directory's modification time to match its newest file.

## Installation

### Linux (systemd)
```bash
./install-watcher.sh
systemctl --user start syncthing-timestamp-watcher
systemctl --user enable syncthing-timestamp-watcher
```

### macOS (launchd)
```bash
./install-mac.sh
launchctl load ~/Library/LaunchAgents/com.harold.syncthing-timestamp-watcher.plist
```

## Manual Usage

Fix timestamps once:
```bash
python3 fix-dir-times.py ~/Projects ~/Documents
```

Run the watcher manually:
```bash
python3 syncthing-timestamp-watcher.py
```

## How It Works

1. Connects to Syncthing's Event API
2. Monitors for folder sync completion events
3. Waits a configurable delay (default 10 seconds)
4. Updates directory mtimes to match their newest file
5. Never modifies file timestamps

## Features

- ✅ Fully automated with Event API integration
- ✅ Cross-platform (Linux, macOS, Windows with WSL)
- ✅ Runs as a system service
- ✅ Smart delay to prevent race conditions
- ✅ Preserves all file timestamps
- ✅ No risk of sync loops (Syncthing ignores directory mtimes)

## Configuration

Edit `timestamp-fixer.conf` to customize:
- API key and URL
- Delay after sync
- Folders to monitor/exclude

## Requirements

- Python 3.6+
- `requests` module (`pip install requests`)
- Syncthing running locally

## Safety

This tool is completely safe because:
- Syncthing doesn't monitor or sync directory timestamps
- Only directory times are modified, never files
- Changes don't trigger new syncs
- Fully reversible by stopping the service

## License

MIT

## Author

Created by halapenyoharry for personal use with Syncthing