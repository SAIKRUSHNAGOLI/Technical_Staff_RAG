# Makefile（Azure AI Search インデックス管理）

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
create: ## Create Azure AI Search index for patents
	@cd ../../../ && \
	PYTHONPATH=. uv run python scripts/data/index/manage_patent_search_index.py create

delete: ## Delete Azure AI Search index (WARNING: destructive)
	@cd ../../../ && \
	PYTHONPATH=. uv run python scripts/data/index/manage_patent_search_index.py delete --force

clear: ## Clear all documents from index (keep schema)
	@cd ../../../ && \
	PYTHONPATH=. uv run python scripts/data/index/manage_patent_search_index.py clear --force

usage: ## Show usage of the command
	@cd ../../../ && \
	PYTHONPATH=. uv run python scripts/data/index/manage_patent_search_index.py --help

usage-create: ## Show usage of the create command
	@cd ../../../ && \
	PYTHONPATH=. uv run python scripts/data/index/manage_patent_search_index.py create --help

usage-delete: ## Show usage of the delete command
	@cd ../../../ && \
	PYTHONPATH=. uv run python scripts/data/index/manage_patent_search_index.py delete --help

usage-clear: ## Show usage of the clear command
	@cd ../../../ && \
	PYTHONPATH=. uv run python scripts/data/index/manage_patent_search_index.py clear --help

# --------------------------------------
# Docker Environment
# --------------------------------------
docker-create: ## Create Azure AI Search index in Docker container
	@cd ../../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		uv run python scripts/data/index/manage_patent_search_index.py create

docker-delete: ## Delete Azure AI Search index in Docker container (WARNING: destructive)
	@cd ../../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		uv run python scripts/data/index/manage_patent_search_index.py delete --force

docker-clear: ## Clear all documents from index in Docker container (keep schema)
	@cd ../../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		uv run python scripts/data/index/manage_patent_search_index.py clear --force

docker-usage: ## Show usage of the command in Docker container
	@cd ../../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		uv run python scripts/data/index/manage_patent_search_index.py --help

docker-usage-create: ## Show usage of the create command in Docker container
	@cd ../../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		uv run python scripts/data/index/manage_patent_search_index.py create --help

docker-usage-delete: ## Show usage of the delete command in Docker container
	@cd ../../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		uv run python scripts/data/index/manage_patent_search_index.py delete --help

docker-usage-clear: ## Show usage of the clear command in Docker container
	@cd ../../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		uv run python scripts/data/index/manage_patent_search_index.py clear --help
