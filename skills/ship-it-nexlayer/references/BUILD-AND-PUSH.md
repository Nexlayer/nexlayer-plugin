# Build Container Images

## Build on Nexlayer with `nexlayer_remote_build`

Images are built on Nexlayer's build cluster and pushed to the user's registry by `nexlayer_remote_build`. No local Docker, no registry login, and no credential ever reaches the agent or the shell.

| Source | Call |
|--------|------|
| GitHub repository | `nexlayer_remote_build repoUrl=<github url> tag=<tag>`. Optional: `branch`, `dockerfile`, `contextPath` (for a monorepo service, e.g. `apps/web`), `imageName` (defaults to the repo name). |
| Local folder that is not on GitHub | Run `nexlayer build` with the Nexlayer CLI to upload it; it prints a `sourceId`. Then `nexlayer_remote_build sourceId=<id> imageName=<name> tag=<tag>`. |

The first call returns a `buildId`. Call `nexlayer_remote_build buildId=<id>` until it reports **Build Complete** with the exact image reference and digest, and use that reference as `image` in `nexlayer.yaml`.

- A committed Dockerfile is always used as-is. Without one, the build service generates one; for anything non-trivial, commit your own Dockerfile (see below) and push it first.
- Images run on `linux/amd64`. The build cluster builds for it. If an image is built anywhere else, build with `--platform linux/amd64`, or it fails with `exec format error`.
- Never run `docker login` / `docker push` against the Nexlayer registry, and never put a token in a shell command.
- `nexlayer_build_and_push_image` only previews the target reference. It does not build, push, or return a credential.

## Image Naming Convention

**Format:** `registry.nexlayer.io/<userID>/<imageName>:<tag>`

| Component | Description | Example |
|-----------|-------------|---------|
| `registry.nexlayer.io` | Fixed registry host | — |
| `<userID>` | The signed-in user's id, filled in by the build | `user_01exampleexampleexample` |
| `<imageName>` | Repository name (lowercase, hyphens ok) | `my-nextjs-app` |
| `<tag>` | Immutable version tag | `v1.0.0`, git SHA |

**`latest` is rejected** — use a specific version or git SHA for reproducible deployments.

## Dockerfile Best Practices

### Multi-Stage Builds (Recommended)

```dockerfile
# Build stage
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
RUN npm run build

# Production stage
FROM node:20-alpine
WORKDIR /app
COPY --from=builder /app/dist ./dist
COPY --from=builder /app/node_modules ./node_modules
ENV HOST=0.0.0.0
ENV PORT=3000
EXPOSE 3000
CMD ["node", "dist/index.js"]
```

### Common Stacks

| Detected Files | Base Image | Notes |
|---------------|------------|-------|
| `package.json` + Next.js | `node:20-alpine` | Set `output: 'standalone'` in next.config |
| `requirements.txt` | `python:3.11-slim` | Use `gunicorn` for production |
| `go.mod` | `golang:1.23-alpine` | Multi-stage with `CGO_ENABLED=0` |
| `Cargo.toml` | `rust:1.75` | Multi-stage, copy only binary |

### Key Rules
- Always set `ENV HOST=0.0.0.0` (not localhost)
- Always `EXPOSE` the port your app listens on
- Use `HEALTHCHECK` instruction when possible
- Minimize layers and image size with multi-stage builds

## Troubleshooting

| Error | Cause | Fix |
|-------|-------|-----|
| `exec format error` | Image built for ARM | Build with `nexlayer_remote_build`, or rebuild with `--platform linux/amd64` |
| `Invalid tag: 'latest' is not allowed` | Mutable tag used | Pass an immutable tag like `v0.0.1` or a git SHA |
| Build fails reading the repo | Wrong `dockerfile` or `contextPath`, or a `COPY` path that doesn't exist | Fix the path; commit and push the Dockerfile before building |
| `ImagePullBackOff` after deploy | `image` in `nexlayer.yaml` differs from the reference the build returned | Copy the exact reference from the **Build Complete** result |
