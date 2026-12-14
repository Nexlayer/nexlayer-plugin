# Mistakes agents make in nexlayer.yaml

Each entry: what you see, the wrong form, the right form, and why. Several of these pass `nexlayer_validate_yaml`, so check for them yourself before every deploy. Field rules: reference `LAUNCHFILE-SCHEMA`.

## 1. `<%URL%>` without spaces

**Symptom:** OAuth fails with a redirect mismatch, or links and CORS origins contain the literal text `<%URL%>`.
```yaml wrong
        AUTH_CALLBACK_URL: <%URL%>/auth/callback
```
```yaml
        AUTH_CALLBACK_URL: <% URL %>/auth/callback
```

**Why:** only `<% URL %>` and `<% DOMAIN %>`, with a space on each side, are replaced.

## 2. `command` or `entrypoint` as a list

**Symptom:** `Deployment Failed (HTTP 500)` right after `nexlayer_deploy`, although the validator said `Status: VALID`.
```yaml wrong
      command: ["node", "server.js"]
```
```yaml
      command: "node server.js"
```

**Why:** both fields are one string. For a shell line: `entrypoint: "sh"` with `command: '-c "node migrate.js && node server.js"'` (double quotes inside, single outside).

## 3. `env:`, `depends_on:` and other fields that don't exist

**Symptom:** the app starts without its configuration. No error anywhere.
```yaml wrong
    - name: api
      image: registry.nexlayer.io/user_01example/shop-api:3f2a91c
      path: /api
      servicePorts: [8080]
      env:
        LOG_LEVEL: info
      depends_on: [db]
```
```yaml
    - name: api
      image: registry.nexlayer.io/user_01example/shop-api:3f2a91c
      path: /api
      servicePorts: [8080]
      vars:
        LOG_LEVEL: info
```

**Why:** unknown fields (`env`, `ports`, `environment`, `depends_on`, `healthcheck`) are silently ignored. Only the fields in `LAUNCHFILE-SCHEMA` exist. Services start together; the app must retry its database connection rather than rely on start order.

## 4. A database without `version: 2.0`, `statefulset` and a volume

**Symptom:** the app works, then after a restart or an update its data is gone.
```yaml wrong
application:
  name: shop
  pods:
    - name: cache
      image: redis:7.4-alpine
      resourceType: statefulset   # silently ignored: no version 2.0
      servicePorts: [6379]        # and no volume
```
```yaml
    - name: cache
      image: redis:7.4-alpine
      resourceType: statefulset
      replicas: 1
      servicePorts: [6379]
      volumes:
        - name: data
          size: 1Gi
          mountPath: /data
```

…with `version: 2.0` under `application`.

**Why:** without a volume, data lives only as long as the running copy. Without `version: 2.0`, `resourceType` is dropped and the database runs as a stateless service.

## 5. Postgres at the wrong directory, or without `PGDATA`

**Symptom:** Postgres won't start and logs that its data directory isn't empty, or data disappears.
```yaml wrong
      volumes:
        - name: pgdata
          size: 5Gi
          mountPath: /var/lib/postgresql   # or /data
```
```yaml
      vars:
        PGDATA: /var/lib/postgresql/data/pgdata
      volumes:
        - name: pgdata
          size: 5Gi
          mountPath: /var/lib/postgresql/data
```

**Why:** a new volume's top directory isn't empty, and Postgres refuses to set up in a directory that isn't empty, so its data goes one level down in `pgdata`. The pod also needs `resourceType: statefulset` and `replicas: 1` (see 4).

## 6. The first port isn't the app's port, or the app listens on localhost

**Symptom:** the URL keeps answering 503 or never responds, long after the minute it normally takes to start. Status may stay `pending`.
```yaml wrong
      servicePorts: [9090, 3000]   # app serves on 3000; 9090 is metrics
```
```yaml
      servicePorts: [3000, 9090]
```

**Why:** public traffic and the "is it up" check use the **first** port. The app must also listen on `0.0.0.0`: a server started with `listen(3000, "127.0.0.1")` or `--host localhost` can't be reached. Fix the code or start command, then rebuild.

## 7. `.pod` addresses or secrets in browser variables

**Symptom:** the browser console shows `api.pod` failing to resolve, or calls to `localhost`; or a secret key shows up in the page's JavaScript.
```yaml wrong
        NEXT_PUBLIC_API_URL: http://api.pod:8080
        VITE_STRIPE_SECRET_KEY: ${STRIPE_SECRET_KEY}
```

Right: no variable at all. Every service shares one URL, so browser code calls the API with a relative path: `fetch("/api/items")`.

**Why:** `NEXT_PUBLIC_*`, `VITE_*` and `REACT_APP_*` are baked into the bundle when the image is built. Runtime `vars` never reach it, the browser can't resolve `.pod`, and anything in those variables is public.

## 8. `localhost` in vars

