# 特許データ投入スクリプト

## 概要

Azure Blob StorageからJ-PlatPat ST96形式のXMLファイルを取得し、パース・ベクトル化してAzure AI Searchに投入するスクリプトです。

差分更新に対応しており、変更があったファイルのみを自動的に検出して投入します。

## クイックスタート

特許データの投入は3つのステップで行います：

```bash
cd mcp-server/scripts/data/ingest

# ステップ1: インデックス作成
make index-create

# ステップ2: XMLファイル配置（データソース → Azure Blob Storage）
make upload-local SOURCE=/path/to/xml_files

# ステップ3: データ投入（Blob Storage → AI Search）
make run PREFIX=v2/xmls/
```

## 必要な環境変数

以下の環境変数を`.env`ファイルに設定してください：

```bash
# Azure Blob Storage
AZURE_STORAGE_CONNECTION_STRING=<your-connection-string>
AZURE_STORAGE_CONTAINER_NAME=<your-container-name>

# Azure AI Search
AZURE_SEARCH_ENDPOINT=https://<your-service>.search.windows.net
AZURE_SEARCH_API_KEY=<your-api-key>
AZURE_SEARCH_INDEX_NAME=<your-index-name>

# Azure OpenAI (Embedding用)
AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.com
AZURE_OPENAI_API_KEY=<your-api-key>
AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME=<your-embedding-deployment-name>
```

## 詳細説明

### Azure AI Searchインデックスの作成

データ投入前に、特許検索用インデックスを作成する必要があります：

```bash
cd mcp-server/scripts/data
make index-create

# または直接実行
cd mcp-server
PYTHONPATH=. uv run python scripts/data/index/manage_patent_search_index.py create
```

詳細は [特許インデックス作成スクリプト](./patent_index_creation.md) を参照してください。

### Azure Blob StorageへのXMLファイル配置

**重要**: `run_batch_ingest.py`は、**既にBlob Storageに配置されているXMLファイル**を処理対象とします。

複数のデータソース（ローカル/S3/GCS/Google Drive）から直接アップロードできます。
詳細は [特許XMLファイルアップロードスクリプト](./patent_upload_to_blob.md) を参照してください。

```bash
# ローカルディレクトリからアップロード
make upload-local SOURCE=/path/to/xml_files

# オプション: Blob Storage内のフォルダを指定
make upload-local SOURCE=/path/to/xml_files PREFIX=v2/xmls/
```

## 使用方法

**前提**: XMLファイルが既にAzure Blob Storage（環境変数`AZURE_STORAGE_CONTAINER_NAME`で指定したコンテナ）に配置されていること

### 基本的な使用方法（差分更新）

特定のフォルダを指定して、変更があったファイルのみを投入します：

```bash
cd mcp-server/scripts/data/ingest

# v2/xmls/フォルダ配下のみ処理（既存データはスキップ）
make run PREFIX=v2/xmls/

# ルート全体を処理
make run PREFIX=/
```

または、Pythonスクリプトを直接実行：

```bash
cd mcp-server

# v2/xmls/フォルダ配下のみ処理
PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py --prefix v2/xmls/

# ルート全体を処理
PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py --prefix /
```

**Pythonスクリプトで他の引数も指定する例:**

```bash
# バッチサイズを指定
PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --batch-size 500

# 特定のコンテナを指定
PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --container my-patent-container

# 既存データをスキップしない（上書き）
PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --no-skip-existing

# JSON形式で結果を出力（監視用）
PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --output-json

# 複数のオプションを組み合わせ
PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --batch-size 500 \
  --output-json

# ログレベルを変更（詳細ログを表示）
LOG_LEVEL=DEBUG PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --max-files 10
```

### テストモード（10件のみ処理）

```bash
cd mcp-server/scripts/data/ingest

# v2/xmls/フォルダから10件のみ処理
make test PREFIX=v2/xmls/
```

または、Pythonスクリプトを直接実行：

```bash
cd mcp-server

# v2/xmls/フォルダから10件のみ処理
PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --max-files 10
```

