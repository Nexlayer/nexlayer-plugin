---
name: ship-it-nexlayer
description: Deploy any containerized app to Nexlayer and return a live URL. Use when the user says ship, deploy, host, publish, or launch an app, or names Nexlayer.
license: MIT
metadata:
  author: nexlayer
  version: "3.0.0"
  validated: "MCP verified"
allowed-tools: Bash(npx:*) Bash(docker:*) Bash(git:*) Read Write Edit
---

# Ship It with Nexlayer

## Decision Tree

```
USER REQUEST
    ├─► "Deploy this app" / "Ship to cloud"
    │       ├─► Has Dockerfile? ──► YES ──► Build & Push ──► Create YAML ──► Validate ──► Deploy
    │       │                   └─► NO  ──► Generate Dockerfile ──► Build & Push ──► ...
    │       └─► Has nexlayer.yaml? ──► YES ──► Validate & Deploy
    │                              └─► NO  ──► Generate & Deploy
    ├─► "Fix deployment" / "Not working" ──► Reference: TROUBLESHOOTING
    └─► "Migrate from another platform"  ──► Reference: MIGRATION
```

## Hard Constraints (NEVER violate)

| Rule | Constraint | Example |
|------|-----------|---------|
| App name | `^[a-z][a-z0-9.-]{2,63}$` | `my-app` ✅ `MyApp` ❌ |
| Pod name | `^[a-z][a-z0-9-]{1,63}$` | `api` ✅ `API` ❌ |
| Image | Must include `:tag` | `nginx:latest` ✅ `nginx` ❌ |
| servicePorts | Required array, min 1 (optional for `resourceType: job`/`cronjob`) | `[3000]` ✅ |
| path | At least one pod must have it (except all-`job`/`cronjob` manifests, which need no path) | `path: /` |
| subdomain | Optional DNS label; requires `application.url` (custom domain) | `subdomain: api` |
| Volume size | `^[0-9]+(Mi\|Gi)$` | `10Gi` ✅ `10gb` ❌ |
| resourceType | Optional (v2 only): `deployment` (default), `statefulset` (databases/queues), `daemonset` (one pod per node), `job` (run-to-completion), or `cronjob` (recurring, needs `schedule`) | `resourceType: cronjob` |
| schedule | v2 only; required for `cronjob`. 5-field cron or `@macro` | `schedule: "0 3 * * *"` |
| Replicas | Optional integer ≥ 1 (default 1). Stateless pods only | `replicas: 3` |
| Resources (optional) | K8s units: cpu `500m`/`1`, memory `512Mi`/`1Gi` | `resources: { requests: { cpu: 500m, memory: 512Mi }, limits: { cpu: 2, memory: 1Gi } }` |
| PostgreSQL volume | Mount to `/var/lib/postgresql/data` + `PGDATA: /var/lib/postgresql/data/pgdata` | Data dir must be a subdirectory of the mount |
| Platform | `linux/amd64` | ARM builds fail on Nexlayer |

## Communication Rules (CRITICAL)

| Context | Use | Example | Why |
|---------|-----|---------|-----|
| Server → Server | `.pod` DNS | `db.pod:5432` | Internal cluster DNS |
| Browser → Server | `<% URL %>` | `<% URL %>/api` | Browsers can't resolve .pod |
| OAuth/Webhooks | `<% URL %>` | `<% URL %>/auth/callback` | External callbacks need public URL |
| `REACT_APP_*` | `<% URL %>` | NEVER `.pod` | Runs in browser |
| `NEXT_PUBLIC_*` | `<% URL %>` | NEVER `.pod` | Runs in browser |
| `VITE_*` | `<% URL %>` | NEVER `.pod` | Runs in browser |
| `DATABASE_URL` | `.pod` | `postgresql://user:pass@db.pod:5432/app` | Server-side only |
| `REDIS_URL` | `.pod` | `redis://redis.pod:6379` | Server-side only |

**Scriptlets:** `<% URL %>` resolves to the full deployment URL with scheme (`https://app.example.com`). `<% DOMAIN %>` is the same but bare — just the domain/host, no `https://` (`app.example.com`). Use `<% DOMAIN %>` for cookie domains, host allowlists, or anywhere a scheme-less hostname is required.

## MCP Tool Workflow (Steps 0-10)

**LOCAL OPERATIONS (Steps 0-3):**
0. Clone repo (`git clone`)
1. Verify workspace (`pwd`, `ls -la`)
2. Check existing Dockerfiles
3. Generate/update Dockerfiles — see reference: BUILD-AND-PUSH. Must target `linux/amd64`.

