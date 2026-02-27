# 特許ホワイトスペース検索ツール テストスクリプト

`whitespace_search` MCPツールの動作確認を行うためのテストスクリプトです。

## 概要

このスクリプトは以下の処理を行います：

1. MCPサーバーに接続
2. `whitespace_search` ツールが登録されているか確認
3. 仮請求項リストを送信
4. Azure AI Searchによるベクトル検索を実行
5. オプションでGPT-4による再ランキングを実行
6. 類似度の高い特許リスト（最大1000件）をJSON形式で表示

## 前提条件

- MCPサーバーが起動していること（デフォルト: `http://localhost:8000`）
- Azure AI Search インデックスにデータが投入されていること
- Azure OpenAI Embedding APIキーが設定されていること
- （再ランキング有効時）Azure OpenAI GPT-4 APIキーが設定されていること

## 使用方法

### Makefileターゲットを使う（推奨）

```bash
# scripts/mcp_client/http ディレクトリから実行
cd mcp-server/scripts/mcp_client/http

# 再ランキングなし（デフォルト）
make tool-whitespace-search

# 再ランキングあり（GPT-4使用、精度向上）
make tool-whitespace-search-rerank
```

### 基本的な使い方（cli.pyを使用）

```bash
# Dockerコンテナ内で実行（再ランキングなし）
docker compose exec test-client python scripts/mcp_client/http/cli.py send tools/call \
  --url http://localhost:8000 \
  --params '{"name":"whitespace_search","arguments":{"provisional_claims":["電子機器において、ユーザーの生体情報を取得するセンサーと、前記センサーから取得した生体情報を解析する処理部と、を備える装置。"],"top":10,"enable_reranking":false}}'

# 再ランキングあり
docker compose exec test-client python scripts/mcp_client/http/cli.py send tools/call \
  --url http://localhost:8000 \
  --params '{"name":"whitespace_search","arguments":{"provisional_claims":["電子機器において、ユーザーの生体情報を取得するセンサーと、前記センサーから取得した生体情報を解析する処理部と、を備える装置。"],"top":10,"enable_reranking":true}}'
```

### 複数の仮請求項を指定

```bash
make tool-whitespace-search

# または、cli.pyで直接実行
docker compose exec test-client python scripts/mcp_client/http/cli.py send tools/call \
  --url http://localhost:8000 \
  --params '{"name":"whitespace_search","arguments":{"provisional_claims":["電子機器において、ユーザーの生体情報を取得するセンサーと、前記センサーから取得した生体情報を解析する処理部と、を備える装置。","前記処理部は、生体情報に基づいてユーザーの健康状態を判定する。"],"top":100,"enable_reranking":true}}'
```

### 取得件数を変更

```bash
# 最大1000件まで取得可能
docker compose exec test-client python scripts/mcp_client/http/cli.py send tools/call \
  --url http://localhost:8000 \
  --params '{"name":"whitespace_search","arguments":{"provisional_claims":["あなたの仮請求項"],"top":1000,"enable_reranking":false}}'
```

### 再ランキングパラメータを調整

```bash
# 再ランキング対象を200件、バッチサイズを30件に設定
docker compose exec test-client python scripts/mcp_client/http/cli.py send tools/call \
  --url http://localhost:8000 \
  --params '{"name":"whitespace_search","arguments":{"provisional_claims":["あなたの仮請求項"],"top":500,"enable_reranking":true,"reranking_count":200,"reranking_batch_size":30}}'
```

## コマンドオプション

### 引数（arguments内）

| パラメータ | 型 | デフォルト値 | 範囲 | 説明 |
|-----------|-----|-------------|------|------|
| `provisional_claims` | `list[str]` | **必須** | 1件以上 | 申請予定の特許の仮請求項リスト |
| `top` | `int` | `1000` | 1-1000 | 取得する類似特許の件数 |
| `enable_reranking` | `bool` | `true` | - | LLMによる再ランキングを有効化（精度向上、処理時間増加） |
| `reranking_count` | `int` | `100` | 1-200 | 再ランキング対象件数（上位N件のみ再ランキング） |
| `reranking_batch_size` | `int` | `20` | 1-50 | 再ランキングのバッチサイズ（GPT-4への同時送信件数） |