### 全ファイル強制再投入

Last-Modifiedを無視して全ファイルを再投入します：

```bash
cd mcp-server/scripts/data/ingest

# v2/xmls/フォルダを強制再投入
make force PREFIX=v2/xmls/

# ルート全体を強制再投入
make force PREFIX=/
```

または、Pythonスクリプトを直接実行：

```bash
cd mcp-server

# v2/xmls/フォルダを強制再投入
PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --force-reimport

# ルート全体を強制再投入
PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
  --prefix / \
  --force-reimport
```

**Pythonスクリプトで他の引数も組み合わせる例:**

```bash
# バッチサイズを指定して強制再投入
PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --force-reimport \
  --batch-size 500

# 最初の100件のみ強制再投入（テスト用）
PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/2024/ \
  --force-reimport \
  --max-files 100

# 複数オプションの組み合わせ（JSON出力付き）
PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/2024/ \
  --force-reimport \
  --batch-size 500 \
  --output-json
```

## コマンドラインオプション

| オプション | 説明 | デフォルト値 | 必須 |
|-----------|------|------------|------|
| `--prefix` | XMLファイルのプレフィックス（フォルダ指定）。ルート全体は`/`を指定 | なし | ✅ |
| `--container` | Blob Storageコンテナ名 | 環境変数`AZURE_STORAGE_CONTAINER_NAME` | ❌ |
| `--batch-size` | Azure AI Searchへの一括登録サイズ | `1000` | ❌ |
| `--skip-existing/--no-skip-existing` | 既存データをスキップ | `True` (スキップ) | ❌ |
| `--max-files` | 処理する最大ファイル数（テスト用） | `None` (全て) | ❌ |
| `--force-reimport` | 強制再投入（Last-Modified無視） | `False` | ❌ |
| `--output-json` | JSON形式で結果を出力 | `False` | ❌ |

### オプションの詳細

#### --prefix（必須）

XMLファイルのプレフィックス（フォルダ指定）を指定します。

```bash
# v2/xmlsフォルダ配下のみ処理
python scripts/data/ingest/run_batch_ingest.py --prefix v2/xmls/

# v2/xmls/2024フォルダ配下のみ処理
python scripts/data/ingest/run_batch_ingest.py --prefix v2/xmls/2024/

# ルート全体を処理
python scripts/data/ingest/run_batch_ingest.py --prefix /
```

**`/` を指定した場合**

コンテナ内のルート全体が対象になります。
警告ログが表示されますが、自動的に処理を開始します。

#### --container

処理対象のBlob Storageコンテナ名を指定します。

```bash
python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --container my-patent-container
```

#### --batch-size

Azure AI Searchへの投入時のバッチサイズを指定します。
デフォルトは1000件です。

```bash
python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --batch-size 500
```

#### --skip-existing / --no-skip-existing

既存のデータをスキップするかどうかを指定します。
デフォルトは`True`（スキップ）です。

```bash
# 既存データをスキップ（デフォルト）
python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --skip-existing

# 既存データも上書き
python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --no-skip-existing
```

#### --max-files

処理する最大ファイル数を指定します。テスト用途で使用します。

```bash
# 最初の10ファイルのみ処理
python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --max-files 10
```

#### --force-reimport

Last-Modifiedを無視して全ファイルを強制的に再投入します。

```bash
# 全ファイル強制再投入
python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --force-reimport
```

#### --output-json

実行結果をJSON形式で出力します。監視システムとの連携に使用します。

```bash
# JSON形式で結果を出力
python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --output-json
```

**出力例（成功時）:**

```json
{
  "job_name": "patent_batch_ingest",
  "status": "success",
  "timestamp": "2025-11-19T16:10:01.925077",
  "result": {
    "prefix": "v2/xmls/",
    "success": true,
    "duration_seconds": 1.128794,
    "timestamp": "2025-11-19T16:10:01.906924"
  }
}
```

**出力例（失敗時）:**

