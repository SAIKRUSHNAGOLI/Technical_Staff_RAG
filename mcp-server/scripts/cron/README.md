# 定期バッチ処理（cron）

特許データの定期投入を行うcronジョブの設定ファイルを格納するディレクトリです。

## 概要

- **実行環境**: Docker cronコンテナ（supercronic使用）
- **スケジュール**: 毎日深夜2時（JST）
- **処理内容**: Azure Blob Storage → Azure AI Search へのデータ投入
- **ログ出力**: stdout/stderr（docker logsまたはAzure Monitorで収集）

## ファイル構成

```
scripts/cron/
├── README.md       # このファイル
└── crontab         # cron設定ファイル
```

## crontab設定

現在の設定：

```cron
# 特許データ定期投入
# 毎日深夜2時（JST）に実行
# 出力はstdout/stderrに送られ、docker logsまたはAzure Monitorで収集される
0 2 * * * cd /usr/src/app && LOG_LEVEL=INFO PYTHONPATH=/usr/src/app uv run python scripts/data/ingest/run_batch_ingest.py --prefix v2/xmls/ --skip-existing --output-json
```

### ログレベル制御

環境変数 `LOG_LEVEL` でログの詳細度を制御できます：

| ログレベル | 出力内容 | 用途 |
|-----------|---------|------|
| `INFO` | ジョブ開始・完了、処理サマリー、統計情報、JSON出力 | 本番環境（cron実行）での効率的なログ管理 |
| `DEBUG` | 上記 + 各ファイルの処理詳細、個別の成功・スキップ・エラー | デバッグ・トラブルシューティング |

**本番環境（cron）**: `LOG_LEVEL=INFO` を設定し、ログ量を削減  
**手動実行・デバッグ**: `LOG_LEVEL=DEBUG` で詳細ログを確認

### スケジュール変更

crontabファイルを編集してスケジュールを変更できます：

```cron
# 毎日午前3時に実行
0 3 * * * cd /usr/src/app && ...

# 毎週月曜日の午前2時に実行
0 2 * * 1 cd /usr/src/app && ...

# 毎月1日の午前2時に実行
0 2 1 * * cd /usr/src/app && ...

# 2時間ごとに実行
0 */2 * * * cd /usr/src/app && ...
```

## Docker環境での実行

### 1. cronコンテナの起動

```bash
cd mcp-server
docker compose up cron -d
```

### 2. 実行確認

```bash
# コンテナの状態確認
docker compose ps cron

# ログの確認
docker compose logs -f cron

# 最新20行のログ
docker compose logs --tail 20 cron
```

### 3. コンテナの再起動

設定変更後は再起動が必要です：

```bash
# crontab変更後
docker compose restart cron

# Dockerfile変更後（再ビルド）
docker compose up cron --build -d
```

## 手動実行

cronを待たずに手動でバッチ処理を実行する場合は、Makefileのターゲットを使用してください：

```bash
cd mcp-server/scripts/data/ingest

# ローカル実行
make run PREFIX=v2/xmls/              # 基本実行（LOG_LEVEL=INFO）
make test PREFIX=v2/xmls/         # テスト実行（10ファイル）
make force PREFIX=v2/xmls/        # 強制再インポート

# Docker内実行
make docker-run PREFIX=v2/xmls/       # Docker内で実行
make docker-test PREFIX=v2/xmls/  # Docker内でテスト実行
```

### ログレベルの変更

手動実行時にログレベルを変更する場合：

```bash
# 詳細ログ表示（各ファイルの処理状況も確認）
LOG_LEVEL=DEBUG python run_batch_ingest.py --prefix v2/xmls/ --max-files 10 --output-json

# 重要な情報のみ表示（デフォルト）
LOG_LEVEL=INFO python run_batch_ingest.py --prefix v2/xmls/ --output-json

# WARNING以上のみ表示
LOG_LEVEL=WARNING python run_batch_ingest.py --prefix v2/xmls/ --output-json
```

## ログ管理

### ローカル開発環境

Docker Composeで実行する場合：

```bash
# リアルタイムでログを確認
docker compose logs -f cron

# 過去のログを確認
docker compose logs --tail 100 cron

# タイムスタンプ付きでログを確認
docker compose logs -t cron

# 特定の時間以降のログを確認
docker compose logs --since 2024-01-01T00:00:00 cron
```

### Azure Container Apps（本番環境）

Azure Monitorで自動的にログが収集されます：

