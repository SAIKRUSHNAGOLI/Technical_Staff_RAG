# Azure AI Search - 特許データ投入デプロイメントガイド

## 概要

このドキュメントは、Azure Blob Storage と Azure AI Search を使った特許データ投入の手順をまとめたデプロイメントガイドです。

**対応データ形式:**

- XML 形式（特許庁提供の XML ファイル）
- PDF 形式（特許 PDF ファイル）

**主な処理フロー:**

```
[1. インデックス作成] → [2. データアップロード] → [3. データ投入]
```

**関連スクリプト:**

| スクリプト                      | 説明                                | 場所                                 |
| ------------------------------- | ----------------------------------- | ------------------------------------ |
| `manage_patent_search_index.py` | Azure AI Search インデックス管理    | `mcp-server/scripts/data/index/`     |
| `upload_patents_to_blob.py`     | Azure Blob Storage へのアップロード | `mcp-server/scripts/data/upload/`    |
| `run_batch_ingest.py`           | XML データの投入                    | `mcp-server/scripts/data/ingest/`    |
| `patent_pdf_ingester.py`        | PDF データの投入                    | `mcp-server/scripts/data/ingestion/` |

---

## 事前準備

### 1. Azure リソースの作成

以下の Azure リソースが必要です:

- **Azure AI Search サービス**
  - SKU: Standard (S1) 以上推奨
  - リージョン: East US / Japan East 等
- **Azure Blob Storage アカウント**
  - コンテナ: `patent-xml`, `patent-pdfs`
- **Azure OpenAI サービス**
  - デプロイ: `text-embedding-ada-002` (Embedding 用)
  - デプロイ: `gpt-4o` (Vision API、特許番号抽出用)

### 2. 環境変数の設定

`.env` ファイルに以下の環境変数を設定してください:

```bash
# Azure AI Search
AZURE_SEARCH_ENDPOINT=https://your-resource.search.windows.net
AZURE_SEARCH_API_KEY=your-search-api-key
AZURE_SEARCH_INDEX_NAME=patents-dev

# Azure AI Search - インデックス名（用途別）
AZURE_SEARCH_CLEARANCE_INDEX_NAME=patents-clearance-index
AZURE_SEARCH_WHITESPACE_INDEX_NAME=patents-whitespace-index

# Azure Blob Storage
AZURE_STORAGE_CONNECTION_STRING=DefaultEndpointsProtocol=https;AccountName=xxx;AccountKey=xxx;...
AZURE_STORAGE_CONTAINER_NAME=patent-xml

# Azure Blob Storage - コンテナ名（用途別）
AZURE_STORAGE_CLEARANCE_CONTAINER_NAME=clearance-patents
AZURE_STORAGE_WHITESPACE_CONTAINER_NAME=whitespace-patents

# Azure OpenAI (Embedding用)
AZURE_OPENAI_ENDPOINT=https://your-openai.openai.azure.com
AZURE_OPENAI_API_KEY=your-openai-api-key
AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME=text-embedding-ada-002
```

### 3. Docker 環境の起動

```bash
# すべてのサービスを起動
docker-compose up -d

# MCP Server のログを確認
docker-compose logs -f mcp-server
```

---

## 完全なデータ投入フロー

### ステップ 1: Azure AI Search インデックスの作成

まず、Azure AI Search のインデックスを作成します。

```bash
# インデックス作成
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create

# インデックス情報を確認
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py info
```

**インデックスの削除（注意）:**

```bash
# インデックスを削除（すべてのデータが削除されます）
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py delete
```

### ステップ 2: データを Azure Blob Storage にアップロード

特許データを Azure Blob Storage にアップロードします。

#### XML ファイルのアップロード

```bash
# ローカルディレクトリからアップロード
docker-compose exec mcp-server python scripts/data/upload/upload_patents_to_blob.py \
  --source-type local \
  --source-path /path/to/xml_files \
  --file-type xml \
  --prefix v2/xmls/

# S3 からアップロード
docker-compose exec mcp-server python scripts/data/upload/upload_patents_to_blob.py \
  --source-type s3 \
  --source-path s3://bucket-name/path/ \
  --file-type xml \
  --prefix v2/xmls/

# GCS からアップロード
docker-compose exec mcp-server python scripts/data/upload/upload_patents_to_blob.py \
  --source-type gcs \
  --source-path gs://bucket-name/path/ \
  --file-type xml \
  --prefix v2/xmls/
```

#### PDF ファイルのアップロード

```bash
# ローカルディレクトリからアップロード
docker-compose exec mcp-server python scripts/data/upload/upload_patents_to_blob.py \
  --source-type local \
  --source-path /path/to/pdf_files \
  --file-type pdf \
  --prefix v2/pdfs/
```

