# Changelog

## 1.3.0 (2026-12-14)

Skills 4.1, synced from the Nexlayer MCP (claudecode-mcp-go 0d1eaae, live 12-14).

- **Works in a chat as well as an editor.** `ship-it-nexlayer` 4.1.0 and `debug-nexlayer` 2.1.0 add an "In a chat" path for claude.ai and the Claude desktop and mobile apps, where there are no files, shell or git: read the repo with `nexlayer_analyze_github_repo`, fix in `nexlayer.yaml` first, give exact GitHub edits otherwise, and ask the user to open the URL when it can't be fetched.
- **Reads the code before building:** the port and `0.0.0.0` bind, secrets, build-time browser variables (now set in a committed Dockerfile; Next.js steps included) and migrations (run as a job).
- **Secrets:** existing apps read their database password back instead of making a new one; signing keys are truly random; outside tokens and secret files come only from the CLI vault, never pasted in a chat.
- **Fixes:** the exact status line for a failed update; `entrypoint` for jobs; data imports that stop on the first error; the `/api` prefix is kept (checked on a live app); GPU advice names `nexlayer_check_plan`.
- **Claude directory build:** rewrites updated for 4.1; the Next.js Dockerfile is described in prose there.

## 1.2.0 (2026-12-09)

Ready for directory submission: the skills are rewritten, and the plugin no longer runs any code on your machine.

- **Skills v4.** `ship-it-nexlayer` and `debug-nexlayer` are rewritten against what the Nexlayer API and deployer actually do: six steps from repo to a live URL you've opened yourself, the checks the validator misses, one secrets model (`${NAME}`), safe updates, and real error messages mapped to fixes. All references, the schema and the examples are rewritten; 18 examples become 6, and a new `EXAMPLES` reference holds them. Fixes broken advice from earlier versions: `latest` tags in examples, browser variables built from `<% URL %>`, shell lines quoted so they crash, `.pod` names from the debug tools, CNAME instead of nameservers, docker login.
- **No hooks.** The advisory `nexlayer.yaml` hook is gone, so the plugin ships no local code. Its checks are in the skill. `validate.py` now fails if a hook, a local script, or a locally launched MCP server is added.
- **Wrappers match v4.** `/ship-it-nexlayer`, the `nexlayer-deploy` subagent and the Cursor rule follow the six steps and the v4 rules.
- **Listing metadata.** The Claude manifest has an `icon`; the README says what data the plugin sends.
- **Patches 0001–0008 removed:** v4 includes their fixes.
- **License: Apache 2.0** (was MIT), with a `NOTICE` that keeps the Nexlayer name and logo out of the grant. Earlier versions stay MIT.

## 1.1.0 (2026-12-03)

Synced to the Nexlayer MCP server `main` @ `bfa5792` (2026-12-01) and tightened around what agents got wrong in real deploys.

- **Build without Docker.** The skills, the `nexlayer-deploy` subagent, and `SECURITY.md` now use `nexlayer_remote_build`: images build on Nexlayer and push to the user's registry, with no local Docker, no registry login, and no credential in the agent's hands. The old JWT-login instructions are gone from every shipped file (patch `0008`).
- **Done means the URL serves the new revision.** `ship-it-nexlayer` step 10, the subagent, and `/ship-it-nexlayer` now fetch the live URL and check the revision before reporting, and keep the last working `nexlayer.yaml` to redeploy if an update does not come up (patch `0006`).
- **Status calls that work first time.** Step 9 names `applicationName` and `environment`, and points to `nexlayer_get_deployment_logs` for a crash's cause (patch `0006`).
- **Debug skill finds the app.** It now uses `nexlayer_get_project_by_url` / `nexlayer_list_projects` instead of a tool that does not exist (patch `0005`).
- **Skills trigger on the right requests.** Both descriptions say what and when (patch `0007`).
- Upstream changes picked up: `cronjob` resource type and `schedule`, all-job manifests need no `path`, fuller `LAUNCHFILE-SCHEMA.md` and JSON schema, fixed `websocket-chat` and `local-ai-chat` examples.
- `nexlayer.yaml` rule: covers `cronjob`/`schedule`, and says plainly that validation cannot see inside an image.
- Listing copy no longer states a tool count (it changes with each server release); `docs/VALIDATION.md` has the counted numbers (62 live for a Pro client on 2026-12-03).
- Patch `0001` regenerated (upstream fixed Cline); `known-canon-issues.txt` entry for the missing list-deployments tool removed.

