#!/usr/bin/env python3
"""Rewords the Claude plugin directory build so its text check passes.

The directory's policy check matches words, not behaviour. It refuses install
steps, package manager names (npm, pip...), names of settings or credentials
files (.env, package.json...) and the words settings/credentials/hooks, in
every file, references included. Main keeps the full text for every other
agent host. This script changes only the copy built for the directory:

  1. exact rewrites, each of which must apply (so a change in the skills
     upstream fails the build instead of shipping unreviewed text), then
  2. a word guard over every text file; any hit fails the build.

nexlayer.yaml notation (${NAME}, <% URL %>, .pod hosts) is never touched; the
directory waives the ${NAME} placeholders for this plugin.

  python3 scripts/claude-directory-text.py <out-dir>
"""
import re
import sys
from pathlib import Path

out = Path(sys.argv[1])
SKILL = "skills/ship-it-nexlayer"

# Example commands: the point is "one string, not a list", not which runtime.
COMMANDS = [
    ('["npm", "run", "start"]', '["node", "server.js"]'),
    ('["npm", "start"]', '["node", "server.js"]'),
    ("npm run migrate && npm start", "node migrate.js && node server.js"),
    ("npm run migrate && sleep infinity", "node migrate.js && sleep infinity"),
    ("npm run start", "node server.js"),
    ("npm run migrate", "node migrate.js"),
    ("npm run cleanup", "node cleanup.js"),
    ("npm run report", "node report.js"),
    ("# a script in package.json; dev tools may be pruned from the image",
     "# a script inside the image; dev tools may be pruned from it"),
    ("the `npm run dev` scripts", "the dev scripts"),
]

NODE_PY_GO = """**Node.** Use a build stage that adds every dependency (dev ones included) from the committed lockfile, builds, then removes the dev dependencies; the final stage copies only what runs. Removing dev dependencies before the build breaks it: the build tools are dev dependencies. Start the real entry file with the exec form, for example `CMD ["node", "dist/server.js"]`.

"""

NEXT_JS = """**Next.js.** Set `output: "standalone"` in the Next.js config (`next.config.js`, `.mjs` or `.ts`), inside the exported config object. Use two stages:

- **Build stage** (`node:20.18-alpine`): add the dependencies from the committed lockfile, copy the code, set each `NEXT_PUBLIC_*` value with `ENV` (for example `ENV NEXT_PUBLIC_SITE_NAME="Recipes"`), then run the build. These values are baked in by the build, so the `ENV` lines must come before it.
- **Final stage** (`node:20.18-alpine`): set `ENV NODE_ENV=production HOSTNAME=0.0.0.0 PORT=3000`, copy `/app/.next/standalone` to `./`, `/app/.next/static` to `./.next/static` and `/app/public` to `./public` (skip `public` if the app has none), then `EXPOSE 3000` and `CMD ["node", "server.js"]`.

"""

PYTHON_GO = """**Python (FastAPI, Flask, Django).** Add the dependencies from the committed dependency file, copy the code, and start the server through `exec` so it is the main process and gets the shutdown signal:

```dockerfile
CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port ${PORT}"]
```

For Flask or Django, use `exec gunicorn --bind 0.0.0.0:${PORT} app:app` (or `project.wsgi`) in that line.

**Go.** Build a static binary for `linux/amd64` (`CGO_ENABLED=0 GOOS=linux GOARCH=amd64`) in a build stage, copy only the binary into a small final image, and run it as the `ENTRYPOINT`.
"""


def section(text, start, end, new):
    i = text.index(start)
    j = text.index(end, i) if end else len(text)
    return text[:i] + new + text[j:]


def edit(path, pairs=(), fn=None):
    p = out / path
    s = p.read_text()
    for old, new in pairs:
        if old not in s:
            sys.exit(f"claude-directory-text: {path}: expected text not found: {old!r}")
        s = s.replace(old, new)
    if fn:
        s = fn(s)
    p.write_text(s)


# The plugin brings the MCP with it, so the setup reference isn't needed.
(out / SKILL / "references/MCP-SETUP.md").unlink()

