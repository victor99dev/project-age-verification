# =====================================================================
# Site demonstrativo (apps/demo-client) — build multi-stage com nginx
# Contexto de build: raiz do monorepo (pnpm workspace)
# =====================================================================

# ---------- Stage 1: dependências + build ----------
FROM node:22-alpine AS builder

RUN corepack enable

WORKDIR /repo

COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/web/package.json apps/web/
COPY apps/demo-client/package.json apps/demo-client/
COPY packages/shared-types/package.json packages/shared-types/
COPY packages/verification-sdk/package.json packages/verification-sdk/
COPY packages/verification-widget/package.json packages/verification-widget/
RUN pnpm install --frozen-lockfile --filter @age-verification/demo-client...

COPY apps/demo-client apps/demo-client
COPY packages packages
RUN pnpm --filter "@age-verification/demo-client..." build

# ---------- Stage 2: nginx ----------
FROM nginx:1.27-alpine AS runtime

COPY infrastructure/nginx/demo.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /repo/apps/demo-client/dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
    CMD wget -qO- http://127.0.0.1/ >/dev/null 2>&1 || exit 1
