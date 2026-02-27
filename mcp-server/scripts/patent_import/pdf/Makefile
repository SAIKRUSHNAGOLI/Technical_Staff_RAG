# 📄 特許PDFインポート Makefile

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
	@echo "📄 特許PDFインポート"
	@echo ""
	@echo "利用可能なコマンド:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-30s\033[0m %s\n", $$1, $$2}'
	@echo ""
	@echo "環境変数:"
	@echo "  MCP_SERVER_URL    MCPサーバーのURL (デフォルト: http://app:8000)"
	@echo ""
	@echo "GCSインポート用:"
	@echo "  bucket            GCSバケット名 (必須)"
	@echo "  prefix            GCS内のプレフィックス (gcs-import-batch用、必須)"
	@echo "  blob              GCS内のファイルパス (gcs-import-single用、必須)"
	@echo "  mode              抽出モード (デフォルト: text)"
	@echo "  temperature       温度パラメータ (デフォルト: 0.0)"
	@echo "  overwrite         上書きモード (デフォルト: false)"
	@echo "  credentials       GCP認証情報パス (デフォルト: /usr/src/app/secure/gcp-credentials.json)"
	@echo ""
	@echo "ローカルインポート用:"
	@echo "  pdf_path          PDFファイルパス (必須)"
	@echo "  mode              抽出モード (デフォルト: text)"
	@echo "  temperature       温度パラメータ (デフォルト: 0.0)"
	@echo "  overwrite         上書きモード (デフォルト: false)"

# =============================================================================
# ローカルPDFインポート
# =============================================================================

local-import: ## ローカル特許PDFをインポート（Help: make local-import ARGS="--help"）
	@if [ -z "$(pdf_path)" ] && [ -z "$(ARGS)" ]; then \
		echo "エラー: pdf_path を指定してください"; \
		echo "例: make local-import pdf_path='/usr/src/app/tests/assets/patent/JP6845156B2.pdf'"; \
		echo "ヘルプ: make local-import ARGS='--help'"; \
		exit 1; \
	fi
	@mode="$${mode:-text}"; \
	temperature="$${temperature:-0.0}"; \
	overwrite="$${overwrite:-false}"; \
	if [ -z "$(ARGS)" ]; then \
		echo "ローカル特許PDFをインポート中..."; \
		echo "  ファイル: $(pdf_path)"; \
		echo "  モード: $$mode"; \
		echo "  温度: $$temperature"; \
		echo "  上書き: $$overwrite"; \
	fi; \
	overwrite_flag=""; \
	if [ "$$overwrite" = "true" ]; then overwrite_flag="--overwrite"; fi; \
	docker exec $(TEST_CLIENT_CONTAINER) python /usr/src/app/scripts/mcp_client/http/patent_pdf_to_db.py register \
		$(ARGS) \
		$(if $(pdf_path),"$(pdf_path)") \
		$(if $(pdf_path),--url $(MCP_SERVER_URL)) \
		$(if $(pdf_path),--mode "$$mode") \
		$(if $(pdf_path),--temperature "$$temperature") \
		$(if $(pdf_path),$$overwrite_flag)

# =============================================================================
# GCSからのPDFインポート
# =============================================================================

