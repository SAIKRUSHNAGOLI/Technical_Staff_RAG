# Cloud SQL

- Google Cloud Console: `https://console.cloud.google.com/sql/instances/company-ai-agent-db/overview?inv=1&invt=AbzM3A&project=aiproduct-crowdchem`

# System DB

## DB Info

- DB Name: `company-ai-agent-db`

- DB Pass: `o9zC(ZP_,9(tsHyO`

## DB User

- DB User: `company-user`

- DB User Pass: `MSJIKLJB+qEO@hB6`

## DB 接続

- 接続名: `aiproduct-crowdchem:asia-northeast1:company-ai-agent-db`

### DATABASE_URL のフォーマット for Cloud Build

- 基本のフォーマットは次のとおり。

- `<INSTANCE_CONNECTION_NAME>` ＝ `PROJECT:REGION:INSTANCE`
  - 例: `aiproduct-crowdchem:asia-northeast1:company-ai-agent-db`

```bash
DATABASE_URL="postgresql://${USER}:${PASSWORD}@${HOST}:${PORT}/${DB_NAME}?schema=public"
```

- 今回の場合は、次のような接続 URL になる。

- Cloud Build では、次のフォーマットの DATABASE_URL を設定して、Migration を実行する。

```bash
DATABASE_URL="postgresql://company-user:MSJIKLJB+qEO@hB6@127.0.0.1:5432/company-ai-agent-db?schema=public"
```

- 詳細は、`infra/cloud-build/system-server.yml` を参照。

#### DATABASE_URL のフォーマット for Cloud Run + Unix ソケット（Public IP 経路）

- Cloud Run では、Unix ソケットを使用して Cloud SQL に接続するため、この形式で環境変数を設定する。

```bash
# 基本フォーマット
# DATABASE_URL=postgresql://<USER>:<PASS>@localhost/<DB>?host=/cloudsql/<PROJECT:REGION:INSTANCE>&schema=public

# ex:
# DATABASE_URL=postgresql://admin:securepassword123@localhost/app_db?host=/cloudsql/my-project-123:asia-northeast1:my-postgres-instance&schema=public

# 今回のケース
DATABASE_URL="postgresql://company-user:MSJIKLJB+qEO@hB6@localhost/company-ai-agent-db?host=/cloudsql/aiproduct-crowdchem:asia-northeast1:company-ai-agent-db&schema=public"
```

# Patent DB: 特許 DB

## DB Info

- DB Name: `company-patent-db`

- DB Pass: `XeH@e8bh9ppBvCS8`

## DB User

- DB User: `company-patent-user`

- DB User Pass: `a=9b7NLbUG&P6Gjg`

## DB 接続

- 接続名: `aiproduct-crowdchem:asia-northeast1:company-patent-db`

### DATABASE_URL のフォーマット for Cloud Build

- 基本のフォーマットは次のとおり。

- `<INSTANCE_CONNECTION_NAME>` ＝ `PROJECT:REGION:INSTANCE`
  - 例: `aiproduct-crowdchem:asia-northeast1:company-patent-db`

```bash
DATABASE_URL="postgresql://${USER}:${PASSWORD}@${HOST}:${PORT}/${DB_NAME}"
```

- 今回の場合は、次のような接続 URL になる。

- Cloud Build では、次のフォーマットの DATABASE_URL を設定して、Migration を実行する。

```bash
DATABASE_URL="postgresql://company-patent-user:a=9b7NLbUG&P6Gjg@127.0.0.1:5432/company-patent-db"
```

### DATABASE_URL のフォーマット for Cloud Run + Unix ソケット（Public IP 経路）

- Cloud Run では、Unix ソケットを使用して Cloud SQL に接続するため、この形式で環境変数を設定する。

```bash
# 基本フォーマット
# DATABASE_URL=postgresql://<USER>:<PASS>@localhost/<DB>?host=/cloudsql/<PROJECT:REGION:INSTANCE>

# ex:
# DATABASE_URL=postgresql://admin:securepassword123@localhost/app_db?host=/cloudsql/my-project-123:asia-northeast1:my-postgres-instance

# 今回のケース
DATABASE_URL="postgresql://company-patent-user:a=9b7NLbUG&P6Gjg@localhost/company-patent-db?host=/cloudsql/aiproduct-crowdchem:asia-northeast1:company-patent-db"
```

## Cloud Build での Migration & Seed データ投入

### MCP Server（特許 DB）

MCP Server のデプロイ時に、Cloud Build で自動的に特許 DB の Migration と Seed データ投入を実行します。

#### 実行ステップ

1. **Install-Proxy**: Cloud SQL Auth Proxy のインストール
2. **Alembic-Migrate**: Alembic マイグレーションの実行
3. **Import-Seed-Data**: Seed データのインポート（オプション）
4. **Build**: Docker イメージビルド
5. **Push**: Docker イメージプッシュ
6. **Deploy**: Cloud Run デプロイ

#### Cloud Build 設定ファイル

`infra/cloud-build/mcp-server.yml`

#### 環境変数（Cloud Build substitutions）

```yaml
_PATENT_INSTANCE_CONNECTION_NAME: "aiproduct-crowdchem:asia-northeast1:company-patent-db"
_PATENT_DB_NAME: company-patent-db
_PATENT_DB_USER: company-patent-user
_PATENT_DB_USER_PASS: "a=9b7NLbUG&P6Gjg"
```

#### Seed データファイル

- パス: `mcp-server/scripts/seed/seeds/patents/patent_seed_data.json`
- ファイルが存在しない場合は、Seed データ投入ステップをスキップします

#### ローカルでの Migration & Seed データ投入

```bash
# Makefileコマンドを使用（mcp-serverディレクトリ内）
cd mcp-server/scripts/seed

# マイグレーション実行
make migrate DB_URL='postgresql://company-patent-user:a=9b7NLbUG&P6Gjg@127.0.0.1:5432/company-patent-db'

# Seedデータインポート
make import DB_URL='postgresql://company-patent-user:a=9b7NLbUG&P6Gjg@127.0.0.1:5432/company-patent-db' INPUT='seeds/patents/patent_seed_data.json'
```

#### 参考

- Seed データの詳細: `mcp-server/scripts/seed/README.md`
