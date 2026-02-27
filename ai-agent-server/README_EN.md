# AI Agent

[![CI](https://github.com/crowdchem/ai-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/crowdchem/ai-agent/actions/workflows/ci.yml)
[![CodeQL](https://github.com/crowdchem/ai-agent/actions/workflows/codeql.yml/badge.svg)](https://github.com/crowdchem/ai-agent/actions/workflows/codeql.yml)

## Overview

AI Agent Application built with modern web technologies and AI capabilities.

## Directory Structure

```bash
ai-agent % tree -L 1
.
├── README.md
├── ai-agent-server # AI Agent Server
├── docker-compose.yml # Docker Compose File
├── docs
├── frontend # Frontend
├── mcp-server # MCP Server: Provides Tools (Functions) for AI Agent
└── system-server # System Server

6 directories, 2 files
```

## Tech Stack

- **Frontend**: React, Vite, TypeScript, TailwindCSS, ReactMarkdown
- **Backend**: FastAPI, Semantic Kernel
- **AI**: Azure OpenAI API
- **Database**: PostgreSQL

## Quick Start

### Initial Setup (Recommended: Using Makefile)

**Easiest method** - Complete environment setup with a single command:

```bash
make setup
```

This command automatically:
1. Sets up environment variables (creates `.env` files for each service)
2. Starts Docker Compose (including build)
3. Runs DB migrations (system-server)

**⚠️ Required Configuration**: Edit these files after setup:

**MCP Server** (`mcp-server/.env`):
- `AZURE_OPENAI_ENDPOINT`
- `AZURE_OPENAI_API_KEY`
- `BIGQUERY_PROJECT_ID`
- `GOOGLE_APPLICATION_CREDENTIALS`

### Common Makefile Commands

```bash
# Help
make help                    # Show all available commands

# Docker Operations
make up                      # Start in foreground
make up-d                    # Start in background
make down                    # Stop services
make restart                 # Restart services

# Logs
make logs                    # Show all service logs
make logs-follow             # Real-time log monitoring
make logs-ai-agent           # AI Agent Server logs
make logs-system-server      # System Server logs

# Status & URLs
make status                  # Check container status
make urls                    # List service URLs

# Database
make db-psql                 # Access PostgreSQL
make db-migrate-status       # Check migration status

# Testing
make test-all                # Run all tests
make test-system-server      # System Server tests

# Cleanup
make clean                   # Remove containers
make clean-volumes           # Remove containers + volumes
make clean-reset             # Complete reset + restart
```

### Manual Setup (Alternative)

If not using Makefile:

```bash
# 1. Install root dependencies (includes Husky setup)
pnpm install

# 2. Install service dependencies
cd system-server && pnpm install && cd ..
cd frontend && pnpm install && cd ..

# 3. Create environment files
cp frontend/.env.example frontend/.env
cp system-server/.env.example system-server/.env
cp ai-agent-server/.env.example ai-agent-server/.env
cp mcp-server/.env.example mcp-server/.env

# 4. Edit environment variables (especially Azure OpenAI settings)

# 5. Start with Docker Compose
docker-compose up --build
```

### Direct Docker Commands

```bash
# Start development environment
docker-compose up --build

# Reset environment (delete volumes) & restart
docker-compose down -v && docker-compose up --build

# Reset only Frontend & restart
docker-compose down frontend -v && docker-compose up --build frontend
```

## Git Hooks (Husky)

This project uses Husky for automated code quality checks:

### commit-msg
Validates commit messages follow Conventional Commits (Japanese format).

**Available prefixes**:
- `add:` - New feature
- `fix:` - Bug fix
- `update:` - Feature update
- `docs:` - Documentation
- `style:` - Code style
- `refactor:` - Refactoring
- `test:` - Tests
- `chore:` - Build/tools
- `perf:` - Performance
- `ci:` - CI/CD
- `revert:` - Revert changes

### pre-commit
Runs lint checks on changed files only (lint-staged):
- **Frontend**: ESLint
- **System Server**: ESLint
- **AI Agent Server**: ruff + black
- **MCP Server**: ruff + black

### pre-push
Validates Frontend and System Server builds before push.

## Patent Database Setup

Import patent seed data (`/mcp-server/seeds/patents/patent_seed_data.json`) into `patent-db`.

### Prerequisites
- All services running (`docker-compose up --build`)
- `patent-db` service operational

### Steps

#### 1. Run Migration (First time only)
```bash
cd mcp-server/scripts/seed
make migrate DB_URL='postgresql://postgres:postgres@patent-db:5432/patent-db'
```

#### 2. Import Seed Data
```bash
make import DB_URL='postgresql://postgres:postgres@patent-db:5432/patent-db' INPUT='seeds/patents/patent_seed_data.json'
```

#### 3. Verify Data (Optional)
```bash
# Connect to patent-db container
docker-compose exec patent-db psql -U postgres -d patent-db

# Check patent data count
patent-db=# SELECT COUNT(*) FROM patents;

# Exit
patent-db=# \q
```

### Import Options

**Overwrite existing data**:
```bash
make import DB_URL='postgresql://postgres:postgres@patent-db:5432/patent-db' INPUT='seeds/patents/patent_seed_data.json' OVERWRITE=true
```

**Dry run (check only)**:
```bash
make import DB_URL='postgresql://postgres:postgres@patent-db:5432/patent-db' INPUT='seeds/patents/patent_seed_data.json' DRY_RUN=true
```

### Notes
- See `/mcp-server/scripts/seed/README.md` for detailed options
- Seed data contains 273 patent records
- Import uses transactions with automatic rollback on errors

## References

1. [AI Agent Framework Semantic Kernel Introduction](https://zenn.dev/microsoft/articles/5da423a6846fe5)
2. [DeepResearch Implementation](https://github.com/microsoft/DeepResearch)