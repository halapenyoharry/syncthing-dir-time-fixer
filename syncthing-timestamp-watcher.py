#!/usr/bin/env python3
"""
Watch Syncthing events and fix directory timestamps after sync completes.
Fixed version with memory leak prevention.
"""

import os
import sys
import json
import time
import signal
import argparse
import requests
import subprocess
import gc  # For garbage collection
from pathlib import Path
from datetime import datetime
from collections import defaultdict

class SyncthingWatcher:
    def __init__(self, api_key, api_url="http://localhost:8384", delay=5):
        self.api_key = api_key
        self.api_url = api_url
        self.delay = delay
        self.last_event_id = 0
        self.running = True
        self.pending_fixes = defaultdict(float)  # folder_id -> last_event_time
        self.folder_paths = {}
        self.events_processed = 0  # Track events for periodic cleanup
        
        # Don't keep a persistent session - create new ones as needed
        self.headers = {'X-API-Key': api_key}
        
        # Load folder configuration
        self.load_folders()
        
    def load_folders(self):
        """Load folder configuration from Syncthing."""
        try:
            # Create temporary session for this request
            with requests.Session() as session:
                session.headers.update(self.headers)
                response = session.get(f"{self.api_url}/rest/config/folders")
                response.raise_for_status()
                folders = response.json()
            
            for folder in folders:
                folder_id = folder['id']
                folder_path = folder['path']
                folder_label = folder.get('label', folder_id)
                
                # Expand ~ to home directory
                if folder_path.startswith('~'):
                    folder_path = os.path.expanduser(folder_path)
                
                self.folder_paths[folder_id] = {
                    'path': folder_path,
                    'label': folder_label
                }
                print(f"Monitoring: {folder_label} ({folder_id}) -> {folder_path}")
                
        except Exception as e:
            print(f"Error loading folders: {e}", file=sys.stderr)
            sys.exit(1)
    
    def get_events(self, since=None):
        """Get events from Syncthing API."""
        params = {}
        if since is not None:
            params['since'] = since
        
        try:
            # Create new session for each request to prevent memory accumulation
            with requests.Session() as session:
                session.headers.update(self.headers)
                response = session.get(
                    f"{self.api_url}/rest/events",
                    params=params,
                    timeout=60  # Long polling timeout
                )
                response.raise_for_status()
                events = response.json()
                
            # Explicitly clean up
            del response
            return events
            
        except requests.exceptions.Timeout:
            return []  # Normal timeout, no events
        except Exception as e:
            print(f"Error getting events: {e}", file=sys.stderr)
            return []
    
    def fix_folder_timestamps(self, folder_id):
        """Run timestamp fixer for a specific folder."""
        if folder_id not in self.folder_paths:
            return
        
        folder_info = self.folder_paths[folder_id]
        folder_path = folder_info['path']
        folder_label = folder_info['label']
        
        if not os.path.exists(folder_path):
            print(f"Warning: Folder path does not exist: {folder_path}", file=sys.stderr)
            return
        
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Fixing timestamps for: {folder_label}")
        
        # Run the fix-dir-times script
        script_path = Path(__file__).parent / "fix-dir-times.py"
        
        try:
            result = subprocess.run(
                [sys.executable, str(script_path), folder_path, '-q'],
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode == 0:
                print(f"  ✓ Successfully fixed timestamps for {folder_label}")
            else:
                print(f"  ✗ Error fixing timestamps for {folder_label}", file=sys.stderr)
                if result.stderr:
                    print(f"    {result.stderr}", file=sys.stderr)
            
            # Explicitly clean up subprocess output
            del result
                    
        except subprocess.TimeoutExpired:
            print(f"  ✗ Timeout fixing timestamps for {folder_label}", file=sys.stderr)
        except Exception as e:
            print(f"  ✗ Error running fixer: {e}", file=sys.stderr)
    
    def process_pending_fixes(self):
        """Process folders that have pending timestamp fixes."""
        current_time = time.time()
        folders_to_fix = []
        
        for folder_id, last_event_time in list(self.pending_fixes.items()):
            if current_time - last_event_time >= self.delay:
                folders_to_fix.append(folder_id)
                del self.pending_fixes[folder_id]
        
        for folder_id in folders_to_fix:
            self.fix_folder_timestamps(folder_id)
    
    def handle_event(self, event):
        """Handle a single event from Syncthing."""
        event_type = event.get('type', '')
        event_data = event.get('data', {})
        
        # Track events that indicate sync activity
        sync_events = [
            'ItemFinished',      # File sync completed
            'FolderCompletion',  # Folder sync status update
            'StateChanged',      # Folder state changed
        ]
        
        if event_type in sync_events:
            folder_id = event_data.get('folder')
            
            if folder_id and folder_id in self.folder_paths:
                # Update pending fix time for this folder
                self.pending_fixes[folder_id] = time.time()
                
                if event_type == 'FolderCompletion':
                    completion = event_data.get('completion', 0)
                    if completion == 100:
                        folder_label = self.folder_paths[folder_id]['label']
                        print(f"  Folder complete: {folder_label} (will fix in {self.delay}s)")
    
    def periodic_cleanup(self):
        """Periodically clean up memory."""
        self.events_processed += 1
        
        # Every 1000 events, force garbage collection
        if self.events_processed % 1000 == 0:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Performing periodic cleanup (processed {self.events_processed} events)")
            gc.collect()
            
        # Every hour (approximately 3600 events), reload folder config
        if self.events_processed % 3600 == 0:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Reloading folder configuration")
            self.load_folders()
    
    def run(self):
        """Main event loop."""
        print(f"\nSyncthing Timestamp Watcher Started (Fixed Version)")
        print(f"API URL: {self.api_url}")
        print(f"Delay before fix: {self.delay} seconds")
        print(f"Monitoring {len(self.folder_paths)} folders\n")
        print("Press Ctrl+C to stop\n")
        
        # Get initial event ID
        events = self.get_events(0)
        if events:
            self.last_event_id = events[-1].get('id', 0)
        del events  # Clean up immediately
        
        while self.running:
            try:
                # Get new events
                events = self.get_events(self.last_event_id)
                
                # Process each event
                for event in events:
                    self.handle_event(event)
                    event_id = event.get('id', 0)
                    if event_id > self.last_event_id:
                        self.last_event_id = event_id
                
                # Clean up events after processing
                del events
                
                # Process pending fixes
                self.process_pending_fixes()
                
                # Periodic cleanup
                self.periodic_cleanup()
                
                # Small delay to prevent busy loop
                time.sleep(1)
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"Error in main loop: {e}", file=sys.stderr)
                time.sleep(5)
                # Force cleanup on errors
                gc.collect()
        
        print("\nStopping watcher...")
    
    def stop(self):
        """Stop the watcher."""
        self.running = False

