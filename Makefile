.PHONY: help setup up up-d down restart stop clean clean-volumes clean-reset \
        logs logs-follow logs-ai-agent logs-system-server logs-frontend logs-mcp-server logs-nginx \
        status health-check urls \
        shell-ai-agent shell-system-server shell-frontend shell-mcp-server shell-db shell-mcp-redis \
        db-psql db-migrate-status db-migrate-deploy db-reset \
        test-system-server test-ai-agent test-mcp test-all \
        lint-system-server lint-ai-agent lint-mcp format-ai-agent format-mcp \
        build-frontend build-system-server build-all \
        env-check setup-env

# デフォルトターゲット
.DEFAULT_GOAL := help

# 色定義
GREEN  := \033[0;32m
YELLOW := \033[1;33m
BLUE   := \033[0;34m
NC     := \033[0m # No Color

###############################################
# ヘルプ
###############################################

help: ## ヘルプを表示
	@echo ""
	@echo "$(BLUE)========================================$(NC)"
	@echo "$(BLUE)  AI Agent - Makefile$(NC)"
	@echo "$(BLUE)========================================$(NC)"
	@echo ""
	@echo "$(YELLOW)初回セットアップ:$(NC)"
	@echo "  $(GREEN)make setup$(NC)              環境変数セットアップ → Docker起動"
	@echo ""
	@echo "$(YELLOW)開発コマンド:$(NC)"
	@echo "  $(GREEN)make up$(NC)                 Docker起動（ビルド付き）"
	@echo "  $(GREEN)make up-d$(NC)               Docker起動（バックグラウンド）"
	@echo "  $(GREEN)make down$(NC)               Docker停止"
	@echo "  $(GREEN)make restart$(NC)            Docker再起動"
	@echo "  $(GREEN)make stop$(NC)               Docker一時停止"
	@echo ""
	@echo "$(YELLOW)ログ確認:$(NC)"
	@echo "  $(GREEN)make logs$(NC)               全サービスのログ表示"
	@echo "  $(GREEN)make logs-follow$(NC)        ログのリアルタイム監視"
	@echo "  $(GREEN)make logs-ai-agent$(NC)      AI Agent Serverのログ"
	@echo "  $(GREEN)make logs-system-server$(NC) System Serverのログ"
	@echo "  $(GREEN)make logs-frontend$(NC)      Frontendのログ"
	@echo "  $(GREEN)make logs-mcp-server$(NC)    MCP Serverのログ"
	@echo "  $(GREEN)make logs-nginx$(NC)         Nginxのログ"
	@echo ""
	@echo "$(YELLOW)ステータス確認:$(NC)"
	@echo "  $(GREEN)make status$(NC)             コンテナのステータス確認"
	@echo "  $(GREEN)make health-check$(NC)       ヘルスチェック"
	@echo "  $(GREEN)make urls$(NC)               各サービスのURL一覧"
	@echo ""
	@echo "$(YELLOW)コンテナ操作:$(NC)"
	@echo "  $(GREEN)make shell-ai-agent$(NC)     AI Agent Serverのシェル"
	@echo "  $(GREEN)make shell-system-server$(NC) System Serverのシェル"
	@echo "  $(GREEN)make shell-frontend$(NC)     Frontendのシェル"
	@echo "  $(GREEN)make shell-mcp-server$(NC)   MCP Serverのシェル"
	@echo "  $(GREEN)make shell-db$(NC)           DBコンテナのシェル"
	@echo ""
	@echo "$(YELLOW)データベース操作:$(NC)"
	@echo "  $(GREEN)make db-psql$(NC)            PostgreSQL (system-db) にアクセス"
	@echo "  $(GREEN)make db-migrate-status$(NC)  Prisma migration status"
	@echo "  $(GREEN)make db-migrate-deploy$(NC)  Prisma migration deploy (手動実行)"
	@echo "  $(GREEN)make db-reset$(NC)           DB完全リセット"
	@echo ""
	@echo "$(YELLOW)テスト:$(NC)"
	@echo "  $(GREEN)make test-system-server$(NC) System Serverのテスト"
	@echo "  $(GREEN)make test-ai-agent$(NC)      AI Agent Serverのテスト"
	@echo "  $(GREEN)make test-mcp$(NC)           MCP Serverのテスト"
	@echo "  $(GREEN)make test-all$(NC)           全テスト実行"
	@echo ""
	@echo "$(YELLOW)Lint/フォーマット:$(NC)"
	@echo "  $(GREEN)make lint-system-server$(NC) System Serverのlint"
	@echo "  $(GREEN)make lint-ai-agent$(NC)      AI Agent Serverのlint"
	@echo "  $(GREEN)make lint-mcp$(NC)           MCP Serverのlint"
	@echo "  $(GREEN)make format-ai-agent$(NC)    AI Agent Serverのフォーマット"
	@echo "  $(GREEN)make format-mcp$(NC)         MCP Serverのフォーマット"
	@echo ""
	@echo "$(YELLOW)ビルド:$(NC)"
	@echo "  $(GREEN)make build-frontend$(NC)     Frontendのビルド"
	@echo "  $(GREEN)make build-system-server$(NC) System Serverのビルド"
	@echo "  $(GREEN)make build-all$(NC)          全サービスのビルド"
	@echo ""
	@echo "$(YELLOW)クリーンアップ:$(NC)"
	@echo "  $(GREEN)make clean$(NC)              コンテナ削除（ボリューム保持）"
	@echo "  $(GREEN)make clean-volumes$(NC)      コンテナ＋ボリューム完全削除"
	@echo "  $(GREEN)make clean-reset$(NC)        完全削除 → 再起動"
	@echo ""
	@echo "$(YELLOW)環境変数:$(NC)"
	@echo "  $(GREEN)make env-check$(NC)          .envファイルの存在確認"
	@echo "  $(GREEN)make setup-env$(NC)          環境変数の対話的セットアップ"
	@echo ""

###############################################
# 初回セットアップ
###############################################

setup: ## 初回セットアップ（環境変数 → Docker起動）
	@echo "$(BLUE)========================================$(NC)"
	@echo "$(BLUE)  初回セットアップを開始します$(NC)"
	@echo "$(BLUE)========================================$(NC)"
	@echo ""
	@./scripts/setup-env.sh
	@echo ""
	@echo "$(BLUE)========================================$(NC)"
	@echo "$(BLUE)  Docker Composeを起動します$(NC)"
	@echo "$(BLUE)========================================$(NC)"
	@echo ""
	@docker-compose up --build -d
	@echo ""
	@echo "$(GREEN)========================================$(NC)"
	@echo "$(GREEN)  セットアップ完了！$(NC)"
	@echo "$(GREEN)========================================$(NC)"
	@echo ""
	@make urls
	@echo ""
	@echo "$(YELLOW)ログを確認する場合:$(NC)"
	@echo "  $(GREEN)make logs$(NC)"
	@echo ""

setup-env: ## 環境変数の対話的セットアップ
	@./scripts/setup-env.sh

env-check: ## .envファイルの存在確認
	@echo "$(BLUE).envファイルの存在確認:$(NC)"
	@echo ""
	@if [ -f frontend/.env ]; then \
		echo "$(GREEN)✓ frontend/.env$(NC)"; \
	else \
		echo "$(YELLOW)✗ frontend/.env (未作成)$(NC)"; \
	fi
	@if [ -f system-server/.env ]; then \
		echo "$(GREEN)✓ system-server/.env$(NC)"; \
	else \
		echo "$(YELLOW)✗ system-server/.env (未作成)$(NC)"; \
	fi
	@if [ -f ai-agent-server/.env ]; then \
		echo "$(GREEN)✓ ai-agent-server/.env$(NC)"; \
	else \
		echo "$(YELLOW)✗ ai-agent-server/.env (未作成)$(NC)"; \
	fi
	@if [ -f mcp-server/.env ]; then \
		echo "$(GREEN)✓ mcp-server/.env$(NC)"; \
	else \
		echo "$(YELLOW)✗ mcp-server/.env (未作成)$(NC)"; \
	fi
	@echo ""

###############################################
# Docker Compose操作
###############################################

up: ## Docker起動（ビルド付き）
	@docker-compose up --build

up-d: ## Docker起動（バックグラウンド）
	@docker-compose up --build -d
	@echo ""
	@echo "$(GREEN)Docker Composeをバックグラウンドで起動しました$(NC)"
	@echo ""
	@make urls

down: ## Docker停止
	@docker-compose down

restart: ## Docker再起動
	@docker-compose restart
	@echo ""
	@echo "$(GREEN)Docker Composeを再起動しました$(NC)"

stop: ## Docker一時停止
	@docker-compose stop

###############################################
# ログ確認
###############################################

logs: ## 全サービスのログ表示
	@docker-compose logs

logs-follow: ## ログのリアルタイム監視
	@docker-compose logs -f

logs-ai-agent: ## AI Agent Serverのログ
	@docker-compose logs -f ai-agent-server

logs-system-server: ## System Serverのログ
	@docker-compose logs -f system-server

logs-frontend: ## Frontendのログ
	@docker-compose logs -f frontend

logs-mcp-server: ## MCP Serverのログ
	@docker-compose logs -f mcp-server

logs-nginx: ## Nginxのログ
	@docker-compose logs -f nginx

###############################################
# ステータス確認
###############################################

status: ## コンテナのステータス確認
	@docker-compose ps

health-check: ## ヘルスチェック
	@echo "$(BLUE)各サービスのヘルスチェック:$(NC)"
	@echo ""
	@echo "$(YELLOW)System Server:$(NC)"
	@curl -s http://localhost:3755/ || echo "$(YELLOW)System Server: 未起動$(NC)"
	@echo ""
	@echo "$(YELLOW)AI Agent Server:$(NC)"
	@curl -s http://localhost:8222/ || echo "$(YELLOW)AI Agent Server: 未起動$(NC)"
	@echo ""
	@echo "$(YELLOW)MCP Server:$(NC)"
	@curl -s http://localhost:8030/health || echo "$(YELLOW)MCP Server: 未起動$(NC)"
	@echo ""
	@echo "$(YELLOW)Frontend:$(NC)"
	@curl -s http://localhost:3333/ > /dev/null && echo "$(GREEN)Frontend: OK$(NC)" || echo "$(YELLOW)Frontend: 未起動$(NC)"
	@echo ""

urls: ## 各サービスのURL一覧
	@echo ""
	@echo "$(BLUE)========================================$(NC)"
	@echo "$(BLUE)  各サービスのアクセスURL$(NC)"
	@echo "$(BLUE)========================================$(NC)"
	@echo ""
	@echo "  $(GREEN)Frontend:$(NC)           http://localhost:3333"
	@echo "  $(GREEN)System Server:$(NC)      http://localhost:3755"
	@echo "  $(GREEN)System Server API:$(NC)  http://localhost:3755/ui (Swagger UI)"
	@echo "  $(GREEN)AI Agent Server:$(NC)    http://localhost:8222"
	@echo "  $(GREEN)AI Agent Server API:$(NC) http://localhost:8222/docs (FastAPI Docs)"
	@echo "  $(GREEN)MCP Server:$(NC)         http://localhost:8030"
	@echo "  $(GREEN)MCP Server API:$(NC)     http://localhost:8030/docs (Swagger UI)"
	@echo "  $(GREEN)PostgreSQL (system):$(NC) localhost:8755"
	@echo "  $(GREEN)PostgreSQL (patent):$(NC) localhost:8756"
	@echo "  $(GREEN)PostgreSQL (word):$(NC)   localhost:8757"
	@echo "  $(GREEN)Redis (MCP):$(NC)        localhost:6380"
	@echo ""

###############################################
# コンテナ操作
###############################################

shell-ai-agent: ## AI Agent Serverのシェル
	@docker-compose exec ai-agent-server /bin/bash

shell-system-server: ## System Serverのシェル
	@docker-compose exec system-server /bin/sh

shell-frontend: ## Frontendのシェル
	@docker-compose exec frontend /bin/sh

shell-mcp-server: ## MCP Serverのシェル
	@docker-compose exec mcp-server /bin/bash

shell-db: ## DBコンテナのシェル
	@docker-compose exec db /bin/bash

shell-mcp-redis: ## MCP Redisのシェル
	@docker-compose exec mcp-redis /bin/sh

###############################################
# データベース操作
###############################################

db-psql: ## PostgreSQL (system-db) にアクセス
	@docker-compose exec db psql -U ai-agent-user -d ai-agent-db

db-migrate-status: ## Prisma migration status
	@docker-compose exec system-server npx prisma migrate status

db-migrate-deploy: ## Prisma migration deploy (手動実行)
	@docker-compose exec system-server npx prisma migrate deploy

db-reset: ## DB完全リセット
	@echo "$(YELLOW)警告: DBを完全にリセットします。データは全て削除されます。$(NC)"
	@read -p "続行しますか? [y/N]: " confirm && [ "$$confirm" = "y" ] || exit 1
	@docker-compose down -v
	@docker-compose up -d db
	@sleep 5
	@docker-compose exec system-server npx prisma migrate deploy
	@echo "$(GREEN)DBリセット完了$(NC)"

###############################################
# テスト
###############################################

test-system-server: ## System Serverのテスト
	@docker-compose exec system-server npm test

test-ai-agent: ## AI Agent Serverのテスト
	@docker-compose exec ai-agent-server uv run pytest

test-mcp: ## MCP Serverのテスト
	@cd mcp-server && make test

test-all: ## 全テスト実行
	@echo "$(BLUE)System Serverのテスト:$(NC)"
	@make test-system-server
	@echo ""
	@echo "$(BLUE)AI Agent Serverのテスト:$(NC)"
	@make test-ai-agent
	@echo ""
	@echo "$(BLUE)MCP Serverのテスト:$(NC)"
	@make test-mcp
	@echo ""
	@echo "$(GREEN)全テスト完了$(NC)"

###############################################
# Lint/フォーマット
###############################################

lint-system-server: ## System Serverのlint
	@docker-compose exec system-server npm run lint

lint-ai-agent: ## AI Agent Serverのlint
	@docker-compose exec ai-agent-server uv run ruff check .

lint-mcp: ## MCP Serverのlint
	@cd mcp-server && make check-format

format-ai-agent: ## AI Agent Serverのフォーマット
	@docker-compose exec ai-agent-server uv run ruff format .
	@docker-compose exec ai-agent-server uv run ruff check --fix .

format-mcp: ## MCP Serverのフォーマット
	@cd mcp-server && make run-format

###############################################
# ビルド
###############################################

build-frontend: ## Frontendのビルド
	@docker-compose exec frontend npm run build

build-system-server: ## System Serverのビルド
	@docker-compose exec system-server npm run build

build-all: ## 全サービスのビルド
	@echo "$(BLUE)Frontendのビルド:$(NC)"
	@make build-frontend
	@echo ""
	@echo "$(BLUE)System Serverのビルド:$(NC)"
	@make build-system-server
	@echo ""
	@echo "$(GREEN)全ビルド完了$(NC)"

###############################################
# クリーンアップ
###############################################

clean: ## コンテナ削除（ボリューム保持）
	@docker-compose down

clean-volumes: ## コンテナ＋ボリューム完全削除
	@echo "$(YELLOW)警告: コンテナとボリュームを完全削除します。DBデータも削除されます。$(NC)"
	@read -p "続行しますか? [y/N]: " confirm && [ "$$confirm" = "y" ] || exit 1
	@docker-compose down -v
	@echo "$(GREEN)クリーンアップ完了$(NC)"

clean-reset: ## 完全削除 → 再起動
	@make clean-volumes
	@make up-d
