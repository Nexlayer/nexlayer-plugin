# Build images

Nexlayer builds the images for you from GitHub. You don't log in to a registry or push anything yourself.

## Build from GitHub: `nexlayer_remote_build`

1. **Commit and push.** The build reads GitHub, not your disk. Uncommitted or unpushed changes aren't in the image.
2. **Start it:** `repoUrl` (`https://github.com/owner/repo` or `owner/repo`) and `tag`.
   - `tag` is immutable: use the git SHA (`git rev-parse --short HEAD`) or a release like `v1.2.0`. `latest` is refused.
   - Optional: `branch`, `imageName`, `dockerfile`, `contextPath`.
3. **Poll:** the reply has a `buildId`. Call again with `buildId` about every 30 s. `## Build In Progress` means keep waiting. Builds take 1–5 minutes.
4. **Use the result:** `## Build Complete` gives `**Image:**`, for example `registry.nexlayer.io/user_01example/shop-web:3f2a91c`, and a digest. Copy the image reference into `nexlayer.yaml` exactly.

The build uses the `Dockerfile` committed in the repo. If there is none, it writes one. A Dockerfile you write and commit (patterns below) is more predictable.

On `## Build Failed`, read Reason, Category and Suggestions, fix, push, and build again with the new SHA. Reference `TROUBLESHOOTING` lists the usual reasons.

### Monorepos

One build per service, each with its own `contextPath`, `dockerfile` and `imageName` (for example `apps/api`, `apps/api/Dockerfile`, `shop-api`). Give them all the same `tag`, so the file shows which commit is running.

### Code that isn't on GitHub

- If the `nexlayer` command is available: `nexlayer build <folder>` uploads the local files and builds remotely.
- Otherwise ask the user to push the code to a GitHub repo, then use `nexlayer_remote_build`.

## Dockerfiles that build the first time

Rules for every image:
- `linux/amd64` only. Base images that exist only for ARM fail.
- Listen on `0.0.0.0`, never `localhost`. Read the port from `PORT`, defaulting to the first port in `servicePorts`.
- Build inside the Dockerfile. Never `COPY dist/` or any other output that isn't committed.
- Pin base images (`node:20.18-alpine`, not a moving tag).
- Add a `.dockerignore` with `node_modules`, `.git` and local secrets files, so secrets and local junk stay out of the image.

**Node.** Use a build stage that adds every dependency (dev ones included) from the committed lockfile, builds, then removes the dev dependencies; the final stage copies only what runs. Removing dev dependencies before the build breaks it: the build tools are dev dependencies. Start the real entry file with the exec form, for example `CMD ["node", "dist/server.js"]`.

No build step (plain JavaScript)? Copy the source instead of `dist` and start the real entry file, for example `CMD ["node", "server.js"]`.

**Next.js.** Set `output: "standalone"` in the Next.js config (`next.config.js`, `.mjs` or `.ts`), inside the exported config object. Use two stages:

- **Build stage** (`node:20.18-alpine`): add the dependencies from the committed lockfile, copy the code, set each `NEXT_PUBLIC_*` value with `ENV` (for example `ENV NEXT_PUBLIC_SITE_NAME="Recipes"`), then run the build. These values are baked in by the build, so the `ENV` lines must come before it.
- **Final stage** (`node:20.18-alpine`): set `ENV NODE_ENV=production HOSTNAME=0.0.0.0 PORT=3000`, copy `/app/.next/standalone` to `./`, `/app/.next/static` to `./.next/static` and `/app/public` to `./public` (skip `public` if the app has none), then `EXPOSE 3000` and `CMD ["node", "server.js"]`.

**Python (FastAPI, Flask, Django).** Add the dependencies from the committed dependency file, copy the code, and start the server through `exec` so it is the main process and gets the shutdown signal:

```dockerfile
CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port ${PORT}"]
```

For Flask or Django, use `exec gunicorn --bind 0.0.0.0:${PORT} app:app` (or `project.wsgi`) in that line.

**Go.** Build a static binary for `linux/amd64` (`CGO_ENABLED=0 GOOS=linux GOARCH=amd64`) in a build stage, copy only the binary into a small final image, and run it as the `ENTRYPOINT`.

**Static site or single-page app (Vite, plain React).** Same build stage as Node, then serve the output with nginx. nginx listens on 80 here, so `servicePorts: [80]`.

```dockerfile
FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
```

`nginx.conf`, committed next to the Dockerfile: a `server` that listens on 80 with `root /usr/share/nginx/html`, and a `location /` whose `try_files` tries the requested file, then the folder, then falls back to `/index.html`. The fallback makes client-side routes load on refresh.

Browser code calls the API with relative paths (`/api/...`), so the bundle needs no API URL.
