# 🌐 MCP HTTPクライアント Makefile

# デフォルト設定
DOCKER_COMPOSE = docker-compose -f ../../../docker-compose.yml
TEST_CLIENT_SERVICE = test-client
TEST_CLIENT_CONTAINER = ak-mcp-test-client
MCP_SERVER_URL ?= http://app:8000
MCP_SERVER_URL_LOCAL ?= http://localhost:8000
APP_SERVICE = app
CLIENT_SCRIPT = cli.py

# すべてのターゲットを.PHONYに登録
TARGET_LIST=$(shell egrep -o ^[a-zA-Z_-]+: $(MAKEFILE_LIST) | sed 's/://')
.PHONY: $(TARGET_LIST)

# デフォルトターゲット
.DEFAULT_GOAL := help

# ヘルプ表示
help: ## このヘルプメッセージを表示
	@echo "🌐 MCP HTTPクライアント"
	@echo ""
	@echo "利用可能なコマンド:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-40s\033[0m %s\n", $$1, $$2}'
	@echo ""
	@echo "環境変数:"
	@echo "  MCP_SERVER_URL        MCPサーバーのURL (デフォルト: http://app:8000)"
	@echo "  MCP_SERVER_URL_LOCAL  ローカルMCPサーバーのURL (デフォルト: http://localhost:8000)"
	@echo ""
	@echo "パラメータ:"
	@echo "  PATENTS               特許番号（カンマ区切り）※tool-patent-clearanceで必須"
	@echo "                        例: make tool-patent-clearance PATENTS=JP7748626,JP7748671,JP7748674"

# =============================================================================
# 基本テスト
# =============================================================================

test: ## HTTPプロトコルテストを実行
	@echo "HTTPプロトコルテストを実行中..."
	$(DOCKER_COMPOSE) exec $(APP_SERVICE) \
		python /usr/src/app/scripts/mcp_client/http/$(CLIENT_SCRIPT) test \
		    --url $(MCP_SERVER_URL_LOCAL)

test-quick: ## クイックテスト（ツール一覧スキップ）
	@echo "HTTPプロトコルテストを実行中（クイック）..."
	$(DOCKER_COMPOSE) exec $(APP_SERVICE) \
		python /usr/src/app/scripts/mcp_client/http/$(CLIENT_SCRIPT) test \
		    --url $(MCP_SERVER_URL_LOCAL) --skip-tool-check

test-verbose: ## 詳細ログ付きテスト
	@echo "HTTPプロトコルテストを実行中（詳細ログ）..."
	$(DOCKER_COMPOSE) exec $(APP_SERVICE) \
		python /usr/src/app/scripts/mcp_client/http/$(CLIENT_SCRIPT) test \
		    --url $(MCP_SERVER_URL_LOCAL) --verbose

# =============================================================================
# ツール一覧・情報取得
# =============================================================================

tools-list: ## ツール一覧を取得
	@echo "HTTPでツール一覧を取得中..."
	$(DOCKER_COMPOSE) exec $(APP_SERVICE) \
		python /usr/src/app/scripts/mcp_client/http/$(CLIENT_SCRIPT) tools \
			--url $(MCP_SERVER_URL_LOCAL)

tools-count: ## ツール数を確認
	@echo "HTTPでツール数を確認中..."
	$(DOCKER_COMPOSE) exec $(APP_SERVICE) \
		python /usr/src/app/scripts/mcp_client/http/$(CLIENT_SCRIPT) tools \
			--url $(MCP_SERVER_URL_LOCAL) \
			--count-only

# =============================================================================
# 特許関連ツールテスト
# =============================================================================

tool-patent-claim-extract: ## 特許請求項抽出ツール
	@echo "HTTPで特許請求項抽出ツールをテスト中..."
	$(DOCKER_COMPOSE) exec $(APP_SERVICE) \
		python /usr/src/app/scripts/mcp_client/http/test_patent_claim_extract.py \
			--url $(MCP_SERVER_URL_LOCAL)

tool-patent-claim-extract-quick: ## 特許請求項抽出ツール（ツール一覧チェックスキップ）
	@echo "HTTPで特許請求項抽出ツールをテスト中（クイック）..."
	$(DOCKER_COMPOSE) exec $(APP_SERVICE) \
		python /usr/src/app/scripts/mcp_client/http/test_patent_claim_extract.py \
			--url $(MCP_SERVER_URL_LOCAL) --skip-tool-check

tool-patent-claim-create: ## 特許請求項作成ツール
	@echo "HTTPで特許請求項作成ツールをテスト中..."
	$(DOCKER_COMPOSE) exec $(APP_SERVICE) \
		python /usr/src/app/scripts/mcp_client/http/test_patent_claim_create.py \
			--url $(MCP_SERVER_URL_LOCAL)

tool-patent-clearance: ## 特許クリアランス分析ツール（PATENTS=JP7748626,JP7748671,JP7748674 ※必須）
	@if [ -z "$(PATENTS)" ]; then \
		echo "❌ エラー: PATENTSパラメータが必須です"; \
		echo ""; \
		echo "使用例:"; \
		echo "  make tool-patent-clearance PATENTS=JP7748626,JP7748671,JP7748674"; \
		echo ""; \
		exit 1; \
	fi
	@echo "HTTPで特許クリアランス分析ツールをテスト中..."
	$(DOCKER_COMPOSE) exec $(APP_SERVICE) \
		python /usr/src/app/scripts/mcp_client/http/test_patent_clearance.py \
			--url $(MCP_SERVER_URL_LOCAL) \
			--patents $(PATENTS)

