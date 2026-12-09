# Nexlayer Plugin

**Ship your app to a live URL from inside your coding agent.**

The official [Nexlayer](https://nexlayer.com) plugin: the Nexlayer MCP server plus the two skills that teach an agent how to deploy on it and how to debug what it deployed.

One plugin, every agent. It follows the [Agent Plugins 1.0](https://agent-plugins.org) standard, so the same directory installs in Cursor, Codex, VS Code, and Claude Code.

```
"deploy this"  →  Dockerfile → remote build → nexlayer.yaml → validated → deployed → live URL checked
```

## What you get

| Component | What it does |
|-----------|--------------|
| `nexlayer` MCP server | Every Nexlayer tool: build images on Nexlayer (no local Docker), validate and deploy YAML, read status/logs/events, exec into pods, edit files, query databases, restart and scale, manage domains, keys, and billing |
| `ship-it-nexlayer` skill | How to deploy without failing: six steps from repo to a live URL you've opened yourself, the rules the validator doesn't catch, secrets, safe updates, and a fix for every common error, plus 10 references, 6 complete examples, and the machine-readable schema |
| `debug-nexlayer` skill | Fixing a live app: read its state first, match the cause, then use the debug tools, asking before anything destructive |

Clients that support them also pick up two commands (`/ship-it-nexlayer`, `/debug-nexlayer`), a `nexlayer-deploy` subagent, and a rule that guards edits to `nexlayer.yaml`.

The plugin runs no code on your machine. Everything in it is instructions for your agent, plus the address of Nexlayer's hosted server.

## Install

### Cursor

Open **Customize** in the sidebar, find **Nexlayer**, select **Install**, and choose project or user scope.

### Claude Code

```bash
/plugin marketplace add Nexlayer/nexlayer-plugin
/plugin install nexlayer@nexlayer
```

### Codex

```bash
codex plugin marketplace add Nexlayer/nexlayer-plugin
```

### VS Code / GitHub Copilot

Command Palette → **Chat: Install Plugin From Source** → this repo's URL. The root `plugin.json` is spec-conformant, so skills, tools, and the subagent load with no extra setup.

### Devin CLI

```bash
devin plugins install Nexlayer/nexlayer-plugin
```

### Anything with MCP but no plugin support

Point the client at the server directly:

```json
{
  "mcpServers": {
    "nexlayer": { "type": "streamable-http", "url": "https://mcp.nexlayer.ai/api/mcp" }
  }
}
```

You get the tools, not the skills. See [docs/PLATFORMS.md](docs/PLATFORMS.md) for the full matrix.

## First run

1. Install the plugin and reload the client.
2. Ask your agent to run `nexlayer_check_credits` — it walks you through sign-in if needed.
3. Say *"deploy this"* in any repo.

## What it changes on your machine

Only files in the project you ask it to deploy, and only when you ask:

- **Deploy files:** `nexlayer.yaml`, and a `Dockerfile` and `.dockerignore` if the project has none. Secrets are written as `${NAME}` placeholders, never as values.
- **Git:** it commits those files and, after asking you, pushes them, because Nexlayer builds from your GitHub repository.

It doesn't install other plugins, skills or packages, and it doesn't change your agent's settings. If the Nexlayer MCP isn't connected, it shows you the steps and you run them.

## Data and privacy

The plugin itself sends nothing anywhere. It has no hooks, scripts or local servers. When your agent uses a Nexlayer tool, the request goes to Nexlayer's hosted server at `https://mcp.nexlayer.ai/api/mcp` over HTTPS, and only for the tool it called:

- **Sign-in:** your client signs you in to Nexlayer in the browser (OAuth). The plugin never sees or stores a credential.
- **Builds:** the repository URL, branch and tag your agent asks Nexlayer to build. Nexlayer reads the code from GitHub.
- **Deploys:** the `nexlayer.yaml` your agent sends, including the setting values in it.
- **Status, logs and debugging:** the app and environment names, and the commands, files or queries your agent runs against your own app.
- **Account tools:** plan, credit, domain and API-key requests, when your agent calls them.

Nothing else on your machine is read or sent.

- Privacy policy: [nexlayer.com/legal/privacy](https://nexlayer.com/legal/privacy)
- Terms of service: [nexlayer.com/legal/terms](https://nexlayer.com/legal/terms)
- Docs: [nexlayer.com/docs](https://nexlayer.com/docs)
- Support: [nexlayer.com/contact](https://nexlayer.com/contact) or support@nexlayer.com

## License

Licensed under the [Apache License 2.0](LICENSE); see [NOTICE](NOTICE.md). Source, other agents' manifests and maintainer tooling: [Nexlayer/nexlayer-plugin](https://github.com/Nexlayer/nexlayer-plugin). Security reports go to support@nexlayer.com.
