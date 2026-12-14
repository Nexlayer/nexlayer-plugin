# nexlayer.yaml field reference

Every field that exists, and only those. Anything else (`env`, `ports`, `environment`, `depends_on`, `healthcheck`) is silently ignored: no error, it just doesn't apply. For each field: the rule, a right example, the usual wrong form, and what goes wrong.

`nexlayer_validate_yaml` checks most of this. It can't yet see list-form `command`/`entrypoint`, unknown fields, a database with no volume, or a wrong first port. Check those yourself.

## The shape

```text
application:
  name            string, required
  version         2.0 — needed for resourceType, replicas, resources, subdomain, schedule
  url             bare custom domain, optional
  registryLogin   {registry, username, personalAccessToken}, optional
  pods:           list, required
    - name          string, required
      image         string with an immutable tag, required
      path          public route, optional (exactly one pod has /)
      subdomain     v2, needs url
      servicePorts  list of integers (not needed for job/cronjob)
      vars          map KEY: value
      volumes       [{name, size, mountPath}]
      secrets       [{name, data, mountPath, fileName}]
      command       one string
      entrypoint    one string
      useGPU        boolean
      resourceType  v2: deployment | statefulset | job | cronjob | daemonset
      schedule      v2, cronjob only
      replicas      v2, integer
      resources     v2: {requests, limits} × {cpu, memory}
```

## application

### name

Starts with a lowercase letter; then lowercase letters, digits, `-` or `.`; 3–64 characters.

Deploying under an existing app's name **updates that app in place** and replaces what it runs. The URL stays. For a new app, call `nexlayer_list_projects` first and pick a free name, usually the repo or folder name.

```yaml wrong
name: My_App      # uppercase and underscore: rejected
name: shop        # fine as a name, but if "shop" is another app of the user's, this deploy replaces it
```

### version

`version: 2.0` turns on `resourceType`, `replicas`, `resources`, `subdomain` and `schedule`. Without it those fields are **silently stripped**: the validator only warns, and the deploy succeeds without them. A database then runs as a plain service and can lose its data. Any app with a database needs `version: 2.0`.

### url

Leave it out and Nexlayer gives the app its own URL, which stays the same across updates. That URL is in the deploy reply.

Set `url` only to a custom domain the user owns **and has verified**. Write it as a bare host:

```yaml wrong
url: https://shop.example.com/   # no scheme, no slash
```

Right: `url: shop.example.com`, after the domain is verified (steps below).

**Custom domain setup.** Domains are delegated by nameservers, not by a CNAME record. Nexlayer takes the root domain (`example.com`) even when the user only wants one subdomain (`blog.example.com`): the whole domain moves. HTTPS is set up automatically.

1. `nexlayer_check_domain_configuration` with `rootDomain` (`example.com`, no subdomain).
2. `nexlayer_add_domain_to_profile` with `rootDomain`. It returns the nameservers. Switching nameservers moves the whole domain, email (MX) and other subdomains included: warn the user and have them check their existing DNS records first.
3. The user sets those nameservers at their domain registrar. You can't do this step. Tell them exactly what to enter.
4. `nexlayer_verify_name_servers_configuration` with `rootDomain`. Changes can take hours to spread. If it isn't verified yet, tell the user, and check again when they come back. Don't wait in a loop.
5. Add `url: shop.example.com` and deploy. `<% URL %>` now becomes `https://shop.example.com`.

### registryLogin

Only for private images from a registry other than Nexlayer's. Images from `nexlayer_remote_build` (`registry.nexlayer.io/...`) and public images need no login. Write the private image as `<% REGISTRY %>/<path>:<tag>`: Nexlayer uses the login only for images written that way, copies the image into its own registry, and runs the copy.

```yaml
application:
  name: acme-portal
  registryLogin:
    registry: ghcr.io
    username: acme
    personalAccessToken: ${REGISTRY_TOKEN}
  pods:
    - name: web
      image: <% REGISTRY %>/acme/portal:v1.4.2
      path: /
      servicePorts: [3000]
```

- `registry` is the registry's host. The path after `<% REGISTRY %>/` is the image's path on that registry.
- The token is a secret. Use a read-only (pull) token. Keep `${REGISTRY_TOKEN}` in the committed file. The token comes from the user: they store it with the Nexlayer CLI (`nexlayer vault set REGISTRY_TOKEN`) and `nexlayer ship` fills it in. With the MCP only there is no safe way to pass it: don't ask for it in the chat; tell the user it needs the CLI.

```yaml wrong
    personalAccessToken: ghp_8f2kQ...   # a real token in a committed file
```

## Pod fields

### name

Starts with a lowercase letter; then lowercase letters, digits or `-`; 2–64 characters; unique in the app. Other services reach it at `<name>.pod:<port>`.