tool-patent-clearance-quick: ## 特許クリアランス分析ツール（ツール一覧チェックスキップ、PATENTS=JP7748626,JP7748671,JP7748674 ※必須）
	@if [ -z "$(PATENTS)" ]; then \
		echo "❌ エラー: PATENTSパラメータが必須です"; \
		echo ""; \
		echo "使用例:"; \
		echo "  make tool-patent-clearance-quick PATENTS=JP7748626,JP7748671,JP7748674"; \
		echo ""; \
		exit 1; \
	fi
	@echo "HTTPで特許クリアランス分析ツールをテスト中（クイック）..."
	$(DOCKER_COMPOSE) exec $(APP_SERVICE) \
		python /usr/src/app/scripts/mcp_client/http/test_patent_clearance.py \
			--url $(MCP_SERVER_URL_LOCAL) \
			--skip-tool-check \
			--patents $(PATENTS)

tool-whitespace-search: ## 特許ホワイトスペース検索ツール
	@echo "HTTPで特許ホワイトスペース検索ツールをテスト中..."
	$(DOCKER_COMPOSE) exec $(APP_SERVICE) \
		python /usr/src/app/scripts/mcp_client/http/test_whitespace_search.py \
			--url $(MCP_SERVER_URL_LOCAL) \

tool-whitespace-search-rerank: ## 特許ホワイトスペース検索ツール（再ランキング有効）
	@echo "HTTPで特許ホワイトスペース検索ツールをテスト中（再ランキング有効）..."
	$(DOCKER_COMPOSE) exec $(APP_SERVICE) \
		python /usr/src/app/scripts/mcp_client/http/test_whitespace_search.py \
			--url $(MCP_SERVER_URL_LOCAL) \
			--rerank

tool-whitespace-clearance: ## ホワイトスペース / クリアランス統合フロー
	@echo "HTTPでホワイトスペース / クリアランス統合フローをテスト中..."
	$(DOCKER_COMPOSE) exec $(APP_SERVICE) \
		python /usr/src/app/scripts/mcp_client/http/test_whitespace_clearance.py \
			--url $(MCP_SERVER_URL_LOCAL)

tool-whitespace-clearance-quick: ## ホワイトスペース / クリアランス統合フロー（ツール一覧チェックスキップ）
	@echo "HTTPでホワイトスペース / クリアランス統合フローをテスト中（クイック）..."
	$(DOCKER_COMPOSE) exec $(APP_SERVICE) \
		python /usr/src/app/scripts/mcp_client/http/test_whitespace_clearance.py \
			--url $(MCP_SERVER_URL_LOCAL) \
			--skip-tool-check

tool-whitespace-clearance-rerank: ## ホワイトスペース / クリアランス統合フロー（再ランキング有効）
	@echo "HTTPでホワイトスペース / クリアランス統合フローをテスト中（再ランキング有効）..."
	$(DOCKER_COMPOSE) exec $(APP_SERVICE) \
		python /usr/src/app/scripts/mcp_client/http/test_whitespace_clearance.py \
			--url $(MCP_SERVER_URL_LOCAL) \
			--rerank

# =============================================================================
# 開発・デバッグ
# =============================================================================

debug: ## HTTPクライアントのデバッグ実行
	@echo "HTTPクライアントをデバッグモードで実行中..."
	$(DOCKER_COMPOSE) exec $(APP_SERVICE) \
		python /usr/src/app/scripts/mcp_client/http/$(CLIENT_SCRIPT) debug \
			--url $(MCP_SERVER_URL_LOCAL)

shell: ## テストクライアントコンテナにシェル接続
	@echo "テストクライアントコンテナに接続中..."
	@echo "終了するには 'exit' を入力してください"
	@echo ""
	docker exec -it $(TEST_CLIENT_CONTAINER) /bin/sh

# =============================================================================
# サーバー確認
# =============================================================================

health-check: ## HTTPでサーバーのヘルスチェック
	@echo "HTTPでヘルスチェック中..."
	@curl -s $(MCP_SERVER_URL_LOCAL)/health || echo "接続失敗"

send-initialize: ## initializeメッセージを送信
	@echo "HTTPでinitializeメッセージを送信中..."
	$(DOCKER_COMPOSE) exec $(APP_SERVICE) \
		python /usr/src/app/scripts/mcp_client/http/$(CLIENT_SCRIPT) init \
			--url $(MCP_SERVER_URL_LOCAL)

send-custom: ## カスタムメッセージを送信（METHOD, PARAMSを指定）
	@echo "HTTPでカスタムメッセージを送信中..."
	$(DOCKER_COMPOSE) exec $(APP_SERVICE) \
		python /usr/src/app/scripts/mcp_client/http/$(CLIENT_SCRIPT) custom \
			--url $(MCP_SERVER_URL_LOCAL) --method $(METHOD) \
			--params '$(PARAMS)'