**アップロード先の確認:**

```bash
# Azure Portal または Azure Storage Explorer で確認
# コンテナ: patent-xml または patent-pdfs
# プレフィックス: v2/xmls/ または v2/pdfs/
```

### ステップ 3: Azure AI Search にデータを投入

#### XML データの投入

```bash
# v2/xmls/ 配下のすべての XML を投入
docker-compose exec mcp-server python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --batch-size 1000

# テスト実行（10件のみ）
docker-compose exec mcp-server python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --max-files 10

# 強制再投入（既存データを再処理）
docker-compose exec mcp-server python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --force-reimport
```

#### PDF データの投入

```bash
# v2/pdfs/ 配下のすべての PDF を投入
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --prefix v2/pdfs/ \
  --batch-size 1000 \
  --max-concurrent 5

# テスト実行（10件のみ）
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --prefix v2/pdfs/ \
  --max-files 10

# 強制再投入（既存データを再処理）
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --prefix v2/pdfs/ \
  --force-reimport
```

**投入結果の確認:**

```bash
# Azure Portal の Azure AI Search で確認
# インデックス: patents-dev
# ドキュメント数: 投入したファイル数と一致することを確認
```

---

## クイックスタートガイド

### XML データの投入（初回）

```bash
# 1. インデックス作成
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create

# 2. XMLファイルをアップロード
docker-compose exec mcp-server python scripts/data/upload/upload_patents_to_blob.py \
  --source-type local \
  --source-path /path/to/xml_files \
  --file-type xml \
  --prefix v2/xmls/

# 3. Azure AI Search に投入
docker-compose exec mcp-server python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --batch-size 1000
```

### PDF データの投入（初回）

```bash
# 1. インデックス作成（既に作成済みの場合はスキップ）
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create

# 2. PDFファイルをアップロード
docker-compose exec mcp-server python scripts/data/upload/upload_patents_to_blob.py \
  --source-type local \
  --source-path /path/to/pdf_files \
  --file-type pdf \
  --prefix v2/pdfs/

# 3. Azure AI Search に投入
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --prefix v2/pdfs/ \
  --batch-size 1000 \
  --max-concurrent 5
```

---

## パフォーマンスチューニング

### XML データ投入のパフォーマンス

| バッチサイズ | 処理速度 (ファイル/秒) | 1000 件完了時の所要時間 |
| ------------ | ---------------------- | ----------------------- |
| 500          | 8-10                   | 約 2 分                 |
| 1000         | 10-12                  | 約 1.5 分               |
| 2000         | 12-15                  | 約 1 分                 |

**推奨設定:**

- バッチサイズ: `1000` (メモリとスピードのバランス)
- Azure AI Search SKU: Standard (S1) 以上

### PDF データ投入のパフォーマンス

| 並列数 | 処理速度 (ファイル/秒) | 1000 件完了時の所要時間 |
| ------ | ---------------------- | ----------------------- |
| 1      | 0.5                    | 約 33 分                |
| 3      | 1.2                    | 約 14 分                |
| 5      | 1.8                    | 約 9 分                 |
| 10     | 2.5                    | 約 7 分                 |

**推奨設定:**

- 並列処理数: `5-10` (Azure OpenAI のレート制限に注意)
- バッチサイズ: `1000`
- Azure OpenAI TPM/RPM: クォータを確認して調整

**注意点:**

- 並列数を増やしすぎると Azure OpenAI のレート制限に達します
- PDF 投入は XML よりも時間がかかります（OCR、Vision API 処理含む）

---

## トラブルシューティング

### エラー: `Index not found`

**原因:** インデックスが作成されていません。

**対処法:**

```bash
# インデックスを作成
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create
```

### エラー: `Blob not found`

**原因:** Blob Storage にファイルがアップロードされていません。

**対処法:**

```bash
# ファイルをアップロード
docker-compose exec mcp-server python scripts/data/upload/upload_patents_to_blob.py \
  --source-type local \
  --source-path /path/to/files \
  --file-type xml \
  --prefix v2/xmls/
```

### エラー: `ModuleNotFoundError: No module named 'app'`

**原因:** スクリプト実行時に PYTHONPATH が設定されていません。

**対処法:**

スクリプト実行前に必ず PYTHONPATH を設定してください:

```bash
# ❌ 間違った実行方法
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create

# ✅ 正しい実行方法
docker-compose exec mcp-server bash -c "cd /usr/src/app && PYTHONPATH=/usr/src/app \
  python scripts/data/index/manage_patent_search_index.py create"
```

**理由:**

