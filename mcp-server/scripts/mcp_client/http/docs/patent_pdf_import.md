# 特許PDFインポートスクリプト

特許PDFファイルから特許情報（請求項、構成要素等）を抽出し、データベースに保存するスクリプトです。

## 概要

このスクリプトは以下の処理を実行します：

1. PDFファイルの読み込み（ローカルまたはGCS）
2. MCP（Model Context Protocol）サーバー経由で特許情報を抽出
3. 抽出したデータをデータベースに保存
4. インポート履歴を記録

## スクリプト種類

| スクリプト | 説明 | 対象 |
|-----------|------|------|
| `patent_pdf_to_db.py` | ローカルPDFファイルをインポート | ローカルファイルシステム |
| `patent_pdf_to_db_from_gcs.py` | GCS上のPDFファイルをインポート | Google Cloud Storage |

---

## 1. ローカルPDFのインポート

### 使い方（Makefile推奨）

```bash
# Makefileを使った簡単な実行
cd scripts/mcp_client/http
make local-import pdf_path='<PDF_PATH>' [OPTIONS]

# ヘルプを表示
make local-import ARGS='--help'
```

### 使い方（直接実行）

```bash
docker compose exec test-client python scripts/mcp_client/http/patent_pdf_to_db.py <PDF_PATH> [OPTIONS]
```

### オプション

| パラメータ/オプション | 説明 | デフォルト値 | 例 |
|-----------|------|------------|-----|
| `pdf_path` / `PDF_PATH` | PDFファイルのパス（必須） | - | `tests/assets/patent/sample.pdf` |
| `mode` / `--mode` | 抽出モード | `text` | `text` / `vision` |
| `temperature` / `--temperature` | LLM温度パラメータ | `0.0` | `0.0` |
| `overwrite` / `--overwrite` | 既存データを上書き | `false` | `true` |
| `ARGS` | Typerコマンドに直接渡す引数（Makefileのみ） | - | `ARGS='--help'` |
| `--mcp-server-url` | MCPサーバーのURL（直接実行のみ） | `http://app:8000` | - |

### 抽出モードについて

#### `text` モード（推奨・デフォルト）
- 埋め込みテキストを優先的に抽出
- テキストが不十分な場合、自動的にTesseract OCRを使用
- 高速・低コスト
- 日本語特許PDFに最適

#### `vision` モード
- Vision API（GPT-4 Vision等）を使用
- 画像ベースのPDFに対応
- 高コスト・時間がかかる
- 複雑なレイアウトや図表が多い場合に有効

### 実行例

#### 基本的な使い方（Makefile）

```bash
# デフォルト設定でインポート
cd scripts/mcp_client/http
make local-import pdf_path='/usr/src/app/tests/assets/patent/JP6845156B2.pdf'
```

#### 上書きモード（Makefile）

```bash
# 既存データを上書き
make local-import pdf_path='/usr/src/app/tests/assets/patent/JP6845156B2.pdf' overwrite=true
```

#### Visionモードで抽出（Makefile）

```bash
# Vision APIを使用（高精度だが低速・高コスト）
make local-import pdf_path='/usr/src/app/tests/assets/patent/scan_document.pdf' mode=vision
```

#### 温度パラメータの調整（Makefile）

```bash
# 温度を0.5に設定
make local-import pdf_path='/usr/src/app/tests/assets/patent/sample.pdf' temperature=0.5
```

---

#### 基本的な使い方（直接実行）

```bash
# デフォルト設定でインポート
docker compose exec test-client python scripts/mcp_client/http/patent_pdf_to_db.py tests/assets/patent/WOA1012011356-all.pdf
```

#### 上書きモード（直接実行）

```bash
# 既存データを上書き
docker compose exec test-client python scripts/mcp_client/http/patent_pdf_to_db.py \
  tests/assets/patent/WOA1012011356-all.pdf \
  --overwrite
```

#### Visionモードで抽出（直接実行）

```bash
# Vision APIを使用（高精度だが低速・高コスト）
docker compose exec test-client python scripts/mcp_client/http/patent_pdf_to_db.py \
  tests/assets/patent/scan_document.pdf \
  --mode vision
```

#### 温度パラメータの調整（直接実行）

```bash
# 温度を0.0に設定（より決定論的な出力）
docker compose exec test-client python scripts/mcp_client/http/patent_pdf_to_db.py \
  tests/assets/patent/sample.pdf \
  --temperature 0.0
```

---

## 2. GCSからのインポート

### 前提条件

**GCP認証情報ファイルの配置**
```bash
# secure/ ディレクトリに配置
mcp-server/secure/gcp-credentials.json
```

### 使い方（Makefile推奨）

```bash
# Makefileを使った簡単な実行
cd scripts/mcp_client/http
make gcs-import-single bucket='<BUCKET_NAME>' blob='<BLOB_PATH>' [OPTIONS]
make gcs-import-batch bucket='<BUCKET_NAME>' prefix='<PREFIX>' [OPTIONS]

# ヘルプを表示
make gcs-import-single ARGS='--help'
make gcs-import-batch ARGS='--help'
```

