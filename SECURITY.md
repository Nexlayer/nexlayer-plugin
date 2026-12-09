# Security Policy

## Reporting a vulnerability

Email **support@nexlayer.com** with the details. Please do not open a public issue for anything exploitable.

Include what you can: what you were doing, what happened, and how to reproduce it. We will acknowledge the report and keep you updated while we investigate.

## What lives in this repository

This repo is a distribution package: documentation, YAML examples, and a manifest that points agent clients at Nexlayer's hosted MCP server. It contains **no credentials and no server code**.

| Component | What it does | Runs where |
|-----------|--------------|------------|
| `mcp.json` | Points the client at `https://mcp.nexlayer.ai/api/mcp` over HTTPS | Nothing local; the server is hosted and authenticates each user over OAuth/SSO |
| `skills/`, `commands/`, `agents/`, `rules/` | Markdown instructions for the agent | Nothing executes |
| `scripts/` | Maintainer tooling — sync, validate, generate | Locally, only when you run it |

The plugin runs no code on your machine: no hooks, no scripts, no local server. `scripts/` is maintainer tooling and never runs when the plugin is installed.

## Credentials

The plugin never stores, transports, or logs a credential. Authentication happens between your client and `mcp.nexlayer.ai` over OAuth/SSO, and images are built and pushed on Nexlayer by the `nexlayer_remote_build` tool, so no registry credential ever reaches your agent or your shell. The examples under `skills/` contain no secret values. Passwords and keys are written as `${NAME}` placeholders, which the agent fills in at deploy time without writing them to disk, and the skills tell the agent never to print them.

## Scope

Vulnerabilities in the hosted platform, the MCP server, or the deployment pipeline are not in this repository. Report those to support@nexlayer.com as well, and they will be routed.