### MCPクライアントオプション

| オプション | 短縮形 | デフォルト値 | 説明 |
|-----------|--------|-------------|------|
| `--url` | `-u` | `http://localhost:8000` | MCPサーバーのURL |
| `--params` | `-p` | なし | JSONRPCパラメータ（JSON形式） |

## 出力例

### 再ランキングなし（5件取得）

```
📋 初期化中...
レスポンス: 200
新しいセッションID: 7fc298b0ab7c475b9d6fb652bfb972a4
結果:
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "protocolVersion": "2024-11-05",
    "capabilities": {...},
    "serverInfo": {...}
  }
}

通知送信: notifications/initialized
通知レスポンス: 202

📋 tools/call を送信...
レスポンス: 200
結果:
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{
  \"patents\": [
    {
      \"patent_number\": \"JP7748659\",
      \"title\": \"健康状態判定方法、及び、健康状態判定システム\",
      \"summary\": \"本発明は、健康状態判定方法、及び、健康状態判定システムに関する。...\",
      \"claims\": \"【請求項1】コンピュータによって実行される健康状態判定方法であって、...\",
      \"similarity_score\": 0.85
    },
    {
      \"patent_number\": \"JP7748678\",
      \"title\": \"計測装置\",
      \"summary\": \"本発明は生体信号を計測する計測装置に関するものである。...\",
      \"claims\": \"【請求項1】生体信号を計測する計測装置であって、...\",
      \"similarity_score\": 0.72
    }
  ],
  \"total_count\": 5
}"
      }
    ],
    "isError": false
  }
}
```

### 再ランキングあり（5件取得）

再ランキングを有効にすると、類似度スコアがGPT-4によって再計算され、より精度の高いランキングが得られます：

```json
{
  "patents": [
    {
      "patent_number": "JP7748659",
      "title": "健康状態判定方法、及び、健康状態判定システム",
      "summary": "本発明は、健康状態判定方法、及び、健康状態判定システムに関する。...",
      "claims": "【請求項1】コンピュータによって実行される健康状態判定方法であって、...",
      "similarity_score": 0.9
    },
    {
      "patent_number": "JP7748678",
      "title": "計測装置",
      "summary": "本発明は生体信号を計測する計測装置に関するものである。...",
      "claims": "【請求項1】生体信号を計測する計測装置であって、...",
      "similarity_score": 0.6
    }
  ],
  "total_count": 5
}
```

## 仮請求項の書き方

### 良い例

```json
{
  "provisional_claims": [
    "電子機器において、ユーザーの生体情報を取得するセンサーと、前記センサーから取得した生体情報を解析する処理部と、を備える装置。",
    "前記処理部は、生体情報に基づいてユーザーの健康状態を判定する。",
    "前記センサーは、心拍数、血圧、体温のうち少なくとも1つを測定する。"
  ]
}
```

**ポイント:**
- 具体的な技術的特徴を記載
- 複数の請求項で発明を多角的に表現
- 特許請求項の形式に準拠

### 避けるべき例

```json
{
  "provisional_claims": [
    "健康管理装置",
    "センサー付きデバイス"
  ]
}
```

**問題点:**
- 抽象的すぎて技術的特徴が不明確
- 検索精度が低下する

## パフォーマンスと制限

### 処理時間

- **再ランキングなし**: 通常1-3秒（検索件数に依存）
- **再ランキングあり**: 5-30秒（再ランキング対象件数とバッチサイズに依存）

### 取得件数の制限

- 最大1000件まで取得可能
- 現在のインデックスには約562件のデータが格納されています

### 再ランキングの推奨設定

| 用途 | `top` | `enable_reranking` | `reranking_count` |
|------|-------|-------------------|-------------------|
| クイック確認 | 10-50 | `false` | - |
| 詳細分析 | 100-500 | `true` | 100 |
| 網羅的調査 | 1000 | `true` | 200 |

