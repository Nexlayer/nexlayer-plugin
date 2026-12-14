# Troubleshooting

Find the text you see, read the cause, apply the fix. Every entry starts from a real reply or a real symptom.

After any fix: rebuild if code changed, validate, deploy, then open the URL. A fix isn't done until the URL works.

For anything that needs a look inside the running app (files, internal calls, the database), use the `debug-nexlayer` skill.

## Before the deploy

### `Status: INVALID`

`nexlayer_validate_yaml` found rule breaks. They're listed under `## Errors`; `## Warnings` are advice.
- Fix every error as written, then validate again. Deploy only on `Status: VALID`.
- If a message shows the URL placeholder without spaces, ignore that spelling. The only form that works is `<% URL %>`.
- `VALID` isn't the whole check. The validator also misses: `command`/`entrypoint` written as a list, unknown fields (silently dropped), a database with no volume, and a public service whose first port isn't the one the app listens on. Check those yourself. It also accepts a `latest` tag, which builds reject.

### `Invalid YAML` … `Cannot reference variable ${X} in <pod> vars: unknown`

Nexlayer resolves `${X}` against the `vars` of every pod in the file. No pod defines `X`.
- If `X` is a secret: the `yamlContent` you send must carry the real value in place of `${X}` (Secrets in `SKILL.md`). Keep `${X}` in the committed file.
- If `X` is a plain setting another pod should share: define `X` in one pod's `vars`.
- `${db:5432}`-style references are never resolved. Use `db.pod:5432`.

### `Deployment Failed (HTTP 500)`

Almost always a `command` or `entrypoint` written as a list.

```yaml wrong
- name: api
  image: registry.nexlayer.io/user_01example/shop-api:3f2a91c
  command: ["node", "server.js"]
```

```yaml
- name: api
  image: registry.nexlayer.io/user_01example/shop-api:3f2a91c
  servicePorts: [8080]
  command: "node server.js"
```

If every `command`/`entrypoint` is already a string and the reply has no app error, it's a Nexlayer problem: wait two minutes, retry once with nothing changed. If it fails again, tell the user and send `nexlayer_feedback` with the reply.

### `Deployment Not Allowed`

The user's plan doesn't allow this deploy (for example, too many apps). The reply carries a link to the dashboard.
- Tell the user what the reply says and pass on the link. `nexlayer_check_plan` shows their plan.
- Never delete one of their apps to make room. Deleting loses its data.

### `Cannot verify user identity. Please ensure you are authenticated.`

The MCP session isn't signed in, or the sign-in expired. Ask the user to reconnect the Nexlayer MCP. Don't look for tokens or keys elsewhere.

## The build

### `needs a signed-in session, not an API key`

`nexlayer_remote_build` refuses API-key sessions. If the `nexlayer` command is available, run `nexlayer build <folder>`. Otherwise ask the user to reconnect the MCP with a browser sign-in.

### `## Build Failed`

The reply has **Reason**, **Category** and **Suggestions**. Read all three.
- Fix the Dockerfile or the code, commit, **push**, and build again with a new tag (the new git SHA). Tags are immutable.
- Common reasons:
  - A file the Dockerfile copies isn't in the repo (`COPY dist/`, a local secrets file, a lockfile). Build it inside the Dockerfile, or commit the file.
  - The dependency step needs a lockfile that isn't committed. Commit the lockfile.
  - The wrong folder in a monorepo. Pass `contextPath` and `dockerfile` for that service.
  - Dev dependencies skipped before the build step. See reference `BUILD-AND-PUSH`.
- `## Build In Progress` isn't a failure. Poll with `buildId` about every 30 s.

## After the deploy

### A crash, with error lines quoted in the status reply

`nexlayer_check_deployment_status` quotes the last error lines of a crashing service. Read them, then:

| Error line | Fix |
|---|---|
| `Cannot find module`, `ModuleNotFoundError`, `exec: not found` | The image is missing files or dependencies. Fix the Dockerfile, rebuild |
| `EADDRINUSE`, or the app says it listens on `127.0.0.1` | Listen on `0.0.0.0`, on the first port in `servicePorts` |
| `ECONNREFUSED 127.0.0.1` / `localhost` | Another service is addressed as localhost. Use `<name>.pod:<port>` in `vars` |
| `ENOTFOUND <x>.pod` | No pod is named `<x>`, or the address is used in browser code |
| A missing setting (`DATABASE_URL is not defined`) | Add it to that pod's `vars`, spelled the way the code reads it |

For more output: `nexlayer_get_deployment_logs` with `pods: [{podName: "<pod>", previous: false}]` (both fields are required). It reads the copy running now, so right after a restart the crash may only be in the status answer.

### `Update failed: the new version won't start; the previous version is still serving.`

The new version never came up, so users still see the old one. Read the new version's logs and fix that error. The old version keeps serving while you do.

If the user needs the old state back for sure, deploy the last `nexlayer.yaml` that worked.

### `no_pods` or `pending` for more than a few minutes

Nothing started. Call `nexlayer_get_deployment_events` with `environment`. It shows images that couldn't be pulled, services killed for running out of memory, and volumes that won't attach. Each has its own entry below.

