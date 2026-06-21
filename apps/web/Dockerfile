# =============================================================================
# Sentinel — Web (Next.js 15) — monorepo standalone build
# Build context MUST be the repo root (dockerContext: . in render.yaml).
# =============================================================================
FROM node:20-alpine AS base
RUN corepack enable && corepack prepare pnpm@9.0.0 --activate
WORKDIR /app

# ---- builder: install ALL workspace deps, then build -----------------------
FROM base AS builder
ENV NEXT_TELEMETRY_DISABLED=1

# Manifests first for layer caching
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml turbo.json ./
COPY apps/web/package.json ./apps/web/
COPY packages/ui/package.json ./packages/ui/
COPY packages/shared/package.json ./packages/shared/

# Installs node_modules at the root AND inside each workspace package
# (packages/ui needs react resolvable for its TSX during the type-check).
RUN pnpm install --frozen-lockfile

# Source (node_modules excluded via .dockerignore, so installs are preserved)
COPY . .

# public/ must exist (git doesn't track empty dirs).
RUN mkdir -p apps/web/public

RUN pnpm --filter @sentinel/web build

# Assemble a single self-contained deploy dir: fold static + public INTO the
# standalone tree so the runner needs exactly ONE COPY (no fragile per-folder
# COPYs that fail when a dir is missing).
RUN mkdir -p apps/web/.next/standalone/apps/web/.next \
 && cp -r apps/web/.next/static apps/web/.next/standalone/apps/web/.next/static \
 && cp -r apps/web/public apps/web/.next/standalone/apps/web/public

# ---- runner ----------------------------------------------------------------
FROM node:20-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1
ENV PORT=3000
ENV HOSTNAME=0.0.0.0

RUN addgroup -g 1001 -S nodejs && adduser -S nextjs -u 1001

# One COPY of the fully-assembled standalone tree (guaranteed to exist).
COPY --from=builder /app/apps/web/.next/standalone ./

USER nextjs
EXPOSE 3000
CMD ["node", "apps/web/server.js"]
