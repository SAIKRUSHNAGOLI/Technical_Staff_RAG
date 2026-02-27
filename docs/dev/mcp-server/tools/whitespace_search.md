# 特許ホワイトスペース / 探索ツール (whitespace_search)

## 概要

申請予定の特許の仮請求項を元に、類似度の高い既存特許を検索するMCPツールです。
ベクトル検索を使用して意味的な類似性を評価し、技術的な重複や先行技術を特定します。

## 機能

- ✅ **ベクトル検索**: Azure AI Searchを使用した高精度なセマンティック検索
- ✅ **大量検索**: 最大1000件の類似特許を取得
- ✅ **再ランキング**: LLMによる上位候補の再評価（オプション）
- ✅ **類似度スコア**: 0.0-1.0の範囲で明確な類似度を提供

## アーキテクチャ

```
Request → Router → Usecase → Repository → Azure AI Search
                                        → Azure OpenAI (Embedding)
                                        → Azure OpenAI (Re-ranking)
```

### レイヤー構成

| レイヤー | ファイル | 責務 |
|---------|---------|------|
| **Presentation** | `whitespace_search_request.py`<br>`whitespace_search_response.py` | リクエスト/レスポンスデータ |
| **Application** | `whitespace_search_usecase.py`<br>`whitespace_search_repository_protocol.py`<br>`whitespace_search_prompt_builder.py` | ビジネスロジック<br>リポジトリインターフェース<br>プロンプト生成 |
| **Domain** | `similar_patent_entity.py`<br>`whitespace_search_entity.py` | ドメインエンティティ |
| **Infrastructure** | `whitespace_search_repository.py`<br>`azure_ai_search_adapter.py`<br>`azure_openai_adapter.py` | データアクセス<br>外部サービス連携 |
| **DI** | `whitespace_search_di.py` | 依存性注入 |
| **Router** | `patent.py` | APIエンドポイント |

## API仕様

### エンドポイント

```
POST /api/v1/mcp/patent/whitespace-search
```

### リクエスト

```json
{
  "provisional_claims": [
    "【請求項1】画像認識技術を用いた自動運転システム...",
    "【請求項2】前記画像認識技術は、深層学習モデルを使用し..."
  ],
  "top": 1000,
  "enable_reranking": false,
  "reranking_count": 100,
  "reranking_batch_size": 20
}
```

| パラメータ | 型 | 必須 | デフォルト | 説明 |
|----------|------|-----|----------|------|
| `provisional_claims` | `list[str]` | ✅ | - | 仮請求項リスト |
| `top` | `int` | ❌ | 1000 | 取得件数（1-1000） |
| `enable_reranking` | `bool` | ❌ | true | 再ランキング有効化 |
| `reranking_count` | `int` | ❌ | 100 | 再ランキング対象件数（1-200） |
| `reranking_batch_size` | `int` | ❌ | 20 | 再ランキングのバッチサイズ（1-50） |

### レスポンス

```json
{
  "patents": [
    {
      "patent_number": "JP2024-123456",
      "title": "AI搭載の自動運転制御システム",
      "summary": "人工知能を活用した...",
      "claims": "【請求項1】...",
      "similarity_score": 0.89
    },
    ...
  ],
  "total_count": 1000
}
```

| フィールド | 型 | 説明 |
|----------|------|------|
| `patents` | `list[SimilarPatent]` | 類似特許リスト（降順） |
| `total_count` | `int` | 取得した特許の総数 |

#### SimilarPatent

| フィールド | 型 | 説明 |
|----------|------|------|
| `patent_number` | `str` | 特許番号 |
| `title` | `str` | 発明の名称 |
| `summary` | `str` | 特許の要約 |
| `claims` | `str` | 請求項 |
| `similarity_score` | `float` | 類似度スコア（0.0-1.0） |

## セットアップ

### 1. 環境変数設定

`.env`ファイルに以下を追加。

```bash
# Azure AI Search
AZURE_SEARCH_ENDPOINT=https://your-search-service.search.windows.net
AZURE_SEARCH_API_KEY=your-search-api-key
AZURE_SEARCH_INDEX_NAME=patents-index

# Azure OpenAI
AZURE_OPENAI_ENDPOINT=https://your-openai-resource.openai.azure.com
AZURE_OPENAI_API_KEY=your-openai-api-key
AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME=text-embedding-ada-002
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4o-mini
```

### 2. インデックス作成

```bash
# インデックスを作成
cd mcp-server/scripts/data
make create-index

# または直接実行
cd mcp-server
python scripts/data/create_patent_search_index.py
```

詳細は [特許インデックス作成スクリプト](../scripts/patent_index_creation.md) を参照してください。

