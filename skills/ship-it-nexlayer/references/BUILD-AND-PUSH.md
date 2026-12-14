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

- If `nexlayer` is installed: `nexlayer build <folder>` uploads the local files and builds remotely.
- Otherwise ask the user to push the code to a GitHub repo, then use `nexlayer_remote_build`.

## Dockerfiles that build the first time

Rules for every image:
- `linux/amd64` only. Base images that exist only for ARM fail.
- Listen on `0.0.0.0`, never `localhost`. Read the port from `PORT`, defaulting to the first port in `servicePorts`.
- Build inside the Dockerfile. Never `COPY dist/` or any other output that isn't committed.
- Pin base images (`node:20.18-alpine`, not a moving tag).
- Add a `.dockerignore` with `node_modules`, `.git`, `.env`, so secrets and local junk stay out of the image.

**Node (API or server-rendered app).** Install everything, build, then drop dev dependencies. `npm ci --omit=dev` before the build breaks it: the build tools are dev dependencies.

```dockerfile
FROM node:20.18-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build --if-present && npm prune --omit=dev

FROM node:20.18-alpine
WORKDIR /app
ENV NODE_ENV=production PORT=3000
COPY --from=build /app/package.json ./
COPY --from=build /app/node_modules ./node_modules
COPY --from=build /app/dist ./dist
EXPOSE 3000
CMD ["node", "dist/server.js"]
```

No build step (plain JavaScript)? Copy the source instead of `dist`: `COPY --from=build /app ./` and start the real entry file, for example `CMD ["node", "server.js"]`.

**Next.js.** Set `output: "standalone"` in the Next.js config (`next.config.js`, `.mjs` or `.ts`): `output: "standalone",` inside the exported config object. `NEXT_PUBLIC_*` values are baked in by `npm run build`, so set each one with `ENV` before that line. Drop the `public` line if the app has no `public/`.

```dockerfile
FROM node:20.18-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
ENV NEXT_PUBLIC_SITE_NAME="Recipes"
RUN npm run build

FROM node:20.18-alpine
WORKDIR /app
ENV NODE_ENV=production HOSTNAME=0.0.0.0 PORT=3000
COPY --from=build /app/.next/standalone ./
COPY --from=build /app/.next/static ./.next/static
COPY --from=build /app/public ./public
EXPOSE 3000
CMD ["node", "server.js"]
```

**Python (FastAPI, Flask, Django).**

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PORT=8000
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port ${PORT}"]
```

`exec` makes the server the main process, so it gets the shutdown signal. For Flask or Django, put `exec gunicorn --bind 0.0.0.0:${PORT} app:app` (or `project.wsgi`) in that line, with `gunicorn` in `requirements.txt`.

**Go.**

```dockerfile
FROM golang:1.23 AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -o /out/server ./cmd/server

# distroless includes CA certificates, so outbound HTTPS works
FROM gcr.io/distroless/static-debian12
COPY --from=build /out/server /server
EXPOSE 8080
ENTRYPOINT ["/server"]
```

**Static site or single-page app (Vite, plain React).** Same build stage as Node, then serve the output with nginx. nginx listens on 80 here, so `servicePorts: [80]`.

```dockerfile
FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
```

`nginx.conf`, committed next to the Dockerfile. The fallback makes client-side routes load on refresh:

```nginx
server {
  listen 80;
  root /usr/share/nginx/html;
  location / {
    try_files $uri $uri/ /index.html;
  }
}
```

Browser code calls the API with relative paths (`/api/...`), so the bundle needs no API URL.
