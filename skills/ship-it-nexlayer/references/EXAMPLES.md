# Examples

Six complete `nexlayer.yaml` files. Each passes `nexlayer_validate_yaml` and follows every rule in the main skill. Start from the closest one and change names, images and ports to match the repo.

- App images come from `nexlayer_remote_build`: copy the `**Image:**` line from `## Build Complete`.
- `${DB_PASSWORD}` is a secret. Keep it as written in the committed file, and fill it in when you deploy (main skill, **Secrets**).
- Public images keep their pinned tags. Never change them to `latest`.

## 1. Website

Use when the whole app is one server: a static site behind nginx, or a single Next.js, Flask or Express app with no database. No `version` needed.

```yaml
application:
  name: portfolio
  pods:
    - name: web
      image: registry.nexlayer.io/user_01example/portfolio:3f2a91c
      path: /
      servicePorts: [8080]          # the port the server in the image listens on
```

## 2. Full stack with Postgres

Use when the app has a separate frontend and API and keeps its data in Postgres. Both services share one URL, so browser code calls `/api/...` with a relative path. Server-side code can use `api.pod:8080`.

```yaml
application:
  name: notes
  version: 2.0                      # needed for resourceType
  pods:
    - name: web
      image: registry.nexlayer.io/user_01example/notes-web:3f2a91c
      path: /                       # browser code calls the API relatively: fetch("/api/notes")
      servicePorts: [3000]
      vars:
        API_URL: http://api.pod:8080   # server-side code only, never a browser bundle
    - name: api
      image: registry.nexlayer.io/user_01example/notes-api:3f2a91c
      path: /api
      servicePorts: [8080]
      vars:
        DATABASE_URL: postgresql://notes:${DB_PASSWORD}@db.pod:5432/notes
        APP_URL: <% URL %>
    - name: db
      image: postgres:16.4
      resourceType: statefulset
      servicePorts: [5432]          # no path: never public
      vars:
        POSTGRES_USER: notes
        POSTGRES_DB: notes
        POSTGRES_PASSWORD: ${DB_PASSWORD}
        PGDATA: /var/lib/postgresql/data/pgdata
      volumes:
        - name: pgdata
          size: 5Gi
          mountPath: /var/lib/postgresql/data
```

## 3. API, Redis queue and background worker

Use when the API hands slow work to a worker. A pod that keeps running needs a `servicePorts` entry even without a path; any unused port works and nothing needs to listen on it. Work that finishes and exits belongs in a `job` or `cronjob` (example 4), which needs no port.

```yaml
application:
  name: thumbnailer
  version: 2.0                      # needed for resourceType and replicas
  pods:
    - name: api
      image: registry.nexlayer.io/user_01example/thumbnailer:3f2a91c
      path: /
      servicePorts: [8000]
      vars:
        REDIS_URL: redis://queue.pod:6379
    - name: worker
      image: registry.nexlayer.io/user_01example/thumbnailer:3f2a91c   # same image as the API
      entrypoint: "python -m app.worker"
      replicas: 2                   # no data of its own, so it can run more than one copy
      servicePorts: [8001]          # required by the validator; nothing needs to listen
      vars:
        REDIS_URL: redis://queue.pod:6379
    - name: queue
      image: redis:7.4-alpine
      resourceType: statefulset
      servicePorts: [6379]
      command: "redis-server --appendonly yes"   # keep queued jobs across restarts
      volumes:
        - name: redis-data
          size: 1Gi
          mountPath: /data
```

## 4. Migration job and scheduled cleanup

Use for work that runs to completion: migrations, seeding, reports, cleanups. `job` runs once; `cronjob` runs on `schedule`. Neither has `servicePorts` or `path`. Never fake a port on a deployment to run one-off work.