1. **Azure Portal** → **Container Apps** → 該当のアプリを選択
2. **ログ** → **ログストリーム** を開く
3. または **Log Analytics** で以下のクエリを実行：

```kusto
ContainerAppConsoleLogs_CL
| where ContainerName_s == "cron"
| where TimeGenerated > ago(24h)
| project TimeGenerated, Log_s
| order by TimeGenerated desc
```

#### Azure Container Appsへのデプロイ

**初回デプロイ手順**:

```bash
# 1. Azure Container Registryへログイン
az acr login --name <your-acr-name>

# 2. cronコンテナイメージをビルド
cd mcp-server
docker build -t <your-acr-name>.azurecr.io/ak-mcp-cron:latest \
  -f docker/cron/Dockerfile .

# 3. イメージをプッシュ
docker push <your-acr-name>.azurecr.io/ak-mcp-cron:latest

# 4. Container Appを作成
az containerapp create \
  --name ak-mcp-cron \
  --resource-group <your-resource-group> \
  --environment <your-container-app-env> \
  --image <your-acr-name>.azurecr.io/ak-mcp-cron:latest \
  --registry-server <your-acr-name>.azurecr.io \
  --registry-username <acr-username> \
  --registry-password <acr-password> \
  --secrets \
    azure-storage-connection-string=<your-value> \
    azure-search-endpoint=<your-value> \
    azure-search-admin-key=<your-value> \
    azure-openai-api-key=<your-value> \
    database-url=<your-value> \
  --env-vars \
    "AZURE_STORAGE_CONNECTION_STRING=secretref:azure-storage-connection-string" \
    "AZURE_STORAGE_CONTAINER_NAME=<your-container-name>" \
    "AZURE_SEARCH_ENDPOINT=secretref:azure-search-endpoint" \
    "AZURE_SEARCH_ADMIN_KEY=secretref:azure-search-admin-key" \
    "AZURE_OPENAI_API_KEY=secretref:azure-openai-api-key" \
    "DATABASE_URL=secretref:database-url" \
    "APP_ENV=production" \
    "TZ=Asia/Tokyo" \
  --cpu 1.0 \
  --memory 2.0Gi \
  --min-replicas 1 \
  --max-replicas 1
```

**更新デプロイ手順**:

```bash
# 1. 新しいイメージをビルド＆プッシュ
cd mcp-server
docker build -t <your-acr-name>.azurecr.io/ak-mcp-cron:latest \
  -f docker/cron/Dockerfile .
docker push <your-acr-name>.azurecr.io/ak-mcp-cron:latest

# 2. Container Appを更新
az containerapp update \
  --name ak-mcp-cron \
  --resource-group <your-resource-group> \
  --image <your-acr-name>.azurecr.io/ak-mcp-cron:latest
```

**ログ確認**:

```bash
# Azure CLIからリアルタイムログを確認
az containerapp logs show \
  --name ak-mcp-cron \
  --resource-group <your-resource-group> \
  --follow

# 最新100行のログを取得
az containerapp logs show \
  --name ak-mcp-cron \
  --resource-group <your-resource-group> \
  --tail 100
```

**注意事項**:
- cronコンテナは必ず **1レプリカ** で実行してください（重複実行を防ぐため）
- タイムゾーンは `TZ=Asia/Tokyo` で設定されています
- crontab変更後は、イメージの再ビルド＆デプロイが必要です

### JSON出力

バッチジョブは `--output-json` オプションで実行結果をJSON形式で出力します：

