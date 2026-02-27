# Makefile（特許データ投入）

.DEFAULT_GOAL := help

# ターゲットリストを自動生成
TARGET_LIST=$(shell egrep -o ^[a-zA-Z_-]+: $(MAKEFILE_LIST) | sed 's/://')

# すべてのターゲットを.PHONYに登録
.PHONY: $(TARGET_LIST)

# --------------------------------------
# Help
# --------------------------------------
help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-30s\033[0m %s\n", $$1, $$2}'

# --------------------------------------
# Local Environment
# --------------------------------------
run: ## Run batch ingest job (usage: make run PREFIX=v2/xmls/)
	@if [ -z "$(PREFIX)" ]; then \
		echo "ERROR: PREFIX を指定してください"; \
		echo "使用例: make run PREFIX=v2/xmls/"; \
		exit 1; \
	fi
	@cd ../../../ && \
	PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
		--prefix $(PREFIX)

test: ## Run batch ingest job (test: 10 files, usage: make test PREFIX=v2/xmls/)
	@if [ -z "$(PREFIX)" ]; then \
		echo "ERROR: PREFIX を指定してください"; \
		exit 1; \
	fi
	@cd ../../../ && \
	PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
		--prefix $(PREFIX) \
		--max-files 10

force: ## Force re-import (usage: make force PREFIX=v2/xmls/)
	@if [ -z "$(PREFIX)" ]; then \
		echo "ERROR: PREFIX を指定してください"; \
		exit 1; \
	fi
	@cd ../../../ && \
	PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
		--prefix $(PREFIX) \
		--force-reimport

usage: ## Show usage of the command
	@cd ../../../ && \
	PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py --help

# --------------------------------------
# Docker Environment
# --------------------------------------
docker-run: ## Run batch ingest in Docker (usage: make docker-run PREFIX=v2/xmls/)
	@if [ -z "$(PREFIX)" ]; then \
		echo "ERROR: PREFIX を指定してください"; \
		exit 1; \
	fi
	@cd ../../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		uv run python scripts/data/ingest/run_batch_ingest.py \
			--prefix $(PREFIX)

docker-test: ## Run batch ingest in Docker (test: 10 files)
	@if [ -z "$(PREFIX)" ]; then \
		echo "ERROR: PREFIX を指定してください"; \
		exit 1; \
	fi
	@cd ../../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		uv run python scripts/data/ingest/run_batch_ingest.py \
			--prefix $(PREFIX) \
			--max-files 10

docker-usage: ## Show usage of the command in Docker container
	@cd ../../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		uv run python scripts/data/ingest/run_batch_ingest.py --help
