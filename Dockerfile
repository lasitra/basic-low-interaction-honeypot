FROM python:3.12-slim

WORKDIR /app

# Create non-root user
RUN useradd -m -u 1000 appuser && \
    mkdir -p /app/logs && \
    chown -R appuser:appuser /app

COPY --chown=appuser:appuser requirements.txt .
COPY --chown=appuser:appuser config.json .
COPY --chown=appuser:appuser src/ ./src/

USER appuser

EXPOSE 2222 2323 8080 2121

ENTRYPOINT ["python", "-m", "src.main"]
CMD ["-c", "config.json"]