```json
{
  "job_name": "patent_batch_import",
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

エラー時：

```json
{
  "job_name": "patent_batch_import",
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

## トラブルシューティング

### cronジョブが実行されない

**確認手順**:

1. cronコンテナが起動しているか確認：
   ```bash
   docker compose ps cron
   ```

2. crontabファイルの構文エラーを確認：
   ```bash
   docker compose logs cron | grep -i error
   ```

3. 依存サービス（app）が起動しているか確認：
   ```bash
   docker compose ps app
   ```

### 環境変数が読み込まれない

**原因**: `.env` ファイルが正しく配置されていない

**解決方法**:
1. `mcp-server/.env` ファイルが存在するか確認
2. `docker-compose.yml` の `env_file` 設定を確認
3. コンテナを再起動：
   ```bash
   docker compose restart cron
   ```

### ジョブは実行されるが処理が失敗する

**確認手順**:

1. JSON出力でエラー内容を確認：
   ```bash
   docker compose logs cron | grep '"status": "failed"'
   ```

2. 詳細なログを確認：
   ```bash
   docker compose logs --tail 100 cron
   ```

3. Azure接続情報を確認：
   ```bash
   # .env ファイルの確認
   cat mcp-server/.env | grep AZURE
   ```

### コンテナが起動しない

**確認手順**:

1. ビルドエラーを確認：
   ```bash
   docker compose build cron
   ```

2. 依存関係の問題を確認：
   ```bash
   docker compose logs cron
   ```

3. 再ビルドして起動：
   ```bash
   docker compose up cron --build --force-recreate -d
   ```

## カスタマイズ

### プレフィックスの変更

異なるBlob Storageプレフィックスを処理する場合は、crontabファイルを編集：

```cron
# v1/xmls/ を処理する場合
0 2 * * * cd /usr/src/app && PYTHONPATH=/usr/src/app uv run python scripts/data/ingest/run_batch_ingest.py --prefix v1/xmls/ --skip-existing --output-json

# 複数プレフィックスを処理する場合（別々のジョブとして登録）
0 2 * * * cd /usr/src/app && PYTHONPATH=/usr/src/app uv run python scripts/data/ingest/run_batch_ingest.py --prefix v1/xmls/ --skip-existing --output-json
30 2 * * * cd /usr/src/app && PYTHONPATH=/usr/src/app uv run python scripts/data/ingest/run_batch_ingest.py --prefix v2/xmls/ --skip-existing --output-json
```

### バッチサイズの変更

Azure AI Searchへの一括登録サイズを変更：

```cron
0 2 * * * cd /usr/src/app && PYTHONPATH=/usr/src/app uv run python scripts/data/ingest/run_batch_ingest.py --prefix v2/xmls/ --batch-size 500 --skip-existing --output-json
```

### 強制再インポート

既存データを含めて全て再処理する場合：

```cron
0 2 * * * cd /usr/src/app && PYTHONPATH=/usr/src/app uv run python scripts/data/ingest/run_batch_ingest.py --prefix v2/xmls/ --force-reimport --output-json
```

## 監視・アラート

### ログベース監視（Azure Monitor）

Log Analyticsで失敗ジョブを検出するクエリ：

```kusto
ContainerAppConsoleLogs_CL
| where ContainerName_s == "cron"
| where Log_s contains '"status": "failed"'
| project TimeGenerated, Log_s
| order by TimeGenerated desc
```

### アラート設定

1. **Azure Portal** → **Monitor** → **アラート**
2. 上記クエリを使用してアラートルールを作成
3. 失敗時にメール/Slack通知を設定

## アーキテクチャ

```
┌─────────────────────────────────────────────┐
│ Docker cronコンテナ (supercronic)            │
│                                             │
│  ┌─────────────────────────────────────┐   │
│  │ crontab (スケジュール設定)           │   │
│  └──────────────┬──────────────────────┘   │
│                 │                           │
│                 ▼                           │
│  ┌─────────────────────────────────────┐   │
│  │ run_batch_ingest.py (CLI)           │   │
│  │  - typer でコマンドライン引数処理    │   │
│  └──────────────┬──────────────────────┘   │
│                 │                           │
│                 ▼                           │
│  ┌─────────────────────────────────────┐   │
│  │ BatchIngestJob (ビジネスロジック)    │   │
│  │  - 将来のジョブキュー対応を考慮      │   │
│  └──────────────┬──────────────────────┘   │
│                 │                           │
│                 ▼                           │
│  ┌─────────────────────────────────────┐   │
│  │ PatentSearchIngester (実処理)       │   │
│  │  - Blob Storageからファイル取得      │   │
│  │  - XMLパース                         │   │
│  │  - ベクトル化                        │   │
│  │  - Azure AI Searchへ投入            │   │
│  └─────────────────────────────────────┘   │
│                                             │
└─────────────────────────────────────────────┘
         │                        │
         ▼                        ▼
   stdout/stderr          JSON出力
         │                        │
         ▼                        ▼
  docker logs             監視システム
  Azure Monitor           (将来対応)
```

## 関連ドキュメント

- [バッチジョブ実装](../../data/ingestion/batch_ingest_job.py)
- [CLIスクリプト](../../data/ingest/run_batch_ingest.py)
- [Makefile](../../data/ingest/Makefile)
- [Docker Compose設定](../../../docker-compose.yml)
