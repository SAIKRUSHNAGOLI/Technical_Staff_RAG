# Makefile（特許XMLアップロード）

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
local: ## Upload patent XMLs from local directory (usage: make local SOURCE=/path/to/dir [PREFIX=path/])
	@if [ -z "$(SOURCE)" ]; then \
		echo "ERROR: SOURCE を指定してください"; \
		echo "使用例: make local SOURCE=/path/to/xml_files"; \
		echo "オプション: make local SOURCE=/path/to/xml_files PREFIX=v2/xmls/"; \
		exit 1; \
	fi
	@cd ../../../ && \
	PYTHONPATH=. uv run python scripts/data/upload/upload_patents_to_blob.py \
		--source-type local \
		--source-path $(SOURCE) \
		$(if $(PREFIX),--prefix $(PREFIX),)

s3: ## Upload patent XMLs from S3 (usage: make s3 SOURCE=s3://bucket/path [PREFIX=path/])
	@if [ -z "$(SOURCE)" ]; then \
		echo "ERROR: SOURCE を指定してください"; \
		echo "使用例: make s3 SOURCE=s3://bucket/path"; \
		exit 1; \
	fi
	@cd ../../../ && \
	PYTHONPATH=. uv run python scripts/data/upload/upload_patents_to_blob.py \
		--source-type s3 \
		--source-path $(SOURCE) \
		$(if $(PREFIX),--prefix $(PREFIX),)

gcs: ## Upload patent XMLs from GCS (usage: make gcs SOURCE=gs://bucket/path [PREFIX=path/])
	@if [ -z "$(SOURCE)" ]; then \
		echo "ERROR: SOURCE を指定してください"; \
		echo "使用例: make gcs SOURCE=gs://bucket/path"; \
		exit 1; \
	fi
	@cd ../../../ && \
	PYTHONPATH=. uv run python scripts/data/upload/upload_patents_to_blob.py \
		--source-type gcs \
		--source-path $(SOURCE) \
		$(if $(PREFIX),--prefix $(PREFIX),)

gdrive: ## Upload patent XMLs from Google Drive (usage: make gdrive SOURCE=folder_id [PREFIX=path/])
	@if [ -z "$(SOURCE)" ]; then \
		echo "ERROR: SOURCE を指定してください"; \
		echo "使用例: make gdrive SOURCE=1234567890abcdef"; \
		exit 1; \
	fi
	@cd ../../../ && \
	PYTHONPATH=. uv run python scripts/data/upload/upload_patents_to_blob.py \
		--source-type gdrive \
		--source-path $(SOURCE) \
		$(if $(PREFIX),--prefix $(PREFIX),)

test: ## Upload patent XMLs (test: 10 files only)
	@if [ -z "$(SOURCE)" ]; then \
		echo "ERROR: SOURCE を指定してください"; \
		echo "使用例: make test SOURCE=/path/to/xml_files"; \
		exit 1; \
	fi
	@cd ../../../ && \
	PYTHONPATH=. uv run python scripts/data/upload/upload_patents_to_blob.py \
		--source-type local \
		--source-path $(SOURCE) \
		--max-files 10

usage: ## Show usage of the command
	@cd ../../../ && \
	PYTHONPATH=. uv run python scripts/data/upload/upload_patents_to_blob.py --help

# --------------------------------------
# Docker Environment
# --------------------------------------
docker-local: ## Upload patent XMLs from local in Docker container
	@if [ -z "$(SOURCE)" ]; then \
		echo "ERROR: SOURCE を指定してください"; \
		exit 1; \
	fi
	@cd ../../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		uv run python scripts/data/upload/upload_patents_to_blob.py \
			--source-type local \
			--source-path $(SOURCE) \
			$(if $(PREFIX),--prefix $(PREFIX),)

docker-s3: ## Upload patent XMLs from S3 in Docker container
	@if [ -z "$(SOURCE)" ]; then \
		echo "ERROR: SOURCE を指定してください"; \
		exit 1; \
	fi
	@cd ../../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		uv run python scripts/data/upload/upload_patents_to_blob.py \
			--source-type s3 \
			--source-path $(SOURCE) \
			$(if $(PREFIX),--prefix $(PREFIX),)

docker-gcs: ## Upload patent XMLs from GCS in Docker container
	@if [ -z "$(SOURCE)" ]; then \
		echo "ERROR: SOURCE を指定してください"; \
		exit 1; \
	fi
	@cd ../../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		uv run python scripts/data/upload/upload_patents_to_blob.py \
			--source-type gcs \
			--source-path $(SOURCE) \
			$(if $(PREFIX),--prefix $(PREFIX),)

docker-usage: ## Show usage of the command in Docker container
	@cd ../../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		uv run python scripts/data/upload/upload_patents_to_blob.py \
			--help
