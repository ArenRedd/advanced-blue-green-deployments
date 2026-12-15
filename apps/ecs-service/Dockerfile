FROM node:20-alpine AS runtime
WORKDIR /app
COPY package.json server.js ./
ENV PORT=8080 \
    APP_VERSION=2.0.0 \
    DEPLOYMENT_COLOR=green
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -qO- http://127.0.0.1:8080/health || exit 1
CMD ["node", "server.js"]
