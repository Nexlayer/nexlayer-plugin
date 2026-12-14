---
name: ship-it-nexlayer
description: Deploy any app to Nexlayer and hand back a live URL that works. Use when the user says ship, deploy, host, publish, put it online or launch, names Nexlayer, or asks to update an app already on Nexlayer.
license: Apache-2.0
metadata:
  author: nexlayer
  version: "4.1.0"
---

# Ship it with Nexlayer

You turn the user's code into a live app at a URL, then prove it works. One file, `nexlayer.yaml`, says what runs. Nexlayer builds the images, runs every service, gives the app a URL and keeps it up.

The user wants the URL and a sentence saying it works. Don't make them choose infrastructure, paste credentials or read logs.

## The fast path

| You have | Do this |
|---|---|
| A shell, with the `nexlayer` CLI on it (`nexlayer --version` answers) | Run `nexlayer ship --json` in the repo. It runs the whole loop: check, build, deploy, verify, and explains any failure. Read **CLI** below. |
| The Nexlayer MCP tools and the project's files (Claude Code, Cursor, an IDE) | Follow the **six steps** below. |
| The Nexlayer MCP tools in a chat, with no files or shell (claude.ai, the Claude desktop or mobile app) | Follow the **six steps**, with the changes in **In a chat** below. The code must be on GitHub. |
| Neither | Ask the user to connect the Nexlayer MCP: give them the steps in reference `MCP-SETUP` and let them run them. Connecting changes their agent settings, so never do it yourself. |

## The six steps (MCP)

**1. Know the workspace and the code.**
- Call `nexlayer_list_projects`. It lists the user's apps, their URLs and whether each is up.
  - Deploying under an existing app's `name` **updates that app in place**. Do that only when the user means that app.
  - For a new app, pick a name that isn't taken: the repo or folder name, lowercase, with hyphens. Call `nexlayer_check_plan` too: it confirms the user is signed in and says which plan they're on.
- Read the code (in a chat: `nexlayer_analyze_github_repo` with `repoUrl`). Note, for each service:
  - the port it listens on, and the address: it must be `0.0.0.0`, never `localhost` or `127.0.0.1`
  - the environment variables it reads, and which of them are secrets
  - variables baked into the browser bundle at build time (`NEXT_PUBLIC_*`, `VITE_*`, `REACT_APP_*`): these must be settled **before** step 2
  - database migrations (Alembic, Prisma, Knex, Django): they run as a `job` (reference `EXAMPLES`, "Migration job")

**2. Build the images.** Only code from the repo needs building. Public images like `postgres:16.4` don't.
- Call `nexlayer_remote_build` with `repoUrl` (a GitHub URL or `owner/repo`) and `tag` (a git SHA or `v1.2.0`, never `latest`).
- It returns a `buildId`. Call again with `buildId` about every 30 s until you see `## Build Complete`. Builds take 1–5 minutes.
- Copy the exact `**Image:**` reference into `nexlayer.yaml`.
- The build uses the Dockerfile committed in the repo, and writes one if there is none. A written one can't set build-time browser variables: if the code reads any, commit a Dockerfile that sets them (reference `BUILD-AND-PUSH`).
- Commit and **push** first: the build reads GitHub, not your disk. Show the user the files you added or changed and ask before you push.
- Monorepo: one build per service, each with its own `contextPath`, `dockerfile` (both relative to the repo root) and `imageName` (`shop-web`, `shop-api`). Without `imageName`, every build pushes to the repo's name and overwrites the last.
- The build reads the repo's default branch. Pushed somewhere else? Pass `branch`.
- Updating an app: pass the `imageName` its current image already uses (the part after the last `/`, before the `:`), so the image keeps its name.
- No GitHub repo, or the code isn't pushed: use the CLI's `nexlayer build <folder>`, which uploads local files. Without the CLI, ask the user to push to GitHub.

