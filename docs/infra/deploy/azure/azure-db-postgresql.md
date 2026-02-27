# Azure Database for PostgreSQL

## DB Info

- DB Name: `patenworddb`

- DB Pass: `MSJIKLJB@5522`

## DB 接続情報

### コマンドラインからの接続

```bash
export PGHOST=patent-word-search-db.postgres.database.azure.com
export PGUSER=suda@crowdchemai.onmicrosoft.com
export PGPORT=5432
export PGDATABASE=patent-word-search-db
export PGPASSWORD="$(az account get-access-token --resource https://ossrdbms-aad.database.windows.net --query accessToken --output tsv)"
```

### ai-agent-server からの接続

`ai-agent-server`から Azure Database for PostgreSQL に接続するには、Azure AD 認証を使用します。

#### 環境変数の設定

以下の環境変数を設定してください：

```bash
# Azure Database for PostgreSQL接続設定
export AZURE_PG_HOST=patent-word-search-db.postgres.database.azure.com
export AZURE_PG_PORT=5432
export AZURE_PG_DATABASE=patent-word-search-db
export AZURE_PG_USER=suda@crowdchemai.onmicrosoft.com
```

#### 認証方法

Azure AD 認証トークンの取得は、以下の順序で試行されます：

1. **azure-identity ライブラリ**（推奨）

   - `DefaultAzureCredential`を使用して自動的に認証
   - 環境変数、マネージド ID、Azure CLI などから自動的に認証情報を取得

2. **Azure CLI**（フォールバック）

   - `az account get-access-token`コマンドを使用
   - 事前に`az login`でログインが必要

#### データ投入スクリプトの実行

特許ワード検索用データを投入するには、以下のスクリプトを実行します：

```bash
cd ai-agent-server
python scripts/azure_db_import_data.py
```

スクリプトは以下の処理を実行します：

1. Azure AD 認証トークンの取得
2. Azure Database for PostgreSQL への接続
3. テーブル作成（既存テーブルは削除されます）
4. CSV ファイル（`data/bigquery_exports/bi_data_ver3_20251110_123623.csv`）からのデータ投入

#### 接続文字列の形式

プログラムから接続する場合の接続文字列形式：

```bash
postgresql://<USER>@<HOST>:<PORT>/<DATABASE>?sslmode=require
```

パスワードは Azure AD 認証トークンを使用します。

#### 注意事項

- Azure Database for PostgreSQL は SSL 接続が必須です（`sslmode=require`）
- Azure AD 認証トークンは有効期限があるため、長時間実行する処理では再取得が必要な場合があります
- 本番環境では、マネージド ID や Service Principal を使用することを推奨します

## 統合された DB 接続設定（Local/Azure 自動切り替え）

### 概要

`db_query_search.py` スクリプトは、環境変数に基づいて Local PostgreSQL と Azure Database for PostgreSQL を自動的に切り替えます。

**切り替えロジック**:

- `AZURE_PG_HOST` が設定されている場合 → Azure Database for PostgreSQL に接続（Azure AD 認証）
- `AZURE_PG_HOST` が未設定の場合 → Local PostgreSQL に接続（パスワード認証）

### 特許ワード検索での使用方法

特許ワード検索機能では、以下の環境変数でデータソースを切り替えます：

```bash
# データソースの選択: "bigquery" または "db"
export PATENT_WORD_SEARCH_DATA_SOURCE=db
```

#### Local 環境での設定例

```bash
# データソース: PostgreSQL
export PATENT_WORD_SEARCH_DATA_SOURCE=db

# Local PostgreSQL接続設定
export DB_HOST=localhost
export DB_PORT=8757
export DB_NAME=patent-word-search-db
export DB_USER=postgres
export DB_PASSWORD=postgres
export DB_TABLE=bi_data_ver3

# AZURE_PG_HOST を設定しない（Local PostgreSQLに接続）
```

#### Azure 環境での設定例

```bash
# データソース: PostgreSQL
export PATENT_WORD_SEARCH_DATA_SOURCE=db

# Azure Database for PostgreSQL接続設定
export AZURE_PG_HOST=patent-word-search-db.postgres.database.azure.com
export AZURE_PG_PORT=5432
export AZURE_PG_DATABASE=patent-word-search-db
export AZURE_PG_USER=suda@crowdchemai.onmicrosoft.com

# Azure AD認証が自動的に実行されます（AZURE_PG_PASSWORDは不要）
```

#### BigQuery を使用する場合

```bash
# データソース: BigQuery
export PATENT_WORD_SEARCH_DATA_SOURCE=bigquery

# BigQuery接続設定
export BIGQUERY_PROJECT_ID=main-design-387806
export BIGQUERY_DATASET=usage_analysis
export BIGQUERY_TABLE=bi_data_ver3
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
```

### データフロー

```
PATENT_WORD_SEARCH_DATA_SOURCE="db"
    ↓
AZURE_PG_HOST が設定済み？
    ├─ YES → Azure Database for PostgreSQL (Azure AD認証)
    └─ NO  → Local PostgreSQL (パスワード認証)

PATENT_WORD_SEARCH_DATA_SOURCE="bigquery"
    ↓
BigQuery検索（既存の実装）
```

