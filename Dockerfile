# Unified frontend + gateway image for Cloud Run (serves Vite dist + /health)
FROM node:22-slim AS builder

WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm ci || npm install

COPY index.html tsconfig.json vite.config.ts server.ts ./
COPY src ./src
RUN npm run build

FROM node:22-slim AS runner
WORKDIR /app
ENV NODE_ENV=production
ENV ENVIRONMENT=production
ENV PORT=8080

COPY package.json package-lock.json* ./
RUN npm ci --omit=dev || npm install --omit=dev
COPY --from=builder /app/dist ./dist
COPY server.ts ./
COPY src/utils ./src/utils

EXPOSE 8080
CMD ["npx", "tsx", "server.ts"]
