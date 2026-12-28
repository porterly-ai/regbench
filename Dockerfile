FROM node:22-alpine

WORKDIR /app

COPY data ./data
COPY mcp ./mcp
COPY LICENSE README.md ./

RUN adduser -D -u 10001 mcp && chown -R mcp:mcp /app
USER mcp

ENTRYPOINT ["node", "/app/mcp/server.mjs"]
