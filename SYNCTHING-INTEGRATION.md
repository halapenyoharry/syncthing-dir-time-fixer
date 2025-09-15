# Syncthing Integration Options

## Why This Exists

Syncthing deliberately doesn't sync directory modification times (see [issue #3667](https://github.com/syncthing/syncthing/issues/3667)). This is by design because:
- Directory mtimes change whenever any file is added/removed
- They're considered "not semantically useful" by the core team
- Syncing them could cause unnecessary conflicts

However, many users want directories to show when content was last modified, not when it was synced.

## Integration Possibilities

### 1. Community Tools Page
Add to Syncthing's community tools documentation as an optional enhancement.

### 2. Event API Example
This tool demonstrates best practices for using Syncthing's Event API - could be valuable as example code.

### 3. Optional Hook System
If Syncthing ever adds official hook support (discussed in various issues), this could become a standard hook script.

## Related Syncthing Issues

- [#3667](https://github.com/syncthing/syncthing/issues/3667) - Cannot synchronize folder timestamps
- [#1791](https://github.com/syncthing/syncthing/forum/issues/1791) - Why are directory modification times not preserved?
- [#9191](https://github.com/syncthing/syncthing/issues/9191) - Sync file creation timestamps
- [#8121](https://github.com/syncthing/syncthing/issues/8121) - Script hooks before/after sync

## Submitting to Community

To add this to Syncthing's community tools:
1. Open issue on syncthing/docs repository
2. Reference this tool as an Event API example
3. Add to "Third Party Contributions" section