"use strict";

const http = require("http");

const PORT = Number(process.env.PORT || 8080);
const APP_VERSION = process.env.APP_VERSION || "1.0.0";
const DEPLOYMENT_COLOR = process.env.DEPLOYMENT_COLOR || "blue";

let requestCount = 0;
let errorCount = 0;
let forceErrorMode = process.env.FORCE_ERROR_MODE === "true";

function createServer() {
  return http.createServer((req, res) => {
    requestCount += 1;
    const url = req.url.split("?")[0];

    if (url === "/health") {
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(
        JSON.stringify({
          status: "healthy",
          version: APP_VERSION,
          color: DEPLOYMENT_COLOR,
          uptime_seconds: Math.round(process.uptime()),
        })
      );
      return;
    }

    if (url === "/ready") {
      const code = forceErrorMode ? 503 : 200;
      res.writeHead(code, { "Content-Type": "application/json" });
      res.end(
        JSON.stringify({
          ready: !forceErrorMode,
          version: APP_VERSION,
          color: DEPLOYMENT_COLOR,
        })
      );
      return;
    }

    if (url === "/error" || forceErrorMode) {
      errorCount += 1;
      res.writeHead(500, { "Content-Type": "application/json" });
      res.end(
        JSON.stringify({
          error: "Simulated 5XX failure for CloudWatch alarm rollback testing",
          version: APP_VERSION,
          color: DEPLOYMENT_COLOR,
        })
      );
      return;
    }

    if (url === "/metrics") {
      res.writeHead(200, { "Content-Type": "text/plain; version=0.0.4" });
      res.end(
        [
          "# HELP http_requests_total Total HTTP requests served",
          "# TYPE http_requests_total counter",
          `http_requests_total{color="${DEPLOYMENT_COLOR}",version="${APP_VERSION}"} ${requestCount}`,
          "# HELP http_5xx_errors_total Total simulated 5XX errors",
          "# TYPE http_5xx_errors_total counter",
          `http_5xx_errors_total{color="${DEPLOYMENT_COLOR}",version="${APP_VERSION}"} ${errorCount}`,
        ].join("\n") + "\n"
      );
      return;
    }

    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(
      JSON.stringify({
        service: "orders-api",
        version: APP_VERSION,
        color: DEPLOYMENT_COLOR,
        message: "Zero-downtime Blue-Green response",
      })
    );
  });
}

if (require.main === module) {
  const server = createServer();
  server.listen(PORT, () => {
    console.log(
      JSON.stringify({
        level: "info",
        msg: "ECS service listening",
        port: PORT,
        version: APP_VERSION,
        color: DEPLOYMENT_COLOR,
      })
    );
  });
}

module.exports = {
  createServer,
  setForceErrorMode: (enabled) => {
    forceErrorMode = Boolean(enabled);
  },
};