## 1.0.0

First release.

- Agent Plugins 1.0 conformant `plugin.json` — installs in Cursor, Codex, VS Code, and Copilot with no per-host packaging
- Nexlayer MCP server over streamable HTTP at `https://mcp.nexlayer.ai/api/mcp`, registered as `nexlayer-mcp` — the same name the public docs and the skill use. 55 tools reach a connected client; `scripts/mcp-tools.txt` lists 59 because four billing tools are registered server-side but runtime-gated
- `ship-it-nexlayer` skill v3.0.0 and `debug-nexlayer` skill v1.1.0, copied verbatim from `Nexlayer/claudecode-mcp-go` (commit 0f5cc32) with their references, examples, and schema
- Cursor manifest adding two commands, a `nexlayer-deploy` subagent, and a `nexlayer.yaml` rule
- Claude Code manifest and marketplace entry, with `category: deployment` matching the vocabulary in Anthropic's official catalog
- Codex support: `.codex-plugin/plugin.json` with listing metadata and `.agents/plugins/marketplace.json`, so `codex plugin marketplace add Nexlayer/nexlayer-plugin` works
- `.devin-plugin/plugin.json` — Devin CLI shipped plugins; it also honors the root Agent Plugins manifest
- `com.github.copilot/agents/nexlayer-deploy.agent.md` so VS Code and Copilot get the subagent, generated by `scripts/gen-host-components.py` and drift-checked
- `hooks/nexlayer-yaml-check.py`: advisory `nexlayer.yaml` check on file edit, covering the five hard constraints the server-side validator returns VALID for, plus the `version: 2.0` gate, `.pod` in browser-facing vars, loopback addresses, volume-size units, and the Postgres `PGDATA` trap. `hooks/hooks.json` is the nested Claude Code + Codex schema (`PostToolUse`, matcher covers `Write|Edit|MultiEdit|NotebookEdit|apply_patch`); `hooks/cursor.json` is Cursor's flat schema. Finds the edited file in Claude Code, Cursor, Codex `apply_patch`, and Copilot payloads
- `.mcp.json` alongside `mcp.json` — Claude Code discovers MCP servers only from the dot-prefixed name; the manifest `mcpServers` key is ignored. Verified by real install
- `.claude-plugin/plugin.json` carries no `hooks` or `mcpServers` pointer (Claude Code reads the default locations regardless) and sets `"commands": []`, because `commands/` is deprecated there and duplicated the skills' own slash names
- Every path-valued manifest key is `./`-prefixed; `.devin-plugin/plugin.json` drops the undocumented `agentSubagents` key
- `validate.py` encodes every host-loading rule found by real installs — hook file schemas and wiring per host, `.mcp.json`/`mcp.json` agreement, Agent Plugins transport values, `./` paths, Devin's documented key set, Agent Skills frontmatter shape — each confirmed to fire by breaking it
- `assets/logo.png` (512×512) for hosts whose listings want a raster logo
- `scripts/sync-from-mcp.sh` — resync or drift-check skills and the tool list against the MCP repo
- `scripts/validate.py` — spec schemas, skill frontmatter, links, MCP tool names, manifest agreement, hook scripts
- `patches/` layer: `sync-from-mcp.sh` reapplies patches with `git apply` after every sync and exits 3 if one goes stale, so a local fix can neither rot nor be silently reverted
  - `0001` — `references/MCP-SETUP.md`: dashboard is `app.nexlayer.com` (there is no `app.nexlayer.io`), transport is `http` not the deprecated `sse`, Cursor config path is `~/.cursor/mcp.json`, and Claude Code leads with `npx @nexlayer/mcp-install` — all matching nexlayer.com/docs/mcp. Upstream: claudecode-mcp-go#45
  - `0002` — scrubbed a real-shaped account identifier from the registry example and removed a dead internal-tool link
  - `0004` — `allowed-tools` frontmatter split into one `Tool(pattern)` per token, per the Agent Skills spec
  - `0003` — scrubbed the remaining internal tool name from `SKILL.md` frontmatter and both antipattern references, and replaced named third-party platforms in `SKILL.md`'s decision tree and reference table with neutral wording
- Pre-publication security review (`docs/SECURITY-REVIEW.md`): no credentials in the tree or in git history, registry rejects anonymous access, workflow token scoped read-only with actions pinned to SHAs, `SECURITY.md` added