### 認証方法（Azure 環境のみ）

Azure Database for PostgreSQL への接続時、Azure AD 認証トークンは以下の方法で自動取得されます：

1. **azure-identity ライブラリ**（推奨）
   - `DefaultAzureCredential` を使用して自動的に認証
   - 環境変数、マネージド ID、Azure CLI などから自動的に認証情報を取得

**注意**: フォールバック（Azure CLI、環境変数）は廃止されました。`azure-identity` パッケージを使用してください。

### 実装ファイル

- **検索スクリプト**: `ai-agent-server/scripts/db_query_search.py`

  - `get_db_connection()` 関数が Local/Azure を自動切り替え
  - `search_keywords_with_column_mapping_from_db()` 関数で検索実行

- **データ投入スクリプト**: `ai-agent-server/scripts/azure_db_import_data.py`
  - Azure Database for PostgreSQL へのデータ投入専用

### ファイアウォール設定（重要）

Cloud Run から Azure Database for PostgreSQL に接続するには、**ファイアウォール設定で接続を許可する必要があります**。

#### 問題: 接続タイムアウトエラー

本番環境で以下のようなエラーが発生する場合、ファイアウォール設定が原因です：

```
connection to server at "patent-word-search-db.postgres.database.azure.com" (48.210.87.151), port 5432 failed: Connection timed out
Is the server running on that host and accepting TCP/IP connections?
```

#### 解決方法

Azure Portal で以下の手順を実行してください：

1. **Azure Portal にログイン**

   - https://portal.azure.com にアクセス

2. **Azure Database for PostgreSQL リソースを開く**

   - リソースグループから `patent-word-search-db` を検索

3. **ファイアウォール設定を開く**

   - 左メニューから「接続のセキュリティ」を選択

4. **Azure サービスへのアクセスを許可**

   - 「Azure サービスへのアクセスを許可」を **ON** に設定
   - これにより、すべての Azure サービス（Cloud Run を含む）からの接続が許可されます

5. **設定を保存**
   - 「保存」ボタンをクリック

#### よりセキュアな設定（オプション）

より厳密なセキュリティが必要な場合は、特定の IP アドレス範囲のみを許可することもできます：

1. **Cloud Run の IP アドレス範囲を確認**

   - Cloud Run は動的 IP アドレスを使用するため、特定の IP アドレスを許可するのは実用的ではありません
   - そのため、「Azure サービスへのアクセスを許可」を使用することを推奨します

2. **Private Link を使用（推奨）**
   - よりセキュアな接続が必要な場合は、Azure Private Link を使用してプライベート接続を確立できます
   - ただし、設定が複雑になるため、まずは「Azure サービスへのアクセスを許可」で動作確認することを推奨します

#### Azure CLI での設定（オプション）

Azure CLI を使用してファイアウォール設定を変更することもできます：

```bash
# Azureサービスへのアクセスを許可
az postgres flexible-server firewall-rule create \
  --resource-group <RESOURCE_GROUP_NAME> \
  --name patent-word-search-db \
  --rule-name AllowAzureServices \
  --start-ip-address 0.0.0.0 \
  --end-ip-address 0.0.0.0
```

**注意**: 上記のコマンドは Flexible Server 用です。Single Server の場合は異なるコマンドが必要です。

### トラブルシューティング

#### 接続タイムアウトエラー

```
connection to server at "patent-word-search-db.postgres.database.azure.com" (48.210.87.151), port 5432 failed: Connection timed out
Is the server running on that host and accepting TCP/IP connections?
```

**原因**: Azure Database for PostgreSQL のファイアウォール設定で、Cloud Run からの接続が許可されていません。

**対処法**:

1. Azure Portal で Azure Database for PostgreSQL の「接続のセキュリティ」を開く
2. 「Azure サービスへのアクセスを許可」を **ON** に設定
3. 設定を保存して、数分待ってから再度接続を試す

#### Azure AD 認証エラー

```
RuntimeError: Azure AD認証トークンの取得に失敗しました
```

**対処法**:

1. `azure-identity` パッケージがインストールされているか確認:

   ```bash
   uv add azure-identity
   ```

2. 環境変数が正しく設定されているか確認:

   ```bash
   echo $AZURE_TENANT_ID
   echo $AZURE_CLIENT_ID
   echo $AZURE_CLIENT_SECRET
   ```

3. Service Principal の認証情報が正しいか確認:
   - Azure Portal で Service Principal の設定を確認
   - クライアントシークレットの有効期限を確認

#### Local PostgreSQL 接続エラー

```
データベース接続エラー: could not connect to server
```

**対処法**:

1. Docker Compose で PostgreSQL が起動しているか確認:

   ```bash
   docker-compose ps patent-word-search-db
   ```

2. 環境変数が正しく設定されているか確認:
   ```bash
   echo $DB_HOST
   echo $DB_PORT
   ```