### image

An immutable tag: the exact `**Image:**` from `## Build Complete` for the user's code (`registry.nexlayer.io/user_01example/shop-web:3f2a91c`), a pinned version for public images (`postgres:16.4`, `redis:7.4-alpine`). Images are `linux/amd64` only.

```yaml wrong
image: registry.nexlayer.io/user_01example/shop-web:latest   # builds reject latest; the validator doesn't
image: postgres                                               # no tag: rejected
```

### path

The public route. Exactly one pod has `path: /`. Other public services use a prefix (`/api`). The prefix is not removed: `/api/tasks` reaches the service as `/api/tasks`, so its routes must include `/api` (for example Express `app.use("/api", router)`, FastAPI `APIRouter(prefix="/api")`). Databases, caches, workers, jobs and cronjobs have no `path`: without one, a pod is reachable only from other pods.

```yaml wrong
    - name: db
      image: postgres:16.4
      path: /db        # exposes the database publicly
```

### subdomain (v2)

Serves the pod at `<subdomain>.<url>`. Needs `version: 2.0` and `application.url`. Without `url` the validator rejects it; without `version: 2.0` it is ignored.

```yaml
subdomain: docs     # docs.shop.example.com, with url: shop.example.com
```

### servicePorts

A list of integers: the ports the service listens on.

- On a pod with a `path`, the **first** port is the one Nexlayer sends public traffic to. It must be the port the app actually listens on.
- The app must listen on `0.0.0.0`. An app bound to `localhost` or `127.0.0.1` can't be reached, even on the right port.
- Not needed for `job` and `cronjob` pods.

```yaml wrong
      servicePorts: [9090, 3000]   # app listens on 3000, metrics on 9090: traffic goes to 9090
      servicePorts: ["3000"]       # strings, not integers
```

Right: `servicePorts: [3000, 9090]`.

### vars

A map, `KEY: value`. Never a list.

```yaml wrong
      vars:
        - name: NODE_ENV
          value: production
```

Inside values, four forms are special:

| Write | Becomes | Use for |
|---|---|---|
| `<name>.pod:<port>` | the address of another pod | server-to-server: `postgresql://app:${DB_PASSWORD}@db.pod:5432/app` |
| `<% URL %>` | `https://<app-host>` | OAuth callbacks, CORS origins, links in emails, webhooks |
| `<% DOMAIN %>` | `<app-host>` | cookie domains, host allowlists |
| `${NAME}` | the value of `NAME` | secrets and shared values |

- `<% URL %>` is spelled exactly, with a space on each side. Only the first one in a value is replaced. `<%URL%>` is never replaced and the app gets the literal text.
- `<% DOMAIN %>` is only used in a value that has no `<% URL %>`.
- `.pod` works only in `vars`. Never `localhost` (the validator rejects it).
- `${NAME}` is looked up in the `vars` of **every pod in the file**. If no pod defines `NAME`, the deploy is refused: `Cannot reference variable ${NAME} in <pod> vars: unknown`. It is not a secret store. Keep `${NAME}` in the committed file; with the CLI, `nexlayer vault set NAME` supplies it; with the MCP only, fill the real value into the `yamlContent` you send and never write that copy to disk.
- `${db:5432}`-style references are never resolved. Write `db.pod:5432`.

**Browser variables.** `NEXT_PUBLIC_*`, `VITE_*` and `REACT_APP_*` are baked in when the image is built. A value in `vars` never reaches a built bundle. All services share one URL, so browser code calls the API with a relative path (`fetch("/api/items")`). Never put `.pod` addresses or secrets in those variables.

```yaml wrong
      vars:
        NEXT_PUBLIC_API_URL: http://api.pod:8080   # the browser can't resolve .pod
        VITE_STRIPE_SECRET: ${STRIPE_SECRET_KEY}    # shipped to every visitor
```

### volumes

Storage that survives restarts and updates: `name`, `size` (`Mi` or `Gi` only), `mountPath` (absolute, used once per pod). Anything that keeps data on disk needs a volume, `resourceType: statefulset` and `version: 2.0`.

**Postgres:** mount at `/var/lib/postgresql/data` and set `PGDATA: /var/lib/postgresql/data/pgdata`, so the data lives in a subdirectory of the volume.

```yaml
- name: db
  image: postgres:16.4
  resourceType: statefulset
  replicas: 1
  servicePorts: [5432]
  vars:
    POSTGRES_USER: app
    POSTGRES_DB: app
    POSTGRES_PASSWORD: ${DB_PASSWORD}
    PGDATA: /var/lib/postgresql/data/pgdata
  volumes:
    - name: pgdata
      size: 5Gi
      mountPath: /var/lib/postgresql/data
```

