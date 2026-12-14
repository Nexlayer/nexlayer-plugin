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
