# 特許XMLインポートスクリプト

J-PlatPat ST96形式のXMLファイルから特許情報を抽出し、データベースに保存するスクリプトです。

## 概要

このスクリプトは以下の処理を実行します：

1. Azure Blob StorageからXMLファイルをダウンロード
2. J-PlatPat ST96形式のXMLをパース
3. 抽出したデータをデータベースに保存
4. Azure AI Searchにベクトルインデックスを登録
5. インポート履歴を記録

## スクリプト種類

| スクリプト | 説明 | 対象 |
|-----------|------|------|
| `patent_xml_to_db_from_blob.py` | Azure Blob Storage上のXMLファイルをインポート | Azure Blob Storage |
| `explore_blob_storage_xml.py` | Blob Storage内のXMLファイルを探索 | Azure Blob Storage |

---

## 1. Azure Blob StorageからのXMLインポート

### 前提条件

**環境変数設定**（`.env`ファイル）
```bash
# Azure Blob Storage
AZURE_STORAGE_CONNECTION_STRING=<接続文字列>
AZURE_STORAGE_CONTAINER_NAME=patent-xml

# Azure AI Search（ベクトルインデックス用）
AZURE_SEARCH_ENDPOINT=https://your-search-service.search.windows.net
AZURE_SEARCH_API_KEY=<APIキー>
AZURE_SEARCH_INDEX_NAME=patents-index

# Azure OpenAI（Embedding用）
AZURE_OPENAI_ENDPOINT=https://your-openai-resource.openai.azure.com
AZURE_OPENAI_API_KEY=<APIキー>
AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME=text-embedding-ada-002
```

**test-clientコンテナの起動**
```bash
cd mcp-server
docker-compose --profile test up -d test-client
```

### 使い方（Makefile推奨）

```bash
# Makefileを使った簡単な実行
cd scripts/mcp_client/http
make blob-import-single blob='<BLOB_PATH>' [OPTIONS]
make blob-import-batch prefix='<PREFIX>' [OPTIONS]

# ヘルプを表示
make blob-import-single ARGS='--help'
make blob-import-batch ARGS='--help'
```

### 使い方（直接実行）

```bash
docker compose exec test-client python scripts/mcp_client/http/patent_xml_to_db_from_blob.py <COMMAND> [OPTIONS]
```

### オプション

#### 単一ファイルインポート

| パラメータ/オプション | 説明 | デフォルト値 | 必須 |
|-----------|------|------------|------|
| `blob` | Blob Storage内のXMLファイルパス（位置引数） | - | ✅ |
| `--temperature` / `-t` | LLM温度パラメータ（将来の構成要素抽出用） | `0.0` | - |
| `--overwrite` | 既存データを上書き | `false` | - |
| `--url` / `-u` | MCPサーバーのURL | `http://app:8000` | - |
| `--container-name` / `-c` | Blob Storageコンテナ名 | 環境変数から取得 | - |
| `--connection-string` / `-s` | Blob Storage接続文字列 | 環境変数から取得 | - |
| `--verbose` / `-v` | 詳細出力モード | `false` | - |

#### バッチインポート

| パラメータ/オプション | 説明 | デフォルト値 | 必須 |
|-----------|------|------------|------|
| `prefix` | Blob Storage内のプレフィックス（位置引数） | - | ✅ |
| `--temperature` / `-t` | LLM温度パラメータ（将来の構成要素抽出用） | `0.0` | - |
| `--overwrite` | 既存データを上書き | `false` | - |
| `--skip-existing` / `--no-skip-existing` | 既に処理済みのファイルをスキップ | `true` | - |
| `--url` / `-u` | MCPサーバーのURL | `http://app:8000` | - |
| `--container-name` / `-c` | Blob Storageコンテナ名 | 環境変数から取得 | - |
| `--connection-string` / `-s` | Blob Storage接続文字列 | 環境変数から取得 | - |
| `--verbose` / `-v` | 詳細出力モード | `false` | - |

### 抽出方式について

XMLファイルは構造化データなので、OCRやVision APIは不要です：
- **高速**: パース処理のみで完了（5-10秒/ファイル）
- **高精度**: 構造化データのため100%の精度
- **低コスト**: Azure Blob Storageのダウンロード料金のみ

### 実行例

#### Blob Storage内のXMLファイルを探索（Makefile）

```bash
# XMLファイルのリストを表示
cd scripts/mcp_client/http
make explore-blob-xml
```

#### サンプルファイルをダウンロード（Makefile）

```bash
# サンプルファイルを `samples/xml/` にダウンロード
make explore-blob-xml-download
```

#### 単一ファイルのインポート（Makefile）

