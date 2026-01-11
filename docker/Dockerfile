# Svony Studio - Enterprise Docker Configuration
# Multi-stage build for optimal image size

# ============================================
# Stage 1: Base Python environment
# ============================================
FROM python:3.11-slim as base

LABEL maintainer="Svony Studio <borg@svony.dev>"
LABEL description="Svony Studio - Evony Age II Development Environment"
LABEL version="1.0.0"

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONFAULTHANDLER=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Create non-root user for security
RUN groupadd --gid 1000 svony && \
    useradd --uid 1000 --gid 1000 --create-home --shell /bin/bash svony

WORKDIR /app

# ============================================
# Stage 2: Dependencies builder
# ============================================
FROM base as builder

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    libffi-dev \
    libssl-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for caching
COPY requirements.txt requirements-dev.txt ./

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install Python dependencies
RUN pip install --upgrade pip setuptools wheel && \
    pip install -r requirements.txt

# ============================================
# Stage 3: Production image
# ============================================
FROM base as production

# Install runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    # For GUI support
    tk \
    tcl \
    libx11-6 \
    libxext6 \
    libxrender1 \
    libxinerama1 \
    libxi6 \
    libxrandr2 \
    libxcursor1 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libgtk-3-0 \
    # For FFDec (Java)
    default-jre-headless \
    # For Tor
    tor \
    # For networking
    curl \
    wget \
    # Cleanup
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy application code
COPY --chown=svony:svony . /app/

# Create necessary directories
RUN mkdir -p /app/logs /app/data /app/projects /app/exports && \
    chown -R svony:svony /app

# Switch to non-root user
USER svony

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import src.core.config; print('OK')" || exit 1

# Default command
CMD ["python", "main.py"]

# ============================================
# Stage 4: Development image
# ============================================
FROM production as development

USER root

# Install dev dependencies
RUN pip install -r requirements-dev.txt

# Install additional dev tools
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    vim \
    htop \
    && rm -rf /var/lib/apt/lists/*

USER svony

# Enable hot reload
ENV SVONY_DEV_MODE=1

CMD ["python", "-m", "pytest", "tests/", "-v", "--tb=short"]

# ============================================
# Stage 5: Test image
# ============================================
FROM development as test

# Run tests on build
RUN python -m pytest tests/ -v --tb=short || true

CMD ["python", "-m", "pytest", "tests/", "-v", "--cov=src", "--cov-report=html"]
