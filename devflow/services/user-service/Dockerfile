# ── Stage 1: install Python dependencies ─────────────────────────────────────
FROM python:3.13-slim AS builder
WORKDIR /app

# Layer-cache trick: copy requirements first so Docker reuses this layer
# unless requirements.txt actually changes
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# ── Stage 2: lean, non-root runtime image ────────────────────────────────────
FROM python:3.13-slim AS runner
WORKDIR /app

# Security: never run as root inside a container
RUN addgroup --system app && adduser --system --group app

# Copy only the installed packages from the builder stage (not the whole pip cache)
COPY --from=builder /root/.local /home/app/.local
COPY app/ ./app/

USER app

ENV PATH=/home/app/.local/bin:$PATH
ENV PYTHONPATH=/app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=8000

EXPOSE 8000

# ECS and ALB both use this — if it fails, the task is replaced
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