## トラブルシューティング

### MCPサーバーに接続できない

```
❌ 初期化に失敗
```

**対処法:**
- MCPサーバーが起動しているか確認: `docker compose ps`
- URLが正しいか確認: デフォルトは `http://localhost:8000`（`patent_claim_extract`は`8020`なので注意）
- ファイアウォール設定を確認

### ツールが見つからない

```
❌ whitespace_search ツールが見つかりません
```

**対処法:**
- `main.py`の`MCP_TOOL_OPERATIONS`リストに`"whitespace_search"`が含まれているか確認
- サーバーを再起動: `docker compose restart app`
- サーバーログを確認: `docker compose logs app`

### Azure AI Search エラー

```
❌ ツール実行に失敗しました: Azure AI Search returned an error
```

**対処法:**
- Azure AI Search インデックスが作成されているか確認
- インデックスにデータが投入されているか確認: `make data-ingest-test`
- `.env`ファイルの`AZURE_SEARCH_ENDPOINT`と`AZURE_SEARCH_API_KEY`を確認
- Azure Portal でインデックスの状態を確認

### データが見つからない

```json
{
  "patents": [],
  "total_count": 0
}
```

**対処法:**
- インデックスにデータが投入されているか確認
- 仮請求項の内容が具体的か確認
- 検索クエリの日本語表記を確認（文字化けなど）

### 再ランキングエラー

```
❌ Re-ranking failed
```

**対処法:**
- Azure OpenAI GPT-4 APIキーが正しく設定されているか確認
- `.env`ファイルの`AZURE_OPENAI_API_KEY`と`AZURE_OPENAI_DEPLOYMENT_NAME`を確認
- APIクォータが残っているか確認
- `reranking_batch_size`を小さくしてみる（例: 10）

### レスポンスが大きすぎる

1000件のデータを取得すると、JSONレスポンスが非常に大きくなる可能性があります。

**対処法:**
- `top`パラメータを小さくする（例: 100）
- 必要な場合のみ大量のデータを取得
- クライアント側のメモリ制限を確認

## データ投入

### インデックス作成

```bash
cd mcp-server/scripts/data
make index-create
```

### テストデータ投入（10件）

```bash
make data-ingest-test
```

### 全データ投入

```bash
make data-ingest
```

### データ確認

Azure Portal または REST API で確認:

```bash
# ドキュメント数を確認
curl -X GET "https://<search-service-name>.search.windows.net/indexes/<index-name>/docs/$count?api-version=2024-07-01" \
  -H "api-key: <api-key>"
```

## その他のコマンド

### ヘルプを表示

```bash
docker compose exec test-client python scripts/mcp_client/http/cli.py --help
docker compose exec test-client python scripts/mcp_client/http/cli.py send --help
```

### MCPサーバーのツール一覧を表示

```bash
docker compose exec test-client python scripts/mcp_client/http/cli.py send tools/list --url http://localhost:8000
```

## 関連ドキュメント

- [特許データ投入ガイド](../../../../docs/mcp-server/data/patent_ingestion.md)
- [特許インデックススキーマ](../../../../docs/mcp-server/data/patent_index_schema.md)
- [MCP HTTPクライアント仕様](../README.md)

## 技術詳細

### ベクトル検索

仮請求項のテキストをAzure OpenAI Embeddingモデル（`text-embedding-ada-002`）でベクトル化し、Azure AI Searchの`content_vector`フィールドとコサイン類似度で比較します。

### 再ランキング

Azure AI Searchの検索結果上位N件に対して、GPT-4が仮請求項と各特許の類似度を0.0-1.0のスコアで再評価します。これにより、セマンティック検索の精度が向上します。

### トークン制限への対応

特許文書が長すぎる場合（8192トークン超過）、自動的に以下の優先順位で切り詰めます：
1. タイトル（全文保持）
2. 要約（全文保持）
3. 請求項（残りトークン数まで）

この処理により、すべての特許データが確実にインデックスに投入されます。