```yaml
application:
  name: invoices
  version: 2.0                      # needed for job, cronjob and statefulset
  pods:
    - name: api
      image: registry.nexlayer.io/user_01example/invoices:3f2a91c
      path: /
      servicePorts: [3000]
      vars:
        DATABASE_URL: postgresql://invoices:${DB_PASSWORD}@db.pod:5432/invoices
    - name: migrate
      image: registry.nexlayer.io/user_01example/invoices:3f2a91c
      resourceType: job             # runs once to completion, then stops
      entrypoint: "sh"              # retries while the database starts; migrations must be safe to run twice
      command: '-c "for i in 1 2 3 4 5 6 7 8 9 10; do node migrate.js && exit 0; sleep 6; done; exit 1"' 
      vars:
        DATABASE_URL: postgresql://invoices:${DB_PASSWORD}@db.pod:5432/invoices
    - name: cleanup
      image: registry.nexlayer.io/user_01example/invoices:3f2a91c
      resourceType: cronjob
      schedule: "0 3 * * *"         # 5-field cron; @daily also works
      entrypoint: "node cleanup.js"
      vars:
        DATABASE_URL: postgresql://invoices:${DB_PASSWORD}@db.pod:5432/invoices
    - name: db
      image: postgres:16.4
      resourceType: statefulset
      servicePorts: [5432]
      vars:
        POSTGRES_USER: invoices
        POSTGRES_DB: invoices
        POSTGRES_PASSWORD: ${DB_PASSWORD}
        PGDATA: /var/lib/postgresql/data/pgdata
      volumes:
        - name: pgdata
          size: 5Gi
          mountPath: /var/lib/postgresql/data
```

## 5. AI app with its own model and vector search

Use when the app runs an open model with Ollama and searches its own documents with Qdrant. Ollama needs no `command` or `entrypoint`: the image already serves on port 11434, and `command: ollama serve` would break it. The image ships with no model, so the app pulls one through Ollama's API on start, and the volume keeps it across restarts. A small model runs on CPU. Add `useGPU: true` only if the user's plan includes GPUs: `nexlayer_check_plan` says which plan they're on, and `nexlayer_list_models` says which plans include GPUs.

```yaml
application:
  name: docs-chat
  version: 2.0                      # needed for resourceType
  pods:
    - name: web
      image: registry.nexlayer.io/user_01example/docs-chat:3f2a91c
      path: /
      servicePorts: [3000]
      vars:
        OLLAMA_URL: http://model.pod:11434
        OLLAMA_MODEL: llama3.2:3b   # the app pulls it on start (POST /api/pull); it stays on the volume
        QDRANT_URL: http://vectors.pod:6333
    - name: model
      image: ollama/ollama:0.9.0
      resourceType: statefulset
      servicePorts: [11434]         # no command: the image already runs "ollama serve"
      volumes:
        - name: models
          size: 20Gi
          mountPath: /root/.ollama
    - name: vectors
      image: qdrant/qdrant:v1.13.4
      resourceType: statefulset
      servicePorts: [6333]
      volumes:
        - name: qdrant-data
          size: 5Gi
          mountPath: /qdrant/storage
```

## 6. Custom domain and subdomain

Use when the user owns a domain. Verify it first: `nexlayer_add_domain_to_profile` returns nameservers for the user to set, then `nexlayer_verify_name_servers_configuration` confirms them. `subdomain` gives a pod its own host. That pod is no longer under the main URL, so browser code calls the API at `https://api.example.com` (set when the frontend is built) and the API allows that origin. Inside a subdomain pod, `<% URL %>` is that pod's own host.

```yaml
application:
  name: storefront
  version: 2.0                      # needed for subdomain
  url: example.com                  # bare domain, verified first; no https://
  pods:
    - name: web
      image: registry.nexlayer.io/user_01example/storefront-web:3f2a91c
      path: /
      servicePorts: [3000]
      vars:
        APP_URL: <% URL %>          # https://example.com
    - name: api
      image: registry.nexlayer.io/user_01example/storefront-api:3f2a91c
      subdomain: api                # serves all of https://api.example.com; no path needed
      servicePorts: [8080]
      vars:
        CORS_ORIGIN: https://example.com   # in this pod <% URL %> is https://api.example.com
```
