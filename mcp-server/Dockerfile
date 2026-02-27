# FastAPI-MCP Server Production Dockerfile
# For Cloud Run deployment and production use
FROM continuumio/miniconda3

# Set work directory
WORKDIR /usr/src/app

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
# Add conda environment to PATH
ENV PATH=/opt/conda/envs/fastapi-mcp/bin:$PATH
# Set production mode by default
ENV APP_ENV=production

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    curl \
    netcat-openbsd \
    tesseract-ocr \
    tesseract-ocr-eng \
    tesseract-ocr-jpn \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libgl1-mesa-glx \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Create conda environment
RUN conda create -n fastapi-mcp python=3.11 -y \
    && conda clean -afy

# Activate environment in shell
RUN echo "source activate fastapi-mcp" > ~/.bashrc

# Create directories for FastAPI-MCP
RUN mkdir -p /usr/src/app/data \
    && mkdir -p /usr/src/app/logs

# Copy dependency files
COPY ./pyproject.toml ./uv.lock* /usr/src/app/

# Install Python dependencies (production only, no dev dependencies)
RUN /bin/bash -c "source activate fastapi-mcp && \
    pip install --upgrade pip setuptools wheel && \
    pip install uv && \
    uv sync --frozen"

# Ensure .venv/bin is in PATH for uv-created virtual environment
ENV PATH=/usr/src/app/.venv/bin:$PATH

# Copy application source code
COPY ./app /usr/src/app/app
COPY ./docker /usr/src/app/docker
COPY ./alembic /usr/src/app/alembic
COPY ./alembic.ini /usr/src/app/alembic.ini

# Setup entrypoint script permissions
RUN chmod +x /usr/src/app/docker/app/entrypoint.sh

# Create non-root user for security
RUN groupadd -r app && useradd -r -g app app && \
    chown -R app:app /usr/src/app

# Switch to non-root user
USER app

# Expose port
EXPOSE 8000

# Use unified entrypoint (supports both development and production)
CMD ["/usr/src/app/docker/app/entrypoint.sh"]
