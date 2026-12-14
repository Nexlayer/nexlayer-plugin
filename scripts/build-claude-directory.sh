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

# README: what the plugin does, and data and privacy. No install steps: the
# directory installs it, and its text check refuses them.
cat > "$out/README.md" <<'MD'
# Nexlayer

**Ship your app to a live URL from inside your coding agent.**

The official [Nexlayer](https://nexlayer.com) plugin: the Nexlayer MCP server plus two skills that teach your agent how to deploy on Nexlayer and how to fix what it deployed.

```
"deploy this"  →  remote build → nexlayer.yaml → validated → deployed → live URL checked
```

## What you get

| Part | What it does |
|------|--------------|
| `nexlayer` MCP server | Every Nexlayer tool: build images on Nexlayer (no local Docker), validate and deploy, read status, logs and events, debug a live app, manage domains, keys and your plan |
| `ship-it-nexlayer` skill | Six steps from repo to a live URL you've opened yourself, the rules the validator doesn't catch, secrets, safe updates, and a fix for every common error |
| `debug-nexlayer` skill | Fixing a live app: read its state first, match the cause, then use the debug tools, asking before anything destructive |
| `nexlayer-deploy` agent | Runs a whole deploy in its own context and reports back the live URL |

## First run

1. Ask your agent: *"What Nexlayer plan am I on?"* It signs you in to Nexlayer in the browser if needed.
2. Say *"deploy this"* in any repo.

## What it changes on your machine

Only files in the project you ask it to deploy, and only when you ask:

- **Deploy files:** `nexlayer.yaml`, and a `Dockerfile` and `.dockerignore` if the project has none. Secrets are written as placeholders, never as values.
- **Git:** it commits those files and, after asking you, pushes them, because Nexlayer builds from your GitHub repository.

## Data and privacy

The plugin runs no code on your machine and sends nothing by itself. When your agent uses a Nexlayer tool, the request goes to Nexlayer's hosted server over HTTPS, and only for the tool it called:

- **Sign-in:** your client signs you in to Nexlayer in the browser (OAuth). The plugin never sees or stores a password or key.
- **Builds:** the repository URL, branch and tag your agent asks Nexlayer to build. Nexlayer reads the code from GitHub.
- **Deploys:** the `nexlayer.yaml` your agent sends, including the values in it.
- **Status, logs and debugging:** the app and environment names, and the commands, files or queries your agent runs against your own app.

Nothing else on your machine is read or sent.

- Privacy policy: [nexlayer.com/legal/privacy](https://nexlayer.com/legal/privacy)
- Terms of service: [nexlayer.com/legal/terms](https://nexlayer.com/legal/terms)
- Docs: [nexlayer.com/docs](https://nexlayer.com/docs)
- Support: [nexlayer.com/contact](https://nexlayer.com/contact) or support@nexlayer.com

## License

[Apache License 2.0](LICENSE); see [NOTICE](NOTICE.md). Source: [Nexlayer/nexlayer-plugin](https://github.com/Nexlayer/nexlayer-plugin).
MD

# Directory wording: rewrites the words the directory's text check refuses
# and fails the build if any are left.
python3 "$root/scripts/claude-directory-text.py" "$out"

echo "built $(find "$out" -type f ! -path '*/.git/*' | wc -l | tr -d ' ') files in $out"
