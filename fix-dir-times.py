#!/usr/bin/env python3
"""
Fix directory modification times based on their contents.
Sets each directory's mtime to match the newest file within it.
"""

import os
import sys
import argparse
from pathlib import Path
from datetime import datetime

def get_dir_content_times(dirpath):
    """Get the oldest and newest times from files in a directory (non-recursive)."""
    oldest_ctime = None
    newest_mtime = None
    
    try:
        for entry in os.scandir(dirpath):
            if entry.is_file(follow_symlinks=False):
                stat = entry.stat(follow_symlinks=False)
                
                # Track newest modification time
                if newest_mtime is None or stat.st_mtime > newest_mtime:
                    newest_mtime = stat.st_mtime
                
                # Track oldest creation time (actually ctime on Linux)
                if oldest_ctime is None or stat.st_ctime < oldest_ctime:
                    oldest_ctime = stat.st_ctime
                    
    except (OSError, PermissionError) as e:
        print(f"Warning: Cannot read {dirpath}: {e}", file=sys.stderr)
        
    return oldest_ctime, newest_mtime

def fix_directory_times(root_path, dry_run=False, verbose=False):
    """Fix directory times recursively, bottom-up."""
    root = Path(root_path)
    
    if not root.exists():
        print(f"Error: Path does not exist: {root}", file=sys.stderr)
        return False
    
    # Process directories bottom-up (deepest first)
    # This ensures subdirectory times are fixed before parent directories
    dirs_to_process = []
    
    if root.is_dir():
        for dirpath, dirnames, filenames in os.walk(root, topdown=False):
            dirs_to_process.append(Path(dirpath))
    else:
        print(f"Error: Not a directory: {root}", file=sys.stderr)
        return False
    
    changes_made = 0
    
    for dirpath in dirs_to_process:
        # Skip hidden directories and syncthing internals
        if any(part.startswith('.') for part in dirpath.parts):
            if verbose:
                print(f"Skipping hidden: {dirpath}")
            continue
            
        oldest_ctime, newest_mtime = get_dir_content_times(dirpath)
        
        if newest_mtime is None:
            # No files in this directory, check subdirectories
            subdirs_mtime = None
            try:
                for entry in os.scandir(dirpath):
                    if entry.is_dir(follow_symlinks=False):
                        stat = entry.stat(follow_symlinks=False)
                        if subdirs_mtime is None or stat.st_mtime > subdirs_mtime:
                            subdirs_mtime = stat.st_mtime
                newest_mtime = subdirs_mtime
            except (OSError, PermissionError):
                pass
        
        if newest_mtime is not None:
            current_stat = dirpath.stat()
            
            # Check if update is needed
            if abs(current_stat.st_mtime - newest_mtime) > 1:  # Allow 1 second tolerance
                if verbose or dry_run:
                    current_time = datetime.fromtimestamp(current_stat.st_mtime)
                    new_time = datetime.fromtimestamp(newest_mtime)
                    print(f"{'Would update' if dry_run else 'Updating'} {dirpath}")
                    print(f"  Current mtime: {current_time}")
                    print(f"  New mtime:     {new_time}")
                
                if not dry_run:
                    try:
                        # Set both atime and mtime
                        os.utime(dirpath, (newest_mtime, newest_mtime))
                        changes_made += 1
                    except (OSError, PermissionError) as e:
                        print(f"Error updating {dirpath}: {e}", file=sys.stderr)
    
    if verbose or dry_run:
        print(f"\n{'Would make' if dry_run else 'Made'} {changes_made} changes")
    
    return True

def main():
    parser = argparse.ArgumentParser(
        description='Fix directory modification times based on their contents'
    )
    parser.add_argument(
        'paths',
        nargs='+',
        help='Paths to process (directories)'
    )
    parser.add_argument(
        '-n', '--dry-run',
        action='store_true',
        help='Show what would be changed without making changes'
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Show detailed output'
    )
    parser.add_argument(
        '-q', '--quiet',
        action='store_true',
        help='Suppress all output except errors'
    )
    
    args = parser.parse_args()
    
    # Process each path
    success = True
    for path in args.paths:
        if not args.quiet:
            print(f"Processing: {path}")
        
        if not fix_directory_times(
            path, 
            dry_run=args.dry_run, 
            verbose=args.verbose and not args.quiet
        ):
            success = False
    
    return 0 if success else 1

if __name__ == '__main__':
    sys.exit(main())