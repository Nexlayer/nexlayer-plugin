# Production readiness

Code changes that make an app run well on Nexlayer. Most apps need only the first three. Make them in the repo, commit, then build.

## 1. Listen on 0.0.0.0, on the port in `servicePorts`

An app that listens on `localhost` or `127.0.0.1` can't be reached, and Nexlayer treats it as not ready. Read the port from `PORT`, defaulting to the first port in that pod's `servicePorts`.

```js
const port = Number(process.env.PORT ?? 3000);
app.listen(port, "0.0.0.0");
```

```python
uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
```

Dev servers (`vite dev`, `next dev`, `flask run`) often bind to localhost. Run the production server in the image.

## 2. Read every setting from the environment

Settings come from the pod's `vars`. Nothing about the environment belongs in code.
- **No localhost fallbacks.** `process.env.DATABASE_URL || "postgres://localhost/app"` hides a missing setting until a request fails. Exit at startup with a clear message instead:

  ```js
  for (const k of ["DATABASE_URL", "SESSION_SECRET"]) {
    if (!process.env[k]) { console.error(`missing ${k}`); process.exit(1); }
  }
  ```

  The status reply then quotes `missing DATABASE_URL`, which names the fix.
- **Other services** are `<name>.pod:<port>` in `vars`: `REDIS_URL: redis://cache.pod:6379`.
- **The public URL** is `<% URL %>` in `vars`. Use it for OAuth callbacks, links in emails, webhooks you register.
- **Browser code** calls the API with relative paths (`/api/...`). Build-time browser variables can't be changed after the build.

## 3. Secrets through `${NAME}`

Never put a secret in code, the Dockerfile or a committed `nexlayer.yaml`. Write `${NAME}` in the file and supply the value at deploy (Secrets in `SKILL.md`).

```yaml
- name: api
  image: registry.nexlayer.io/user_01example/shop-api:3f2a91c
  path: /api
  servicePorts: [8080]
  vars:
    DATABASE_URL: postgresql://app:${DB_PASSWORD}@db.pod:5432/app
    STRIPE_SECRET_KEY: ${STRIPE_SECRET_KEY}
    CORS_ORIGIN: <% URL %>
```

## 4. CORS from the public URL

Frontend and API share one URL, so same-origin calls need no CORS at all. If something else must call the API from a browser, allow exactly the app's URL, not `*`:

```js
app.use(cors({ origin: process.env.CORS_ORIGIN, credentials: true }));
```

## 5. Log to stdout and stderr

`nexlayer_get_deployment_logs` and the crash lines in the status reply read stdout and stderr. Write logs there, not to files. One line per event; JSON lines are easy to search. Print the reason before exiting on a fatal error.

## 6. Shut down cleanly on SIGTERM

On every update and restart the running copy gets `SIGTERM`. Stop taking new work, finish in-flight requests, close the database pool, exit.

```js
process.on("SIGTERM", () => {
  server.close(() => pool.end().then(() => process.exit(0)));
});
```

In a container the app must be the main process to receive the signal. Use the exec form `CMD ["node", "server.js"]`, not `npm start` behind a shell.

## 7. A health route, for your own checks

Nexlayer never calls a health URL, so a running container can still be a broken app. So:
- **Open the port only when the app can serve.** Connect to the database and load config first, then listen.
- **Still add `/health` (or `/api/health`)** that checks the database. It's what you open after a deploy to prove the app works, since a 200 from `/` proves little for an API.

```js
app.get("/api/health", async (_req, res) => {
  try { await pool.query("select 1"); res.json({ ok: true }); }
  catch { res.status(503).json({ ok: false }); }
});
```

## 8. Keep app pods stateless

Any app pod can be replaced at any time, and with `replicas` above 1 there are several copies. Nothing on an app pod's disk or in its memory survives.
- Data goes in a database pod (Postgres, MySQL, MongoDB) with a volume.
- Sessions, caches, rate limits and locks go in Redis or the database, not in process memory.
- Uploaded files go on a volume of a single-copy service, or in external object storage.

## 9. Database connections

- **One pool per process,** created at startup and reused. Never a new connection per request.
- **Keep pools small.** Copies × pool size must stay under the database's connection limit (Postgres allows 100 by default). Ten per copy is a good start. To raise the limit: `command: "postgres -c max_connections=200"` on the Postgres pod.
- **Retry the first connection.** Services start in no fixed order, so the database may come up after the app. Retry for a minute with a short backoff, then exit with the error.

## 10. Migrations

Pick one:
- **On start, idempotently.** Run the migration tool before the server listens (`prisma migrate deploy`, `alembic upgrade head`). These tools skip what's already applied. With several replicas, use a tool that takes a lock.
- **As a job.** A v2 `job` pod from the same image runs to completion and exits. It needs no `path` and no `servicePorts`:

  ```yaml
  - name: migrate
    image: registry.nexlayer.io/user_01example/shop-api:3f2a91c
    resourceType: job
    command: "npm run migrate"     # a script in package.json; dev tools may be pruned from the image
    vars:
      DATABASE_URL: postgresql://app:${DB_PASSWORD}@db.pod:5432/app
  ```

  The job starts alongside the database, so the migration tool must retry its connection too. Needs `version: 2.0` at the top of the file.

Never run migrations from a service that only exists to hold a port open.