```json
{
  "job_name": "patent_batch_ingest",
  "status": "failed",
  "timestamp": "2025-11-19T16:10:01.925077",
  "result": {
    "prefix": "v2/xmls/",
    "success": false,
    "error": "Connection timeout",
    "error_type": "TimeoutError",
    "duration_seconds": 30.5,
    "timestamp": "2025-11-19T16:10:01.906924"
  }
}
```

## 処理フロー

このスクリプトは、**Blob Storage → Azure AI Search** へのデータ投入を自動化します。

```
Azure Blob Storage (コンテナ)
  ├── v2/xmls/0007748603.xml
  ├── v2/xmls/0007748604.xml
  └── ...
       ↓ (1) XMLファイル一覧取得（Last-Modifiedで差分検出）
       ↓ (2) 各XMLダウンロード
       ↓ (3) パース（特許番号、タイトル、要約、請求項を抽出）
       ↓ (4) ベクトル化（Azure OpenAI Embedding）
       ↓ (5) バッチ投入
Azure AI Search (インデックス)
```

### 詳細ステップ

1. **XMLファイル一覧取得**: Blob Storageから処理対象のXMLファイル一覧を取得
   - デフォルト: Last-Modifiedが更新されたファイルのみ（差分更新）
   - `--force-reimport`: 全ファイル強制投入
2. **XMLダウンロード**: 各XMLファイルをダウンロード
3. **XMLパース**: J-PlatPat ST96形式から特許情報を抽出
   - **特許番号**: `特許7748603号`（日本語形式、表示用）
   - **特許コード**: `JP7748603B2`（Google Patents標準形式、検索・ソート用）
     - 形式: `JP{番号}{Kind Code}`（例: `JP7748603B2`, `JP2021123456A`）
     - Kind Code: 公開系（A）、登録系（B, B2）などを自動付与
   - タイトル（発明の名称）
   - 要約（技術分野 + 背景技術）
   - 請求項
   - メタデータ（出願人、発明者、出願日、公開日、登録日など）
4. **ベクトル化**: Azure OpenAI Embeddingでベクトルを生成
5. **データ投入**: Azure AI Searchにバッチ投入（デフォルト: 1000件ずつ）

**注意**
`patent_code`は、インデックス内でユニークキーとして使用されます。
スキーマ変更時は、全データの再投入が必要です。

詳細は「スキーマ変更時の再投入」を参照してください。

## Makefileコマンド一覧

### ローカル環境

| コマンド | 説明 |
|---------|------|
| `make run PREFIX=folder/` | データ投入（既存データはスキップ） |
| `make test PREFIX=folder/` | テスト投入（10件のみ） |
| `make force PREFIX=folder/` | 全ファイル強制再投入 |

**注意**: すべてのコマンドで`PREFIX`引数は必須です。

### Docker環境

| コマンド | 説明 |
|---------|------|
| `make docker-run PREFIX=folder/` | Docker環境でデータ投入 |
| `make docker-test PREFIX=folder/` | Docker環境でテスト投入 |

**注意**: 
- すべてのコマンドで`PREFIX`引数は必須です。
- Docker環境での強制再投入は、スクリプトを直接実行してください：
  ```bash
  docker compose exec app python scripts/data/ingest/run_batch_ingest.py \
    --prefix v2/xmls/ \
    --force-reimport
  ```

## 定期実行（cron）

特許データの定期投入は、Docker cronコンテナで自動実行されます。

### 設定内容

- **スケジュール**: 毎日深夜2時（JST）
- **処理内容**: `v2/xmls/` 配下の差分更新
- **ログレベル**: `INFO`（詳細ログは出力せず、重要な情報とJSON出力のみ）
- **ログ**: stdout/stderr（docker logsまたはAzure Monitorで収集）

### ログ確認

```bash
# リアルタイムでログを確認
docker compose logs -f cron

# 過去のログを確認
docker compose logs --tail 100 cron
```

詳細は [定期バッチ処理（cron）のREADME](../../../mcp-server/scripts/cron/README.md) を参照してください。