**Symptom:** the validator rejects it; if it gets past, the app logs `ECONNREFUSED 127.0.0.1:5432`.
```yaml wrong
        DATABASE_URL: postgresql://app:${DB_PASSWORD}@localhost:5432/app
```
```yaml
        DATABASE_URL: postgresql://app:${DB_PASSWORD}@db.pod:5432/app
```

**Why:** each service runs on its own. `localhost` is the service itself. Other services are at `<name>.pod:<port>`.

## 9. Literal secrets in the file

**Symptom:** nothing breaks. The secret is now in the repo's history.
```yaml wrong
        JWT_SECRET: change-me-123
        STRIPE_SECRET_KEY: sk_live_REPLACE_ME
```
```yaml
        JWT_SECRET: ${JWT_SECRET}
        STRIPE_SECRET_KEY: ${STRIPE_SECRET_KEY}
```

**Why:** the committed file only names secrets. Fill in values at deploy: the CLI uses `nexlayer vault set NAME`; with the MCP only, put values into the `yamlContent` you send and never write that copy to disk. Generate an internal password once and send the same value every time: a database keeps the password it started with. On a later deploy, read it back from the running database, never from the user's machine. Never ask the user to paste a key into the chat.

## 10. `:latest`

**Symptom:** `nexlayer_remote_build` refuses the tag. The validator accepts it, so a public `:latest` image slips through, and nobody can tell which version is running.
```yaml wrong
      image: registry.nexlayer.io/user_01example/shop-web:latest
      image: postgres:latest
```

Right: `registry.nexlayer.io/user_01example/shop-web:3f2a91c` (the git SHA) and `postgres:16.4`.

**Why:** an immutable tag makes every deploy name exactly what runs, and lets the last working file restore the app.

## 11. Reusing another app's name

**Symptom:** one of the user's other apps stops working, or shows this app instead.
```yaml wrong
application:
  name: demo        # already the name of a different app the user has
```

Right: call `nexlayer_list_projects` first. Reuse a name only to update that same app; otherwise pick a free one (the repo or folder name).

**Why:** deploying under an existing name replaces what that app runs.

## 12. `${pod:port}` and other invented references

**Symptom:** the app receives the text as written, or the deploy is refused with `Cannot reference variable ${...} ... unknown`.
```yaml wrong
        DATABASE_URL: postgresql://app:${DB_PASSWORD}@${db:5432}/app
```
```yaml
        DATABASE_URL: postgresql://app:${DB_PASSWORD}@db.pod:5432/app
```

**Why:** the only forms are `<name>.pod:<port>`, `<% URL %>`, `<% DOMAIN %>` and `${NAME}`, where `NAME` is a variable some pod in the file defines.

## 13. `command` on an image whose entrypoint is the program

**Symptom:** the service exits at start with an "unknown command" error; status quotes it.
```yaml wrong
    - name: ollama
      image: ollama/ollama:0.9.0
      command: ollama serve     # runs "ollama ollama serve"
```
```yaml
    - name: ollama
      image: ollama/ollama:0.9.0
      servicePorts: [11434]
```

**Why:** `command` is passed as arguments to the image's entrypoint. The `ollama/ollama` image already starts the server. Set `command` only when the image needs different arguments; use `entrypoint` to run a different program.

## 14. Fake ports to run one-off or scheduled work

**Symptom:** a migration pod that "never becomes ready", or a worker kept alive with `sleep infinity` and a port nothing listens on.
```yaml wrong
    - name: migrate
      image: registry.nexlayer.io/user_01example/shop-api:3f2a91c
      servicePorts: [9999]
      command: "node migrate.js && sleep infinity"
```
```yaml
    - name: migrate
      image: registry.nexlayer.io/user_01example/shop-api:3f2a91c
      resourceType: job
      entrypoint: "node migrate.js"
```

…with `version: 2.0`. Scheduled work: `resourceType: cronjob` plus `schedule: "0 3 * * *"`.

**Why:** `job` runs once to completion and `cronjob` on a schedule. Neither needs `servicePorts` or `path`. A worker that runs all the time stays a normal pod without a `path`: list any port in `servicePorts`; nothing needs to listen on it.

## 15. `vars` as a list

**Symptom:** the variables never reach the app, or the validator rejects the file.
```yaml wrong
      vars:
        - name: NODE_ENV
          value: production
```
```yaml
      vars:
        NODE_ENV: production
```

**Why:** `vars` is a map, `KEY: value`. The list form is another platform's format.

## 16. A datastore with a `path`

**Symptom:** a route on the public URL leads to the database instead of the app.
```yaml wrong
    - name: db
      image: postgres:16.4
      path: /db
```

Right: no `path` and no `subdomain` on databases, caches and queues. Other services reach them at `<name>.pod:<port>`.

**Why:** `path` makes a service public. Datastores stay private.
