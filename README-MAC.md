# Syncthing Timestamp Fixer - macOS Installation

## Quick Setup

1. **Copy the project-hub folder to your Mac**
   ```bash
   # On Mac, in ~/Projects/ or wherever you want it
   rsync -av harold@lumen:~/Projects/project-hub/ ~/Projects/project-hub/
   # OR just let Syncthing sync it!
   ```

2. **Run the Mac installer**
   ```bash
   cd ~/Projects/project-hub
   ./install-mac.sh
   ```

3. **Start the service**
   ```bash
   launchctl load ~/Library/LaunchAgents/com.harold.syncthing-timestamp-watcher.plist
   ```

## Manual Commands (macOS)

```bash
# Check if service is running
launchctl list | grep syncthing-timestamp

# View logs
tail -f /tmp/syncthing-timestamp-watcher.log

# Stop service
launchctl unload ~/Library/LaunchAgents/com.harold.syncthing-timestamp-watcher.plist

# Restart service
launchctl unload ~/Library/LaunchAgents/com.harold.syncthing-timestamp-watcher.plist
launchctl load ~/Library/LaunchAgents/com.harold.syncthing-timestamp-watcher.plist

# Run timestamp fixer manually
python3 ~/Projects/project-hub/fix-dir-times.py ~/Projects

# Test what would change
python3 ~/Projects/project-hub/fix-dir-times.py ~/Projects -n -v
```

## Differences from Linux

- Uses **launchd** instead of systemd
- Config file is a **.plist** in ~/Library/LaunchAgents/
- Logs go to **/tmp/** instead of journald
- Otherwise works exactly the same!

## Syncthing Config Location on Mac

The watcher will automatically find your Syncthing config at:
- `~/Library/Application Support/Syncthing/config.xml` (GUI version)
- `~/.config/syncthing/config.xml` (CLI version)

## Troubleshooting

If the service won't start:
1. Check Syncthing is running: `ps aux | grep syncthing`
2. Check logs: `tail /tmp/syncthing-timestamp-watcher.error.log`
3. Test manually: `python3 ~/Projects/project-hub/syncthing-timestamp-watcher.py`

## Both Systems Working Together

With the watcher running on both Mac and Linux:
- Files created on Mac → sync to Linux → both show correct times
- Files created on Linux → sync to Mac → both show correct times
- No more confusion about when work was actually done!

## Note on Creation Times

- On macOS, creation time (birth time) also can't be changed
- We only fix modification times (which is what Finder shows in list view)
- Use "Date Modified" not "Date Created" in Finder to see real work times