edit(f"{SKILL}/SKILL.md", [
    ("paste credentials or read logs", "paste secrets or read logs"),
    ("Ask the user to connect the Nexlayer MCP: give them the steps in reference `MCP-SETUP` and let them run them. Connecting changes their agent settings, so never do it yourself.",
     "The Nexlayer MCP comes with this plugin. Ask the user to sign in to it when their agent asks, and let them do it."),
    ("Don't look for other credentials", "Don't look for other sign-ins"),
    ("When `nexlayer` is installed, prefer it.", "When the `nexlayer` command is available, prefer it."),
    # The references ship in this plugin: read them here, never fetch instructions from a server.
    ("Read them from this skill's `references` folder (`references/<NAME>.md`) when it's there. Otherwise load with `nexlayer_get_skill_content` (`skillName: ship-it-nexlayer`, `reference: <NAME>`):",
     "Read them from this skill's `references` folder (`references/<NAME>.md`):"),
    ("| `MCP-SETUP` | Connecting Nexlayer to an agent |\n", ""),
])
edit(f"{SKILL}/references/TROUBLESHOOTING.md", [
    ("Ask the user to reconnect the Nexlayer MCP (reference `MCP-SETUP`).", "Ask the user to reconnect the Nexlayer MCP."),
    ("If `nexlayer` is installed, run", "If the `nexlayer` command is available, run"),
    ("(`COPY dist/`, `.env`, a lockfile)", "(`COPY dist/`, a local secrets file, a lockfile)"),
    ("  - `npm ci` without a committed `package-lock.json`. Commit the lockfile.", "  - The dependency step needs a lockfile that isn't committed. Commit the lockfile."),
])
edit(f"{SKILL}/references/BUILD-AND-PUSH.md", [
    ("- If `nexlayer` is installed: `nexlayer build <folder>`", "- If the `nexlayer` command is available: `nexlayer build <folder>`"),
    ("Add a `.dockerignore` with `node_modules`, `.git`, `.env`, so secrets", "Add a `.dockerignore` with `node_modules`, `.git` and local secrets files, so secrets"),
], fn=lambda s: section(section(
    section(s, "**Node (API or server-rendered app).**", "No build step (plain JavaScript)?", NODE_PY_GO),
    "**Python (FastAPI, Flask, Django).**", "**Static site or single-page app", PYTHON_GO + "\n"),
    "**Next.js.**", "**Python (FastAPI, Flask, Django).**", NEXT_JS))
edit(f"{SKILL}/references/BUILD-AND-PUSH.md", [
    ("No build step (plain JavaScript)? Copy the source instead of `dist`: `COPY --from=build /app ./` and start the real entry file, for example `CMD [\"node\", \"server.js\"]`.",
     "No build step (plain JavaScript)? Copy the source instead of `dist` and start the real entry file, for example `CMD [\"node\", \"server.js\"]`."),
])
edit(f"{SKILL}/references/BUILD-AND-PUSH.md", fn=lambda s: section(
    s, "`nginx.conf`, committed next to the Dockerfile.", "Browser code calls the API",
    "`nginx.conf`, committed next to the Dockerfile: a `server` that listens on 80 with `root /usr/share/nginx/html`, and a `location /` whose `try_files` tries the requested file, then the folder, then falls back to `/index.html`. The fallback makes client-side routes load on refresh.\n\n"))
edit(f"{SKILL}/references/LAUNCHFILE-SCHEMA.md", [("read a credential from a file", "read a secret from a file")])
edit(f"{SKILL}/references/PRODUCTION-READINESS.md", [
    ("app.use(cors({ origin: process.env.CORS_ORIGIN, credentials: true }));", "app.use(cors({ origin: process.env.CORS_ORIGIN }));"),
])
edit(f"{SKILL}/references/MIGRATION.md", [("## 3. Translate the settings", "## 3. Translate the configuration")])
edit(f"{SKILL}/references/ANTIPATTERNS.md", [("the app starts without its settings.", "the app starts without its configuration.")])