### 使い方（直接実行）

```bash
docker compose exec test-client python scripts/mcp_client/http/patent_pdf_to_db_from_gcs.py <COMMAND> [OPTIONS]
```

### オプション

#### 単一ファイルインポート

| パラメータ/オプション | 説明 | デフォルト値 | 必須 |
|-----------|------|------------|------|
| `bucket` / `--bucket-name` | GCSバケット名 | - | ✅ |
| `blob` / `BLOB_NAME` | GCS内のファイルパス | - | ✅ |
| `mode` / `--mode` | 抽出モード | `text` | - |
| `temperature` / `--temperature` | LLM温度パラメータ | `0.0` | - |
| `overwrite` / `--overwrite` | 既存データを上書き | `false` | - |
| `credentials` / `--credentials-path` | 認証情報ファイルパス | `/usr/src/app/secure/gcp-credentials.json` | - |
| `ARGS` | Typerコマンドに直接渡す引数（Makefileのみ） | - | - |

#### バッチインポート

| パラメータ/オプション | 説明 | デフォルト値 | 必須 |
|-----------|------|------------|------|
| `bucket` / `--bucket-name` | GCSバケット名 | - | ✅ |
| `prefix` / `--prefix` | GCS内のプレフィックス（フォルダパス） | - | ✅ |
| `mode` / `--mode` | 抽出モード | `text` | - |
| `temperature` / `--temperature` | LLM温度パラメータ | `0.0` | - |
| `overwrite` / `--overwrite` | 既存データを上書き | `false` | - |
| `credentials` / `--credentials-path` | 認証情報ファイルパス | `/usr/src/app/secure/gcp-credentials.json` | - |
| `ARGS` | Typerコマンドに直接渡す引数（Makefileのみ） | - | - |
| `--limit` | 処理するファイル数の上限（直接実行のみ） | なし | - |
| `--skip-existing` | 既に登録済みの特許をスキップ（直接実行のみ） | `false` | - |

### 実行例

#### 単一ファイルのインポート（Makefile）

```bash
# GCSから単一PDFをインポート
cd scripts/mcp_client/http
make gcs-import-single bucket='usage-analysis' blob='patents/JP2004146629A.pdf'
```

#### 上書きモード（Makefile）

```bash
# 既存データを上書き
make gcs-import-single bucket='usage-analysis' blob='patents/JP2004146629A.pdf' overwrite=true
```

#### フォルダ内の全PDFをバッチインポート（Makefile）

```bash
# 特定フォルダ内の全PDFをインポート
make gcs-import-batch bucket='usage-analysis' prefix='patents/2024/'
```

#### Visionモードで実行（Makefile）

```bash
# Vision APIを使用
make gcs-import-single bucket='usage-analysis' blob='patents/scan.pdf' mode=vision
```

---

#### 単一ファイルのインポート（直接実行）

```bash
# GCSから単一PDFをインポート
docker compose exec test-client python scripts/mcp_client/http/patent_pdf_to_db_from_gcs.py \
  register-single "patents/JP2004146629A.pdf" \
  --bucket-name usage-analysis \
  --credentials-path secure/gcp-credentials.json
```

#### 上書きモード（直接実行）

```bash
# 既存データを上書き
docker compose exec test-client python scripts/mcp_client/http/patent_pdf_to_db_from_gcs.py \
  register-single "patents/JP2004146629A.pdf" \
  --bucket-name usage-analysis \
  --credentials-path secure/gcp-credentials.json \
  --overwrite
```

#### フォルダ内の全PDFをバッチインポート（直接実行）

```bash
# 特定フォルダ内の全PDFをインポート
docker compose exec test-client python scripts/mcp_client/http/patent_pdf_to_db_from_gcs.py \
  register-batch \
  --prefix "patents/2024/" \
  --bucket-name usage-analysis \
  --credentials-path secure/gcp-credentials.json
```

#### 件数制限付きバッチインポート（直接実行）

```bash
# 最初の10件のみインポート
docker compose exec test-client python scripts/mcp_client/http/patent_pdf_to_db_from_gcs.py \
  register-batch \
  --prefix "patents/" \
  --limit 10 \
  --bucket-name usage-analysis \
  --credentials-path secure/gcp-credentials.json
```

#### 既存データをスキップ（直接実行）

```bash
# 既に登録済みの特許はスキップ
docker compose exec test-client python scripts/mcp_client/http/patent_pdf_to_db_from_gcs.py \
  register-batch \
  --prefix "patents/" \
  --skip-existing \
  --bucket-name usage-analysis \
  --credentials-path secure/gcp-credentials.json
```

---

## データベーススキーマ

### 保存されるテーブル

#### 1. `patents` - 特許メタデータ

- `patent_number`: 特許番号
- `kind_code`: 公報種別コード（A, B等）
- `title`: 発明の名称
- `application_date`: 出願日
- `publication_date`: 公開日
- `registration_date`: 登録日
- `applicant`: 出願人
- `inventor`: 発明者
- `summary`: 全体の概要

#### 2. `patent_claims` - 請求項

