# Azure AI Search - 特許検索インデックス作成ガイド

## 概要

`manage_patent_search_index.py` は、Azure AI Search で特許検索用インデックスを作成・管理するための CLI ツールです。

**対応コマンド:**
- `create` - インデックスを作成
- `delete` - インデックスを削除
- `clear` - 全ドキュメントを削除（インデックス定義は保持）

**Script パス:** `mcp-server/scripts/data/index/manage_patent_search_index.py`

---

## 前提条件

### 1. 環境変数の設定

`.env` ファイルに以下の環境変数を設定してください:

```bash
# Azure AI Search
AZURE_SEARCH_ENDPOINT=https://your-resource.search.windows.net
AZURE_SEARCH_API_KEY=your-search-api-key
AZURE_SEARCH_INDEX_NAME=patents-dev  # デフォルトインデックス名
```

### 2. MCP Server コンテナの起動

```bash
docker-compose up -d mcp-server
```

---

## インデックススキーマ

作成されるインデックスには以下のフィールドが含まれます:

### 基本情報フィールド

| フィールド名 | 型 | 説明 | 検索可能 | フィルタ可能 | ソート可能 |
|------------|----|----|---------|------------|-----------|
| `id` | String | 一意識別子（キー） | - | ✅ | ✅ |
| `patent_number` | String | 人間可読形式（特開2021-123456） | ✅ | ✅ | ✅ |
| `patent_code` | String | Google Patents形式（JP2021123456A） | ✅ | ✅ | ✅ |
| `title` | String | 特許タイトル | ✅ | - | - |
| `summary` | String | 要約 | ✅ | - | - |
| `claims` | String | 請求項（全文） | ✅ | - | - |

### メタデータフィールド

| フィールド名 | 型 | 説明 | 検索可能 | フィルタ可能 | ソート可能 |
|------------|----|----|---------|------------|-----------|
| `applicant` | String | 出願人 | ✅ | ✅ | - |
| `inventor` | String | 発明者 | ✅ | - | - |
| `application_date` | DateTimeOffset | 出願日 | - | ✅ | ✅ |
| `publication_date` | DateTimeOffset | 公開日 | - | ✅ | ✅ |
| `registration_date` | DateTimeOffset | 登録日 | - | ✅ | ✅ |
| `kind_code` | String | 公報種別（A, B1, B2） | - | ✅ | - |

### 請求項詳細情報（Complex型配列）

`claims_detail[]` - 各請求項の詳細:
- `claim_number` (Int32) - 請求項番号
- `claim_text` (String, 検索可能) - 請求項テキスト
- `claim_type` (String) - 請求項タイプ（独立項/従属項）
- `dependent_claim_numbers` (Int32[]) - 引用請求項番号
- `claim_items[]` - 構成要件（Complex型配列）
  - `item_number` (String) - 構成要件番号
  - `description` (String, 検索可能) - 構成要件説明
  - `reference_numbers` (String[]) - 参照符号

### 画像参照情報（Complex型配列）

`claim_images[]` - 請求項に関連する画像:
- `claim_number` (Int32) - 請求項番号
- `filename` (String) - ファイル名
- `category` (String) - カテゴリ（化学式/図面/表）
- `blob_path` (String) - Azure Blob Storage パス
- `reference_tag` (String) - 参照タグ

### ベクトル検索フィールド

| フィールド名 | 型 | 次元数 | アルゴリズム | 距離メトリック |
|------------|----|----|---------|------------|
| `content_vector` | Single[] | 1536 | HNSW | Cosine類似度 |

**ベクトル検索パラメータ:**
- `m`: 4（近傍接続数）
- `ef_construction`: 400（インデックス構築時の近傍探索数）
- `ef_search`: 500（検索時の近傍探索数）

---

## コマンド実行方法

### 1. インデックス作成

```bash
# 環境変数から自動取得（推奨）
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create --purpose clearance
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create --purpose whitespace

# デフォルトインデックス名で作成（AZURE_SEARCH_INDEX_NAME）
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create

# カスタムインデックス名で作成（明示的に指定）
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create --index-name patents-prod
```

**実行例:**
```bash
$ docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create

Azure AI Search エンドポイント: https://your-resource.search.windows.net
インデックス名: patents-dev

インデックスを作成中...
インデックス 'patents-dev' を作成しました

インデックス情報:
   - フィールド数: 13 個
   - ベクトルプロファイル: 1 個
   - アルゴリズム: 1 個
```

**エラーケース（既存インデックス）:**
```bash
インデックス 'patents-dev' は既に存在します
   削除して再作成する場合は、以下を実行してください:
   python scripts/data/index/manage_patent_search_index.py delete
```

### 2. インデックス削除

```bash
# 確認プロンプトあり
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py delete

# 確認なし（強制削除）
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py delete --force

# カスタムインデックス名で削除
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py delete --index-name patents-test
```