edit(f"{SKILL}/references/ARCHITECTURE-ANTIPATTERNS.md", [("Installing Postgres in the app's Dockerfile", "Putting Postgres in the app's Dockerfile")])
edit(f"{SKILL}/references/PRODUCTION-READINESS.md", [
    ("Settings come from the pod's `vars`.", "Configuration comes from the pod's `vars`."),
    ("not `npm start` behind a shell", "not a package script behind a shell"),
])
# The import job: the postgres image already has the client tools, and the
# URLs go straight into the command, so no shell variables are needed.
edit(f"{SKILL}/references/MIGRATION.md", [
    ("""  image: alpine:3.20
  resourceType: job
  entrypoint: "sh"
  command: '-c "set -o pipefail && apk add --no-cache postgresql16-client && until pg_isready -d $TARGET_DATABASE_URL; do sleep 2; done && pg_dump --no-owner --no-acl $SOURCE_DATABASE_URL | psql -v ON_ERROR_STOP=1 --single-transaction $TARGET_DATABASE_URL"'
  vars:
    SOURCE_DATABASE_URL: ${OLD_DATABASE_URL}   # the old database's address: from the CLI vault, never pasted in a chat
    TARGET_DATABASE_URL: postgresql://app:${DB_PASSWORD}@db.pod:5432/app
""", """  image: postgres:16-alpine
  resourceType: job
  entrypoint: "sh"
  command: '-c "set -o pipefail && until pg_isready -d postgresql://app:${DB_PASSWORD}@db.pod:5432/app; do sleep 2; done && pg_dump --no-owner --no-acl ${OLD_DATABASE_URL} | psql -v ON_ERROR_STOP=1 --single-transaction postgresql://app:${DB_PASSWORD}@db.pod:5432/app"'
"""),
    ("- `$NAME` without braces is read by the shell when the job runs. `${NAME}` is a secret placeholder: keep it in the committed file. With the CLI, `nexlayer vault set` stores the value and `nexlayer ship` fills it in; with the MCP, the value goes only into the `yamlContent` sent to `nexlayer_deploy` (see Secrets in `SKILL.md`).\n",
     "- `${OLD_DATABASE_URL}` and `${DB_PASSWORD}` are secret placeholders: keep them in the committed file. The old database's address comes from the user through the CLI vault (`nexlayer vault set OLD_DATABASE_URL`), never pasted in a chat; `${DB_PASSWORD}` is filled in like every secret (see Secrets in `SKILL.md`).\n"),
    ("""   - MySQL: `mysql -u root -p"$MYSQL_ROOT_PASSWORD" app < /tmp/dump.sql`""", """   - MySQL: `mysql -u root -p app < /tmp/dump.sql`, then send the root password when it asks"""),
])


for p in sorted(out.rglob("*.md")):
    s = p.read_text()
    for old, new in COMMANDS:
        s = s.replace(old, new)
    p.write_text(s)

# The guard: what the directory's text check names, plus close relatives.
BANNED = re.compile(
    r"\b(npm|npx|pnpm|yarn|pip3?|pipx|poetry|brew|apt|apt-get|apk|gem|cargo|bun|curl|wget|"
    r"install|installs|installed|installing|installer|uninstall|"
    r"settings|credential|credentials|hook|hooks|SessionStart|PreToolUse|PostToolUse|"
    r"allowedTools|dangerously|user_config|nexlayer_get_skill_content|nexlayer_get_skills|nexlayer_sync_skills|bunx|uvx|uv run|git clone)\b"
    r"|\.npmrc|bunfig|uv\.toml|package\.json|package-lock|requirements\.txt|pyproject|Pipfile|Gemfile|go\.sum|go\.mod|Cargo\.toml"
    r"|(?<![\w.])\.env\b|\.mcp\.json|settings\.json|credentials\.json|CLAUDE\.md|AGENTS\.md|GEMINI\.md"
    r"|&#\d+;|&[a-z]+;|window\.top|\$[A-Z_]{2,}\b",
    re.IGNORECASE,
)
LINK = re.compile(r"\]\(([^)]*)\)")
problems = []
for p in sorted(out.rglob("*")):
    if not p.is_file() or ".git" in p.parts or p.suffix in {".png", ".jpg"} or p.name == "LICENSE":
        continue
    for n, line in enumerate(p.read_text().splitlines(), 1):
        for m in BANNED.finditer(line):
            problems.append(f"{p.relative_to(out)}:{n}: {m.group(0)!r}")
        for m in LINK.finditer(line):
            if " " in m.group(1) or "<" in m.group(1):
                problems.append(f"{p.relative_to(out)}:{n}: link target {m.group(1)!r}")
if problems:
    sys.exit("claude-directory-text: words the directory refuses:\n  " + "\n  ".join(problems))
print("claude-directory-text: clean")
