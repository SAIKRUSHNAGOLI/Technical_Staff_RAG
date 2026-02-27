# Azure PostgreSQL with Entra ID Authentication 設定ガイド

このドキュメントでは、system-server を Azure PostgreSQL と Azure Managed Identity / Entra ID 認証を使用して接続する方法を説明します。

## 概要

- **認証方式**: Azure Managed Identity / Entra ID トークン認証
- **環境変数**: `DB_AUTH_METHOD=entra_id`
- **トークン管理**: 自動リフレッシュ（50分ごと）
- **フォールバック**: Prisma Middleware による自動リトライ（最大3回）

## 前提条件

1. Azure PostgreSQL インスタンスが作成済み
2. Entra ID 認証が有効化されている
3. デプロイ先のサービスアカウントに適切な権限が付与されている

## Azure PostgreSQL 側の設定

### 1. Entra ID 認証の有効化

Azure Portal で以下の手順を実施：

1. **Azure Portal** にログイン
2. PostgreSQL サーバーを選択
3. **設定** → **認証** に移動
4. **Microsoft Entra 認証のみ** または **PostgreSQL 認証と Microsoft Entra 認証** を選択
5. **Microsoft Entra 管理者を設定** をクリック
6. 管理者ユーザーまたはグループを選択
7. **保存** をクリック

### 2. データベースユーザーの作成

PostgreSQL に接続して、Entra ID ユーザーを作成：

```sql
-- Entra ID ユーザーを作成
CREATE USER "username@projectid.iam" WITH LOGIN;

-- 必要な権限を付与
GRANT ALL PRIVILEGES ON DATABASE "database_name" TO "username@projectid.iam";
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO "username@projectid.iam";
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO "username@projectid.iam";

-- 将来作成されるテーブルにも権限を付与
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO "username@projectid.iam";
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO "username@projectid.iam";
```

**注意**: ユーザー名は `username@projectid.iam` 形式で指定する必要があります。

### 3. ファイアウォール設定

Azure Portal でファイアウォールルールを設定：

1. PostgreSQL サーバーを選択
2. **セキュリティ** → **ネットワーク** に移動
3. **パブリック アクセス** タブで、接続元 IP アドレスを追加
4. または、**プライベート エンドポイント** を使用（推奨）

## system-server 側の設定

### 1. 環境変数の設定

#### ローカル開発環境（`.env.dev`）

ローカル開発環境では、パスワード認証を継続使用（推奨）：

```bash
DB_AUTH_METHOD=password
DATABASE_URL=postgresql://company-user:company-user-pass@localhost:8755/company-db
```

#### 本番環境（`.env.prod` または Cloud Run YAML）

Entra ID 認証を使用する場合：

```bash
# 認証方式を entra_id に設定
DB_AUTH_METHOD=entra_id

# DATABASE_URL にはパスワードを含めない
# トークンは自動的に注入されます
DATABASE_URL=postgresql://username@hostname:5432/database?schema=public&sslmode=require
```

**重要な注意点**:
- `sslmode=require` を必ず追加してください（Entra ID 認証では必須）
- パスワード部分（`:password@`）は不要です
- ユーザー名は Entra ID ユーザー名（`username@projectid.iam` 形式）を使用

### 2. Cloud Run の設定

#### サービスアカウントの権限設定

Cloud Run のサービスアカウント（`xxx-compute@developer.gserviceaccount.com`）に以下の権限を付与：

```bash
# Cloud SQL Client 権限（Cloud SQL Proxy 経由の接続に必要）
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:xxx-compute@developer.gserviceaccount.com" \
  --role="roles/cloudsql.client"

# Cloud SQL Instance User 権限（Entra ID 認証に必要）
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:xxx-compute@developer.gserviceaccount.com" \
  --role="roles/cloudsql.instanceUser"
```

#### Cloud Run YAML の更新

`infra/cloud-run/system-server.yml` を更新：

```yaml
env:
  # 認証方式を entra_id に変更
  - name: DB_AUTH_METHOD
    value: entra_id

  # DATABASE_URL（パスワード不要）
  - name: DATABASE_URL
    value: postgresql://username@hostname:5432/database?schema=public&sslmode=require
```

