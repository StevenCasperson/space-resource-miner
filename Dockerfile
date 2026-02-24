# Stage 1: Builder
FROM python:3.13-slim as builder

WORKDIR /app

# Install system dependencies for building Python packages (e.g. gcc, libjpeg-dev)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libjpeg-dev \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

# Install python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: Runtime
FROM python:3.13-slim

WORKDIR /app

# Create a non-root user with explicit UID/GID for better host compatibility
RUN groupadd -g 1000 appuser && useradd -u 1000 -g appuser -s /bin/bash appuser

# Install runtime system dependencies (e.g. libjpeg for Pillow)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libjpeg62-turbo \
    zlib1g \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy installed python packages from builder
COPY --from=builder /install /usr/local

# Copy application code
COPY . .

# Ensure data directory exists and has correct permissions
RUN mkdir -p /app/data && chown -R appuser:appuser /app

# Entrypoint script (ensure it's executable)
RUN chmod +x /app/entrypoint.sh

# Switch to non-root user
USER appuser

# Expose port
EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]

# Run gunicorn
CMD ["gunicorn", "-c", "gunicorn_config.py", "app:app"]