### 3. データ投入

特許データをAzure AI Searchに投入します。

#### 3.1 XMLファイルのアップロード（Blob Storageへ）

まず、J-PlatPat ST96形式のXMLファイルをAzure Blob Storageにアップロードします。

```bash
# ローカルディレクトリから
cd mcp-server/scripts/data
make upload-patents-from-local SOURCE=/path/to/xml_files

# S3から
make upload-patents-from-s3 SOURCE=s3://bucket/path

# GCSから
make upload-patents-from-gcs SOURCE=gs://bucket/path

# Google Driveから
make upload-patents-from-gdrive SOURCE=folder_id
```

詳細は [patent_upload_to_blob.md](../scripts/patent_upload_to_blob.md) を参照してください。

#### 3.2 データの投入（Blob Storage → AI Search）

Blob StorageからXMLを取得し、パース・ベクトル化してAI Searchに投入します。

```bash
# 全ファイル投入
cd mcp-server/scripts/data
make ingest-patents

# テスト（10件のみ）
make ingest-patents-test

# 特定のフォルダのみ
make ingest-patents-prefix PREFIX=folder/
```

詳細は [patent_ingestion.md](../scripts/patent_ingestion.md) を参照してください。

## 使用方法

### 基本的な使用（デフォルト：再ランキングあり）

```bash
curl -X POST http://localhost:8000/api/v1/mcp/patent/whitespace-search \
  -H "Content-Type: application/json" \
  -d '{
    "provisional_claims": [
      "【請求項1】画像認識技術を用いた自動運転システム"
    ],
    "top": 1000
  }'
```

### 高速検索（再ランキングなし）

```bash
curl -X POST http://localhost:8000/api/v1/mcp/patent/whitespace-search \
  -H "Content-Type: application/json" \
  -d '{
    "provisional_claims": [
      "【請求項1】画像認識技術を用いた自動運転システム"
    ],
    "top": 1000,
    "enable_reranking": false
  }'
```

## 再ランキング機能

### 概要

初回検索で取得した上位候補をLLMで再評価し、精度を向上させます。
**デフォルトで有効**です。

### メリット

- ✅ **高精度**: ベクトル検索のみより10-20%精度向上
- ✅ **意味的理解**: キーワードマッチではなく本質的な類似性を評価
- ✅ **柔軟性**: 対象件数を調整可能
- ✅ **デフォルト有効**: 明示的に無効化しない限り、常に高精度な結果を提供

### デメリット

- ⚠️ **処理時間**: 10-30秒程度かかる（候補数による）
- ⚠️ **コスト**: LLM APIコールが発生

### 使用方法

1. **通常使用（推奨）**: デフォルトで再ランキング有効（高精度）
2. **高速化が必要な場合**: `enable_reranking=false`で再ランキング無効化（1-2秒）

## パフォーマンス

| 処理 | 件数 | 処理時間（目安） |
|------|------|---------------|
| デフォルト（再ランキング100件） | 1000件 | 20-30秒 |
| 再ランキング（50件） | 1000件 | 10-15秒 |
| ベクトル検索のみ | 1000件 | 1-2秒 |

## エラーハンドリング

### BadRequestException

```json
{
  "detail": "仮請求項リストが空です"
}
```

### ExternalServiceException

```json
{
  "detail": "類似特許検索に失敗しました: Connection timeout"
}
```

## テスト

```bash
# ユニットテスト
pytest tests/unit/test_whitespace_search_usecase.py

# 統合テスト
pytest tests/integration/test_whitespace_search_api.py
```

## トラブルシューティング

### インデックスが見つからない

```
ValueError: AZURE_SEARCH_INDEX_NAME is required
```

**解決策**: `.env`ファイルに`AZURE_SEARCH_INDEX_NAME`を設定

### ベクトルフィールドが見つからない

```
SearchIndexException: Field 'content_vector' not found
```

**解決策**: インデックススキーマを確認し、`content_vector`フィールドを追加

### 再ランキングでタイムアウト

```
ExternalServiceException: LLM request timeout
```

**解決策**: `reranking_count`または`reranking_batch_size`を減らす

## 参考資料

- [特許インデックス作成スクリプト](../scripts/patent_index_creation.md)
- [特許XMLファイルアップロードスクリプト](../scripts/patent_upload_to_blob.md)
- [特許データ投入スクリプト](../scripts/patent_ingestion.md)
- [特許インデックススキーマ（Azure AI Search）](../data/patent_index_schema.md)
- [Azure OpenAI Embedding API](https://learn.microsoft.com/azure/ai-services/openai/concepts/embeddings)
- [HNSW アルゴリズム](https://arxiv.org/abs/1603.09320)
