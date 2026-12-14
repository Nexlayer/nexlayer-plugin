#!/usr/bin/env bash
# Builds the plugin-only tree the Claude plugin directory scans.
#
# The directory refuses scripts and unknown file types from organizations that
# aren't verified, and it scans every file in what you submit. main also holds
# this tooling, the Cursor rule (.mdc) and other agents' manifests, so the
# directory is pointed at the `claude-directory` branch instead, which CI
# rebuilds from main with this script. Never edit that branch by hand.
#
#   scripts/build-claude-directory.sh <out-dir>
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
out="${1:?usage: build-claude-directory.sh <out-dir>}"
mkdir -p "$out"
find "$out" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +

cp -R "$root/skills" "$root/agents" "$out/"
# No .gitignore: the plugin has no use for it, and the directory's text check
# flags the names it lists (.env, credentials, CLAUDE.md).
cp "$root/.mcp.json" "$root/LICENSE" "$out/"
# Left out: the example manifests (the same files are in references/EXAMPLES.md)
# and the JSON schema (the MCP serves it: nexlayer_get_schema). As .yaml/.json,
# their ${DB_PASSWORD} placeholders read to the directory's scanner as a
# credential sent to a host, which it refuses; in Markdown they're docs.
rm -rf "$out/skills/ship-it-nexlayer/assets" "$out/skills/ship-it-nexlayer/schema"
cp "$root/NOTICE" "$out/NOTICE.md"
mkdir -p "$out/.claude-plugin"
cp "$root/assets/logo.png" "$out/.claude-plugin/icon.png"

# Manifest: the icon where the directory expects it. commands/ isn't shipped
# (each skill is already a slash command), so the "commands": [] that keeps
# Claude Code from loading it on main isn't needed here.
python3 - "$root/.claude-plugin/plugin.json" "$out/.claude-plugin/plugin.json" <<'PY'
import json, sys
m = json.load(open(sys.argv[1]))
m["icon"] = "./.claude-plugin/icon.png"
m.pop("commands", None)
json.dump(m, open(sys.argv[2], "w"), indent=2, ensure_ascii=False)
open(sys.argv[2], "a").write("\n")
PY

# README: what the plugin does, install, data and privacy. The maintainer
# sections (sync scripts, layout) describe main, not this branch.
python3 - "$root/README.md" "$out/README.md" <<'PY'
import sys
s = open(sys.argv[1]).read()
cut = s.index("\n## Where the skills come from")
s = s[:cut].rstrip() + """

## License

Licensed under the [Apache License 2.0](LICENSE); see [NOTICE](NOTICE.md). Source, other agents' manifests and maintainer tooling: [Nexlayer/nexlayer-plugin](https://github.com/Nexlayer/nexlayer-plugin). Security reports go to support@nexlayer.com.
"""
open(sys.argv[2], "w").write(s)
PY

echo "built $(find "$out" -type f ! -path '*/.git/*' | wc -l | tr -d ' ') files in $out"
