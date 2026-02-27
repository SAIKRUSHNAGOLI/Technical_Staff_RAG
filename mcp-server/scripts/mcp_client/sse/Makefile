# 🔌 MCP SSE クライアント Makefile
# 
# 使用方法:
#   make help          - ヘルプを表示
#   make test          - SSEプロトコルテスト
#   make connect       - SSE接続を維持
#   make tools-list    - ツール一覧を取得
#   make health-check  - ヘルスチェック

# デフォルト設定
DOCKER_COMPOSE = docker-compose -f ../../../docker-compose.yml
TEST_CLIENT_SERVICE = test-client
MCP_SERVER_URL ?= http://app:8000
CLIENT_SCRIPT = cli.py

# すべてのターゲットを.PHONYに登録
TARGET_LIST=$(shell egrep -o ^[a-zA-Z_-]+: $(MAKEFILE_LIST) | sed 's/://')
.PHONY: $(TARGET_LIST)

# デフォルトターゲット
.DEFAULT_GOAL := help

# ヘルプ表示
help: ## Show this help message
	@echo "🔌 MCP SSE クライアント"
	@echo ""
	@echo "利用可能なコマンド:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-30s\033[0m %s\n", $$1, $$2}'
	@echo ""
	@echo "環境変数:"
	@echo "  MCP_SERVER_URL    MCPサーバーのURL (デフォルト: http://app:8000)"

# =============================================================================
# テスト実行
# =============================================================================