gcs-import-single: ## GCSから単一特許PDFをインポート（Help: make gcs-import-single ARGS="--help"）
	@if [ -z "$(bucket)" ] && [ -z "$(blob)" ] && [ -z "$(ARGS)" ]; then \
		echo "エラー: bucket と blob を指定してください"; \
		echo "例: make gcs-import-single bucket='your-bucket' blob='path/to/file.pdf'"; \
		echo "ヘルプ: make gcs-import-single ARGS='--help'"; \
		exit 1; \
	fi
	@if [ -z "$(ARGS)" ] && [ -z "$(bucket)" ]; then \
		echo "エラー: bucket を指定してください"; \
		echo "例: make gcs-import-single bucket='your-bucket' blob='path/to/file.pdf'"; \
		exit 1; \
	fi
	@if [ -z "$(ARGS)" ] && [ -z "$(blob)" ]; then \
		echo "エラー: blob を指定してください"; \
		echo "例: make gcs-import-single bucket='your-bucket' blob='path/to/file.pdf'"; \
		exit 1; \
	fi
	@mode="$${mode:-text}"; \
	temperature="$${temperature:-0.0}"; \
	overwrite="$${overwrite:-false}"; \
	credentials="$${credentials:-/usr/src/app/secure/gcp-credentials.json}"; \
	if [ -z "$(ARGS)" ]; then \
		echo "GCSから単一特許PDFをインポート中..."; \
		echo "  バケット: $(bucket)"; \
		echo "  Blob名: $(blob)"; \
		echo "  モード: $$mode"; \
		echo "  温度: $$temperature"; \
		echo "  上書き: $$overwrite"; \
	fi; \
	overwrite_flag=""; \
	if [ "$$overwrite" = "true" ]; then overwrite_flag="--overwrite"; fi; \
	docker exec $(TEST_CLIENT_CONTAINER) python /usr/src/app/scripts/mcp_client/http/patent_pdf_to_db_from_gcs.py register-single \
		$(ARGS) \
		$(if $(blob),"$(blob)") \
		$(if $(blob),--url $(MCP_SERVER_URL)) \
		$(if $(blob),--bucket-name "$(bucket)") \
		$(if $(blob),--credentials-path "$$credentials") \
		$(if $(blob),--mode "$$mode") \
		$(if $(blob),--temperature "$$temperature") \
		$(if $(blob),$$overwrite_flag)

gcs-import-batch: ## GCSから特許PDFを一括インポート（Help: make gcs-import-batch ARGS="--help"）
	@if [ -z "$(bucket)" ] && [ -z "$(prefix)" ] && [ -z "$(ARGS)" ]; then \
		echo "エラー: bucket と prefix を指定してください"; \
		echo "例: make gcs-import-batch bucket='your-bucket' prefix='path/to/pdfs/'"; \
		echo "ヘルプ: make gcs-import-batch ARGS='--help'"; \
		exit 1; \
	fi
	@if [ -z "$(ARGS)" ] && [ -z "$(bucket)" ]; then \
		echo "エラー: bucket を指定してください"; \
		echo "例: make gcs-import-batch bucket='your-bucket' prefix='path/to/pdfs/'"; \
		exit 1; \
	fi
	@if [ -z "$(ARGS)" ] && [ -z "$(prefix)" ]; then \
		echo "エラー: prefix を指定してください"; \
		echo "例: make gcs-import-batch bucket='your-bucket' prefix='path/to/pdfs/'"; \
		exit 1; \
	fi
	@mode="$${mode:-text}"; \
	temperature="$${temperature:-0.0}"; \
	overwrite="$${overwrite:-false}"; \
	credentials="$${credentials:-/usr/src/app/secure/gcp-credentials.json}"; \
	if [ -z "$(ARGS)" ]; then \
		echo "GCSから特許PDFを一括インポート中..."; \
		echo "  バケット: $(bucket)"; \
		echo "  プレフィックス: $(prefix)"; \
		echo "  モード: $$mode"; \
		echo "  温度: $$temperature"; \
		echo "  上書き: $$overwrite"; \
	fi; \
	overwrite_flag=""; \
	if [ "$$overwrite" = "true" ]; then overwrite_flag="--overwrite"; fi; \
	docker exec $(TEST_CLIENT_CONTAINER) python /usr/src/app/scripts/mcp_client/http/patent_pdf_to_db_from_gcs.py register-batch \
		$(ARGS) \
		$(if $(prefix),"$(prefix)") \
		$(if $(prefix),--url $(MCP_SERVER_URL)) \
		$(if $(prefix),--bucket-name "$(bucket)") \
		$(if $(prefix),--credentials-path "$$credentials") \
		$(if $(prefix),--mode "$$mode") \
		$(if $(prefix),--temperature "$$temperature") \
		$(if $(prefix),$$overwrite_flag)