```yaml wrong
      volumes:
        - name: pgdata
          size: 5GB                       # GB isn't a unit here: use 5Gi
          mountPath: /var/lib/postgresql  # wrong directory for Postgres
```

Other engines' mount paths are in reference `POD-TEMPLATES`.

### secrets

Files mounted into the container, for apps that read a secret from a file. Not environment variables: for those, use `${NAME}` in `vars`. Each entry needs `name`, `data`, `mountPath`, `fileName`. The app reads `<mountPath>/<fileName>`. `mountPath` is never `/run` or under it, and never a volume's directory.

```yaml
      secrets:
        - name: service-account
          data: ${SERVICE_ACCOUNT_JSON}     # from the CLI vault at deploy, never committed or pasted in a chat
          mountPath: /var/secrets
          fileName: service-account.json
```

- Nexlayer doesn't fill `${NAME}` in `secrets` from other pods. A secret file comes from outside (a service account, a key file), so the user stores it with the CLI (`nexlayer vault set NAME`) and `nexlayer ship` fills it in. With the MCP only, don't ask for it in a chat: tell the user it needs the CLI.
- A multi-line value (JSON, a PEM key) must be a YAML block (`data: |` then the indented text), or the file breaks.
- A value made only of letters, digits, `+`, `/` and `=` whose length divides by 4 is treated as base64 and decoded. Base64-encode such a value yourself so it decodes to the right text.

### command and entrypoint

One string each. A list fails the deploy with `Deployment Failed (HTTP 500)`, and the validator doesn't catch it.

- `command` is passed as arguments to the image's ENTRYPOINT and replaces the image's default arguments. It runs as a full command on images with no ENTRYPOINT (`node`, `python`) and on images whose entrypoint script runs its arguments (`postgres -c max_connections=200`).
- `entrypoint` replaces the image's ENTRYPOINT. For a shell line: `entrypoint: "sh"` and `command: '-c "node migrate.js && node server.js"'`. Only double quotes keep words together; single quotes are passed through literally and break the shell line.
- Most images need neither. Images whose ENTRYPOINT is the program itself need no `command`: on `ollama/ollama`, `command: ollama serve` runs `ollama ollama serve` and fails.

```yaml wrong
      command: ["node", "server.js"]   # list: HTTP 500
      command: ollama serve       # on ollama/ollama: becomes "ollama ollama serve"
```

### resourceType (v2)

| Value | For | Notes |
|---|---|---|
| `deployment` (default) | web apps, APIs, stateless workers | copies are interchangeable and may be replaced at any time |
| `statefulset` | databases, queues, anything with a volume | keeps its identity and volume; leave `replicas` out |
| `job` | migrations, seeding, one-off tasks | runs once to completion; no `servicePorts`, no `path` |
| `cronjob` | scheduled work | needs `schedule`; no `servicePorts`, no `path` |
| `daemonset` | not needed for apps | don't use it unless the user asks |

Use `job`/`cronjob` for work that ends. Don't give a worker a fake port so it can run as a deployment.

### schedule (v2)

Required for `cronjob`, ignored otherwise. A 5-field cron expression (`"0 3 * * *"` is 03:00 daily) or a macro (`@hourly`, `@daily`, `@weekly`, `@monthly`). Quote it.

```yaml
application:
  name: shop-jobs
  version: 2.0
  pods:
    - name: migrate
      image: registry.nexlayer.io/user_01example/shop-api:3f2a91c
      resourceType: job
      entrypoint: "node migrate.js"
    - name: nightly-report
      image: registry.nexlayer.io/user_01example/shop-api:3f2a91c
      resourceType: cronjob
      schedule: "0 3 * * *"
      entrypoint: "node report.js"
```

### replicas (v2)

How many copies run; default 1. Traffic is spread across them. Use more than 1 only for stateless services (no sessions in memory, no files on local disk). Databases and queues stay at 1.

### resources (v2)

CPU and memory. Units: cpu `500m` (half a core), `1`, `2`; memory `512Mi`, `1Gi`. `requests` is guaranteed; `limits` is the cap. Above the CPU limit the service slows down; above the memory limit it runs out of memory and restarts. Keep each limit at or above its request. Omit the field to use Nexlayer's defaults.

```yaml
      resources:
        requests: { cpu: "500m", memory: "512Mi" }
        limits: { cpu: "1", memory: "1Gi" }
```

```yaml wrong
      resources:
        limits: { memory: "1GB" }   # use 1Gi
```

### useGPU

Asks for a GPU for the pod. Use it only if the user's plan includes GPUs: `nexlayer_check_plan` says which plan they're on, and `nexlayer_list_models` says which plans include GPUs. Otherwise leave it out.

Complete files for common stacks: reference `EXAMPLES`.