### Azure Container Apps での実行

本番環境（Azure Container Apps）でのデプロイ・運用については、[定期バッチ処理（cron）のREADME - Azure Container Appsへのデプロイ](../../../mcp-server/scripts/cron/README.md#azure-container-appsへのデプロイ) を参照してください。

**主な内容**:
- Dockerイメージのビルド＆プッシュ（Azure Container Registry）
- Container Appの作成・更新手順
- ログ確認方法（Azure Portal、Azure CLI、Log Analytics）
- 環境変数・シークレットの設定
- cron設定の変更手順

**ログ確認**:

Azure Portal:
1. Container Apps → `ak-mcp-cron` を選択
2. **ログストリーム** または **Log Analytics** を開く

Azure CLI:
```bash
# リアルタイムログ
az containerapp logs show \
  --name ak-mcp-cron \
  --resource-group <your-resource-group> \
  --follow

# 最新100行
az containerapp logs show \
  --name ak-mcp-cron \
  --resource-group <your-resource-group> \
  --tail 100
```

Log Analytics クエリ:
```kusto
ContainerAppConsoleLogs_CL
| where ContainerName_s == "cron"
| where TimeGenerated > ago(24h)
| project TimeGenerated, Log_s
| order by TimeGenerated desc
```

## スキーマ変更時の再投入

インデックススキーマを変更した場合（例: `patent_code`形式の変更、フィールド追加・削除、型変更など）、全データの再投入が必要です。

**詳細な手順は [特許インデックス作成スクリプト - データ再投入の方法](./patent_index_creation.md#データ再投入の方法) を参照してください。**

再投入後は、このドキュメントの手順でデータを投入します：

```bash
cd mcp-server/scripts/data/ingest
make force PREFIX=v2/xmls/
```

## 安全機能

### プレフィックス指定の必須化

`--prefix`オプションは**必須**です。これにより、誤操作による意図しない大量処理を防ぎます。

**仕組み:**
- `--prefix`を指定しないとエラーになります
- ルート全体を対象にする場合は`--prefix /`を明示的に指定する必要があります
- `--prefix /`を指定した場合、警告ログが表示されますが自動的に処理を開始します（cron実行対応）

**推奨事項:**
- 通常は特定のフォルダを指定してください（例: `--prefix v2/xmls/`）
- テスト時は`--max-files`オプションで件数を制限してください
- 全体を処理する場合は、事前にファイル数と処理時間を見積もってください

## エラーハンドリング

### XMLパースエラー

XMLのパースに失敗した場合、エラーログを出力してスキップし、次のファイルの処理を継続します。

### Embedding生成エラー

Embedding生成に失敗した場合、最大3回リトライします。
3回失敗した場合、エラーログを出力してスキップします。

### Azure AI Search投入エラー

投入に失敗した場合、最大3回リトライします。
3回失敗した場合、処理を停止します。

### トークン制限による影響

#### 特許本文の切り詰め（Embedding生成）

**概要**:
Azure OpenAI Embedding APIの入力制限（8,192トークン）を超える特許は、自動的に8,000トークンに切り詰められます。

**警告ログ例**:
```
[WARNING] 特許 特許7748939号: トークン数 25414 → 8000 に切り詰めました
```

**影響**:
- ✅ 特許データは正常に投入されます
- ⚠️ 切り詰められた部分（主に末尾の請求項）はEmbeddingに含まれません
- ⚠️ ベクトル検索の精度がわずかに低下する可能性があります

**発生頻度**:
- 請求項が多い特許（10項目以上）で発生しやすい
- 全体の約5-10%程度

**注意**:
- これは**Azure OpenAI APIの制限**であり、システムの問題ではありません
- 切り詰めは自動的に行われ、処理は正常に継続します
- 切り詰められても、特許の主要な技術内容は含まれるため、実用上の問題はありません

#### 構成要件抽出のトークン制限

**概要**:
構成要件抽出時、Azure OpenAI o1-miniの出力制限（16,000トークン）を超える場合、JSONが途中で切れてエラーになることがあります。

**エラーログ例**:
```
[ERROR] JSON解析エラー: Invalid control character at: line 25 column 63
```

**対策**:
- プロンプトで構成要件の説明を**150文字以内**に制限
- `max_tokens=16000`で余裕を持たせる
- エラー時は空配列を返して処理継続

**影響**:
- ✅ 特許データは正常に投入されます
- ⚠️ エラーが発生した請求項は構成要件が空配列（`claim_items: []`）で保存されます
- ⚠️ その請求項は構成要件単位の分析ができませんが、請求項全文での分析は可能です

**発生頻度**:
- 非常に複雑な請求項（15個以上の構成要件）で稀に発生
- 全体の約1%未満

### コンテンツフィルタエラー（構成要件抽出）

**概要**:
Azure OpenAIのコンテンツフィルタリング機能により、特定の請求項で構成要件抽出がブロックされる場合があります。

**エラー例**:
```
[ERROR] 構成要件抽出エラー: Error code: 400 - 'invalid_prompt' / 'content_filter'
[WARNING] コンテンツフィルタ検出（構成要件抽出スキップ）: 請求項=[...]
```

**発生しやすい特許分野**:
- 医薬品・バイオテクノロジー関連
- 化学物質・化合物関連
- 生物学的プロセス関連

**原因**:
特許の技術用語や化学物質名が、Azure OpenAIの安全フィルター（sexual、violence、hate等）に誤検出される場合があります。

**影響**:
- ✅ 特許データ自体は正常に投入されます
- ⚠️ その請求項の構成要件は**空配列**（`claim_items: []`）で保存されます
- ⚠️ 構成要件単位の分析には影響がありますが、請求項全文での分析は可能です

**対応**:
1. **自動スキップ**: エラーが発生した請求項は構成要件なしで保存（処理は継続）
2. **ログ記録**: どの請求項でエラーが発生したか記録されます
3. **手動対応**: 必要に応じて、該当請求項の構成要件を手動で追加

**エラー発生率**:
- 通常は全体の1-5%程度（特許分野による）
- 医薬品・バイオ分野では5-10%程度に上昇する可能性

**注意**:
- このエラーは**システムの問題ではなく、Azure OpenAIのポリシー**によるものです
- コンテンツフィルタ設定の緩和は推奨されません（Azureポリシー違反のリスク）

## ログ出力

### ログレベル制御

環境変数 `LOG_LEVEL` でログの詳細度を制御できます：

| ログレベル | 出力内容 | 用途 |
|-----------|---------|------|
| `INFO`（デフォルト） | ジョブ開始・完了、処理サマリー、統計情報 | 通常の実行、cron実行 |
| `DEBUG` | 上記 + 各ファイルの処理詳細、個別の成功・スキップ | デバッグ・トラブルシューティング |

**設定例**:

```bash
# デフォルト（INFO）: 重要な情報のみ
python run_batch_ingest.py --prefix v2/xmls/

# DEBUG: 詳細ログを含む
LOG_LEVEL=DEBUG python run_batch_ingest.py --prefix v2/xmls/ --max-files 10
```

### 標準ログ出力（LOG_LEVEL=INFO）

処理中は以下の情報が出力されます：

```
============================================================
特許データ投入処理を開始します
============================================================
プレフィックス: v2/xmls/
バッチサイズ: 1000
既存データスキップ: True
強制再処理: False
============================================================
XMLファイル一覧を取得中...
検出ファイル数: 25件
ドキュメントを投入中: 25件
投入完了: 25件
============================================================
処理完了
============================================================
処理時間: 32.15秒
対象ファイル数: 25件
処理成功: 25件
スキップ: 0件
失敗: 0件
投入完了: 25件
============================================================
```

### 詳細ログ出力（LOG_LEVEL=DEBUG）

`LOG_LEVEL=DEBUG` を設定すると、各ファイルの処理状況も表示されます：

```
============================================================
特許データ投入処理を開始します
============================================================
プレフィックス: v2/xmls/
バッチサイズ: 1000
既存データスキップ: True
強制再処理: False
最大ファイル数: 10 (テストモード)
============================================================
XMLファイル一覧を取得中...
検出ファイル数: 10件
[DEBUG] 処理対象: v2/xmls/0007748603.xml (理由: new_file)
[DEBUG] [1/10] 処理中: v2/xmls/0007748603.xml
[DEBUG] 投入成功: v2/xmls/0007748603.xml (特許番号: JP7748603, 処理時間: 1.23秒)
[DEBUG] スキップ: v2/xmls/0007748604.xml (理由: already_exists)
...
ドキュメントを投入中: 9件
投入完了: 9件
============================================================
処理完了
============================================================
処理時間: 12.45秒
対象ファイル数: 10件
処理成功: 9件
スキップ: 1件
失敗: 0件
投入完了: 9件
============================================================
```

### JSON出力モード

`--output-json` オプションを使用すると、処理結果がJSON形式で出力されます：

```json
{
  "job_name": "patent_batch_ingest",
  "status": "success",
  "timestamp": "2025-11-19T16:10:01.925077",
  "result": {
    "prefix": "v2/xmls/",
    "success": true,
    "duration_seconds": 1.128794,
    "timestamp": "2025-11-19T16:10:01.906924"
  }
}
```

## パフォーマンス

### 処理速度の目安

- **XMLパース**: 約0.1秒/ファイル
- **Embedding生成**: 約0.5-1秒/ファイル
- **投入**: 約0.1秒/バッチ（1000件）

合計: 約0.6-1.2秒/ファイル

### 推奨設定

- **小規模（~1,000件）**: デフォルト設定で問題なし
- **中規模（1,000~10,000件）**: `--batch-size 1000` を維持
- **大規模（10,000件~）**: 複数回に分けて実行することを推奨

### 差分更新の効率化

初回投入後は、差分更新により変更があったファイルのみを自動的に投入します。
これにより、大幅に処理時間を短縮できます：

- **初回**: 全ファイル投入（例: 10,000件 → 約3時間）
- **2回目以降**: 変更分のみ（例: 50件 → 約1分）

## Docker環境での実行

Docker環境で実行する場合：

```bash
cd mcp-server/scripts/data/ingest

# データ投入（差分更新）
make docker-run PREFIX=v2/xmls/

# テスト投入（10件のみ）
make docker-test PREFIX=v2/xmls/

# 強制再投入（スクリプト直接実行）
cd ../../..
docker compose exec app python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --force-reimport
```

## アーキテクチャ

```
┌─────────────────────────────────────────────┐
│ CLI (run_batch_ingest.py)                   │
│  - typer でコマンドライン引数処理            │
└──────────────┬──────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────┐
│ BatchIngestJob (ビジネスロジック)           │
│  - 将来のジョブキュー対応を考慮              │
│  - JSON出力機能                             │
└──────────────┬──────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────┐
│ PatentSearchIngester (実処理)               │
│  - Blob Storageからファイル取得              │
│  - XMLパース                                 │
│  - ベクトル化                                │
│  - Azure AI Searchへ投入                    │
└─────────────────────────────────────────────┘
```

**実行環境:**
- **ローカル実行**: Makefileまたは直接実行
- **Docker実行**: docker compose経由
- **cron実行**: Docker cronコンテナ（毎日深夜2時）

## 関連ドキュメント

- [特許インデックス作成スクリプト](./patent_index_creation.md) - **インデックス管理とデータ再投入の詳細**
- [特許XMLファイルアップロードスクリプト](./patent_upload_to_blob.md) - Blob Storageへのファイル配置方法
- [定期バッチ処理（cron）](../../../mcp-server/scripts/cron/README.md) - cron設定とログ管理
- [特許インデックススキーマ（Azure AI Search）](../data/patent_index_schema.md) - スキーマ定義と検索クエリ例
- [特許ホワイトスペース / 探索ツール](../tools/whitespace_search.md) - 投入したデータを使った検索ツール
