# Repository Guidelines

## Project Structure & Module Organization

- `frontend/` – Vite + React client; feature routes under `src/router`, UI building blocks in `src/components`, Tailwind styles colocated.
- `system-server/` – Hono + TypeScript API; Prisma schema in `src/vendors/prisma/schema.prisma`, handlers under `src/apis`, logic/services split by domain, tests under `src/tests/{unit,integration}`.
- `ai-agent-server/` – FastAPI/Semantic Kernel orchestrator; core skills in `ai_agents/` and `services/`, prompt assets in `prompts/`, pytest suites in `tests/`.
- `mcp-server/` – FastAPI-based MCP tool host; `app/` for routers, `alembic/` migrations, `seeds/` and `scripts/seed` for patent bootstrap; tests mirror backend layout.
- `docs/`, `infra/`, and `docker-compose.yml` cover cross-cutting specs plus Postgres/Redis wiring.

## Build, Test, and Development Commands

- `pnpm install` (root) installs Husky; run `pnpm install` again inside `frontend`, `system-server`, `ai-agent-server`, and `mcp-server` to fetch service deps.
- `docker-compose up --build` runs the full stack; add `docker-compose down -v` when DB schemas or seed data change.
- `pnpm run build` compiles both TypeScript services; use `cd frontend && pnpm dev`, `cd system-server && pnpm dev`, or `uvicorn main:app --reload` inside each Python server for tight loops.
- Lint via `pnpm lint` (TS) plus `ruff --fix`/`black .` for Python.

## Coding Style & Naming Conventions

- TypeScript/React code uses service ESLint configs: 2-space indentation, PascalCase components (`AgentDashboard.tsx`), camelCase hooks/utils, and colocated Tailwind classes.
- Server TypeScript uses DTOs in `src/types` plus Prisma-generated types; keep helpers pure and unit-testable.
- Python follows Black + Ruff (88 chars) with import sorting; prefer dependency injection via FastAPI routers/services over module-level globals.

## Testing Guidelines

- Run `pytest` inside `ai-agent-server` and `mcp-server`; follow the enforced `test_*.py` pattern, use `@pytest.mark.unit/integration`, and re-enable the commented `--cov ... --cov-fail-under=80` flags when touching agent logic.
- `system-server` uses Vitest: `pnpm test` for the whole suite, `pnpm test:unit`/`test:integration` for scoped runs, `pnpm test:coverage` for the V8 report. Place specs beside the code or under `src/tests`.
- Frontend automation is not yet wired; add Vitest + Testing Library specs named `ComponentName.test.tsx` and mock network calls to keep runs hermetic.

## Commit & Pull Request Guidelines

- Husky enforces Conventional Commits with Japanese prefixes (`add:`, `fix:`, `docs:`, etc.). Example: `git commit -m "add: 特許検索バーを追加"`.
- Before pushing, run `pnpm lint`, the relevant tests, and any needed `docker-compose` rebuilds; pre-push hooks already rebuild `frontend` and `system-server`.
- Pull requests should explain scope, affected services, env/config deltas, and include issue links plus screenshots or log excerpts for UI/API changes.
