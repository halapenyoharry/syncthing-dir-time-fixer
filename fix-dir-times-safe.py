#!/usr/bin/env python3
"""
Safer version of directory timestamp fixer with additional protections.
"""

import os
import sys
import argparse
import subprocess
from pathlib import Path
from datetime import datetime
import time

# Safety limits
MAX_FILES_PER_DIR = 10000
MAX_DEPTH = 20
MAX_RUNTIME_SECONDS = 300  # 5 minutes max

# Directories to never modify
EXCLUDE_DIRS = {
    'node_modules',
    '.git', 
    'venv',
    '.venv',
    '__pycache__',
    '.stversions',  # Syncthing versions
    'build',
    'dist',
    '.docker',
    'Maildir',
    '.cache',
    '.npm',
    '.cargo',
}

# Skip directories containing these files
EXCLUDE_IF_CONTAINS = {
    '.dockerenv',
    'database.sqlite',
    'db.sqlite3',
    '.vagrant',
    'mysql.sock',
}

class SafeTimestampFixer:
    def __init__(self, dry_run=False, verbose=False, use_find=True):
        self.dry_run = dry_run
        self.verbose = verbose
        self.use_find = use_find
        self.start_time = time.time()
        self.changes_made = 0
        self.errors = []
        self.skipped = []
        
    def should_skip_dir(self, dirpath):
        """Check if directory should be skipped."""
        path = Path(dirpath)
        
        # Check directory name
        if path.name in EXCLUDE_DIRS:
            return True
            
        # Check for special files
        for marker in EXCLUDE_IF_CONTAINS:
            if (path / marker).exists():
                return True
                
        # Check file count (simple heuristic)
        try:
            entries = list(os.scandir(dirpath))
            if len(entries) > MAX_FILES_PER_DIR:
                self.skipped.append(f"{dirpath} (too many files: {len(entries)})")
                return True
        except (OSError, PermissionError):
            pass
            
        return False
    
    def get_newest_mtime_find(self, dirpath):
        """Use find command for better performance on large directories."""
        try:
            # Find newest file modification time
            result = subprocess.run(
                ['find', dirpath, '-maxdepth', '1', '-type', 'f', 
                 '-printf', '%T@\n', '2>/dev/null'],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.stdout:
                times = [float(t) for t in result.stdout.strip().split('\n') if t]
                return max(times) if times else None
                
        except (subprocess.TimeoutExpired, ValueError, OSError):
            pass
            
        return None
    
    def get_newest_mtime_python(self, dirpath):
        """Python fallback for getting newest mtime."""
        newest_mtime = None
        
        try:
            file_count = 0
            for entry in os.scandir(dirpath):
                if entry.is_file(follow_symlinks=False):
                    file_count += 1
                    if file_count > MAX_FILES_PER_DIR:
                        self.skipped.append(f"{dirpath} (too many files during scan)")
                        return None
                        
                    stat = entry.stat(follow_symlinks=False)
                    if newest_mtime is None or stat.st_mtime > newest_mtime:
                        newest_mtime = stat.st_mtime
                        
        except (OSError, PermissionError) as e:
            self.errors.append(f"{dirpath}: {e}")
            
        return newest_mtime
    
    def fix_directory(self, dirpath):
        """Fix a single directory's timestamp."""
        # Safety check: runtime limit
        if time.time() - self.start_time > MAX_RUNTIME_SECONDS:
            raise TimeoutError(f"Runtime exceeded {MAX_RUNTIME_SECONDS} seconds")
            
        # Skip excluded directories
        if self.should_skip_dir(dirpath):
            if self.verbose:
                print(f"Skipping: {dirpath}")
            return False
            
        # Get newest file time
        if self.use_find and os.name == 'posix':
            newest_mtime = self.get_newest_mtime_find(dirpath)
        else:
            newest_mtime = self.get_newest_mtime_python(dirpath)
            
        if newest_mtime is None:
            return False
            
        # Check current directory time
        try:
            current_stat = os.stat(dirpath)
            
            # Only update if significantly different (>2 seconds)
            if abs(current_stat.st_mtime - newest_mtime) > 2:
                if self.verbose or self.dry_run:
                    current_time = datetime.fromtimestamp(current_stat.st_mtime)
                    new_time = datetime.fromtimestamp(newest_mtime)
                    print(f"{'Would update' if self.dry_run else 'Updating'}: {dirpath}")
                    print(f"  From: {current_time}")
                    print(f"  To:   {new_time}")
                    
                if not self.dry_run:
                    os.utime(dirpath, (newest_mtime, newest_mtime))
                    self.changes_made += 1
                    
                return True
                
        except (OSError, PermissionError) as e:
            self.errors.append(f"{dirpath}: {e}")
            
        return False
    
    def fix_tree(self, root_path):
        """Fix directory timestamps recursively."""
        root = Path(root_path)
        
        if not root.exists():
            print(f"Error: Path does not exist: {root}", file=sys.stderr)
            return False
            
        if not root.is_dir():
            print(f"Error: Not a directory: {root}", file=sys.stderr)
            return False
            
        # Check if this is a syncthing folder
        if (root / '.stfolder').exists():
            print(f"Note: {root} is a Syncthing folder")
            
        # Walk bottom-up
        depth = 0
        for dirpath, dirnames, filenames in os.walk(root, topdown=False):
            # Depth check
            depth = len(Path(dirpath).relative_to(root).parts)
            if depth > MAX_DEPTH:
                self.skipped.append(f"{dirpath} (max depth exceeded)")
                continue
                
            # Filter out excluded directories
            dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
            
            # Skip hidden directories
            path_parts = Path(dirpath).parts
            if any(part.startswith('.') for part in path_parts):
                continue
                
            self.fix_directory(dirpath)
            
        return True
    
    def print_summary(self):
        """Print operation summary."""
        print(f"\n{'Would make' if self.dry_run else 'Made'} {self.changes_made} changes")
        
        if self.errors:
            print(f"\nErrors ({len(self.errors)}):")
            for error in self.errors[:10]:  # Limit error output
                print(f"  - {error}")
                
        if self.skipped and self.verbose:
            print(f"\nSkipped ({len(self.skipped)}):")
            for skip in self.skipped[:10]:
                print(f"  - {skip}")
                
        runtime = time.time() - self.start_time
        print(f"\nRuntime: {runtime:.2f} seconds")

def main():
    parser = argparse.ArgumentParser(
        description='Safely fix directory modification times based on their contents'
    )
    parser.add_argument('paths', nargs='+', help='Paths to process')
    parser.add_argument('-n', '--dry-run', action='store_true',
                       help='Show what would be changed without making changes')
    parser.add_argument('-v', '--verbose', action='store_true',
                       help='Show detailed output')
    parser.add_argument('--no-find', action='store_true',
                       help='Use Python instead of find command')
    parser.add_argument('--max-runtime', type=int, default=300,
                       help='Maximum runtime in seconds (default: 300)')
    
    args = parser.parse_args()
    
    # Update runtime limit
    global MAX_RUNTIME_SECONDS
    MAX_RUNTIME_SECONDS = args.max_runtime
    
    fixer = SafeTimestampFixer(
        dry_run=args.dry_run,
        verbose=args.verbose,
        use_find=not args.no_find
    )
    
    success = True
    for path in args.paths:
        print(f"Processing: {path}")
        try:
            if not fixer.fix_tree(path):
                success = False
        except TimeoutError as e:
            print(f"Error: {e}", file=sys.stderr)
            success = False
            break
            
    fixer.print_summary()
    
    return 0 if success else 1

if __name__ == '__main__':
    sys.exit(main())