- `app`モジュールは`/usr/src/app`ディレクトリにあります
- Python は`PYTHONPATH`を参照してモジュールを探します
- `cd /usr/src/app`で作業ディレクトリを変更し、`PYTHONPATH=/usr/src/app`を設定することで、正しくモジュールを import できます

### エラー: `ModuleNotFoundError: No module named 'tenacity'`

**原因:** MCP Server コンテナが古く、依存関係がインストールされていません。

**対処法:**

コンテナを再ビルドして依存関係をインストールしてください:

```bash
# コンテナを停止
docker-compose down mcp-server

# コンテナを再ビルド
docker-compose build mcp-server

# コンテナを起動
docker-compose up -d mcp-server

# ログを確認
docker-compose logs -f mcp-server
```

**理由:**

- `pyproject.toml`に新しい依存関係（`tenacity`等）が追加された場合、コンテナの再ビルドが必要です
- `docker-compose up`では既存のイメージを使用するため、依存関係が更新されません

### エラー: `特許番号抽出失敗` (PDF 投入時)

**原因:** PDF から特許番号を抽出できませんでした。

**4 段階フォールバックの詳細:**

PDF 投入時、特許番号抽出は以下の 4 段階で試行されます:

1. **ファイル名から抽出**

   - 正規表現で特許番号を抽出（例: `JP2025090412A.pdf` → `JP2025090412A`）
   - 最も高速で確実な方法

2. **PyMuPDF でテキスト抽出**

   - PDF からテキストを抽出し、正規表現で特許番号を検索
   - テキストベースの PDF で有効

3. **Tesseract OCR でテキスト抽出**

   - PDF を OCR で読み取り、特許番号を検索
   - スキャン画像の PDF で有効

4. **Azure OpenAI Vision API で抽出**
   - Vision API を使って PDF の画像から特許番号を抽出
   - 最も高精度だが、最も遅い方法

**失敗例:**

以下のような PDF は 4 段階すべてで失敗する可能性があります:

- ファイル名が不正規（例: `JPU_003245040-000001.pdf`）
- PDF 内に特許番号が記載されていない
- スキャン画像の品質が低い
- OCR では読み取れないフォント

**対処法:**

1. **ファイル名を正規化する:**

   ```bash
   # 例: JPU_003245040-000001.pdf → JP003245040U.pdf
   mv JPU_003245040-000001.pdf JP003245040U.pdf
   ```

2. **PDF が壊れていないか確認:**

   ```bash
   # PDFを開いて内容を確認
   docker-compose exec mcp-server bash -c "apt-get update && apt-get install -y poppler-utils"
   docker-compose exec mcp-server pdfinfo /tmp/patent-pdfs/JP6845156B2.pdf
   ```

3. **手動で特許番号を確認:**
   - PDF を開いて、特許番号が正しく記載されているか確認
   - 記載がない場合は、元データから再生成を検討

### エラー: `Embedding エラー` (PDF 投入時)

**原因:** Azure OpenAI のレート制限に達しました。

**対処法:**

1. 並列数を減らす: `--max-concurrent 3`
2. 少し待機してから再実行
3. Azure OpenAI のクォータを確認

### エラー: `投入失敗しました`

**原因:** Azure AI Search への投入に失敗しました。

**対処法:**

1. インデックスが存在するか確認
2. ドキュメントスキーマが正しいか確認
3. Azure AI Search の状態確認（Portal で確認）

### 警告: `トークン数 XXX が YYY を超過しました` (PDF 投入時)

**原因:** 特許文書のトークン数が上限（8192）を超えました。

**対処法:**

- 警告のみで処理は継続します
- Embedding テキストは切り詰められますが、致命的な問題ではありません

### エラー: `patent_pdf_ingester.py`が CLI として実行できない

**原因:** `PatentPdfIngester`クラスには CLI インターフェースが用意されていません。

**対処法:**

一時的な Python スクリプトを作成して実行してください:

```bash
docker-compose exec mcp-server bash -c 'cat > /tmp/run_pdf_ingest.py << '\''EOF'\''
#!/usr/bin/env python3
import asyncio
import logging
import sys
sys.path.insert(0, "/usr/src/app")

from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.storage.blob import BlobServiceClient
from app.api.infra.adapters import AzureOpenAIAdapter
from app.api.infra.services import PatentNumberExtractor
from app.core.config import settings
from scripts.data.ingestion.patent_pdf_ingester import PatentPdfIngester

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

async def main():
    blob_service = BlobServiceClient.from_connection_string(settings.AZURE_STORAGE_CONNECTION_STRING)
    container_client = blob_service.get_container_client("clearance-patents")  # コンテナ名を変更
    search_client = SearchClient(
        endpoint=settings.AZURE_SEARCH_ENDPOINT,
        index_name="patents-clearance-index",  # インデックス名を変更
        credential=AzureKeyCredential(settings.AZURE_SEARCH_API_KEY),
    )
    openai_adapter = AzureOpenAIAdapter()
    patent_extractor = PatentNumberExtractor()

    ingester = PatentPdfIngester(
        container_client=container_client,
        search_client=search_client,
        openai_adapter=openai_adapter,
        patent_number_extractor=patent_extractor,
        prefix="sample-pdfs/",
        max_files=5,  # 必要に応じて変更
        max_concurrent=3,
        skip_existing=False,
    )

    await ingester.run()

if __name__ == "__main__":
    asyncio.run(main())
EOF
python /tmp/run_pdf_ingest.py'
```

**パラメータのカスタマイズ:**

- `container_client = blob_service.get_container_client("コンテナ名")`: Blob Storage コンテナ名
- `index_name="インデックス名"`: Azure AI Search インデックス名
- `prefix="プレフィックス/"`: Blob Storage 内のプレフィックス
- `max_files=5`: 処理する最大ファイル数（テスト用、本番では削除）
- `max_concurrent=3`: 並列処理数
- `skip_existing=False`: 既存ドキュメントをスキップするか

### エラー: MCP Server コンテナが起動しない

**原因 1: 環境変数が不足している**

**対処法:**

`.env`ファイルを確認し、必要な環境変数がすべて設定されているか確認してください:

```bash
# 必須の環境変数を確認
cat mcp-server/.env | grep -E "AZURE_SEARCH_ENDPOINT|AZURE_STORAGE_CONNECTION_STRING"

# 期待される出力:
# AZURE_SEARCH_ENDPOINT=https://your-resource.search.windows.net
# AZURE_STORAGE_CONNECTION_STRING=DefaultEndpointsProtocol=https;...
```

**原因 2: ポートが既に使用されている**

**対処法:**

```bash
# ポート8030が使用されているか確認
lsof -i :8030

# 既存のコンテナを停止
docker-compose down mcp-server

# コンテナを再起動
docker-compose up -d mcp-server
```

### 処理が遅い

**対処法（XML）:**

- バッチサイズを増やす: `--batch-size 2000`
- Azure AI Search SKU を上げる（Standard S2 以上）

**対処法（PDF）:**

- 並列数を増やす: `--max-concurrent 10`（レート制限に注意）
- Azure OpenAI のクォータを増やす

### PDF 投入の成功率を上げる方法

PDF 投入の成功率を上げるためのベストプラクティス:

1. **ファイル名を正規化する:**

   - 標準形式: `JP{番号}{種別}.pdf` (例: `JP2025090412A.pdf`)
   - 実用新案: `JP{番号}U.pdf` (例: `JP003245040U.pdf`)

2. **PDF の品質を確認する:**

   - テキストベースの PDF を使用（スキャン画像は避ける）
   - 文字が明瞭に表示されることを確認

3. **少量ずつテストする:**

   ```bash
   # 最初は5件でテスト
   max_files=5

   # 成功率を確認してから本番投入
   max_files=1000
   ```

---

## インデックススキーマリファレンス

### フィールド一覧

| フィールド名        | 型                          | 説明                                | 検索可能    | フィルタ可能 | ソート可能 |
| ------------------- | --------------------------- | ----------------------------------- | ----------- | ------------ | ---------- |
| `id`                | Edm.String                  | ドキュメント ID（特許コード小文字） | ❌          | ✅           | ✅         |
| `patent_number`     | Edm.String                  | **特許番号**（日本国内向け人間可読形式）<br>・公開特許: `特開2025-036041`, `特開2021-123456`<br>・登録特許: `特許7748603号` | ✅          | ✅           | ❌         |
| `patent_code`       | Edm.String                  | **特許コード**（国際的に通じるGoogle Patents形式）<br>・公開特許: `JP2025036041A`, `JP2021123456A`<br>・登録特許: `JP7748603B2` | ✅          | ✅           | ❌         |
| `title`             | Edm.String                  | 特許タイトル                        | ✅          | ❌           | ❌         |
| `summary`           | Edm.String                  | 要約                                | ✅          | ❌           | ❌         |
| `claims`            | Edm.String                  | 請求項                              | ✅          | ❌           | ❌         |
| `applicant`         | Edm.String                  | 出願人                              | ✅          | ✅           | ❌         |
| `inventor`          | Edm.String                  | 発明者                              | ✅          | ✅           | ❌         |
| `application_date`  | Edm.DateTimeOffset          | 出願日                              | ❌          | ✅           | ✅         |
| `publication_date`  | Edm.DateTimeOffset          | 公開日                              | ❌          | ✅           | ✅         |
| `registration_date` | Edm.DateTimeOffset          | 登録日                              | ❌          | ✅           | ✅         |
| `kind_code`         | Edm.String                  | 公報種別（A, B1, B2 等）            | ❌          | ✅           | ❌         |
| `content_vector`    | Collection(Edm.Single)      | ベクトル (1536 次元)                | ✅ (Vector) | ❌           | ❌         |
| `claim_images`      | Collection(Edm.ComplexType) | 請求項の図面情報                    | ❌          | ❌           | ❌         |
| `claims_detail`     | Collection(Edm.ComplexType) | 請求項詳細                          | ✅          | ❌           | ❌         |

