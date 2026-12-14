# Pod templates

Ready-to-paste entries for the `pods:` list of `nexlayer.yaml`. Each one is a single `- name:` item.

- **Every template assumes `version: 2.0`** under `application`. Without it, `resourceType`, `replicas` and `schedule` are silently dropped.
- Rename the pod if you like, then use the new name in every `<name>.pod` address.
- `${NAME}` values are secrets. Keep them as written in the committed file and fill them in when you deploy (main skill, **Secrets**). Use the same `${NAME}` in the datastore and in every pod that connects to it.
- Datastores: `resourceType: statefulset`, a volume, one copy (leave out `replicas`), no `path`. They are never public.
- Public images are pinned. Never change a tag to `latest`.

For whole files, see reference `EXAMPLES`.

## Datastores

### Postgres 16

```yaml
- name: db
  image: postgres:16.4
  resourceType: statefulset
  servicePorts: [5432]
  vars:
    POSTGRES_USER: app
    POSTGRES_DB: app
    POSTGRES_PASSWORD: ${DB_PASSWORD}
    PGDATA: /var/lib/postgresql/data/pgdata   # a subfolder of the volume
  volumes:
    - name: pgdata
      size: 5Gi
      mountPath: /var/lib/postgresql/data
```

Connect from another pod with: `DATABASE_URL: postgresql://app:${DB_PASSWORD}@db.pod:5432/app`

Server flags go in `command`, because the image's entrypoint runs them: `command: "postgres -c max_connections=200"`.

### MySQL 8.4

```yaml
- name: mysql
  image: mysql:8.4.3
  resourceType: statefulset
  servicePorts: [3306]
  command: "mysqld --datadir=/var/lib/mysql/data"   # a subfolder: MySQL won't set up in a folder that isn't empty
  vars:
    MYSQL_DATABASE: app
    MYSQL_USER: app
    MYSQL_PASSWORD: ${MYSQL_PASSWORD}
    MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD}
  volumes:
    - name: mysql-data
      size: 5Gi
      mountPath: /var/lib/mysql
```

Connect from another pod with: `DATABASE_URL: mysql://app:${MYSQL_PASSWORD}@mysql.pod:3306/app`

### MongoDB 7

```yaml
- name: mongo
  image: mongo:7.0.14
  resourceType: statefulset
  servicePorts: [27017]
  vars:
    MONGO_INITDB_ROOT_USERNAME: app
    MONGO_INITDB_ROOT_PASSWORD: ${MONGO_PASSWORD}
  volumes:
    - name: mongo-data
      size: 5Gi
      mountPath: /data/db
```

Connect from another pod with: `MONGODB_URI: mongodb://app:${MONGO_PASSWORD}@mongo.pod:27017/app?authSource=admin`

The user is created in the `admin` database, so keep `authSource=admin`.

### Redis 7.4

```yaml
- name: redis
  image: redis:7.4-alpine
  resourceType: statefulset
  servicePorts: [6379]
  command: "redis-server --appendonly yes"   # write data to the volume so it survives a restart
  volumes:
    - name: redis-data
      size: 1Gi
      mountPath: /data
```

Connect from another pod with: `REDIS_URL: redis://redis.pod:6379`

`command` works here because the image's entrypoint runs it.

### Qdrant (vector database)

```yaml
- name: qdrant
  image: qdrant/qdrant:v1.13.4
  resourceType: statefulset
  servicePorts: [6333, 6334]   # 6333 HTTP, 6334 gRPC
  volumes:
    - name: qdrant-data
      size: 5Gi
      mountPath: /qdrant/storage
```

Connect from another pod with: `QDRANT_URL: http://qdrant.pod:6333` (gRPC clients: `qdrant.pod:6334`)

## Models

### Ollama

```yaml
- name: ollama
  image: ollama/ollama:0.9.0
  resourceType: statefulset
  servicePorts: [11434]
  volumes:
    - name: models
      size: 20Gi
      mountPath: /root/.ollama   # downloaded models live here
```

Connect from another pod with: `OLLAMA_URL: http://ollama.pod:11434`

- **No `command`, no `entrypoint`.** The image already runs `ollama serve` on all interfaces. `command: "ollama serve"` becomes `ollama ollama serve` and fails.
- The image ships with no model. Have the app pull the model it needs on start (`POST /api/pull` with the model name). The volume keeps it, so later starts skip the download.
- A small model (around 3B parameters) runs on CPU. Add `useGPU: true` only if the user's plan includes GPUs: `nexlayer_check_plan` says which plan they're on, and `nexlayer_list_models` says which plans include GPUs.

## The app's own code

These use the image built from the repo (`nexlayer_remote_build`). A runtime image like `node:20` or `python:3.12` with a start command deploys no code: build the repo instead.

### Public service at a path

```yaml
- name: api
  image: registry.nexlayer.io/user_01example/shop-api:3f2a91c
  path: /api
  servicePorts: [8080]   # the port the app listens on, on 0.0.0.0
  vars:
    DATABASE_URL: postgresql://app:${DB_PASSWORD}@db.pod:5432/app
    APP_URL: <% URL %>
```

Exactly one pod in the file has `path: /`.

### Background worker

```yaml
- name: worker
  image: registry.nexlayer.io/user_01example/shop:3f2a91c   # often the same image as the API
  entrypoint: "node worker.js"   # one string: the worker's start command
  replicas: 2
  servicePorts: [8001]           # required by the validator; nothing needs to listen
  vars:
    REDIS_URL: redis://redis.pod:6379
```

A pod that keeps running needs a `servicePorts` entry, even without a `path`. Any unused port works; nothing connects to it, so don't add a web server for it. If the work finishes and exits, use a job or a scheduled job instead.

### Job (runs once to completion)

```yaml
- name: migrate
  image: registry.nexlayer.io/user_01example/shop:3f2a91c
  resourceType: job
  entrypoint: "node migrate.js"
  vars:
    DATABASE_URL: postgresql://app:${DB_PASSWORD}@db.pod:5432/app
```

No `servicePorts`, no `path`. The database may still be starting when the job runs, so have the script retry until it connects, and make it safe to run twice.

### Scheduled job

```yaml
- name: nightly-cleanup
  image: registry.nexlayer.io/user_01example/shop:3f2a91c
  resourceType: cronjob
  schedule: "0 3 * * *"   # 5-field cron, or @hourly / @daily / @weekly
  entrypoint: "node cleanup.js"
  vars:
    DATABASE_URL: postgresql://app:${DB_PASSWORD}@db.pod:5432/app
```

`schedule` is required for a `cronjob`. No `servicePorts`, no `path`.

### A full shell line

When the start needs more than one command, use a shell:

```yaml
- name: api
  image: registry.nexlayer.io/user_01example/shop-api:3f2a91c
  path: /api
  servicePorts: [8080]
  entrypoint: "sh"
  command: '-c "node migrate.js && node server.js"'
```

`command` and `entrypoint` are always one string each. A list makes the deploy fail. Inside, only double quotes group words: single quotes break the shell line.