test: ## SSEプロトコルテストを実行
	@echo "🔌 SSEプロトコルテストを実行中..."
	$(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python mcp_client/sse/$(CLIENT_SCRIPT) test --url $(MCP_SERVER_URL)

test-quick: ## クイックテスト（ツール一覧スキップ）
	@echo "⚡ SSEクイックテストを実行中..."
	$(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python mcp_client/sse/$(CLIENT_SCRIPT) test --url $(MCP_SERVER_URL) --skip-tools

test-verbose: ## 詳細ログ付きテスト
	@echo "🔍 SSE詳細テストを実行中..."
	$(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python mcp_client/sse/$(CLIENT_SCRIPT) test --url $(MCP_SERVER_URL) --verbose

# =============================================================================
# 接続テスト
# =============================================================================

connect: ## SSE接続を維持（リアルタイム通信テスト）
	@echo "🔗 SSE接続を維持中... (Ctrl+Cで終了)"
	$(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python mcp_client/sse/$(CLIENT_SCRIPT) connect --url $(MCP_SERVER_URL)

connect-timeout: ## SSE接続を維持（60秒タイムアウト）
	@echo "🔗 SSE接続を維持中（60秒）..."
	$(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python mcp_client/sse/$(CLIENT_SCRIPT) connect --url $(MCP_SERVER_URL) --timeout 60

connect-long: ## SSE接続を維持（5分間）
	@echo "🔗 SSE長時間接続テスト（5分間）..."
	$(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python mcp_client/sse/$(CLIENT_SCRIPT) connect --url $(MCP_SERVER_URL) --timeout 300

# =============================================================================
# ツール操作
# =============================================================================

tools-list: ## ツール一覧を取得
	@echo "🛠️  SSEでツール一覧を取得中..."
	$(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python mcp_client/sse/$(CLIENT_SCRIPT) send tools/list --url $(MCP_SERVER_URL) --params '{}'

# =============================================================================
# 開発・デバッグ
# =============================================================================

debug: ## SSEクライアントのデバッグ実行
	@echo "🐛 SSEクライアントをデバッグモードで実行..."
	$(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python mcp_client/sse/$(CLIENT_SCRIPT) test --url $(MCP_SERVER_URL) --verbose

shell: ## テストクライアントコンテナにシェル接続
	@echo "🐚 テストクライアントコンテナに接続中..."
	$(DOCKER_COMPOSE) run --rm -it $(TEST_CLIENT_SERVICE) /bin/bash

# =============================================================================
# ヘルスチェック
# =============================================================================

health-check: ## SSEでサーバーのヘルスチェック
	@echo "🏥 SSEでヘルスチェック実行中..."
	@if $(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python mcp_client/sse/$(CLIENT_SCRIPT) test --url $(MCP_SERVER_URL) --skip-tools > /dev/null 2>&1; then \
		echo "✅ SSEサーバーは正常に動作しています"; \
	else \
		echo "❌ SSEサーバーに問題があります"; \
		exit 1; \
	fi

# =============================================================================
# 個別ツールテスト
# =============================================================================

tools-count: ## ツール数を確認
	@echo "📊 SSEでツール数を確認中..."
	$(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python mcp_client/sse/$(CLIENT_SCRIPT) test --url $(MCP_SERVER_URL) | grep -c '"name":'

tool-text-search: ## テキスト検索ツール
	@echo "🔍 SSEでテキスト検索ツールをテスト中..."
	$(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python mcp_client/sse/$(CLIENT_SCRIPT) send tools/call --url $(MCP_SERVER_URL) --params '{"name":"text_search","arguments":{"text":"Hello world! This is a test text for searching.","pattern":"test","case_sensitive":false,"api_key":"fastapi-mcp-dev-key-123"}}'

tool-patent-claim-extract: ## 特許請求項抽出ツール
	@echo "📄 SSEで特許請求項抽出ツールをテスト中..."
	$(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python scripts/mcp_client/sse/test_patent_claim_extract.py test --url $(MCP_SERVER_URL)

tool-patent-claim-extract-quick: ## 特許請求項抽出ツール（ツール一覧チェックスキップ）
	@echo "⚡ SSEで特許請求項抽出ツールをテスト中（クイック）..."
	$(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python scripts/mcp_client/sse/test_patent_claim_extract.py test --url $(MCP_SERVER_URL) --skip-tool-check

tool-patent-claim-create: ## 特許請求項作成ツール
	@echo "📝 SSEで特許請求項作成ツールをテスト中..."
	$(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python scripts/mcp_client/sse/test_patent_claim_create.py test --url $(MCP_SERVER_URL) -p JP2021-123456 -p JP2020-987654 -d "本発明は、エネルギー効率を向上させる新しい太陽光発電システムに関する。" -t "高効率太陽光発電システム"

tool-patent-clearance: ## 特許クリアランス分析ツール
	@echo "🔍 SSEで特許クリアランス分析ツールをテスト中..."
	$(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python scripts/mcp_client/sse/test_patent_clearance.py test --url $(MCP_SERVER_URL)

tool-patent-clearance-quick: ## 特許クリアランス分析ツール（ツール一覧チェックスキップ）
	@echo "⚡ SSEで特許クリアランス分析ツールをテスト中（クイック）..."
	$(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python scripts/mcp_client/sse/test_patent_clearance.py test --url $(MCP_SERVER_URL) --skip-tool-check

# =============================================================================
# カスタムメッセージ送信
# =============================================================================

send-initialize: ## initializeメッセージを送信
	@echo "📋 SSEでinitializeメッセージを送信中..."
	$(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python mcp_client/sse/$(CLIENT_SCRIPT) send initialize --url $(MCP_SERVER_URL) --params '{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"sse-test","version":"1.0.0"}}'

send-custom: ## カスタムメッセージを送信（METHOD, PARAMSを指定）
	@echo "📤 SSEでカスタムメッセージを送信中..."
	@echo "使用方法: make send-custom METHOD=tools/list PARAMS='{}'"
	@if [ -z "$(METHOD)" ] || [ -z "$(PARAMS)" ]; then \
		echo "❌ エラー: METHOD と PARAMS を指定してください"; \
		echo "例: make send-custom METHOD=tools/list PARAMS='{}'"; \
		exit 1; \
	fi
	$(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python mcp_client/sse/$(CLIENT_SCRIPT) send $(METHOD) --url $(MCP_SERVER_URL) --params '$(PARAMS)'

# =============================================================================
# パフォーマンステスト
# =============================================================================

stress-test: ## ストレステスト（長時間接続）
	@echo "💪 SSEストレステストを実行中（5分間接続維持）..."
	$(DOCKER_COMPOSE) run --rm $(TEST_CLIENT_SERVICE) python mcp_client/sse/$(CLIENT_SCRIPT) connect --url $(MCP_SERVER_URL) --timeout 300
