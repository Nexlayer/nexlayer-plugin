# Splitting an app into pods

How many pods, and which. Get this right and the rest of `nexlayer.yaml` follows.

## The rule

**One pod per process that runs on its own.** Look at what the app starts in development (the `docker-compose.yml` services, the `Procfile` lines, the `npm run dev` scripts) and map each long-running process to a pod.

| Process | Pod |
|---|---|
| The web frontend, or a server that renders pages | `path: /`, `servicePorts` = its port |
| An API on its own port | `path: /api` (or similar), its port |
| Postgres, MySQL, MongoDB, Redis, a vector database | `version: 2.0`, `resourceType: statefulset`, a volume, no `replicas`, no `path` |
| A queue worker that listens to nothing | no `path`, no public port |
| A one-off task (migrations, a seed) | `resourceType: job`, no `path`, no `servicePorts` |
| Scheduled work (nightly report, cleanup) | `resourceType: cronjob` + `schedule`, no `path`, no `servicePorts` |

A frontend that's only static files after its build doesn't need its own pod if the API server can serve them. Either shape works; one pod is simpler.

## A typical split

```yaml
application:
  name: notes
  version: 2.0
  pods:
    - name: web
      image: registry.nexlayer.io/user_01example/notes-web:9c1d7e2
      path: /
      servicePorts: [3000]
    - name: api
      image: registry.nexlayer.io/user_01example/notes-api:9c1d7e2
      path: /api
      servicePorts: [8080]
      vars:
        DATABASE_URL: postgresql://notes:${DB_PASSWORD}@db.pod:5432/notes
        REDIS_URL: redis://cache.pod:6379
    - name: worker
      image: registry.nexlayer.io/user_01example/notes-api:9c1d7e2
      command: "node dist/worker.js"
      servicePorts: [8081]
      vars:
        DATABASE_URL: postgresql://notes:${DB_PASSWORD}@db.pod:5432/notes
        REDIS_URL: redis://cache.pod:6379
    - name: cache
      image: redis:7.4-alpine
      resourceType: statefulset
      replicas: 1
      servicePorts: [6379]
      volumes:
        - name: redis-data
          size: 1Gi
          mountPath: /data
    - name: db
      image: postgres:16.4
      resourceType: statefulset
      replicas: 1
      servicePorts: [5432]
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

The worker reuses the API image with a different `command`. One build, two pods. The validator wants a port on every long-running pod, but nothing needs to listen on the worker's.

## Mistakes

### A database inside the app container

Installing Postgres in the app's Dockerfile, or starting it from the app's start script, means the data lives in a container that's replaced on every deploy. It also ties the database's life to the app's crashes. Run the database as its own statefulset pod from the official image, with a volume.

### Everything in one pod

A start script that runs the API, the worker and nginx together (`supervisord`, `&` in a shell line, `concurrently`):
- One crash takes everything down, and the logs of three processes are mixed.
- Only the first port is routed, so the others are unreachable from outside.
- You can't give the worker more memory without giving it to the API too.

Split them: one process per pod. Several pods can share one image.

### Every function its own service

The opposite mistake: a pod for auth, a pod for users, a pod for each endpoint group. Each pod adds a build, a port, an address to wire and a place to fail, for an app that one process serves fine. Split along processes that already exist, not along folders in the code.

### A fake port to keep a worker alive

Don't add a web server to a worker so it "has something to check". Leave it without a `path`; its `servicePorts` entry can be any unused port, and nothing connects to it. For work that finishes, use `job` or `cronjob` instead of a pod that loops and sleeps.

### `localhost` between services

Pods don't share a network address. `localhost:5432` from the API reaches nothing. Use `db.pod:5432` in `vars`.

### Two pods writing to one volume

Each volume belongs to one pod. If two services need the same files, one of them owns the files and serves them to the other over HTTP, or both use the database.

### Scaling something that holds state

`replicas: 3` on a database or a queue gives three separate databases, not one bigger one. Keep datastores at one copy (leave `replicas` out). Scale only stateless app pods (reference `PRODUCTION-READINESS`).

## Checklist

- Exactly one pod has `path: /`.
- Every datastore: `resourceType: statefulset`, a volume, no `replicas` (one copy), no `path`, and `version: 2.0` at the top.
- Every address between pods is `<name>.pod:<port>` in `vars`.
- Workers, jobs and cronjobs have no `path`.
- Every app image comes from a build of this repo, pinned to a git SHA.
