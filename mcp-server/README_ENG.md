# MCP Server - Model Context Protocol Server

A flexible and extensible **Model Context Protocol (MCP) server** built with FastAPI. This server acts as a bridge between AI agents and various backend services, providing tools and resources for patent search, data processing, and AI-powered analysis.

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Server](#running-the-server)
- [API Documentation](#api-documentation)
- [Database & Migrations](#database--migrations)
- [Testing](#testing)
- [Deployment](#deployment)
- [Development Workflow](#development-workflow)
- [Troubleshooting](#troubleshooting)

## 🚀 Overview

The MCP Server serves as a centralized hub for:

- **Tool Execution**: Expose complex business logic as tools accessible to AI agents
- **Resource Management**: Provide access to data sources and external services
- **Data Integration**: Bridge between multiple data providers (Google Cloud, Azure, AWS)
- **Patent Processing**: Specialized endpoints for patent search, analysis, and extraction
- **Authentication & Security**: IP-based, JWT, API key, or no authentication (configurable)
- **Stateless Design**: Optimized for cloud-native deployment with graceful shutdown

## 🏗️ Architecture

### High-Level Design

```
┌─────────────────────────────────────┐
│     FastAPI-MCP Application         │
├─────────────────────────────────────┤
│  Middleware Layer                   │
│  - CORS                             │
│  - IP Restriction                   │
│  - Error Handling                   │
├─────────────────────────────────────┤
│  API Routes (V1)                    │
│  - Application Layer                │
│  - Domain Logic                     │
│  - Data Access Layer                │
├─────────────────────────────────────┤
│  External Integrations              │
│  - Google Cloud (BigQuery, GCS)     │
│  - Azure (Cognitive Search, Blob)   │
│  - AWS (S3, etc.)                   │
│  - OpenAI (GPT models)              │
│  - Redis (Caching)                  │
└─────────────────────────────────────┘
```

### Technology Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| Framework | FastAPI | ≥0.104.0 |
| MCP Support | fastapi-mcp | ≥0.4.0 |
| ASGI Server | uvicorn | ≥0.24.0 |
| Production Server | gunicorn | ≥21.2.0 |
| Database ORM | SQLAlchemy | ≥2.0.0 |
| Database Driver | asyncpg / psycopg2 | ≥2.9.0 |
| Cloud: Google | google-cloud-* | Latest |
| Cloud: Azure | azure-* | Latest |
| Cloud: AWS | boto3 | Latest |
| Auth | PyJWT, passlib | Latest |
| PDF Processing | pymupdf, pytesseract | Latest |

## 📁 Project Structure

```
mcp-server/
├── app/                          # Main application package
│   ├── api/                      # API routes and endpoints
│   │   ├── api_v1/               # Version 1 API
│   │   ├── application/          # Application layer services
│   │   ├── domain/               # Domain models and business logic
│   │   ├── infra/                # Infrastructure layer (DB, external APIs)
│   │   ├── presentation/         # Request/response models
│   │   └── di/                   # Dependency injection
│   ├── core/                     # Core configurations
│   │   ├── config.py             # Environment and settings
│   │   ├── error_handlers.py     # Global error handling
│   │   └── redis_connection.py   # Redis integration
│   ├── decorators/               # Custom decorators (auth, logging, etc.)
│   ├── enums/                    # Enumeration types
│   ├── middlewares/              # Custom middleware
│   │   └── IPRestrictionMiddleware
│   ├── models/                   # Database models (SQLAlchemy)
│   ├── utils/                    # Utility functions
│   └── main.py                   # FastAPI app initialization
├── alembic/                      # Database migrations (if using)
├── scripts/                      # Utility and setup scripts
│   ├── seed/                     # Database seeding scripts
│   ├── patent_import/            # Patent data import utilities
│   ├── benchmark/                # Performance benchmarking
│   ├── mcp_client/               # MCP client for testing
│   └── ...
├── tests/                        # Test suite
│   ├── api/                      # API endpoint tests
│   ├── core/                     # Core functionality tests
│   ├── infra/                    # Infrastructure tests
│   ├── conftest.py              # Pytest configuration
│   └── ...
├── seeds/                        # Database seed data
├── docker/                       # Docker-related files
├── keys/                         # Credential files (git-ignored)
├── main.py                       # Entry point
├── pyproject.toml                # Python dependencies
├── Dockerfile                    # Production container
├── Dockerfile.dev                # Development container
├── docker-compose.yml            # Local development environment
├── .env.example                  # Environment template
├── alembic.ini                   # Alembic configuration
├── Makefile                      # Common commands
└── README.md                     # This file
```

## 📋 Prerequisites

- **Python**: ≥3.11
- **Docker**: Latest (for containerized development)
- **Docker Compose**: ≥2.0
- **UV** (Python package manager): Recommended for faster dependency resolution
- **PostgreSQL**: ≥13 (for database operations)
- **Redis**: ≥6.0 (optional, for caching)

### Cloud Credentials

The server integrates with multiple cloud providers. Ensure you have:

- **Google Cloud**: Service account JSON file (`credentials/google-service-account.json`)
- **Azure**: Entra ID credentials and connection strings
- **AWS**: IAM credentials in environment variables
- **OpenAI**: API key for GPT models
## 🔧 Installation

### 1. Clone the Repository
### 1. Clone the Repository

Copy the example configuration:

```bash
cp .env.example .env
```

Edit `.env` and configure:

```env
# Server Configuration
MCP_SERVER_NAME=MCP Server
MCP_PORT=8030
APP_ENV=development

# Authentication (options: none, ip, jwt, api_key)
AUTH_METHOD=none
MCP_REQUIRE_AUTH=false

# Database
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/mcp_db

# Redis (optional)
REDIS_URL=redis://localhost:6379/0

# Cloud Credentials
GOOGLE_APPLICATION_CREDENTIALS=credentials/main-design-387806-3c74c0c2745e.json
AZURE_SEARCH_SERVICE_ENDPOINT=https://<your-service>.search.windows.net
AZURE_SEARCH_ADMIN_KEY=<your-key>
```

### 3. Install Dependencies (Local Development)

Using UV (recommended):

```bash
cd mcp-server
uv sync --all-extras --dev
```

Or using pip:

```bash
cd mcp-server
pip install -e ".[dev]"
```

## ⚙️ Configuration

### Core Settings (`app/core/config.py`)

The application uses Pydantic v2 for configuration management:

```python
class Settings(BaseSettings):
    # Server
    MCP_SERVER_NAME: str = "MCP Server"
    MCP_PORT: int = 8030
    MCP_HOST: str = "0.0.0.0"
    
    # Authentication
    AUTH_METHOD: str = "none"  # none | ip | jwt | api_key
    MCP_REQUIRE_AUTH: bool = False
    
    # Database
    DATABASE_URL: str
    
    # Redis
    REDIS_URL: Optional[str] = None
    
    # Logging
    LOG_LEVEL: str = "info"
```

### Authentication Methods

#### 1. IP-Based Restriction

```env
AUTH_METHOD=ip
ALLOWED_IPS_STR=127.0.0.1,192.168.0.0/16
TRUST_PROXY_HEADERS=false
```

#### 2. JWT Authentication

```env
AUTH_METHOD=jwt
JWT_SECRET_KEY=your-secret-key
JWT_ALGORITHM=HS256
```

#### 3. API Key Authentication

```env
AUTH_METHOD=api_key
API_KEY=your-api-key
```

#### 4. No Authentication (Development)

```env
AUTH_METHOD=none
```

## 🚀 Running the Server

### Using Docker Compose (Recommended for Development)

**Start all services (API, Database, Redis):**

```bash
make env-up-all
# or
docker-compose up --build -d
```

**Start only the MCP server:**

```bash
make env-up-app-d
```

**Check server status:**

```bash
docker-compose logs -f app
```

**Stop services:**

```bash
make env-down
```

### Local Development (Without Docker)

Ensure PostgreSQL and Redis are running, then:

```bash
# Using the Makefile
make run-local

# Or directly with uvicorn
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Production Deployment

Using Gunicorn with multiple workers:

```bash
gunicorn \
  -w 4 \
  -b 0.0.0.0:8000 \
  --worker-class uvicorn.workers.UvicornWorker \
  app.main:app
```

## 📚 API Documentation

### Swagger UI

Once the server is running, access the interactive API documentation:

```
http://localhost:8000/docs
```

### ReDoc

Alternative API documentation:

```
http://localhost:8000/redoc
```

### Health Check Endpoint

```bash
curl http://localhost:8000/health
# Returns: {"status": "ok"}
```

### MCP Endpoint

The main MCP endpoint for tool calls:

```
POST /mcp
```

**Example request:**

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/list",
  "params": {}
}
```

## 🗄️ Database & Migrations

### Database Setup (Legacy - Currently Stateless)

The server is designed to be stateless, but can integrate with a PostgreSQL database for persistent storage.

**Connection string format:**

```
postgresql+asyncpg://user:password@host:5432/database_name
```

### Creating Migrations

If you modify database models:

```bash
# Generate a new migration
make db-rev-generate MSG="add new_column to users table"

# Apply migrations
make db-migration

# Downgrade to previous revision
make db-rev-downgrade REV=<revision_number>
```

### Using Alembic Directly

```bash
# In the container
docker-compose exec app alembic upgrade head

# Locally (if uvicorn installed)
alembic upgrade head
alembic revision --autogenerate -m "Migration message"
```

## 🧪 Testing

### Running Tests

**Run all tests:**

```bash
pytest
```

**Run with coverage:**

```bash
pytest --cov=app --cov-report=html
```

**Run specific test category:**

```bash
# Unit tests only
pytest -m unit

# Integration tests only
pytest -m integration

# API tests
pytest tests/api/
```

### Test Structure

```
tests/
├── api/               # API endpoint tests
├── core/              # Configuration and utility tests
├── infra/             # Database and external service tests
├── conftest.py        # Pytest fixtures and configuration
└── ...
```

### Coverage Requirements

The project aims for ≥80% code coverage. Run coverage checks:

```bash
pytest --cov=app --cov-fail-under=80
```

## 🐳 Docker & Containerization

### Build Docker Image

```bash
# Development image
docker build -f Dockerfile.dev -t mcp-server:latest .

# Production image
docker build -f Dockerfile -t mcp-server:prod .
```

### Docker Compose Services

The `docker-compose.yml` defines:

- **app**: MCP Server (FastAPI)
- **postgres**: PostgreSQL database (if needed)
- **redis**: Redis cache (optional)
- **test-client**: Testing container

### Environment-Specific Setup

- **Development**: Uses auto-reload, detailed logging
- **Production**: Optimized for performance, uses Gunicorn

## 🔄 Development Workflow

### 1. Create a Feature Branch

```bash
git checkout -b feature/my-new-tool
```

### 2. Make Changes

```bash
# Edit files in app/api/api_v1/, app/domain/, etc.
```

### 3. Format and Lint

```bash
# Check code style
make check-format

# Auto-fix formatting
make format

# Run linter
ruff check .
```

### 4. Test Your Changes

```bash
pytest tests/api/test_my_feature.py -v
```

### 5. Commit Following Conventional Commits

```bash
git commit -m "add: new patent search tool"
git commit -m "fix: MCP endpoint validation"
```

### 6. Push and Create Pull Request

```bash
git push origin feature/my-new-tool
```

## 🛠️ Common Make Commands

```bash
# Environment Management
make env-up-all              # Start all services
make env-up-app-d            # Start MCP server in detached mode
make env-down                # Stop all services
make env-reload-all          # Reload all services
make env-down-v              # Remove volumes

# Running
make run-local               # Run server locally
make app-logs                # View server logs

# Testing
make check-format            # Check code format
make format                  # Auto-format code

# Database
make db-migration            # Apply database migrations
make db-rev-generate MSG="..."  # Create migration

# Development
make exec-bash               # Open shell in container
make pkg-install-local       # Install dependencies locally
```

## 🚨 Troubleshooting

### Issue: Port 8000 Already in Use

```bash
# Find process using port 8000
lsof -i :8000

# Kill the process
kill -9 <PID>

# Or use a different port
MCP_PORT=8001 make run-local
```

### Issue: PostgreSQL Connection Failed

```bash
# Check if PostgreSQL is running
docker-compose ps

# View PostgreSQL logs
docker-compose logs postgres

# Restart PostgreSQL
docker-compose restart postgres
```

### Issue: Redis Connection Warning

Redis is optional. If you see connection warnings:

```env
REDIS_URL=  # Leave empty to disable
```

### Issue: Missing Cloud Credentials

Ensure the credential files are in the correct location:

```
mcp-server/credentials/
├── main-design-387806-3c74c0c2745e.json  (Google Cloud)
└── ...
```

Or set environment variables:

```bash
export GOOGLE_APPLICATION_CREDENTIALS=path/to/credentials.json
export AZURE_SEARCH_ADMIN_KEY=your-key
```

### Issue: Tests Failing Locally

```bash
# Clear cache
rm -rf .pytest_cache __pycache__

# Reinstall dependencies
uv sync --all-extras --dev --refresh

# Run tests with verbose output
pytest -vv tests/
```

## 📖 Additional Resources

- **FastAPI Documentation**: https://fastapi.tiangolo.com/
- **Model Context Protocol**: https://modelcontextprotocol.io/
- **SQLAlchemy ORM**: https://docs.sqlalchemy.org/
- **Alembic Migrations**: https://alembic.sqlalchemy.org/
- **Pydantic Documentation**: https://docs.pydantic.dev/

## 🤝 Contributing

1. Follow the Conventional Commits convention with Japanese prefixes
2. Ensure all tests pass: `pytest --cov=app --cov-fail-under=80`
3. Format code: `make check-format && make format`
4. Update documentation for API changes
5. Link related issues in pull request

## 📝 License

MIT License - See LICENSE file for details

---

**Last Updated**: January 2026  
**Maintained By**: AI Agent Company Team


app/
├── main.py                           # MCP mount point
├── api/
│   ├── api_v1/
│   │   ├── router.py                # Main API router (includes MCP)
│   │   └── mcp/                     # MCP-specific endpoints
│   │       ├── router.py            # MCP main router
│   │       └── routers/             # Individual tool routers
│   │           ├── chat_ai.py       # Chat AI tools
│   │           ├── patent_analysis.py # Patent tools
│   │           ├── text_processing.py # Text tools
│   │           └── rag_tools.py     # Your RAG tools
│   ├── application/                 # Business logic layer
│   │   ├── usecases/
│   │   │   └── mcp/                # MCP-specific use cases
│   │   │       ├── chat_ai_usecase.py
│   │   │       ├── patent_clearance_usecase.py
│   │   │       └── rag_inquiry_usecase.py
│   │   └── services/               # Application services
│   │       ├── embedding_service.py
│   │       ├── vector_search_service.py
│   │       └── rag_service.py
│   └── infra/                      # Infrastructure layer
│       └── adapters/               # External service adapters
│           ├── azure_openai_adapter.py
│           └── azure_search_adapter.py
