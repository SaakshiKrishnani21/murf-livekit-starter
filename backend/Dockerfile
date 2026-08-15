# syntax=docker/dockerfile:1

# Use the official UV Python base image with Python 3.13 on Debian Bookworm
ARG PYTHON_VERSION=3.13
FROM ghcr.io/astral-sh/uv:python${PYTHON_VERSION}-bookworm-slim AS base

# Keeps Python from buffering stdout and stderr
ENV PYTHONUNBUFFERED=1

# Use a writable cache directory for UV
ENV UV_CACHE_DIR=/tmp/uv-cache

# --- Build stage ---
FROM base AS build

# Install build dependencies required for Python packages with native extensions
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    python3-dev \
  && rm -rf /var/lib/apt/lists/*

# Create application directory
WORKDIR /app

# Copy dependency files first for better Docker layer caching
COPY pyproject.toml uv.lock ./

# Create source directory
RUN mkdir -p src

# Install Python dependencies using UV's lock file
RUN uv sync --locked

# Copy application files
COPY . .

# Pre-download required ML models/files
RUN uv run "src/agent.py" download-files

# --- Production stage ---
FROM base

# Set working directory
WORKDIR /app

# Create non-privileged user
ARG UID=10001

RUN adduser \
    --disabled-password \
    --gecos "" \
    --home "/app" \
    --shell "/sbin/nologin" \
    --uid "${UID}" \
    appuser

# Create a writable UV cache directory
RUN mkdir -p /tmp/uv-cache \
    && chown -R appuser:appuser /tmp/uv-cache

# Copy application and virtual environment
# with correct ownership
COPY --from=build --chown=appuser:appuser /app /app

# Switch to non-privileged user
USER appuser

# Run the LiveKit Agent
CMD ["uv", "run", "src/agent.py", "start"]