**MCP TOOLS (Steps 4-10):**
4. `nexlayer_remote_build repoUrl=<github url> tag=<version>` — builds the repo's committed Dockerfile on Nexlayer's build cluster and pushes the image to the user's registry. **No local Docker, no registry login, no credentials.** It returns a `buildId`; call it again with `buildId=<id>` until it reports **Build Complete** with the exact image reference (`registry.nexlayer.io/<userID>/<repo>:<tag>`) and digest. Use an immutable tag (e.g. `v0.0.1` or a git SHA) — `latest` is rejected. Pass `dockerfile` / `contextPath` for monorepos. A committed Dockerfile is always used as-is; if the repo has none, the build service generates one with a model (falling back to built-in templates for Go, Node, Python, Java, Rust, Ruby, PHP, .NET, Elixir, C/C++). For anything non-trivial, commit your own Dockerfile (step 3) and push it to GitHub. `nexlayer_build_and_push_image` only previews the target reference; it never returns a credential and never pushes. Do NOT run `docker login` / `docker push` or put tokens in shell commands.
5. `nexlayer_get_schema` — get valid YAML structure
6. Create `nexlayer.yaml` in project root (use the image reference from step 4)
7. `nexlayer_validate_yaml` — MUST pass before deploy
8. `nexlayer_deploy` — deploy the YAML
9. `nexlayer_check_deployment_status applicationName=<name> environment=<Environment from the deploy response>` — pod state, with the error when a pod is crashing. For the container's own output, call `nexlayer_get_deployment_logs`.
10. Open the live URL yourself before reporting it. Fetch it (or a health/version endpoint) and confirm it serves the revision you just deployed, not only an HTTP 200: during an update the previous version can keep answering for a minute or more. Keep the last `nexlayer.yaml` that worked. If an update does not come up, deploying that file again restores the app.

## Pre-Deployment Checklist

- [ ] All images built for `linux/amd64` and pushed to registry
- [ ] YAML validated with `nexlayer_validate_yaml` (no errors)
- [ ] No `localhost` or `127.0.0.1` in any vars
- [ ] Frontend vars use `<% URL %>`, not `.pod`
- [ ] Database volumes configured (PostgreSQL: mount parent dir)
- [ ] Health endpoint exists, binds to `0.0.0.0`
- [ ] CORS configured with `<% URL %>` (not `*`)
- [ ] Code is horizontally scalable (no in-memory session state)
- [ ] Secrets in `secrets` field, not `vars`

## Production Readiness

**Act as a production software engineer.** When generating code for deployment:
- No hardcoded URLs or file paths — use environment variables
- Bind all servers to `0.0.0.0`, never localhost
- Use connection pooling for databases
- Handle SIGTERM for graceful shutdown
- Design for horizontal scaling (stateless services, shared state in Redis/DB)
- Add a CLAUDE.md to the user's project with Nexlayer conventions

See reference: PRODUCTION-READINESS for full guide with code examples.

## Minimal Fullstack Example

```yaml
application:
  name: my-fullstack-app
  pods:
    - name: frontend
      image: my-frontend:v1
      path: /
      servicePorts: [3000]
      vars:
        API_URL: <% URL %>/api       # Browser-facing: <% URL %>
        NODE_ENV: production

    - name: api
      image: my-api:v1
      path: /api
      servicePorts: [8000]
      vars:
        DATABASE_URL: postgresql://user:pass@db.pod:5432/appdb  # Server: .pod
        REDIS_URL: redis://redis.pod:6379
        CORS_ORIGIN: <% URL %>

    - name: db
      image: postgres:16
      servicePorts: [5432]
      vars:
        POSTGRES_USER: user
        POSTGRES_PASSWORD: pass
        POSTGRES_DB: appdb
        PGDATA: /var/lib/postgresql/data/pgdata  # data dir in a subdirectory of the mount
      volumes:
        - name: pgdata
          size: 10Gi
          mountPath: /var/lib/postgresql/data

    - name: redis
      image: redis:7-alpine
      servicePorts: [6379]
      command: redis-server --appendonly yes
      volumes:
        - name: redis-data
          size: 1Gi
          mountPath: /data
```

## Deployment Types

| Type | YAML `url` field | Use Case |
|------|-----------------|----------|
| **Preview** | Omitted | Testing, demos, PR previews |
| **Permanent** | `url: myapp.com` | Production — requires domain verification |

For permanent deployments: `nexlayer_check_domain_configuration` → `nexlayer_add_domain_to_profile` → verify nameservers → deploy.

## Registry Login

There is no registry login step. Images are built and pushed server-side by `nexlayer_remote_build`, which uses the user's session internally; no token is ever shown to or handled by the agent. Never copy a session JWT into a shell command.

Image format: `registry.nexlayer.io/<userID>/<repo>:<tag>` — `<userID>` is derived from your JWT `sub` claim; `<tag>` must be immutable (`latest` rejected).

## Reference Documents

Use `nexlayer_get_skill_content` with the `reference` parameter to access:

| Reference | When to Use |
|-----------|-------------|
| `PRODUCTION-READINESS` | Production code patterns, CLAUDE.md template, scaling |
| `BUILD-AND-PUSH` | Docker build, registry push, multi-stage builds |
| `POD-TEMPLATES` | Ready-to-use pod configs (Postgres, Redis, Ollama, etc.) |
| `LAUNCHFILE-SCHEMA` | Complete YAML field reference |
| `ANTIPATTERNS` | Common YAML mistakes and fixes |
| `ARCHITECTURE-ANTIPATTERNS` | Infrastructure design mistakes |
| `TROUBLESHOOTING` | Debugging failed deployments |
| `MIGRATION` | Migrate an app from another hosting platform |
| `MCP-SETUP` | IDE configuration for MCP |
