# Patches

`skills/` is a verbatim copy of the MCP server repo. Patches here are the *only* sanctioned deviations, applied by `scripts/sync-from-mcp.sh` after every sync. Each one is temporary: it exists because a fix is pending upstream, and it is deleted the moment the upstream change lands and is synced.

Do not hand-edit files under `skills/`. Add a numbered patch instead, with a section in this file saying what it changes and why, then re-sync. Otherwise the next sync silently reverts your edit.

## Current patches

None. Patches 0001–0008 (MCP setup domain and transport, scrubbed identifiers, platform names, `allowed-tools` format, the debug skill's app lookup, verifying the live revision, skill descriptions, remote build) were deleted in 1.2.0: the v4 skills include all of those fixes.