```bash
# 基本的な使い方
cd scripts/mcp_client/http
make blob-import-single blob='v1/xmls/0007748603.xml'
```

#### 上書きモード（Makefile）

```bash
# 既存データを上書き
make blob-import-single blob='v1/xmls/0007748603.xml' overwrite=true
```

#### フォルダ内の全XMLを一括インポート（Makefile）

```bash
# 特定フォルダ内の全XMLをインポート
make blob-import-batch prefix='v1/xmls/'
```

---

#### 単一ファイルのインポート（直接実行）

```bash
# Azure Blob Storageから単一XMLをインポート
docker compose exec test-client python scripts/mcp_client/http/patent_xml_to_db_from_blob.py \
  register-single "v1/xmls/0007748603.xml" \
  --url http://app:8000
```

#### 上書きモード（直接実行）

```bash
# 既存データを上書き
docker compose exec test-client python scripts/mcp_client/http/patent_xml_to_db_from_blob.py \
  register-single "v1/xmls/0007748603.xml" \
  --url http://app:8000 \
  --overwrite
```

#### フォルダ内の全XMLを一括インポート（直接実行）

```bash
# 特定フォルダ内の全XMLをインポート
docker compose exec test-client python scripts/mcp_client/http/patent_xml_to_db_from_blob.py \
  register-batch "v1/xmls/" \
  --url http://app:8000
```

---

## 2. 差分インポート（定期実行向け）

差分インポート機能を使用すると、既に処理済みのファイルをスキップして、新規ファイルのみをインポートできます。

### 使い方（Makefile推奨）

```bash
# 差分インポート（デフォルト: v1/xmls/）
cd scripts/mcp_client/http
make blob-import-incremental

# 別のプレフィックスを指定
make blob-import-incremental prefix='v2/xmls/'
```

### 使い方（直接実行）

```bash
# 差分インポート（--skip-existing はデフォルトで true だが、明示的に指定することを推奨）
docker compose exec test-client python scripts/mcp_client/http/patent_xml_to_db_from_blob.py \
  register-batch "v1/xmls/" \
  --skip-existing
```

> **注意**: `--skip-existing` のデフォルト値は `true` です。差分インポートを無効にする場合は `--no-skip-existing` を指定してください。

### 仕組み

1. **差分検出**: データベースから処理済みファイルのリストを取得
2. **スキップ**: 既に成功したファイルは処理対象から除外
3. **インポート**: 新規ファイルのみを処理

**処理済みの判定基準**:
- `patent_import_histories` テーブルに記録されている
- `source_type = 'azure_blob_xml'`
- `status = 'success'`

### 定期実行（cron）

定期的に差分インポートを実行する場合は、cronスクリプトを使用します：

```bash
# 1. スクリプトに実行権限を付与
chmod +x /path/to/mcp-server/scripts/cron/incremental_xml_import.sh

# 2. crontabに登録
crontab -e

# 毎日午前2時に実行
0 2 * * * /path/to/mcp-server/scripts/cron/incremental_xml_import.sh >> /var/log/patent_import.log 2>&1
```

詳細は [定期実行スクリプトのREADME](../../../cron/README.md) を参照してください。

### ログ管理

差分インポートの実行ログは以下に記録されます：

- **個別ログ**: `mcp-server/logs/incremental_import_YYYYMMDD_HHMMSS.log`
- **cron全体ログ**: `/var/log/patent_import.log`（crontabで指定）

ログは30日以上経過すると自動的に削除されます。

---

## 3. 全件再チェック / 強制再インポート

### 全件再チェック（上書きなし）

既存データを保持したまま、全ファイルをチェックします：

```bash
# Makefile使用
make blob-import-recheck prefix='v1/xmls/'

# 直接実行
docker compose exec test-client python scripts/mcp_client/http/patent_xml_to_db_from_blob.py \
  register-batch "v1/xmls/" \
  --no-skip-existing
```

**用途**: データベースとBlob Storageの整合性チェック

### 全件強制再インポート（上書きあり）

全ファイルを強制的に再処理し、既存データを上書きします：

```bash
# Makefile使用
make blob-import-force prefix='v1/xmls/'

# 直接実行
docker compose exec test-client python scripts/mcp_client/http/patent_xml_to_db_from_blob.py \
  register-batch "v1/xmls/" \
  --no-skip-existing \
  --overwrite
```

**用途**: データ修正後の全件更新

---

## データベーススキーマ

### 保存されるテーブル

#### 1. `patents` - 特許メタデータ

- `patent_number`: 特許番号
- `kind_code`: 公報種別コード（B2等）
- `title`: 発明の名称
- `application_date`: 出願日
- `publication_date`: 公開日
- `registration_date`: 登録日
- `applicant`: 出願人
- `inventor`: 発明者
- `summary`: 全体の概要（技術分野＋背景技術）