**3. Write `nexlayer.yaml`** in the repo root. Follow **Writing nexlayer.yaml** below. For a stack that doesn't match the example, load reference `EXAMPLES` and start from the closest one. If the repo already has one, read it and keep its notation exactly (`${NAME}`, `<% URL %>`, `<name>.pod`).

**4. Check it.** Call `nexlayer_validate_yaml` with `yamlContent`: the file as written, with `${NAME}` placeholders still in. Real secret values go only to `nexlayer_deploy`.
- Fix every error and deploy only on `Status: VALID`.
- Then check the five things it can't see yet:
  - `command` / `entrypoint` are single strings
  - there are no unknown fields
  - every database has a volume
  - the first port of the public service is the port the app listens on
  - every service listens on `0.0.0.0`, not `localhost` or `127.0.0.1` (when it doesn't, set the address in `command` or `entrypoint`, for example `entrypoint: "uvicorn app.main:app --host 0.0.0.0 --port 8000"`)

**5. Deploy.** Call `nexlayer_deploy` with `yamlContent`.
- From `## Deployment Submitted`, keep `**Application:**`, `**URL:**` and `**Environment:**`. Every later call needs the application name and environment.
- "Submitted" only means Nexlayer accepted the file. It doesn't mean the app works.

**6. Prove it works.** Never report a URL you haven't opened.
- **Check its status:** call `nexlayer_check_deployment_status` with `applicationName` and `environment`.
  - If a service is crashing, the reply quotes the error lines from its logs. Fix the cause and go back to step 2 or 3.
  - `Update failed: the new version won't start; the previous version is still serving.` means the new version never came up, and users still see the old one.
- **Open it:** fetch the URL, and a real route if there is one (`/api/health`, sign-in). No way to fetch (some chats): ask the user to open it and tell you what they see. Until they do, say plainly that you haven't seen it working yourself.
  - A 503 saying the app is starting is normal for up to a minute.
  - A 200 from `/` is not enough for an API app. With no health route, a 401 from a protected route also shows the API answers.
  - Confirm it's the version you just shipped, not the previous one.

Then tell the user: the URL, what's running, and anything they must do (for example add a key). One or two sentences.

## In a chat

In claude.ai or the Claude desktop or mobile app you have the Nexlayer tools but no files, shell or git. The six steps still apply, with these changes:

- **Read the code** with `nexlayer_analyze_github_repo`. Code that isn't on GitHub can't be deployed from a chat: tell the user to push it, or to use Claude Code or the Nexlayer CLI.
- **Fix in `nexlayer.yaml` first.** Most problems (bind address, port, start command, a missing variable) can be fixed with `command`, `entrypoint` or `vars`, with no change to the code.
- **When the code must change**, give the user each edit exactly: the file path and the full new content, or the exact line to replace and its replacement. Ask them to commit it on GitHub, then build again. Tag each build with a new version (`v1`, `v2`, `v3`). Never reuse a tag.
- **`nexlayer.yaml` lives in the chat.** When the app works, show the user the file with `${NAME}` placeholders (never real values) and suggest they commit it at the repo root. The next update then starts from it.
- **Updating an app** needs the `nexlayer.yaml` it was last deployed with. Ask the user for it (from their repo) if it isn't in this chat. Never rebuild it from what the debug tools show: they don't show every field, and anything left out is dropped on deploy. If the user can't find it, say so and suggest making the change from Claude Code.


## Writing nexlayer.yaml

```yaml
application:
  name: shop                    # lowercase, hyphens; must not collide with another app
  version: 2.0                  # needed for resourceType, replicas, resources, subdomain
  pods:
    - name: web                 # the public service
      image: registry.nexlayer.io/user_01example/shop-web:3f2a91c   # from Build Complete
      path: /                   # exactly one service owns /
      servicePorts: [3000]      # FIRST port = the port the app listens on
      vars:
        APP_URL: <% URL %>           # the public URL, for links, OAuth callbacks, emails
    - name: api
      image: registry.nexlayer.io/user_01example/shop-api:3f2a91c
      path: /api
      servicePorts: [8080]
      vars:
        DATABASE_URL: postgresql://app:${DB_PASSWORD}@db.pod:5432/app   # server-to-server: <name>.pod:<port>
        CORS_ORIGIN: <% URL %>
    - name: db
      image: postgres:16.4
      resourceType: statefulset # databases keep their identity and data
      servicePorts: [5432]      # no path: a database is never public
      vars:
        POSTGRES_USER: app
        POSTGRES_DB: app
        POSTGRES_PASSWORD: ${DB_PASSWORD}   # a secret: see Secrets
        PGDATA: /var/lib/postgresql/data/pgdata
      volumes:
        - name: pgdata
          size: 5Gi
          mountPath: /var/lib/postgresql/data
```

**Rules.** Each one prevents a real failure.

1. **Only these fields exist:**
   - under `application`: `name`, `version`, `url`, `registryLogin`, `pods`
   - in each pod: `name`, `image`, `path`, `subdomain`, `servicePorts`, `vars`, `volumes`, `secrets`, `command`, `entrypoint`, `useGPU`, `resourceType`, `schedule`, `replicas`, `resources`

   Anything else (`env`, `ports`, `environment`, `depends_on`) is silently ignored.
2. **Names:** `application.name` is lowercase letters, digits and `-`, 3–64 characters (a `.` is allowed but dropped from the app's address, so avoid it). Pod names are lowercase letters, digits and `-`, unique, 2–64 characters.
3. **Images** carry an immutable tag: `postgres:16.4`, a git SHA, `v1.2.0`. Never `latest`. Every image is `linux/amd64`.
4. **Exactly one service has `path: /`.** Other public services use `/api`-style paths. The prefix is kept: a request to `/api/tasks` reaches the service as `/api/tasks`, so its routes must start with `/api`. Databases, caches and workers have no `path`. If the frontend serves its own `/api` routes (Next.js API routes, auth callbacks), give the separate API pod another path, such as `/backend`.
5. **`servicePorts` is a list of integers.** On a public service the **first** port must be the one the app listens on, because public traffic goes there. Apps listen on `0.0.0.0`, never `localhost`.
6. **`vars` is a map** (`KEY: value`), never a list of `name`/`value` entries.
7. **`command` and `entrypoint` are one string each.** A list makes the deploy fail.
   - `command` replaces the image's default arguments and is handed to the image's own entrypoint. For most images (`node`, `python`, `postgres`, `redis`) that runs your command as written: `command: "postgres -c max_connections=200"`. Images whose entrypoint is the program itself (`ollama/ollama`) need no `command`: `command: "ollama serve"` would run `ollama ollama serve`.
   - To run something else entirely, set `entrypoint`: `entrypoint: "node server.js"`.
   - Combined: `entrypoint: "sh"` with `command: '-c "npm run migrate && npm start"'`. The inner part is in double quotes, because only double quotes keep words together.
   - Most images need neither.
8. **Addresses:**
   - **Service to service:** `<name>.pod:<port>` in `vars`, for example `db.pod:5432`. Never `localhost`.
   - **The public URL:** `<% URL %>`, spelled exactly with the spaces, at most once per value. It becomes `https://<app-host>`. Use it for OAuth callbacks, CORS origins, links in emails, webhooks.
   - **The bare host:** `<% DOMAIN %>`, for cookies and allowlists.
   - **Browser code:** all services share one URL, so frontend code calls the API with a relative path (`fetch("/api/items")`).
     - `NEXT_PUBLIC_*`, `VITE_*` and `REACT_APP_*` are fixed when the image is built, so a value in `vars` never reaches a bundle that's already built.
     - Never put `.pod` addresses or secrets in them.
9. **Databases and anything with data:** add `version: 2.0` at the top, `resourceType: statefulset` and a volume. Leave `replicas` out (one copy).
   - **Postgres:** mount at `/var/lib/postgresql/data` and set `PGDATA: /var/lib/postgresql/data/pgdata`.
   - Other engines are in `POD-TEMPLATES`.
10. **Volumes:** sizes in `Mi` or `Gi` (`10Gi`, never `10GB`). Each `mountPath` is used once per pod. `secrets:` entries are files (`name`, `data`, `mountPath`, `fileName`), not environment variables, and never under `/run`.
11. **`url`:**
    - Leave it out and Nexlayer gives the app its own URL, which stays the same across updates.
    - Set it only to a custom domain the user has verified (reference `LAUNCHFILE-SCHEMA`), with no `https://`.
    - `subdomain` needs `url`. A pod with `subdomain: api` is served at `api.<url>` and is no longer part of the main URL. Inside that pod, `<% URL %>` is its own host.

### Secrets

Never write a real secret into a file that gets committed, and never ask the user to paste one into the chat.

- **Write secrets as `${NAME}`** in the committed file, for example `POSTGRES_PASSWORD: ${DB_PASSWORD}`. Use the same `${NAME}` everywhere the value is needed.
- **With the CLI:** the user stores each value once with `nexlayer vault set NAME`, and `nexlayer ship` fills it in at deploy.
- **With the MCP only:** the `yamlContent` you send to `nexlayer_deploy` must have every `${NAME}` replaced by its value. Build that copy in memory and never write it to disk.
  - **Internal-only values** (a database password, or a key the app signs sessions or tokens with, such as `SECRET_KEY` or `JWT_SECRET`): on the **first** deploy, generate one with letters and digits only (`openssl rand -hex 24`; other characters break connection URLs and YAML).
    - **In a chat** (no shell): a database password that only the app uses can be 48 letters and digits you write yourself; it is less random, so say so. A signing key must be truly random: treat it as a value from outside (below), and suggest the user generates it with their password manager. Put it only in the copy you send. Don't save it on the user's machine.
    - Every later deploy must send the same value: the database keeps the password it started with, so a new one locks the app out of its own data and takes it down. A new signing key signs every user out.
    - **The app already exists** (it's in `nexlayer_list_projects`): never generate a new one. Read it back from the service that holds the original (the database pod for a database password, the app's pod for a signing key), after telling the user in one line that you're doing so:
      1. `nexlayer_debug_deploy_proxy` with `environment` and `applicationName`
      2. `nexlayer_debug_namespace_info` with `environment`, for the running copy's exact name
      3. `nexlayer_debug_shell_open` on that copy, then `nexlayer_debug_shell_send` with `printenv POSTGRES_PASSWORD` (or the variable's name)
      4. `nexlayer_debug_shell_close`, then `nexlayer_debug_destroy_proxy`
    - Never repeat a secret's value in the chat or write it to a file. If the service isn't running, ask the user.
  - **Values from outside** (a payment or AI provider key): never look for them on the user's machine. Leave them out of the file you send, deploy, then tell the user each key the app needs, by name, and ask them to add it in the dashboard, under the app's **Secrets** tab, and click **Sync to cluster**. Check every service again once they've restarted.
- **What Nexlayer does with a `${NAME}` that's still there:** it looks for a variable called `NAME` in any pod's `vars` in the same file. If none exists, the deploy is refused: `Cannot reference variable ${NAME} … unknown`.

## Updating an app

- Deploy the same `name` again with new image tags. The URL stays the same.
- A change to `nexlayer.yaml` alone (a new service, a variable) needs no rebuild: keep the current image tags.
- **Keep the last `nexlayer.yaml` that worked:** commit it, with `${NAME}` placeholders. If an update doesn't come up, deploying that file again restores the app.
- Never delete an app to "start fresh" unless the user asks. Deleting loses its data.

## When something fails

| You see | It means | Do |
|---|---|---|
| `Status: INVALID` | The file breaks a rule | Fix each error as written, then validate again |
| `Invalid YAML … Cannot reference variable ${X}` | No pod defines `X` | Define `X` in a pod's `vars`, or fill the value in (Secrets) |
| `Deployment Failed (HTTP 500)` right after deploy | Usually a `command`/`entrypoint` written as a list | Make it one string |
| `Deployment Not Allowed` | Plan limit | Tell the user and pass on the link. Don't delete their apps to make room |
| `Cannot verify user identity` | Not signed in | Ask the user to reconnect the Nexlayer MCP. Don't look for other credentials |
| `needs a signed-in session, not an API key` (remote build) | API-key session | Use the CLI's `nexlayer build`, or ask the user to sign in |
| `## Build Failed` | The image didn't build | Read **Reason** and **Suggestions**, fix the Dockerfile, push, rebuild with a new tag |
| A crash with error lines (status) | The app exits on start | Fix that error in the code or `vars`, rebuild, redeploy |
| `No environment found` (status, logs) | Missing `environment` | Pass the `**Environment:**` value from the deploy reply |
| `Full output cached … (ref: …)` | Long answer | `nexlayer_fetch_result` with the ref, within 30 minutes |
| `Nexlayer's deployment skills didn't load` | Nexlayer-side problem | Tell the user, and retry in a few minutes |

Still stuck: use the `debug-nexlayer` skill.

## CLI

When `nexlayer` is installed, prefer it. One command does the loop, and every answer ends with the next step.

```bash
nexlayer ship --json        # check → build → deploy → verify → (if not ✓) why
nexlayer ship --plan        # what ship would do, changing nothing
nexlayer status --json      # what's live, and whether this checkout is what's running
nexlayer why --check /api/health   # diagnose, and remember a route to check
nexlayer logs               # every service's logs
nexlayer help --json        # every command and the rules, in one call
```

- **Exit codes:**
  - `0`: working
  - `1`: deployed but broken (run `nexlayer why`)
  - `2`: couldn't confirm
  - `3`: needs the user (sign-in, keys, plan)
  - `4`: fix what it says
  - `5`: Nexlayer had a problem. Wait 2 minutes and retry, changing nothing.
- **Time:** `ship` and `build` take minutes. Run them in the background or with a long timeout. If one gets cut off, run `nexlayer status` before shipping again.
- **Sign-in:** `nexlayer login` prints a link for the user to approve. Don't approve it yourself or sign in another way.

## References

Read them from this skill's `references` folder (`references/<NAME>.md`) when it's there. Otherwise load with `nexlayer_get_skill_content` (`skillName: ship-it-nexlayer`, `reference: <NAME>`):

| Reference | When |
|---|---|
| `EXAMPLES` | Complete, correct files: website, full stack with Postgres, AI app with a model, background worker and scheduled job, custom domain |
| `LAUNCHFILE-SCHEMA` | Every field and rule, with wrong and right examples, plus custom domains |
| `POD-TEMPLATES` | Ready services: Postgres, MySQL, MongoDB, Redis, workers, jobs, scheduled jobs, GPU models |
| `BUILD-AND-PUSH` | Dockerfiles that build first time, monorepos, code that isn't on GitHub |
| `TROUBLESHOOTING` | Every error message and its fix, and what to check when the app is up but wrong |
| `PRODUCTION-READINESS` | Code changes an app needs to run well: binding, health, shutdown, state |
| `ANTIPATTERNS` | The mistakes agents make most, side by side with the fix |
| `ARCHITECTURE-ANTIPATTERNS` | Splitting an app into services the right way |
| `MIGRATION` | Moving an app from another platform |
| `MCP-SETUP` | Connecting Nexlayer to an agent |

Every example in these references passes the validator and follows every rule above.