### 特許番号フォーマットの詳細

Azure AI Search に投入される特許番号は、以下の2つの形式で管理されます：

#### patent_number（日本国内向け人間可読形式）

| 特許種別 | フォーマット | 例 | 用途 |
|---------|------------|-----|------|
| 公開特許 | `特開{年}-{番号}` | `特開2025-036041` | J-PlatPat検索 |
| 登録特許 | `特許{番号}号` | `特許7748603号` | J-PlatPat検索 |

- **公開特許**の番号は6桁または7桁（先頭ゼロを保持）
- ハイフン（`-`）で年と番号を区切る

#### patent_code（国際的に通じるGoogle Patents形式）

| 特許種別 | フォーマット | 例 | 用途 |
|---------|------------|-----|------|
| 公開特許 | `JP{年}{番号}{Kind Code}` | `JP2025036041A` | Google Patents検索 |
| 登録特許 | `JP{番号}{Kind Code}` | `JP7748603B2` | Google Patents検索 |

- **Kind Code**: 公報種別（`A`: 公開、`B1`/`B2`: 登録）
- ハイフンなし、連続した文字列

#### 変換例

| patent_number | patent_code | Kind Code | 備考 |
|--------------|-------------|-----------|------|
| `特開2025-036041` | `JP2025036041A` | `A` | 先頭ゼロを保持 |
| `特開2021-123456` | `JP2021123456A` | `A` | 7桁番号 |
| `特許7748603号` | `JP7748603B2` | `B2` | 登録特許 |

**実装**: PDF投入時に `PatentNumberExtractor` が自動的に両形式を生成します。詳細は [patent_pdf_ingestion.md](/docs/dev/mcp-server/scripts/patent_pdf_ingestion.md) を参照してください。

### ベクトル検索設定

- **アルゴリズム:** HNSW (Hierarchical Navigable Small World)
- **距離メトリック:** Cosine Similarity
- **次元数:** 1536 (Azure OpenAI text-embedding-ada-002)
- **パラメータ:**
  - `m`: 4
  - `efConstruction`: 400
  - `efSearch`: 500

---

## 用途別インデックス管理

特許クリアランスとホワイトスペース探索で別々のインデックスを管理します。

### クリアランス用環境の完全フロー

#### 1. インデックス作成（環境変数から自動取得 - 推奨）

```bash
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create --purpose clearance
```

または明示的に指定:

```bash
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create --index-name patents-clearance-index
```

#### 2. PDF ファイルを Blob Storage にアップロード（環境変数から自動取得 - 推奨）

```bash
docker-compose exec mcp-server python scripts/data/upload/upload_patents_to_blob.py \
  --source-type local \
  --source-path /path/to/pdf_files \
  --file-type pdf \
  --purpose clearance \
  --prefix sample-pdfs/
```

または明示的に指定:

```bash
docker-compose exec mcp-server python scripts/data/upload/upload_patents_to_blob.py \
  --source-type local \
  --source-path /path/to/pdf_files \
  --file-type pdf \
  --container clearance-patents \
  --prefix sample-pdfs/
```

**例: コンテナ内の PDF をアップロード**

```bash
# PDFファイルをコンテナにコピー
docker cp docs/domains/patent/sample/特許PDF ak-mcp-server:/tmp/patent-pdfs

# アップロード実行（環境変数から自動取得）
docker-compose exec mcp-server python scripts/data/upload/upload_patents_to_blob.py \
  --source-type local \
  --source-path /tmp/patent-pdfs \
  --file-type pdf \
  --purpose clearance \
  --prefix sample-pdfs/
```

#### 3. PDF データを Azure AI Search に投入

**方法 1: CLIコマンドで実行（推奨 - 環境変数から自動取得）**

```bash
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --purpose clearance \
  --prefix sample-pdfs/ \
  --max-files 5
```

または明示的に指定:

```bash
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --container clearance-patents \
  --index-name patents-clearance-index \
  --prefix sample-pdfs/ \
  --max-files 5
```

**方法 2: 一時スクリプトを作成して実行（従来の方法）**

```bash
docker-compose exec mcp-server bash -c 'cat > /tmp/run_pdf_ingest_clearance.py << '\''EOF'\''
#!/usr/bin/env python3
import asyncio
import logging
import sys
sys.path.insert(0, "/usr/src/app")

from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.storage.blob import BlobServiceClient
from app.api.infra.adapters import AzureOpenAIAdapter
from app.api.infra.services import PatentNumberExtractor
from app.core.config import settings
from scripts.data.ingestion.patent_pdf_ingester import PatentPdfIngester

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

async def main():
    blob_service = BlobServiceClient.from_connection_string(settings.AZURE_STORAGE_CONNECTION_STRING)
    container_client = blob_service.get_container_client("clearance-patents")
    search_client = SearchClient(
        endpoint=settings.AZURE_SEARCH_ENDPOINT,
        index_name="patents-clearance-index",
        credential=AzureKeyCredential(settings.AZURE_SEARCH_API_KEY),
    )
    openai_adapter = AzureOpenAIAdapter()
    patent_extractor = PatentNumberExtractor()

    ingester = PatentPdfIngester(
        container_client=container_client,
        search_client=search_client,
        openai_adapter=openai_adapter,
        patent_number_extractor=patent_extractor,
        prefix="sample-pdfs/",
        max_files=5,  # テスト用: 実際は削除
        max_concurrent=3,
        skip_existing=False,
    )

    await ingester.run()

if __name__ == "__main__":
    asyncio.run(main())
EOF
python /tmp/run_pdf_ingest_clearance.py'
```

#### 4. 検索確認

```bash
docker-compose exec mcp-server bash -c 'cat > /tmp/check_clearance_index.py << '\''EOF'\''
#!/usr/bin/env python3
import sys
sys.path.insert(0, "/usr/src/app")

from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from app.core.config import settings

client = SearchClient(
    endpoint=settings.AZURE_SEARCH_ENDPOINT,
    index_name="patents-clearance-index",
    credential=AzureKeyCredential(settings.AZURE_SEARCH_API_KEY),
)

# ドキュメント数を取得
result = client.search("*", include_total_count=True, top=0)
print(f"✅ インデックス内のドキュメント数: {result.get_count()}件")

# 特定特許番号で検索
result = client.search("JP2025090412A", top=1)
docs = list(result)
if docs:
    print(f"✅ JP2025090412A の検索成功!")
    print(f"   タイトル: {docs[0].get('\''title'\'', '\''N/A'\'')[:100]}")
else:
    print("❌ JP2025090412A が見つかりませんでした")
EOF
python /tmp/check_clearance_index.py'
```

---

### ホワイトスペース用環境の完全フロー

#### 1. インデックス作成（環境変数から自動取得 - 推奨）

```bash
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create --purpose whitespace
```

または明示的に指定:

```bash
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create --index-name patents-whitespace-index
```

#### 2. PDF ファイルを Blob Storage にアップロード（環境変数から自動取得 - 推奨）

```bash
docker-compose exec mcp-server python scripts/data/upload/upload_patents_to_blob.py \
  --source-type local \
  --source-path /tmp/patent-pdfs \
  --file-type pdf \
  --purpose whitespace \
  --prefix sample-pdfs/
```

または明示的に指定:

```bash
docker-compose exec mcp-server python scripts/data/upload/upload_patents_to_blob.py \
  --source-type local \
  --source-path /tmp/patent-pdfs \
  --file-type pdf \
  --container whitespace-patents \
  --prefix sample-pdfs/
```

#### 3. PDF データを Azure AI Search に投入

**方法 1: CLIコマンドで実行（推奨 - 環境変数から自動取得）**

```bash
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --purpose whitespace \
  --prefix sample-pdfs/ \
  --max-files 5
```

または明示的に指定:

```bash
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --container whitespace-patents \
  --index-name patents-whitespace-index \
  --prefix sample-pdfs/ \
  --max-files 5
```

**方法 2: 一時スクリプトを作成して実行（従来の方法）**

