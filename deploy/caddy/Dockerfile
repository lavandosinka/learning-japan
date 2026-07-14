# ---- Стадия 1: сборка фронтенда (Node внутри Docker, на хосте Node не нужен) ----
FROM node:20-alpine AS frontend
WORKDIR /app

# Кэшируемый слой зависимостей
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./

# VITE_API_BASE — BUILD-TIME переменная: адрес API вшивается в бандл на этапе сборки.
ARG VITE_API_BASE
ENV VITE_API_BASE=${VITE_API_BASE}
RUN npm run build   # → /app/dist

# ---- Стадия 2: Caddy (reverse-proxy + авто-TLS + отдача статики) ----
FROM caddy:2-alpine
COPY deploy/caddy/Caddyfile /etc/caddy/Caddyfile
COPY --from=frontend /app/dist /srv/frontend
