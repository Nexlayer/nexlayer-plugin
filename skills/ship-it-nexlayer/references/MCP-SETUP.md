# Connect Nexlayer to an agent

The Nexlayer MCP is a remote server: `https://mcp.nexlayer.ai/api/mcp`, streamable HTTP. Nothing runs on the user's machine.

Every step below changes the user's agent settings. Show the user the step for their agent and let them run it. Never run it or edit their settings files yourself.

## One command

```bash
npx @nexlayer/mcp-install
```

It finds the agents on the user's machine and adds Nexlayer to each. The user runs it, then restarts their agent.

## By hand

**Claude Code**

```bash
claude mcp add --transport http nexlayer https://mcp.nexlayer.ai/api/mcp
```

**Cursor**: `~/.cursor/mcp.json` (or `.cursor/mcp.json` in the project). **Windsurf**: `~/.codeium/windsurf/mcp_config.json`. Same entry for both:

```json
{
  "mcpServers": {
    "nexlayer": { "transport": "http", "url": "https://mcp.nexlayer.ai/api/mcp" }
  }
}
```

**VS Code**: command palette → **MCP: Add Server** → **HTTP** → the URL above. Or in the user `mcp.json`:

```json
{
  "servers": {
    "nexlayer": { "type": "http", "url": "https://mcp.nexlayer.ai/api/mcp" }
  }
}
```

**Codex**: in `~/.codex/config.toml`, then sign in with `codex mcp login nexlayer`:

```toml
[mcp_servers.nexlayer]
url = "https://mcp.nexlayer.ai/api/mcp"
```

## Sign-in

The first Nexlayer tool call opens a browser sign-in. The user approves it there. Never ask for a password or token in the chat.

## Check it works

Call `nexlayer_check_credits` or `nexlayer_list_projects`. An answer means it's connected and signed in. `Cannot verify user identity` means the user needs to sign in again: remove the server, add it back, and approve the browser sign-in.

The user can see their apps at https://app.nexlayer.com.

There's no Nexlayer package to install from npm besides the installer above. Never run `npm install -g nexlayer` or `npx nexlayer`.