```bash
docker-compose exec mcp-server bash -c 'cat > /tmp/run_pdf_ingest_whitespace.py << '\''EOF'\''
#!/usr/bin/env python3
import asyncio
import logging
import sys
sys.path.insert(0, "/usr/src/app")

from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.storage.blob import BlobServiceClient
from app.api.infra.adapters import AzureOpenAIAdapter
from app.api.infra.services import PatentNumberExtractor
from app.core.config import settings
from scripts.data.ingestion.patent_pdf_ingester import PatentPdfIngester

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

async def main():
    blob_service = BlobServiceClient.from_connection_string(settings.AZURE_STORAGE_CONNECTION_STRING)
    container_client = blob_service.get_container_client("whitespace-patents")
    search_client = SearchClient(
        endpoint=settings.AZURE_SEARCH_ENDPOINT,
        index_name="patents-whitespace-index",
        credential=AzureKeyCredential(settings.AZURE_SEARCH_API_KEY),
    )
    openai_adapter = AzureOpenAIAdapter()
    patent_extractor = PatentNumberExtractor()

    ingester = PatentPdfIngester(
        container_client=container_client,
        search_client=search_client,
        openai_adapter=openai_adapter,
        patent_number_extractor=patent_extractor,
        prefix="sample-pdfs/",
        max_files=5,  # テスト用: 実際は削除
        max_concurrent=3,
        skip_existing=False,
    )

    await ingester.run()

if __name__ == "__main__":
    asyncio.run(main())
EOF
python /tmp/run_pdf_ingest_whitespace.py'
```

#### 4. 検索確認

```bash
docker-compose exec mcp-server bash -c 'cat > /tmp/check_whitespace_index.py << '\''EOF'\''
#!/usr/bin/env python3
import sys
sys.path.insert(0, "/usr/src/app")

from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from app.core.config import settings

client = SearchClient(
    endpoint=settings.AZURE_SEARCH_ENDPOINT,
    index_name="patents-whitespace-index",
    credential=AzureKeyCredential(settings.AZURE_SEARCH_API_KEY),
)

# ドキュメント数を取得
result = client.search("*", include_total_count=True, top=0)
print(f"✅ インデックス内のドキュメント数: {result.get_count()}件")

# 特定特許番号で検索
result = client.search("JP2025090412A", top=1)
docs = list(result)
if docs:
    print(f"✅ JP2025090412A の検索成功!")
    print(f"   タイトル: {docs[0].get('\''title'\'', '\''N/A'\'')[:100]}")
else:
    print("❌ JP2025090412A が見つかりませんでした")
EOF
python /tmp/check_whitespace_index.py'
```

---

### 両方のインデックスを同時に確認

```bash
docker-compose exec mcp-server bash -c 'cat > /tmp/check_both_indexes.py << '\''EOF'\''
#!/usr/bin/env python3
import sys
sys.path.insert(0, "/usr/src/app")

from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from app.core.config import settings

print("=" * 60)
print("クリアランス用インデックス (patents-clearance-index)")
print("=" * 60)

clearance_client = SearchClient(
    endpoint=settings.AZURE_SEARCH_ENDPOINT,
    index_name="patents-clearance-index",
    credential=AzureKeyCredential(settings.AZURE_SEARCH_API_KEY),
)

result = clearance_client.search("*", include_total_count=True, top=0)
print(f"✅ ドキュメント数: {result.get_count()}件\n")

print("=" * 60)
print("ホワイトスペース用インデックス (patents-whitespace-index)")
print("=" * 60)

whitespace_client = SearchClient(
    endpoint=settings.AZURE_SEARCH_ENDPOINT,
    index_name="patents-whitespace-index",
    credential=AzureKeyCredential(settings.AZURE_SEARCH_API_KEY),
)

result = whitespace_client.search("*", include_total_count=True, top=0)
print(f"✅ ドキュメント数: {result.get_count()}件\n")
EOF
python /tmp/check_both_indexes.py'
```

---

## データ投入結果の確認

### 投入結果サマリー

実際の投入結果の例を以下に示します。

#### テスト対象 PDF（5 件）

| ファイル名               | 投入結果 | 備考                             |
| ------------------------ | -------- | -------------------------------- |
| JP2025090412A.pdf        | ✅ 成功  | 特許番号抽出成功                 |
| JP2025090579A.pdf        | ✅ 成功  | 特許番号抽出成功                 |
| JP6845156B2.pdf          | ❌ 失敗  | 特許番号抽出失敗（4 段階全失敗） |
| JP6881436B2.pdf          | ❌ 失敗  | 特許番号抽出失敗（4 段階全失敗） |
| JPU_003245040-000001.pdf | ❌ 失敗  | 特許番号抽出失敗（4 段階全失敗） |

**結果:**

- 成功: 2 件 (JP2025090412A, JP2025090579A)
- 失敗: 3 件 (JP6845156B2, JP6881436B2, JPU_003245040-000001)
- 成功率: 40%

### 特許番号抽出の 4 段階フォールバック

PDF 投入時、特許番号抽出は以下の 4 段階で試行されます:

