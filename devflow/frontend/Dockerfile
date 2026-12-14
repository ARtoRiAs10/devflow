# check=skip=JSONArgsRecommended
# ── Stage 1: build the React app ─────────────────────────────────────────────
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

# ── Stage 2: serve with nginx (unprivileged, port 8080) ──────────────────────
FROM nginxinc/nginx-unprivileged:1.31-alpine AS runner
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
ENV USER_API_UPSTREAM=user-service:8000 \
    PRODUCT_API_UPSTREAM=product-service:8001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD wget -q -O- http://localhost:8080/health/user || exit 1
CMD ["nginx", "-g", "daemon off;"]
