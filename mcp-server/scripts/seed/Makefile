.PHONY: help export import migrate

# デフォルト設定
CONTAINER_NAME = ak-mcp-server
OUTPUT ?= patents_data.json
OVERWRITE ?= false
DRY_RUN ?= false

help: ## ヘルプを表示
	@echo "特許データのエクスポート/インポート用Makefileコマンド"
	@echo ""
	@echo "使い方:"
	@echo "  make <ターゲット> [パラメータ]"
	@echo ""
	@echo "ターゲット:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'
	@echo ""
	@echo "パラメータ:"
	@echo "  DB_URL      データベースURL（必須）"
	@echo "  OUTPUT      エクスポート時の出力ファイルパス（デフォルト: patents_data.json）"
	@echo "  INPUT       インポート時の入力ファイルパス（必須）"
	@echo "  OVERWRITE   インポート時に既存データを上書き（true/false、デフォルト: false）"
	@echo "  DRY_RUN     インポート時にドライラン（true/false、デフォルト: false）"
	@echo ""
	@echo "例:"
	@echo "  # マイグレーション"
	@echo "  make migrate DB_URL='postgresql://user:pass@host:5432/dbname'"
	@echo ""
	@echo "  # エクスポート"
	@echo "  make export DB_URL='postgresql://user:pass@host:5432/dbname'"
	@echo "  make export DB_URL='postgresql://user:pass@host:5432/dbname' OUTPUT='data/export.json'"
	@echo ""
	@echo "  # インポート"
	@echo "  make import DB_URL='postgresql://user:pass@host:5432/dbname' INPUT='patents_data.json'"
	@echo "  make import DB_URL='postgresql://user:pass@host:5432/dbname' INPUT='data/export.json' OVERWRITE=true"
	@echo "  make import DB_URL='postgresql://user:pass@host:5432/dbname' INPUT='data/export.json' DRY_RUN=true"

migrate: ## データベースマイグレーション実行（DB_URL指定）
	@if [ -z "$(DB_URL)" ]; then \
		echo "エラー: DB_URL を指定してください"; \
		echo "例: make migrate DB_URL='postgresql://user:pass@host:5432/dbname'"; \
		exit 1; \
	fi
	@echo "データベースマイグレーション実行中..."
	@echo "  DB_URL: $(DB_URL)"
	@docker exec -e DATABASE_URL="$(DB_URL)" $(CONTAINER_NAME) alembic upgrade head

export: ## 特許データをエクスポート（DB_URL, OUTPUT指定）
	@if [ -z "$(DB_URL)" ]; then \
		echo "エラー: DB_URL を指定してください"; \
		echo "例: make export DB_URL='postgresql://user:pass@host:5432/dbname'"; \
		exit 1; \
	fi
	@echo "特許データをエクスポート中..."
	@echo "  DB_URL: $(DB_URL)"
	@echo "  出力先: $(OUTPUT)"
	@docker exec $(CONTAINER_NAME) python /usr/src/app/scripts/seed/export_patent_data.py \
		--db-url "$(DB_URL)" \
		--output "$(OUTPUT)"

import: ## 特許データをインポート（DB_URL, INPUT指定）
	@if [ -z "$(DB_URL)" ]; then \
		echo "エラー: DB_URL を指定してください"; \
		echo "例: make import DB_URL='postgresql://user:pass@host:5432/dbname' INPUT='patents_data.json'"; \
		exit 1; \
	fi
	@if [ -z "$(INPUT)" ]; then \
		echo "エラー: INPUT を指定してください"; \
		echo "例: make import DB_URL='postgresql://user:pass@host:5432/dbname' INPUT='patents_data.json'"; \
		exit 1; \
	fi
	@echo "特許データをインポート中..."
	@echo "  DB_URL: $(DB_URL)"
	@echo "  入力元: $(INPUT)"
	@echo "  上書き: $(OVERWRITE)"
	@echo "  ドライラン: $(DRY_RUN)"
	@overwrite_flag=""; \
	if [ "$(OVERWRITE)" = "true" ]; then overwrite_flag="--overwrite"; fi; \
	dry_run_flag=""; \
	if [ "$(DRY_RUN)" = "true" ]; then dry_run_flag="--dry-run"; fi; \
	docker exec $(CONTAINER_NAME) python /usr/src/app/scripts/seed/import_patent_data.py \
		--db-url "$(DB_URL)" \
		--input "$(INPUT)" \
		$$overwrite_flag \
		$$dry_run_flag
