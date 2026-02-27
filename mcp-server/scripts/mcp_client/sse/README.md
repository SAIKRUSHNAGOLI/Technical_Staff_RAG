# MCP SSE クライアント

SSEプロトコルでMCPサーバーをテストするクライアント

## 使用方法

```bash
# 基本テスト
docker compose exec app python scripts/mcp_client/sse/cli.py test

# SSE接続維持
docker compose exec app python scripts/mcp_client/sse/cli.py connect

# カスタムURL
docker compose exec app python scripts/mcp_client/sse/cli.py test --url http://localhost:8030

# ヘルプ
docker compose exec app python scripts/mcp_client/sse/cli.py --help
```

## Makefile

```bash
# テスト実行
make -C scripts/mcp_client/sse test

# 接続維持
make -C scripts/mcp_client/sse connect

# その他のコマンド
make -C scripts/mcp_client/sse help
```
