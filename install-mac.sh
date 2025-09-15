#!/bin/bash
# Install script for macOS
# Copy this entire project-hub folder to Mac, then run this script

echo "Installing Syncthing Timestamp Watcher for macOS..."

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Check if running on macOS
if [[ "$(uname)" != "Darwin" ]]; then
    echo "Error: This script is for macOS only"
    exit 1
fi

# Make scripts executable
chmod +x "${SCRIPT_DIR}/fix-dir-times.py"
chmod +x "${SCRIPT_DIR}/syncthing-timestamp-watcher.py"

# Check Python dependencies
echo "Checking Python dependencies..."
python3 -c "import requests" 2>/dev/null || {
    echo "Installing requests module..."
    pip3 install --user requests
}

# Create LaunchAgent directory if needed
mkdir -p ~/Library/LaunchAgents

# Create LaunchAgent plist file
cat > ~/Library/LaunchAgents/com.harold.syncthing-timestamp-watcher.plist << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.harold.syncthing-timestamp-watcher</string>
    
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>SCRIPT_PATH/syncthing-timestamp-watcher.py</string>
        <string>-d</string>
        <string>10</string>
    </array>
    
    <key>WorkingDirectory</key>
    <string>SCRIPT_PATH</string>
    
    <key>RunAtLoad</key>
    <true/>
    
    <key>KeepAlive</key>
    <dict>
        <key>SuccessfulExit</key>
        <false/>
    </dict>
    
    <key>StandardOutPath</key>
    <string>/tmp/syncthing-timestamp-watcher.log</string>
    
    <key>StandardErrorPath</key>
    <string>/tmp/syncthing-timestamp-watcher.error.log</string>
    
    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key>
        <string>/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
    </dict>
</dict>
</plist>
EOF

# Replace SCRIPT_PATH with actual path
sed -i '' "s|SCRIPT_PATH|${SCRIPT_DIR}|g" ~/Library/LaunchAgents/com.harold.syncthing-timestamp-watcher.plist

echo ""
echo "Installation complete!"
echo ""
echo "To start the service now:"
echo "  launchctl load ~/Library/LaunchAgents/com.harold.syncthing-timestamp-watcher.plist"
echo ""
echo "To stop the service:"
echo "  launchctl unload ~/Library/LaunchAgents/com.harold.syncthing-timestamp-watcher.plist"
echo ""
echo "To check if it's running:"
echo "  launchctl list | grep syncthing-timestamp"
echo ""
echo "To view logs:"
echo "  tail -f /tmp/syncthing-timestamp-watcher.log"
echo ""
echo "To test the timestamp fixer manually:"
echo "  python3 ${SCRIPT_DIR}/fix-dir-times.py ~/Projects -v -n"
echo ""
echo "Note: The service will auto-start on next login"