### `No environment found`

The call lacks `environment`, or has the wrong one. Use the `**Environment:**` value from the deploy reply. Lost it? `nexlayer_list_projects` lists each app's environment.

### The URL returns 502 or 504

The request reached Nexlayer but the service didn't answer. In order of likelihood:
- The app crashed or is restarting: status and logs.
- The first port in `servicePorts` isn't the port the app listens on.
- The app listens on `localhost`/`127.0.0.1` instead of `0.0.0.0`.
- One request takes too long (a slow start or a long query).

Test the service from inside with `nexlayer_debug_proxy_http` (`http://<app>-<pod>-service:<port>/`). It answers there but not on the URL: the port. It doesn't answer there either: the app.

### The URL returns 503 "starting"

Normal for up to a minute after a deploy. Wait and open it again. Still 503 after two minutes: check status and logs, the app is probably crashing.

### 404 on a route you expected

- The route isn't covered by any pod's `path`, or two pods claim it. Exactly one pod has `path: /`; others use prefixes like `/api`.
- To tell routing from the app: call the route on the service directly with `nexlayer_debug_proxy_http` (`http://<app>-<pod>-service:<port>/api/items`). If it answers there, the `path` in `nexlayer.yaml` is wrong. If not, the app's own routes are.

### The app is up but a setting is empty

- The values sit under `env:` or `environment:`. Those fields don't exist and are dropped without a warning. Use `vars:`.
- `vars` written as a list of `name`/`value`. It's a map: `KEY: value`.
- The name in `vars` differs from the one the code reads.
- Fields like `resources` or `replicas` with no `version: 2.0` are dropped the same way.

### Browser calls fail (CORS errors, calls to `*.pod`, calls to localhost)

- `NEXT_PUBLIC_*`, `VITE_*` and `REACT_APP_*` are baked in when the image is built. A value set in `vars` never reaches a bundle that's already built.
- All services share one URL, so call the API from browser code with a relative path: `fetch("/api/items")`. That needs no build-time variable at all.
- If the bundle must have a value, set it in the Dockerfile before the build step (`ENV VITE_API_BASE=/api`) and rebuild. Never `.pod` addresses or secrets.
- For the API's CORS setting use `CORS_ORIGIN: <% URL %>`.

### `<% URL %>` shows up literally in the app

- It's spelled wrong. Only `<% URL %>` and `<% DOMAIN %>`, with one space inside each bracket, are replaced.
- It's used twice in one value. Only the first is replaced.
- It's in a build-time browser variable. Those are fixed at build; see above.

### The database is empty after a restart or redeploy

The data lived inside the container. The database needs all of: `version: 2.0`, `resourceType: statefulset`, a volume, `replicas: 1`. For Postgres, mount at `/var/lib/postgresql/data` and set `PGDATA` inside it:

```yaml
- name: db
  image: postgres:16.4
  resourceType: statefulset
  replicas: 1
  servicePorts: [5432]
  vars:
    POSTGRES_PASSWORD: ${DB_PASSWORD}
    PGDATA: /var/lib/postgresql/data/pgdata
  volumes:
    - name: pgdata
      size: 5Gi
      mountPath: /var/lib/postgresql/data
```

Data lost before the volume existed can't be brought back.

### `password authentication failed` after a redeploy

A new database password was generated and sent. The database kept the one it started with.
- Send the original value. Read it from the running database: open a shell on the db pod with `nexlayer_debug_shell_open` and read `POSTGRES_PASSWORD` from its environment.
- If the database was set up with a different value: ask the user, then in that shell set the password to a new value (`psql -U app -c "ALTER USER app PASSWORD '…'"`) and deploy with it.

### Killed for running out of memory

Events report the service was killed for using too much memory, or it restarts under load with no error. Give it more:

```yaml
- name: api
  image: registry.nexlayer.io/user_01example/shop-api:3f2a91c
  path: /api
  servicePorts: [8080]
  resources:
    requests:
      memory: 512Mi
    limits:
      memory: 2Gi
```

`resources` needs `version: 2.0` at the top of the file. Also check the app isn't loading a whole dataset into memory.

### Image can't be pulled

- The reference is mistyped, or the tag doesn't exist. Copy the exact `**Image:**` line from `## Build Complete`.
- A private image from another registry: set `application.registryLogin` and write the image as `<% REGISTRY %>/<path>:<tag>` (reference `LAUNCHFILE-SCHEMA`). The token comes from the user through the CLI vault (`nexlayer vault set REGISTRY_TOKEN`, then `nexlayer ship`); never ask for it in a chat.
- The image only exists for ARM. Every image must be `linux/amd64`.

## Tool replies

### `Full output cached … (ref: ref-…)`

The answer was too long for one reply. Read the rest with `nexlayer_fetch_result` and the `ref`, within 30 minutes. It can search and page through it. In the debug tools, use `nexlayer_debug_fetch_result`.

### `Nexlayer's deployment skills didn't load on the server`

A Nexlayer-side problem. The deploy, validate, schema, status and log tools refuse until it's fixed. Tell the user, and retry in a few minutes.
