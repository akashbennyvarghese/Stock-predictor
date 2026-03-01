# ─── Build Stage ─────────────────────────────────────────────────────────────
FROM node:20-alpine AS builder

WORKDIR /app

# Copy package files first for layer caching
COPY package.json package-lock.json* ./

# Install dependencies
RUN npm ci --quiet

# Copy source
COPY . .

# Set API URL for production build (override at build time)
ARG VITE_API_URL=http://localhost:8000
ENV VITE_API_URL=$VITE_API_URL

# Build for production
RUN npm run build


# ─── Runtime Stage (Nginx) ────────────────────────────────────────────────────
FROM nginx:alpine AS runtime

# Copy build output
COPY --from=builder /app/dist /usr/share/nginx/html

# Nginx SPA routing config
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD wget -qO- http://localhost/health || exit 1

CMD ["nginx", "-g", "daemon off;"]
