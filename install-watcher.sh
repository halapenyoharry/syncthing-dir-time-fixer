#!/bin/bash
# Install the Syncthing timestamp watcher as a systemd user service

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_NAME="syncthing-timestamp-watcher"
SERVICE_FILE="${SERVICE_NAME}.service"

echo "Installing Syncthing Timestamp Watcher..."

# Make scripts executable
chmod +x "${SCRIPT_DIR}/fix-dir-times.py"
chmod +x "${SCRIPT_DIR}/syncthing-timestamp-watcher.py"

# Install Python dependencies
echo "Checking Python dependencies..."
python3 -c "import requests" 2>/dev/null || {
    echo "Installing requests module..."
    pip3 install --user requests
}

# Create systemd user directory if it doesn't exist
mkdir -p ~/.config/systemd/user/

# Copy service file
cp "${SCRIPT_DIR}/${SERVICE_FILE}" ~/.config/systemd/user/

# Reload systemd
systemctl --user daemon-reload

echo ""
echo "Installation complete!"
echo ""
echo "To start the service now:"
echo "  systemctl --user start ${SERVICE_NAME}"
echo ""
echo "To enable auto-start on login:"
echo "  systemctl --user enable ${SERVICE_NAME}"
echo ""
echo "To check status:"
echo "  systemctl --user status ${SERVICE_NAME}"
echo ""
echo "To view logs:"
echo "  journalctl --user -u ${SERVICE_NAME} -f"
echo ""
echo "To test the timestamp fixer manually:"
echo "  python3 ${SCRIPT_DIR}/fix-dir-times.py ~/Projects -v -n"