# Syncthing Timestamp Fixer

Fixes directory modification times after Syncthing sync to reflect actual content dates, not sync times.

## The Problem
When Syncthing syncs files, it updates directory modification times to the sync time rather than preserving the time of the newest file within. This makes it hard to know when work was actually done.

## The Solution
Two Python scripts work together:
1. **fix-dir-times.py** - Scans directories and sets their mtime to match their newest file
2. **syncthing-timestamp-watcher.py** - Monitors Syncthing events and automatically runs the fixer after syncs

## Installation

### Quick Install (Systemd Service)
```bash
# Run the installer
./install-watcher.sh

# Start the service
systemctl --user start syncthing-timestamp-watcher

# Enable auto-start
systemctl --user enable syncthing-timestamp-watcher
```

### Manual Usage

#### Fix timestamps once:
```bash
# Fix a single directory
python3 fix-dir-times.py ~/Projects

# Fix multiple directories
python3 fix-dir-times.py ~/Projects ~/Documents ~/ai

# Dry run (show what would change)
python3 fix-dir-times.py ~/Projects -n -v

# Quiet mode
python3 fix-dir-times.py ~/Projects -q
```

#### Run the watcher manually:
```bash
# Basic usage (auto-detects API key from config)
python3 syncthing-timestamp-watcher.py

# Custom delay (seconds after sync completes)
python3 syncthing-timestamp-watcher.py -d 30

# Specify API key
python3 syncthing-timestamp-watcher.py -k YOUR_API_KEY
```

## Configuration

The watcher automatically:
- Reads your Syncthing API key from `~/.config/syncthing/config.xml`
- Monitors all your Syncthing folders
- Waits 10 seconds after sync completes before fixing timestamps
- Only modifies directory times, never file times

Edit `timestamp-fixer.conf` to customize settings.

## How It Works

1. **Monitoring**: The watcher connects to Syncthing's Event API and listens for sync events
2. **Detection**: When files are synced, it tracks which folders were modified
3. **Delay**: After sync activity stops, it waits (default 10 seconds) for everything to settle
4. **Fixing**: For each synced folder, it:
   - Recursively scans all directories (bottom-up)
   - Finds the newest file in each directory
   - Sets the directory's mtime to match that newest file
   - Skips hidden directories (starting with .)

## Service Management

```bash
# Check status
systemctl --user status syncthing-timestamp-watcher

# View logs
journalctl --user -u syncthing-timestamp-watcher -f

# Stop service
systemctl --user stop syncthing-timestamp-watcher

# Restart service
systemctl --user restart syncthing-timestamp-watcher

# Disable auto-start
systemctl --user disable syncthing-timestamp-watcher
```

## Testing

Test the fixer without the watcher:
```bash
# Create test directory with old file
mkdir -p /tmp/test
touch -t 202001010000 /tmp/test/old-file.txt

# Check directory time (will be current)
stat /tmp/test | grep Modify

# Fix it
python3 fix-dir-times.py /tmp/test -v

# Check again (should now match old-file.txt time)
stat /tmp/test | grep Modify
```

## Monitored Folders

Currently monitoring:
- ~/Media
- ~/xplat  
- ~/Obsidian
- ~/Sync
- ~/Projects
- ~/ai
- ~/Downloads

## Notes

- Only changes directory timestamps, never modifies files
- Preserves file modification times exactly as Syncthing set them
- Skips hidden directories (those starting with .)
- Processes directories bottom-up so parent dirs get correct times
- Safe to run multiple times - only updates when needed
- Works with any directory, not just Syncthing folders