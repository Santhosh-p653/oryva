# Frontend image. Build context is the repository root.
#   docker build -f frontend/Dockerfile --build-arg ORYVA_BACKEND_URL=http://backend:8000 .
FROM node:22-slim AS build
ENV NEXT_TELEMETRY_DISABLED=1
WORKDIR /app

COPY frontend/package.json frontend/package-lock.json ./
# Playwright is a dev dependency used only for local demos. Skip its browser download.
ENV PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1
# @sarvam/voice-agents-sdk@0.0.42 mistakenly lists "node": ">=18.0.0" in peerDependencies, pulling node@26
# into node_modules/.bin/node and breaking scripts in node:22-slim (missing libatomic.so.1).
RUN npm ci --ignore-scripts && rm -rf node_modules/node node_modules/.bin/node

COPY frontend/next.config.mjs frontend/tsconfig.json ./
COPY frontend/src ./src
# /library is prerendered from the curated passages (src/lib/libraryData.ts reads ../content at build time).
COPY content/curated/passages.json /content/curated/passages.json

# next.config.mjs bakes the /api rewrite target into the build, so it must be known here.
ARG ORYVA_BACKEND_URL=http://backend:8000
ENV ORYVA_BACKEND_URL=${ORYVA_BACKEND_URL}
# Canonical URLs, Open Graph and the sitemap use this (docs/seo.md). Empty means http://localhost:3000.
ARG NEXT_PUBLIC_SITE_URL=
ENV NEXT_PUBLIC_SITE_URL=${NEXT_PUBLIC_SITE_URL}
RUN npm run build

FROM node:22-slim
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1
WORKDIR /app

COPY --from=build /app/package.json /app/package-lock.json ./
RUN npm ci --omit=dev --ignore-scripts && rm -rf node_modules/node node_modules/.bin/node && npm cache clean --force
COPY --from=build /app/next.config.mjs ./
COPY --from=build /app/.next ./.next

USER node
EXPOSE 3000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD ["node", "-e", "fetch('http://127.0.0.1:3000/').then(r=>process.exit(r.status<500?0:1)).catch(()=>process.exit(1))"]

CMD ["npx", "next", "start", "-H", "0.0.0.0", "-p", "3000"]