**実行例:**
```bash
$ docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py delete

本当にインデックス 'patents-dev' を削除しますか？ [y/N]: y
インデックス 'patents-dev' を削除中...
インデックスを削除しました
```

### 3. 全ドキュメント削除（インデックス定義は保持）

```bash
# 確認プロンプトあり
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py clear

# 確認なし（強制削除）
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py clear --force
```

**実行例:**
```bash
$ docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py clear

本当にインデックス 'patents-dev' の全ドキュメントを削除しますか？ [y/N]: y
インデックス 'patents-dev' の全ドキュメントを削除中...
⏳ ドキュメント数をカウント中...
削除対象: 5,234 件のドキュメント
削除完了: 1,000 / 5,234 件
削除完了: 2,000 / 5,234 件
削除完了: 3,000 / 5,234 件
削除完了: 4,000 / 5,234 件
削除完了: 5,000 / 5,234 件
削除完了: 5,234 / 5,234 件
全ドキュメントを削除しました（5,234 件）
   インデックス定義 'patents-dev' は保持されています
```

---

## コマンドオプション一覧

### create

```bash
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create [OPTIONS]
```

**オプション:**
- `--index-name, -n TEXT` - インデックス名（明示的に指定する場合）
- `--purpose, -p TEXT` - 用途 (`clearance` / `whitespace`) - 環境変数から自動取得

**優先順位:** `--index-name` > `--purpose` > 環境変数 `AZURE_SEARCH_INDEX_NAME`

### delete

```bash
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py delete [OPTIONS]
```

**オプション:**
- `--force, -f` - 確認なしで削除
- `--index-name, -n TEXT` - インデックス名（明示的に指定する場合）
- `--purpose, -p TEXT` - 用途 (`clearance` / `whitespace`) - 環境変数から自動取得

**優先順位:** `--index-name` > `--purpose` > 環境変数 `AZURE_SEARCH_INDEX_NAME`

### clear

```bash
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py clear [OPTIONS]
```

**オプション:**
- `--force, -f` - 確認なしで削除
- `--index-name, -n TEXT` - インデックス名（明示的に指定する場合）
- `--purpose, -p TEXT` - 用途 (`clearance` / `whitespace`) - 環境変数から自動取得

**優先順位:** `--index-name` > `--purpose` > 環境変数 `AZURE_SEARCH_INDEX_NAME`

---

## トラブルシューティング

### エラー: `AZURE_SEARCH_ENDPOINT is not set`

**原因:** 環境変数が設定されていません。

**解決方法:**
```bash
# .env ファイルを確認
cat mcp-server/.env | grep AZURE_SEARCH

# 環境変数を設定
export AZURE_SEARCH_ENDPOINT=https://your-resource.search.windows.net
export AZURE_SEARCH_API_KEY=your-api-key
export AZURE_SEARCH_INDEX_NAME=patents-dev
```

### エラー: `Authentication failure`

**原因:** API キーが無効です。

**解決方法:**
1. Azure Portal で API キーを確認
2. `.env` ファイルの `AZURE_SEARCH_API_KEY` を更新
3. コンテナを再起動: `docker-compose restart mcp-server`

### エラー: `Index already exists`

**原因:** 指定したインデックス名が既に存在します。

**解決方法:**
```bash
# インデックスを削除してから再作成
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py delete --force
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create

# または、別のインデックス名を指定
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create --index-name patents-dev-2
```

### clear コマンドで削除するドキュメントがない

**原因:** インデックスが空です。

**解決方法:** データを投入してください（`patent_search_ingester.py` または `patent_pdf_ingester.py`）。

---

## クリアランス用 / ホワイトスペース用のインデックス分離

用途別にインデックスを分離できます。`--purpose` オプションを使用すると、環境変数から自動的にインデックス名を取得します:

```bash
# クリアランス用インデックス作成（推奨）
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create --purpose clearance

# ホワイトスペース用インデックス作成（推奨）
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create --purpose whitespace

# 明示的に指定する場合（従来の方法）
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create --index-name patents-clearance-index
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create --index-name patents-whitespace-index
```

**必要な環境変数:**
```bash
# .env ファイルに以下を追加
AZURE_SEARCH_CLEARANCE_INDEX_NAME=patents-clearance-index
AZURE_SEARCH_WHITESPACE_INDEX_NAME=patents-whitespace-index
```

---

## 関連ドキュメント

- [特許データ投入ガイド（XML）](./patent_ingestion.md)
- [特許データ投入ガイド（PDF）](./patent_pdf_ingestion.md)
- [Blob Storage アップロードガイド](./patent_upload_to_blob.md)
- [Azure AI Search データソース分離設計書](/docs/spec-driven-dev/patent/azure-ai-search-data.md)

---

**作成日:** 2025-12-08
**バージョン:** 1.0
