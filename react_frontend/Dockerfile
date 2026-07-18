# ============================================================
# STAGE 1: Builder
# This stage installs dependencies and builds your React app
# We call it 'builder' so we can reference it in stage 2
# ============================================================
FROM node:24-slim AS builder

WORKDIR /app

# Copy package files first (same caching trick as requirements.txt)
COPY package.json package-lock.json ./

# Install all node dependencies (ci is useful for clean installs in CI environments)
RUN npm ci

# Copy rest of frontend code
COPY . .

# This build arg lets GitHub Actions inject your production API URL
# at build time — this is how your React app knows where to call in prod
ARG VITE_API_BASE_URL
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL

# Build the React app — produces a /app/dist folder of static files
RUN npm run build

# ============================================================
# STAGE 2: Production
# We throw away everything from stage 1 except the built files
# The final image only contains Nginx + your built React app
# This is why multi-stage builds are powerful — final image is tiny
# ============================================================
FROM nginx:alpine

# Copy the built static files from stage 1 into Nginx's serve directory
COPY --from=builder /app/dist /usr/share/nginx/html

# The official nginx entrypoint substitutes Render's private service addresses
# into templates before starting the server.
COPY nginx.conf /etc/nginx/templates/default.conf.template

EXPOSE 80

# Nginx starts automatically — no CMD needed as it's built into the nginx image
