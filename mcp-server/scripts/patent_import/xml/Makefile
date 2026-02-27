# Makefile（特許XMLインポート）

# デフォルト設定
DOCKER_COMPOSE = docker-compose -f ../../../docker-compose.yml
TEST_CLIENT_CONTAINER = ak-mcp-test-client
MCP_SERVER_URL ?= http://app:8000

# すべてのターゲットを.PHONYに登録
TARGET_LIST=$(shell egrep -o ^[a-zA-Z_-]+: $(MAKEFILE_LIST) | sed 's/://')
.PHONY: $(TARGET_LIST)

# デフォルトターゲット
.DEFAULT_GOAL := help

# ヘルプ表示
help: ## このヘルプメッセージを表示
	@echo "📦 特許XMLインポート"
	@echo ""
	@echo "利用可能なコマンド:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-30s\033[0m %s\n", $$1, $$2}'
	@echo ""
	@echo "環境変数:"
	@echo "  MCP_SERVER_URL    MCPサーバーのURL (デフォルト: http://app:8000)"
	@echo "  prefix            Azure Blob Storageのプレフィックス (デフォルト: v1/xmls/)"
	@echo "  blob              Azure Blob Storage内のXMLファイルパス"
	@echo "  overwrite         上書きモード (デフォルト: false)"

# =============================================================================
# Azure Blob Storage探索
# =============================================================================

explore: ## Azure Blob StorageのXMLファイルを探索
	@echo "Azure Blob StorageのXMLファイルを探索中..."
	docker exec $(TEST_CLIENT_CONTAINER) \
		python /usr/src/app/scripts/mcp_client/http/explore_blob_storage_xml.py explore

explore-download: ## Azure Blob StorageのXMLファイルを探索してサンプルをダウンロード
	@echo "Azure Blob StorageのXMLファイルを探索してサンプルをダウンロード中..."
	docker exec $(TEST_CLIENT_CONTAINER) \
		python /usr/src/app/scripts/mcp_client/http/explore_blob_storage_xml.py explore \
		    --download-sample --sample-count 2

# =============================================================================
# 単一ファイルインポート
# =============================================================================

import-single: ## Azure Blob Storageから単一特許XMLをインポート（Help: make import-single ARGS="--help"）
	@if [ -z "$(blob)" ] && [ -z "$(ARGS)" ]; then \
		echo "エラー: blob を指定してください"; \
		echo "例: make import-single blob='v1/xmls/0007748603.xml'"; \
		echo "ヘルプ: make import-single ARGS='--help'"; \
		exit 1; \
	fi
	@overwrite="$${overwrite:-false}"; \
	if [ -z "$(ARGS)" ]; then \
		echo "Azure Blob Storageから単一特許XMLをインポート中..."; \
		echo "  Blob名: $(blob)"; \
		echo "  上書き: $$overwrite"; \
	fi; \
	overwrite_flag=""; \
	if [ "$$overwrite" = "true" ]; then overwrite_flag="--overwrite"; fi; \
	docker exec $(TEST_CLIENT_CONTAINER) \
		python /usr/src/app/scripts/mcp_client/http/patent_xml_to_db_from_blob.py register-single \
		    $(ARGS) \
		    $(if $(blob),"$(blob)") \
		    $(if $(blob),--url $(MCP_SERVER_URL)) \
		    $(if $(blob),$$overwrite_flag)

# =============================================================================
# バッチインポート
# =============================================================================

import-batch: ## Azure Blob Storageから特許XMLを一括インポート（Help: make import-batch ARGS="--help"）
	@if [ -z "$(prefix)" ] && [ -z "$(ARGS)" ]; then \
		echo "エラー: prefix を指定してください"; \
		echo "例: make import-batch prefix='v1/xmls/'"; \
		echo "ヘルプ: make import-batch ARGS='--help'"; \
		exit 1; \
	fi
	@overwrite="$${overwrite:-false}"; \
	if [ -z "$(ARGS)" ]; then \
		echo "Azure Blob Storageから特許XMLを一括インポート中..."; \
		echo "  プレフィックス: $(prefix)"; \
		echo "  上書き: $$overwrite"; \
	fi; \
	overwrite_flag=""; \
	if [ "$$overwrite" = "true" ]; then overwrite_flag="--overwrite"; fi; \
	docker exec $(TEST_CLIENT_CONTAINER) \
		python /usr/src/app/scripts/mcp_client/http/patent_xml_to_db_from_blob.py register-batch \
		    $(ARGS) \
		    $(if $(prefix),"$(prefix)") \
		    $(if $(prefix),--url $(MCP_SERVER_URL)) \
		    $(if $(prefix),$$overwrite_flag)

# =============================================================================
# 差分インポート（定期実行向け）
# =============================================================================

import-incremental: ## Azure Blob Storageから差分XMLをインポート（既存ファイルをスキップ、定期実行向け）
	@prefix="$${prefix:-v1/xmls/}"; \
	echo "Azure Blob Storageから差分XMLをインポート中..."; \
	echo "  プレフィックス: $$prefix"; \
	echo "  モード: 差分更新（既存ファイルをスキップ）"; \
	docker exec $(TEST_CLIENT_CONTAINER) \
		python /usr/src/app/scripts/mcp_client/http/patent_xml_to_db_from_blob.py register-batch \
		    "$$prefix" \
		    --url $(MCP_SERVER_URL) \
		    --skip-existing

import-recheck: ## Azure Blob Storageの全XMLを再チェック（上書きなし、検証向け）
	@prefix="$${prefix:-v1/xmls/}"; \
	echo "Azure Blob Storageの全XMLを再チェック中..."; \
	echo "  プレフィックス: $$prefix"; \
	echo "  モード: 全件チェック（上書きなし）"; \
	docker exec $(TEST_CLIENT_CONTAINER) \
		python /usr/src/app/scripts/mcp_client/http/patent_xml_to_db_from_blob.py register-batch \
		    "$$prefix" \
		    --url $(MCP_SERVER_URL) \
		    --no-skip-existing

import-force: ## Azure Blob Storageの全XMLを強制再インポート（上書きあり、データ修正時）
	@prefix="$${prefix:-v1/xmls/}"; \
	echo "Azure Blob Storageの全XMLを強制再インポート中..."; \
	echo "  プレフィックス: $$prefix"; \
	echo "  モード: 全件上書き"; \
	docker exec $(TEST_CLIENT_CONTAINER) \
		python /usr/src/app/scripts/mcp_client/http/patent_xml_to_db_from_blob.py register-batch \
		    "$$prefix" \
		    --url $(MCP_SERVER_URL) \
		    --no-skip-existing \
		    --overwrite