def main():
    parser = argparse.ArgumentParser(
        description='Watch Syncthing events and fix directory timestamps after sync'
    )
    parser.add_argument(
        '-k', '--api-key',
        help='Syncthing API key (or set SYNCTHING_API_KEY env var)'
    )
    parser.add_argument(
        '-u', '--api-url',
        default='http://localhost:8384',
        help='Syncthing API URL (default: http://localhost:8384)'
    )
    parser.add_argument(
        '-d', '--delay',
        type=int,
        default=10,
        help='Delay in seconds after last event before fixing timestamps (default: 10)'
    )
    parser.add_argument(
        '-c', '--config',
        help='Path to Syncthing config.xml to read API key from'
    )
    
    args = parser.parse_args()
    
    # Get API key
    api_key = args.api_key
    
    if not api_key:
        api_key = os.environ.get('SYNCTHING_API_KEY')
    
    if not api_key and args.config:
        # Try to read from config file
        try:
            import xml.etree.ElementTree as ET
            tree = ET.parse(args.config)
            root = tree.getroot()
            gui = root.find('gui')
            if gui is not None:
                api_key_elem = gui.find('apikey')
                if api_key_elem is not None:
                    api_key = api_key_elem.text
        except Exception as e:
            print(f"Error reading config file: {e}", file=sys.stderr)
    
    if not api_key:
        # Try default config locations
        config_locations = [
            Path.home() / '.config' / 'syncthing' / 'config.xml',  # Linux/CLI
            Path.home() / 'Library' / 'Application Support' / 'Syncthing' / 'config.xml',  # macOS GUI
        ]
        
        for default_config in config_locations:
            if default_config.exists():
                try:
                    import xml.etree.ElementTree as ET
                    tree = ET.parse(default_config)
                    root = tree.getroot()
                    gui = root.find('gui')
                    if gui is not None:
                        api_key_elem = gui.find('apikey')
                        if api_key_elem is not None:
                            api_key = api_key_elem.text
                            break
                except Exception:
                    pass
    
    if not api_key:
        print("Error: API key required. Use -k, set SYNCTHING_API_KEY, or specify config with -c", file=sys.stderr)
        sys.exit(1)
    
    # Create watcher
    watcher = SyncthingWatcher(api_key, args.api_url, args.delay)
    
    # Handle signals
    def signal_handler(signum, frame):
        watcher.stop()
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Run watcher
    try:
        watcher.run()
    except Exception as e:
        print(f"Fatal error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()