#### 2. `patent_claims` - 請求項

- `patent_id`: 特許ID（外部キー）
- `claim_number`: 請求項番号
- `claim_text`: 請求項の全文
- `claim_type`: 請求項タイプ（`independent` / `dependent`）
- `dependent_claim_numbers`: 従属する請求項番号（配列）
- `summary`: 請求項の要約（将来の機能）

#### 3. `patent_claim_items` - 構成要素

- `claim_id`: 請求項ID（外部キー）
- `item_number`: 構成要素番号
- `description`: 構成要素の説明
- `reference_numbers`: 参照符号（配列）

> **注意**: XMLからの構成要素抽出は現在未実装です。将来的にLLMを使用した自動抽出機能を追加予定です。

#### 4. `patent_import_histories` - インポート履歴

- `patent_id`: 特許ID（外部キー）
- `patent_number`: 特許番号
- `source_type`: ソースタイプ（`azure_blob_xml`）
- `source_path`: ソースパス（Blob名）
- `extraction_mode`: 抽出モード（XMLの場合は`NULL`）
- `extraction_method`: 実際の抽出方法（XMLの場合は`NULL`）
- `temperature`: 温度パラメータ
- `status`: 処理ステータス（`success` / `failed` / `skipped`）
- `is_overwrite`: 上書きフラグ
- `error_message`: エラーメッセージ
- `pdf_size_bytes`: XMLファイルサイズ
- `started_at`: 処理開始時刻
- `completed_at`: 処理完了時刻
- `processing_time_seconds`: 処理時間（秒）
- `claims_count`: 抽出された請求項数
- `claim_items_count`: 抽出された構成要素数（XMLの場合は0）

---

## データフロー

```
Azure Blob Storage (v1/xmls/)
  └── 0007748603.xml
         ↓
  XML Parser (JplatpatXmlParser)
    - 特許番号抽出
    - 公報種別抽出
    - タイトル抽出
    - 要約抽出（技術分野＋背景技術）
    - 請求項抽出（個別請求項＋種別判定）
    - 日付情報抽出（出願日、公開日、登録日）
    - 出願人・発明者抽出
         ↓
  Database (PostgreSQL)
    - patents テーブル
    - patent_claims テーブル
         ↓
  Azure AI Search
    - ベクトルインデックス登録
    - (title + summary + claims をEmbedding化)
         ↓
  ホワイトスペース探索 / クリアランス分析
```

---

## XML vs PDF

| 項目 | XML | PDF |
|-----|-----|-----|
| データソース | Azure Blob Storage | GCS / ローカル |
| 抽出方法 | XMLパース（高速） | OCR / Vision API（低速・高コスト） |
| 精度 | 100%（構造化データ） | OCR精度に依存 |
| 処理時間 | 5-10秒/ファイル | 20-180秒/ファイル |
| コスト | 極低（ダウンロード料金のみ） | 中～高（API利用料金） |
| 画像 | 未実装（将来対応） | 実装済み |
| 適用対象 | 化学系特許に最適 | 機械系・構造系特許に有用 |
| 構成要素抽出 | 未実装（将来対応） | LLM使用で実装済み |

---

## インテグレーションテスト

### ホワイトスペース探索→クリアランスの統合フロー

基本テスト：
```bash
cd scripts/mcp_client/http
make tool-whitespace-clearance
```

クイックテスト（ツール一覧チェックスキップ）：
```bash
make tool-whitespace-clearance-quick
```

再ランキング有効でテスト：
```bash
make tool-whitespace-clearance-rerank
```

---

## 便利な使い方

### ヘルプの表示

各コマンドのヘルプを表示するには、`ARGS='--help'`を使用します：

```bash
# 単一ファイルインポートのヘルプ
make blob-import-single ARGS='--help'

# バッチインポートのヘルプ
make blob-import-batch ARGS='--help'

# Blob探索のヘルプ
make explore-blob-xml ARGS='--help'
```

### カスタムオプションの指定

`ARGS`パラメータを使うことで、Typerコマンドに直接オプションを渡すこともできます：

```bash
# 例: --verbose フラグを使用
make blob-import-single blob='v1/xmls/sample.xml' ARGS='--verbose'
```

---

## トラブルシューティング

### エラー: `AZURE_STORAGE_CONNECTION_STRING is required`

**原因:** 環境変数が設定されていません。

**解決方法:**

```bash
# 1. .env ファイルに環境変数を追加
AZURE_STORAGE_CONNECTION_STRING=<接続文字列>
AZURE_STORAGE_CONTAINER_NAME=patent-xml

# 2. test-clientコンテナを再起動
docker-compose --profile test down test-client
docker-compose --profile test up -d test-client
```

