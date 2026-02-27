# MCP HTTPクライアント

MCP（Model Context Protocol）ツールのHTTPプロトコル経由でのテストを行うクライアントです。

このMakefileは **MCPツールのテスト専用** です。

## 概要

このディレクトリには、MCPサーバーの各種ツールをHTTPプロトコル経由でテストするためのスクリプトとMakefileが含まれています。

## クイックスタート

```bash
# MCPサーバーが起動していることを確認
cd /path/to/mcp-server
docker compose ps

# テストを実行
cd scripts/mcp_client/http
make test
```

## 利用可能なコマンド

### 基本テスト

```bash
make test              # 基本的なHTTPプロトコルテスト
make test-quick        # クイックテスト（ツール一覧チェックスキップ）
make test-verbose      # 詳細ログ付きテスト
```

### ツール一覧・情報取得

```bash
make tools-list        # ツール一覧を取得
make tools-count       # ツール数を確認
```

### 特許関連ツールテスト

```bash
# 請求項抽出
make tool-patent-claim-extract
make tool-patent-claim-extract-quick

# 請求項作成
make tool-patent-claim-create

# クリアランス分析
make tool-patent-clearance
make tool-patent-clearance-quick

# ホワイトスペース検索
make tool-whitespace-search
make tool-whitespace-search-rerank

# ホワイトスペース / クリアランス統合フロー
make tool-whitespace-clearance
make tool-whitespace-clearance-quick
make tool-whitespace-clearance-rerank
```

### 開発・デバッグ

```bash
make debug              # デバッグ実行
make shell              # コンテナにシェル接続
make health-check       # ヘルスチェック
```

## ディレクトリ構成

```
http/
├── Makefile                        # このMakefile
├── README.md                       # このファイル
├── cli.py                          # HTTPクライアントCLI
├── test_*.py                       # 各ツールのテストスクリプト
├── mcp_http_client.py             # HTTPクライアント実装
├── pipelines/                      # データ処理パイプライン（インポート用）
├── docs/                           # ドキュメント
└── samples/                        # サンプルデータ
```

## 環境変数

- `MCP_SERVER_URL`: MCPサーバーのURL（デフォルト: `http://app:8000`）
- `MCP_SERVER_URL_LOCAL`: ローカルMCPサーバーのURL（デフォルト: `http://localhost:8000`）

## テストスクリプト

### 個別ツールテスト

各ツールには専用のテストスクリプトがあります：

- `test_patent_claim_extract.py`: 特許請求項抽出ツール
- `test_patent_claim_create.py`: 特許請求項作成ツール
- `test_patent_clearance.py`: 特許クリアランス分析ツール
- `test_whitespace_search.py`: ホワイトスペース検索ツール
- `test_whitespace_clearance.py`: ホワイトスペース/クリアランス統合フロー

### 統合フローテスト

統合フローのテストは、複数のツールを組み合わせて実行します：

```bash
# ホワイトスペース探索 → クリアランス分析
make tool-whitespace-clearance

# 再ランキング有効
make tool-whitespace-clearance-rerank
```

## カスタムパラメータ

### カスタムメッセージ送信

```bash
make send-custom METHOD=tools/call PARAMS='{"name":"text_search","arguments":{"text":"test","pattern":"test"}}'
```

## トラブルシューティング

### エラー: `service "app" is not running`

MCPサーバーが起動していません：

```bash
cd /path/to/mcp-server
docker compose up -d app
```

### エラー: `Connection refused`

ポートが間違っているか、サーバーが起動していません：

```bash
# サーバーの状態を確認
docker compose ps

# ヘルスチェック
make health-check
```

### テストがタイムアウトする

サーバーの処理に時間がかかっている可能性があります。`--verbose` オプションで詳細を確認：

```bash
make test-verbose
```

## 関連ドキュメント

- [MCPツール一覧](../../../docs/mcp-server/tools/)
- [特許データインポート](../../patent_import/README.md)
- [ホワイトスペース探索ツール](../../../docs/mcp-server/tools/whitespace_search.md)
- [ホワイトスペースクリアランスツール](../../../docs/mcp-server/tools/whitespace_clearance.md)