### 3. Cloud Build でのマイグレーション（オプション）

**注意**: ユーザーの要件により、Cloud Build の設定変更は不要です。Cloud Build ではパスワード認証を継続使用します。

パスワード認証を使用する場合（現状維持）：

```yaml
# Cloud Build YAML (変更不要)
- name: "node:20-bookworm-slim"
  id: Prisma-Migrate
  entrypoint: "bash"
  args:
    - -c
    - |
      # パスワード認証で接続
      export DATABASE_URL="postgresql://user:password@127.0.0.1:5432/database?schema=public"
      cd system-server
      npx prisma migrate deploy
```

## 動作確認

### 1. ローカルでの確認

```bash
# 環境変数を設定
export DB_AUTH_METHOD=entra_id
export DATABASE_URL="postgresql://username@hostname:5432/database?schema=public&sslmode=require"

# Azure にログイン（ローカルでのトークン取得に必要）
az login

# アプリケーションを起動
cd system-server
npm run dev
```

### 2. Cloud Run でのログ確認

```bash
# Cloud Run のログを確認
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=company-ai-agent-system-server" --limit 50 --format json

# Prisma の初期化ログを確認
# [Prisma] Initializing with auth method: entra_id
# [Prisma] Using Azure Entra ID authentication
# [Azure Auth] Access token obtained successfully
```

## トラブルシューティング

### エラー: "authentication failed for user"

**原因**: トークンが無効、または Entra ID ユーザーが正しく作成されていない

**解決策**:
1. Azure Portal で Entra ID 認証が有効化されているか確認
2. データベースユーザーが `username@projectid.iam` 形式で作成されているか確認
3. サービスアカウントに `roles/cloudsql.instanceUser` 権限が付与されているか確認

### エラー: "Failed to obtain access token from Azure"

**原因**: Azure Managed Identity が正しく設定されていない

**解決策**:
1. ローカル環境の場合: `az login` を実行
2. Cloud Run の場合: サービスアカウントに適切な権限が付与されているか確認

### エラー: "SSL connection required"

**原因**: `sslmode=require` が DATABASE_URL に含まれていない

**解決策**:
DATABASE_URL に `sslmode=require` パラメータを追加

```bash
DATABASE_URL="postgresql://username@hostname:5432/database?schema=public&sslmode=require"
```

### トークンリフレッシュが失敗する

**原因**: トークンの有効期限が切れている、またはネットワークエラー

**解決策**:
- Prisma Middleware が自動的にリトライを実行します（最大3回）
- ログを確認してエラー原因を特定
- 必要に応じて、サービスを再起動

## アーキテクチャ

### 認証フロー

```
1. [system-server 起動]
   ↓
2. [環境変数読み取り] DB_AUTH_METHOD=entra_id
   ↓
3. [Azure Managed Identity] トークン取得
   ↓
4. [DATABASE_URL 生成] パスワード部分にトークンを注入
   ↓
5. [Prisma Client 初期化] トークン付き URL で接続
   ↓
6. [Prisma Middleware 適用] トークンエラー時の自動リトライ
   ↓
7. [トークンリフレッシュタイマー] 50分ごとに自動更新
```

### トークンリフレッシュ戦略

1. **定期的なリフレッシュ**: 50分ごとにトークンを自動更新
2. **Prisma Middleware**: トークンエラー検知時に自動リトライ（最大3回）
3. **有効期限チェック**: 有効期限の10分前に自動リフレッシュ

## セキュリティ上の注意

1. **トークンの保護**: トークンはメモリ内でのみ管理され、ログに出力されません
2. **SSL/TLS 接続**: `sslmode=require` を必ず使用してください
3. **最小権限の原則**: サービスアカウントには必要最小限の権限のみを付与
4. **定期的な監査**: Cloud Logging で認証ログを監視

## 参考リンク

- [Azure Database for PostgreSQL - Entra ID 認証](https://learn.microsoft.com/ja-jp/azure/postgresql/)
- [@azure/identity SDK](https://www.npmjs.com/package/@azure/identity)
- [Prisma - PostgreSQL 接続設定](https://www.prisma.io/docs/concepts/database-connectors/postgresql)
