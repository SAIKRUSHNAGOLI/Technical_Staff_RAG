# BigQuery

## 概要

BigQuery は**MCP Server**で特許ワード検索機能に使用されます。AI Agent Server から直接ではなく、MCP Server を経由してアクセスします。

## 特許データ Sample Ver. BigQuery

- https://console.cloud.google.com/bigquery?referrer=search&hl=ja&project=main-design-387806&ws=!1m5!1m4!4m3!1smain-design-387806!2susage_analysis!3sbi_data_ver3

## 環境変数

**設定場所**: `mcp-server/.env`

```bash
PROJECT_ID = "main-design-387806"
DATASET = "usage_analysis"
TABLE = "bi_data_ver3"
```

### BigQuery 接続テスト

```bash
# サービスアカウントキーを使用する場合
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/main-design-387806-credentials.json"

# ex: docsに配置したサービスアカウントキーを使用する場合
export GOOGLE_APPLICATION_CREDENTIALS="/Users/$USER_NAME/Desktop/company-ai-agent/docs/infra/deploy/google-cloud/main-design-387806-3c74c0c2745e.json"

# またはgcloudで認証
gcloud auth application-default login --project=main-design-387806
```
