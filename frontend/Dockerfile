
# ==============================
# Stage 1: Build Stage
# ==============================
FROM alpine:latest AS builder

WORKDIR /app

# Copy frontend source files
COPY . .

# Prepare production files
RUN mkdir -p /app/dist && \
    cp index.html styles.css app.js /app/dist/

# ==============================
# Stage 2: Production Stage
# ==============================
FROM nginx:alpine AS production

# Remove default Nginx website
RUN rm -rf /usr/share/nginx/html/*

# Copy files from builder stage
COPY --from=builder /app/dist/ /usr/share/nginx/html/

# Expose Nginx port
EXPOSE 80

# Start Nginx
CMD ["nginx", "-g", "daemon off;"]
