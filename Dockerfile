FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
LABEL org.opencontainers.image.source="https://github.com/rxlee123/prompt-diff-mcp-server" \
      io.modelcontextprotocol.server.name="io.github.rxlee123/prompt-diff-mcp-server"
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir . && useradd --create-home mcp
USER mcp
ENTRYPOINT ["prompt-diff"]