```
[1] ファイル名から抽出
    ↓ 失敗
[2] PyMuPDFでテキスト抽出
    ↓ 失敗
[3] Tesseract OCRでテキスト抽出
    ↓ 失敗
[4] Azure OpenAI Vision APIで抽出
    ↓ 失敗
投入スキップ
```

**成功例（JP2025090412A.pdf）:**

- ファイル名から正常に抽出
- 4 段階のうち第 1 段階で成功

**失敗例（JP6845156B2.pdf）:**

- ファイル名から抽出失敗
- PyMuPDF → Tesseract OCR → Vision API と順次試行
- すべて失敗し、投入スキップ

### インデックスへの反映確認

#### クリアランス用インデックス

```bash
docker-compose exec mcp-server bash -c 'cat > /tmp/check_clearance_index.py << '\''EOF'\''
#!/usr/bin/env python3
import sys
sys.path.insert(0, "/usr/src/app")

from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from app.core.config import settings

client = SearchClient(
    endpoint=settings.AZURE_SEARCH_ENDPOINT,
    index_name="patents-clearance-index",
    credential=AzureKeyCredential(settings.AZURE_SEARCH_API_KEY),
)

# ドキュメント数を取得
result = client.search("*", include_total_count=True, top=0)
print(f"✅ インデックス内のドキュメント数: {result.get_count()}件")

# 特定特許番号で検索
for patent_number in ["JP2025090412A", "JP2025090579A"]:
    result = client.search(patent_number, top=1)
    docs = list(result)
    if docs:
        print(f"✅ {patent_number} の検索成功!")
        print(f"   タイトル: {docs[0].get('\''title'\'', '\''N/A'\'')[:100]}")
    else:
        print(f"❌ {patent_number} が見つかりませんでした")
EOF
python /tmp/check_clearance_index.py'
```

**期待される出力:**

```
✅ インデックス内のドキュメント数: 2件
✅ JP2025090412A の検索成功!
   タイトル: [特許タイトル...]
✅ JP2025090579A の検索成功!
   タイトル: [特許タイトル...]
```

#### ホワイトスペース用インデックス

```bash
docker-compose exec mcp-server bash -c 'cat > /tmp/check_whitespace_index.py << '\''EOF'\''
#!/usr/bin/env python3
import sys
sys.path.insert(0, "/usr/src/app")

from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from app.core.config import settings

client = SearchClient(
    endpoint=settings.AZURE_SEARCH_ENDPOINT,
    index_name="patents-whitespace-index",
    credential=AzureKeyCredential(settings.AZURE_SEARCH_API_KEY),
)

# ドキュメント数を取得
result = client.search("*", include_total_count=True, top=0)
print(f"✅ インデックス内のドキュメント数: {result.get_count()}件")

# 特定特許番号で検索
for patent_number in ["JP2025090412A", "JP2025090579A"]:
    result = client.search(patent_number, top=1)
    docs = list(result)
    if docs:
        print(f"✅ {patent_number} の検索成功!")
        print(f"   タイトル: {docs[0].get('\''title'\'', '\''N/A'\'')[:100]}")
    else:
        print(f"❌ {patent_number} が見つかりませんでした")
EOF
python /tmp/check_whitespace_index.py'
```

### 失敗した PDF の対処法

特許番号抽出に失敗した PDF については、以下の対処法があります:

1. **ファイル名を正規化する:**

   ```bash
   # 例: JPU_003245040-000001.pdf → JP003245040U.pdf
   mv JPU_003245040-000001.pdf JP003245040U.pdf
   ```

2. **PDF を再生成する:**

   - スキャン画像の PDF の場合、OCR の精度が低い可能性があります
   - 元のデータから再生成することを検討してください

3. **手動で特許番号を指定する（スクリプト改修が必要）:**
   - `PatentPdfIngester`クラスを拡張して、特許番号を手動で指定できるようにする
   - 現時点では対応していません

---

## 関連ドキュメント

### 開発ドキュメント

- [特許インデックス作成スクリプト](/docs/dev/mcp-server/scripts/patent_index_creation.md)
- [特許データ投入スクリプト（XML 版）](/docs/dev/mcp-server/scripts/patent_ingestion.md)
- [特許データ投入スクリプト（PDF 版）](/docs/dev/mcp-server/scripts/patent_pdf_ingestion.md)
- [Blob Storage アップロードスクリプト](/docs/dev/mcp-server/scripts/patent_upload_to_blob.md)

### 設計ドキュメント

- [Azure AI Search データ仕様書](/docs/spec-driven-dev/patent/azure-ai-search-data.md)

---

**作成日:** 2025-12-08
**バージョン:** 1.0
**対象環境:** Azure (Blob Storage + AI Search)
