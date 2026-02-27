# Makefile（パフォーマンスベンチマーク）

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
# Clearance Performance Benchmarks
# --------------------------------------
clearance: ## Run clearance performance comparison (Azure AI Search vs PostgreSQL+Redis)
	@cd ../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		python scripts/benchmark/clearance_performance.py compare

clearance-iterations: ## Run clearance benchmark with custom iterations (usage: make clearance-iterations N=5)
	@if [ -z "$(N)" ]; then \
		echo "ERROR: N を指定してください"; \
		echo "使用例: make clearance-iterations N=5"; \
		exit 1; \
	fi
	@cd ../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		python scripts/benchmark/clearance_performance.py compare --iterations $(N)

test-connection: ## Test connections to Azure AI Search, PostgreSQL, and Redis
	@cd ../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		python scripts/benchmark/clearance_performance.py test-connection

# --------------------------------------
# Cache Analysis
# --------------------------------------
cache-analysis: ## Analyze cache effect on clearance performance
	@cd ../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		python scripts/benchmark/analyze_cache_effect.py

# --------------------------------------
# Benchmark Utilities
# --------------------------------------
find-patents: ## Find patents in Azure AI Search index for benchmarking (default: 50 results)
	@cd ../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		python scripts/benchmark/find_benchmark_patents.py

find-patents-max: ## Find patents with custom max results (usage: make find-patents-max N=100)
	@if [ -z "$(N)" ]; then \
		echo "ERROR: N を指定してください"; \
		echo "使用例: make find-patents-max N=100"; \
		exit 1; \
	fi
	@cd ../../ && \
	docker compose exec -e PYTHONPATH=/usr/src/app app \
		python scripts/benchmark/find_benchmark_patents.py --max $(N)