### エラー: `No module named 'azure.storage'`

**原因:** パッケージがインストールされていません。

**解決方法:**

```bash
# test-clientコンテナをリビルド
docker-compose --profile test build test-client
docker-compose --profile test up -d test-client
```

### エラー: `Blob not found in Azure Blob Storage`

**原因:** 指定したファイルがBlob Storageに存在しません。

**解決方法:**

```bash
# Blob Storage内のXMLファイルを確認
make explore-blob-xml
```

### エラー: `XMLのパースに失敗しました`

**原因:** XMLファイルの形式が不正、またはST96形式ではありません。

**解決方法:**
- ファイルパスが正しいか確認
- XMLファイルがJ-PlatPat ST96形式か確認
- サンプルをダウンロードして構造を確認: `make explore-blob-xml-download`

### 既存データが上書きされない

**原因:** `overwrite`が指定されていません。

**解決方法:**
```bash
# Makefile使用時
make blob-import-single blob='v1/xmls/sample.xml' overwrite=true

# 直接実行時: --overwrite フラグを追加
docker compose exec test-client python scripts/mcp_client/http/patent_xml_to_db_from_blob.py \
  register-single "v1/xmls/sample.xml" \
  --url http://app:8000 \
  --overwrite
```

### データベースマイグレーションエラー

**原因:** `SourceType`と`ExtractionMethod`のENUM値が追加されたため、マイグレーションが必要です。

**解決方法:**
```bash
cd mcp-server
docker-compose exec app alembic upgrade head
```

---

## パフォーマンスとコスト

### 処理時間の目安

| 抽出方法 | 処理時間（1ファイル） | コスト |
|---------|---------------------|-------|
| XMLパース | 5-10秒 | 極低 |

### コスト削減のヒント

1. **XMLを優先**: 構造化データのため、PDFより高速・低コスト・高精度
2. **バッチ処理**: 複数ファイルを一度に処理
3. **既存データのスキップ**: `overwrite=false`（デフォルト）で重複処理を回避

---

## 注意事項

### 画像データについて

現在の実装では、XMLファイルに含まれる画像参照（`<com:TableImage>`）は抽出されますが、実際のTIFFファイルのダウンロードとDB保存は**未実装**です。

化学系特許では、化学式がテキストとして抽出されるため、画像なしでもクリアランス分析は十分に機能します。

### 構成要素抽出について

XMLからの構成要素抽出は現在未実装です。将来的にLLMを使用した自動抽出機能を追加予定です。

---

## パフォーマンスとスケーラビリティ

### データベースインデックス

`patent_import_histories`テーブルには、パフォーマンス最適化のため以下のインデックスが追加されています：

1. **idx_patent_import_histories_source_type_status**: 
   - `source_type` + `status` のコンポジットインデックス
   - 差分検出クエリの高速化

2. **idx_patent_import_histories_source_path**:
   - 特定ファイルの検索の高速化

3. **idx_patent_import_histories_created_at**:
   - 時系列での検索・集計の高速化

### 履歴データの保持

**重要**: 履歴データは差分インポート機能に必須のため、**削除しないでください**。

- 履歴データは「どのファイルが処理済みか」を判定するために使用されます
- 古い履歴データも保持する必要があります（再処理を防ぐため）
- データベースインデックスにより、大量の履歴データがあってもパフォーマンスは維持されます

### パフォーマンスの目安

インデックスを適用した場合の差分検出時間：

| 履歴レコード数 | 差分検出時間 | 備考 |
|--------------|------------|------|
| ~1万件 | < 1秒 | 初期段階 |
| 1万~10万件 | 1-3秒 | 標準的な運用 |
| 10万~100万件 | 3-10秒 | 大規模運用 |
| 100万~1000万件 | 10-30秒 | 超大規模運用 |

**Note**: 
- PostgreSQLのB-Treeインデックスは、1000万件程度まで実用的なパフォーマンスを維持します
- さらなるスケーラビリティが必要な場合は、パーティショニングやアーカイブテーブルの導入を検討してください

---

## 関連ドキュメント

- [ホワイトスペース探索ツール](../../../../docs/mcp-server/tools/whitespace_search.md)
- [ホワイトスペースクリアランスツール](../../../../docs/mcp-server/tools/whitespace_clearance.md)
- [Azure AI Searchインデックススキーマ](../../../../docs/mcp-server/data/patent_index_schema.md)
- [特許PDFインポートスクリプト](./patent_pdf_import.md)
- [差分投入機能 設計書](./incremental_ingest_design.md)
