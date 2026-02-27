# 特許データインポート統合 Makefile

# デフォルトターゲット
.DEFAULT_GOAL := help

# ターゲットリストを自動生成
TARGET_LIST=$(shell egrep -o ^[a-zA-Z_-]+: $(MAKEFILE_LIST) | sed 's/://')

# すべてのターゲットを.PHONYに登録
.PHONY: $(TARGET_LIST) xml-% pdf-%

# ヘルプ表示
help: ## このヘルプメッセージを表示
	@echo "特許データインポート統合"
	@echo ""
	@echo "XML/PDFインポートの統合インターフェースを提供します。"
	@echo ""
	@echo "利用方法:"
	@echo "  make xml-<command>   XMLインポートコマンドを実行"
	@echo "  make pdf-<command>   PDFインポートコマンドを実行"
	@echo ""
	@echo "利用可能なコマンド:"
	@for target in $(TARGET_LIST); do \
		if [ "$$target" != "help" ]; then \
			printf "  \033[36m%-30s\033[0m\n" "$$target"; \
		fi \
	done
	@echo ""
	@echo "詳細なヘルプ:"
	@echo "  cd xml/ && make help              XMLインポートの全コマンド"
	@echo "  cd pdf/ && make help              PDFインポートの全コマンド"

# XML関連のターゲットを委譲
xml-%:
	@$(MAKE) -C xml $(subst xml-,,$@)

# PDF関連のターゲットを委譲
pdf-%:
	@$(MAKE) -C pdf $(subst pdf-,,$@)

# クイックアクセス（よく使うコマンド）
xml-import-incremental: ## 差分XMLインポート（既存ファイルをスキップ）
	@$(MAKE) -C xml import-incremental

xml-explore: ## XMLファイルを探索
	@$(MAKE) -C xml explore

pdf-local-import: ## ローカルPDFをインポート
	@$(MAKE) -C pdf local-import