- `patent_id`: 特許ID（外部キー）
- `claim_number`: 請求項番号
- `claim_text`: 請求項の全文
- `claim_type`: 請求項タイプ（`independent` / `dependent`）
- `dependent_claim_numbers`: 従属する請求項番号（配列）
- `summary`: 請求項の要約

#### 3. `patent_claim_items` - 構成要素

- `claim_id`: 請求項ID（外部キー）
- `item_number`: 構成要素番号
- `description`: 構成要素の説明
- `reference_numbers`: 参照符号（配列）

#### 4. `patent_import_histories` - インポート履歴

- `patent_id`: 特許ID（外部キー）
- `patent_number`: 特許番号
- `source_type`: ソースタイプ（`local` / `gcs`）
- `source_path`: ソースパス
- `extraction_mode`: 抽出モード（`text` / `vision`）
- `extraction_method`: 実際の抽出方法（`text_embedded` / `ocr` / `vision_api`）
- `temperature`: 温度パラメータ
- `status`: 処理ステータス（`success` / `error` / `skipped`）
- `is_overwrite`: 上書きフラグ
- `error_message`: エラーメッセージ
- `pdf_size_bytes`: PDFファイルサイズ
- `started_at`: 処理開始時刻
- `completed_at`: 処理完了時刻
- `processing_time_seconds`: 処理時間（秒）
- `claims_count`: 抽出された請求項数
- `claim_items_count`: 抽出された構成要素数

---

## 抽出方法の自動選択

### 抽出モードと実際の抽出方法の関係

| 指定モード | 実際の抽出方法 | 条件 |
|-----------|---------------|------|
| `text` | `text_embedded` | 埋め込みテキストが十分に存在（100文字以上） |
| `text` | `ocr` | 埋め込みテキストが不十分→Tesseract OCRで抽出 |
| `vision` | `vision_api` | 常にVision APIを使用 |

この情報は`patent_import_histories.extraction_method`に記録されます。

---

## 便利な使い方

### ヘルプの表示

各コマンドのヘルプを表示するには、`ARGS='--help'`を使用します：

```bash
# ローカルPDFインポートのヘルプ
make local-import ARGS='--help'

# GCS単一ファイルインポートのヘルプ
make gcs-import-single ARGS='--help'

# GCSバッチインポートのヘルプ
make gcs-import-batch ARGS='--help'
```

### カスタムオプションの指定

`ARGS`パラメータを使うことで、Typerコマンドに直接オプションを渡すこともできます：

```bash
# 例: --verbose フラグを使用
make local-import pdf_path='/path/to/file.pdf' ARGS='--verbose'
```

---

## トラブルシューティング

### エラー: `bucket を指定してください`

**原因:** GCSバケット名が指定されていません。

**解決方法:**

```bash
# Makefile使用時
make gcs-import-single bucket='your-bucket-name' blob='path/to/file.pdf'

# 直接実行時
--bucket-name your-bucket-name
```

### エラー: `GCS credentials file not found`

**原因:** 認証情報ファイルが見つかりません。

**解決方法:**

```bash
# 1. ファイルを正しい場所に配置
mcp-server/secure/gcp-credentials.json

# 2. Makefile使用時: パスを明示的に指定
make gcs-import-single bucket='your-bucket' blob='path/to/file.pdf' credentials='/custom/path/credentials.json'

# 3. 直接実行時: パスを明示的に指定
--credentials-path secure/gcp-credentials.json
```

### エラー: `Blob not found in GCS`

**原因:** 指定したファイルがGCSに存在しません。

**解決方法:**

```bash
# ❌ 間違い: バケット名を含めている
"bucket-name/path/to/file.pdf"

# ✅ 正解: blob名のみを指定
"path/to/file.pdf"
```

### エラー: `Downloaded file is not a valid PDF`

**原因:** ダウンロードしたファイルがPDFではありません。

**解決方法:**
- ファイルパスが正しいか確認
- GCS上のファイルが破損していないか確認

### 既存データが上書きされない

**原因:** `overwrite`が指定されていません。

**解決方法:**
```bash
# Makefile使用時
make local-import pdf_path='/path/to/file.pdf' overwrite=true

# 直接実行時: --overwrite フラグを追加
docker compose exec test-client python scripts/mcp_client/http/patent_pdf_to_db.py \
  path/to/file.pdf \
  --overwrite
```

---

## パフォーマンスとコスト

### 処理時間の目安

| 抽出方法 | 処理時間（1ファイル） | コスト |
|---------|---------------------|-------|
| `text_embedded` | 5-10秒 | 低 |
| `ocr` (Tesseract) | 20-60秒 | 低 |
| `vision_api` | 60-180秒 | 高 |

### コスト削減のヒント

1. **textモードを優先**: 埋め込みテキストがあるPDFはtextモードで十分
2. **バッチ処理時は件数制限**: `--limit`で少量からテスト
3. **既存データのスキップ**: `--skip-existing`で重複処理を回避

---

## 関連ドキュメント

- [MCP特許請求項抽出ツール](./patent_claim_extract.md)
