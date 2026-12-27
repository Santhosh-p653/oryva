# Frontend image. Build context is the repository root.
#   docker build -f frontend/Dockerfile --build-arg ORYVA_BACKEND_URL=http://backend:8000 .
FROM node:22-slim AS build
ENV NEXT_TELEMETRY_DISABLED=1
WORKDIR /app

COPY frontend/package.json frontend/package-lock.json ./
# Playwright is a dev dependency used only for local demos. Skip its browser download.
ENV PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1
RUN npm ci

COPY frontend/next.config.mjs frontend/tsconfig.json ./
COPY frontend/src ./src

# next.config.mjs bakes the /api rewrite target into the build, so it must be known here.
ARG ORYVA_BACKEND_URL=http://backend:8000
ENV ORYVA_BACKEND_URL=${ORYVA_BACKEND_URL}
RUN npm run build

FROM node:22-slim
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1
WORKDIR /app

COPY --from=build /app/package.json /app/package-lock.json ./
RUN npm ci --omit=dev --ignore-scripts && npm cache clean --force
COPY --from=build /app/next.config.mjs ./
COPY --from=build /app/.next ./.next

USER node
EXPOSE 3000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD ["node", "-e", "fetch('http://127.0.0.1:3000/').then(r=>process.exit(r.status<500?0:1)).catch(()=>process.exit(1))"]

CMD ["npx", "next", "start", "-H", "0.0.0.0", "-p", "3000"]
