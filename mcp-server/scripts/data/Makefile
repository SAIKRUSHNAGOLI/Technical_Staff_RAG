# Makefile（特許データ管理統合）

# デフォルトターゲット
.DEFAULT_GOAL := help

# デフォルト設定
DOCKER_COMPOSE = docker-compose -f ../../docker-compose.yml
REDIS_SERVICE = redis

# ターゲットリストを自動生成
TARGET_LIST=$(shell egrep -o ^[a-zA-Z_-]+: $(MAKEFILE_LIST) | sed 's/://')

# すべてのターゲットを.PHONYに登録
.PHONY: $(TARGET_LIST) index-% upload-% ingest-%

# ヘルプ表示
help: ## このヘルプメッセージを表示
	@echo "特許データ管理統合"
	@echo ""
	@echo "Azure AI Searchインデックス管理、データアップロード、投入の統合インターフェースを提供します。"
	@echo ""
	@echo "詳細なコマンド:"
	@echo "  make index-<command>      インデックス管理（例: make index-create）"
	@echo "  make upload-<command>     アップロード（例: make upload-batch）"
	@echo "  make ingest-<command>     データ投入（例: make ingest-run PREFIX=v2/xmls/）"
	@echo "  make cache-<command>      キャッシュ管理（例: make cache-clear）"
	@echo ""
	@echo "各機能の詳細ヘルプ:"
	@echo "  make index-help                    インデックス管理の全コマンド"
	@echo "  make upload-help                   アップロードの全コマンド"
	@echo "  make ingest-help                   データ投入の全コマンド"
	@echo ""
	@echo "キャッシュ管理:"
	@echo "  make cache-clear                   Redisのキャッシュをクリア"
	@echo "  make cache-clear-all               Redisの全データベースをクリア（要確認）"
	@echo "  make cache-info                    Redisのキャッシュ統計情報を表示"

# インデックス管理関連のターゲットを委譲
index-%:
	@$(MAKE) -C index $(subst index-,,$@)

# アップロード関連のターゲットを委譲
upload-%:
	@$(MAKE) -C upload $(subst upload-,,$@)

# データ投入関連のターゲットを委譲
ingest-%:
	@$(MAKE) -C ingest $(subst ingest-,,$@)

# キャッシュ管理
cache-clear: ## Redisキャッシュをクリア
	@echo "Redisキャッシュをクリア中..."
	@$(DOCKER_COMPOSE) exec $(REDIS_SERVICE) redis-cli FLUSHDB
	@echo "キャッシュクリア完了"

cache-clear-all: ## Redisの全データベースをクリア（注意: 全データ削除）
	@echo "警告: すべてのRedisデータベースをクリアします"
	@read -p "本当に実行しますか？ (yes/no): " confirm; \
	if [ "$$confirm" = "yes" ]; then \
		$(DOCKER_COMPOSE) exec $(REDIS_SERVICE) redis-cli FLUSHALL; \
		echo "すべてのキャッシュをクリア完了"; \
	else \
		echo "キャンセルしました"; \
	fi

cache-info: ## Redisキャッシュの情報を表示
	@echo "Redisキャッシュ情報:"
	@echo ""
	@echo "メモリ使用量:"
	@$(DOCKER_COMPOSE) exec $(REDIS_SERVICE) redis-cli INFO memory | grep used_memory_human
	@echo ""
	@echo "キャッシュ統計:"
	@$(DOCKER_COMPOSE) exec $(REDIS_SERVICE) redis-cli INFO stats | grep -E "keyspace_hits|keyspace_misses"
	@echo ""
	@echo "データベース情報 (db0):"
	@$(DOCKER_COMPOSE) exec $(REDIS_SERVICE) redis-cli INFO keyspace | grep -E "db0" || echo "db0: keys=0 (空)"
	@echo ""
	@echo "現在のキー数:"
	@$(DOCKER_COMPOSE) exec $(REDIS_SERVICE) redis-cli DBSIZE
