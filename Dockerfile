# Svony Studio - Enterprise Docker Configuration
# Multi-stage build for optimized production image

# ============================================
# Stage 1: Base Python Environment
# ============================================
FROM python:3.11-slim-bookworm AS base

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONHASHSEED=random \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Build essentials
    build-essential \
    gcc \
    g++ \
    # GUI dependencies (for tkinter)
    python3-tk \
    tk-dev \
    # X11 for GUI
    libx11-6 \
    libxext6 \
    libxrender1 \
    libxtst6 \
    libxi6 \
    # Java (for FFDec)
    default-jre-headless \
    # Network tools
    curl \
    wget \
    # Tor
    tor \
    # Git
    git \
    # Cleanup
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# ============================================
# Stage 2: Dependencies
# ============================================
FROM base AS dependencies

WORKDIR /app

# Copy requirements first (for better caching)
COPY requirements.txt .

# Install Python dependencies
RUN pip install --upgrade pip setuptools wheel && \
    pip install -r requirements.txt

# ============================================
# Stage 3: FFDec Installation
# ============================================
FROM dependencies AS ffdec

# Download and install FFDec (JPEXS Free Flash Decompiler)
ARG FFDEC_VERSION=21.0.1
RUN mkdir -p /opt/ffdec && \
    curl -L "https://github.com/jindrapetrik/jpexs-decompiler/releases/download/version${FFDEC_VERSION}/ffdec_${FFDEC_VERSION}.zip" \
    -o /tmp/ffdec.zip && \
    unzip /tmp/ffdec.zip -d /opt/ffdec && \
    rm /tmp/ffdec.zip && \
    chmod +x /opt/ffdec/ffdec.sh

ENV FFDEC_PATH=/opt/ffdec/ffdec.sh

# ============================================
# Stage 4: Development Image
# ============================================
FROM ffdec AS development

WORKDIR /app

# Install development dependencies
RUN pip install \
    pytest \
    pytest-cov \
    pytest-xdist \
    black \
    flake8 \
    mypy \
    bandit \
    isort

# Copy application code
COPY . .

# Create non-root user for security
RUN useradd -m -s /bin/bash svony && \
    chown -R svony:svony /app

USER svony

# Default command for development
CMD ["python", "main.py"]

# ============================================
# Stage 5: Production Image
# ============================================
FROM ffdec AS production

WORKDIR /app

# Copy only necessary files
COPY --from=dependencies /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY src/ ./src/
COPY main.py .
COPY config/ ./config/
COPY assets/ ./assets/

# Create non-root user
RUN useradd -m -s /bin/bash svony && \
    chown -R svony:svony /app && \
    mkdir -p /home/svony/.svony && \
    chown -R svony:svony /home/svony/.svony

USER svony

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import src.core.ffdec_extended; print('OK')" || exit 1

# Expose port if needed (for any future web interface)
EXPOSE 8080

# Production command
CMD ["python", "-O", "main.py"]

# ============================================
# Stage 6: Testing Image
# ============================================
FROM development AS testing

USER root

# Install additional test tools
RUN pip install \
    pytest-html \
    pytest-benchmark \
    hypothesis \
    coverage

USER svony

# Run tests by default
CMD ["pytest", "tests/", "-v", "--cov=src", "--cov-report=html"]
