# Moving an app from another platform

The app already works somewhere else. Move it without changing what it does: same code, same data, new home. Switch the domain last, once the Nexlayer copy is proven.

## 1. List what runs

Read the old platform's config in the repo (a `Procfile`, a compose file, a platform config file, the dashboard's list of services) and write down every process that runs on its own: web, API, workers, scheduled tasks, databases, caches.

Map each to a pod (reference `ARCHITECTURE-ANTIPATTERNS`):
- web and API processes: pods with a `path`
- workers: pods without a `path`
- scheduled tasks: `cronjob` pods with a `schedule`
- each database or cache: its own `statefulset` pod with a volume

A managed database can stay where it is for now: point the app at it with its connection string as a secret. Move it later, or in step 5.

## 2. Get an image for each process

- **The repo has a Dockerfile:** build it with `nexlayer_remote_build`.
- **The old platform built from source with no Dockerfile:** write one (reference `BUILD-AND-PUSH`). Its start command is in the `Procfile` or the platform config. Or let the build write one.
- Remove the old platform's own adapter packages and config if the build trips on them.

## 3. Translate the settings

Export the old environment variables. Then, for each one:

| The old value is | Write in `vars` |
|---|---|
| The app's own public URL (`https://myapp.example-host.com`) | `<% URL %>` |
| Its bare host (cookie domain, allowed hosts) | `<% DOMAIN %>` |
| An internal host of another service (`api.internal:8080`, a private database host) | `<name>.pod:<port>`, for example `db.pod:5432` |
| A secret (API keys, passwords, signing keys) | `${NAME}`, value supplied at deploy (Secrets in `SKILL.md`) |
| A connection string to a database you're moving | Rebuilt for the new pod: `postgresql://app:${DB_PASSWORD}@db.pod:5432/app` |
| A variable the old platform injected (`PORT`, its region, its build ID) | Drop it, or set it yourself if the code reads it |

**Browser variables** (`NEXT_PUBLIC_*`, `VITE_*`, `REACT_APP_*`) were fixed when the old platform built the bundle. Change the code to call the API with relative paths (`/api/...`), or set the new value in the Dockerfile before the build step, and rebuild.

## 4. Deploy and prove it

Follow the six steps in `SKILL.md`. The app runs at its Nexlayer URL while the old one keeps serving users. Test every route that matters there before touching data or DNS.

## 5. Bring the data

Dump the old database with the user's help (`pg_dump --no-owner --no-acl`, `mysqldump`). Most platforms show an external connection string for the database. Then pick one:

**A job that copies straight across.** Best for anything larger than a few MB, when the old database is reachable from the internet. Add it to `nexlayer.yaml`, deploy, read its logs:

```yaml
- name: import
  image: alpine:3.20
  resourceType: job
  entrypoint: "sh"
  command: '-c "set -o pipefail && apk add --no-cache postgresql16-client && until pg_isready -d $TARGET_DATABASE_URL; do sleep 2; done && pg_dump --no-owner --no-acl $SOURCE_DATABASE_URL | psql -v ON_ERROR_STOP=1 --single-transaction $TARGET_DATABASE_URL"'
  vars:
    SOURCE_DATABASE_URL: ${OLD_DATABASE_URL}   # the old database's address: from the CLI vault, never pasted in a chat
    TARGET_DATABASE_URL: postgresql://app:${DB_PASSWORD}@db.pod:5432/app
```

- `$NAME` without braces is read by the shell when the job runs. `${NAME}` is a secret placeholder: keep it in the committed file. With the CLI, `nexlayer vault set` stores the value and `nexlayer ship` fills it in; with the MCP, the value goes only into the `yamlContent` sent to `nexlayer_deploy` (see Secrets in `SKILL.md`).
- Import into an empty database, before the app's own migrations run: `ON_ERROR_STOP` makes the job fail instead of reporting success with half the data.
- The file needs `version: 2.0`. Remove the job from `nexlayer.yaml` once it succeeds, and deploy again, so it never runs twice.

**The debug tools.** For a small plain-SQL dump, or when the old database isn't reachable:
1. `nexlayer_debug_deploy_proxy` with `environment` and `applicationName`.
2. `nexlayer_debug_namespace_info` to get the database's running copy name (`<app>-db-<suffix>`).
3. `nexlayer_debug_file_copy_to` with that `pod`, `path: /tmp/dump.sql` and the dump text as `content`.
4. `nexlayer_debug_shell_open` on the same pod, then `nexlayer_debug_shell_send`:
   - Postgres: `psql -v ON_ERROR_STOP=1 --single-transaction -U app -d app -f /tmp/dump.sql`
   - MySQL: `mysql -u root -p"$MYSQL_ROOT_PASSWORD" app < /tmp/dump.sql`
5. Check a few row counts with `nexlayer_debug_db_query`, then `rm /tmp/dump.sql`.

Files a user uploaded to the old platform move the same way: to a volume through the debug tools, or with a job that downloads them.

## 6. Update everything outside the app

External services need the real URL, not the placeholder. Take it from the `**URL:**` line of the deploy reply (or the custom domain, once set):
- OAuth providers: add `<the-url>/<callback path>` as a redirect URI. The `**URL:**` line already starts with `https://`.
- Webhooks (payments, git, chat): point them at the new URL.
- Allowlists on external databases or APIs that check the caller.

## 7. Custom domain, then cut over

1. **Warn the user first:** switching nameservers moves the whole domain, including email (MX), verification (TXT) and every other subdomain. Ask them to list their current DNS records, and don't switch until they've confirmed how those records will be kept.
2. `nexlayer_check_domain_configuration`, then `nexlayer_add_domain_to_profile`, each with `rootDomain` (the root domain, even if only `blog.example.com` moves). It returns nameservers.
3. The user sets those nameservers at their domain registrar.
4. `nexlayer_verify_name_servers_configuration` with `rootDomain`. Nameserver changes can take hours to spread: if it isn't verified yet, tell the user and check again when they come back.
5. Set `application.url` to the bare domain (no `https://`), deploy, open it.

Cut over in this order: final data copy (pause writes on the old app first if the user can), nameserver switch, then watch the new app's logs. Keep the old platform running until the user confirms traffic has moved and nothing is missing. Then they can shut it down.
