# 特許データシーダー

## 概要

- **マイグレーション**: Alembicを使用してデータベーススキーマを作成
- **エクスポート**: データベースから特許データをJSONファイルにエクスポート
- **インポート**: JSONファイルから特許データをデータベースにインポート

## シードデータ

- `seeds/patents/patent_seed_data.json`

このファイルを使用することで、新しい環境でも即座にテストデータをセットアップできます。

## 使い方

以下のMakefileコマンドを実行します。

```bash
# ヘルプを表示
make help

# 1. マイグレーション（新しいDBの場合）
make migrate DB_URL='postgresql://user:pass@host:5432/dbname'

# 2. エクスポート（デフォルト出力先: patents_data.json）
make export DB_URL='postgresql://user:pass@host:5432/dbname'

# エクスポート（出力先を指定）
make export DB_URL='postgresql://user:pass@host:5432/dbname' OUTPUT='seeds/patents/custom_data.json'

# 3. インポート
make import DB_URL='postgresql://user:pass@host:5432/dbname' INPUT='seeds/patents/patent_seed_data.json'

# インポート（上書き）
make import DB_URL='postgresql://user:pass@host:5432/dbname' INPUT='seeds/patents/patent_seed_data.json' OVERWRITE=true

# インポート（ドライラン）
make import DB_URL='postgresql://user:pass@host:5432/dbname' INPUT='seeds/patents/patent_seed_data.json' DRY_RUN=true
```

**パラメータ:**
- `DB_URL`: データベースURL（必須）
- `OUTPUT`: エクスポート時の出力ファイルパス（デフォルト: `patents_data.json`）
- `INPUT`: インポート時の入力ファイルパス（必須）
- `OVERWRITE`: インポート時に既存データを上書き（`true`/`false`、デフォルト: `false`）
- `DRY_RUN`: インポート時にドライラン（`true`/`false`、デフォルト: `false`）

## JSONファイルフォーマット

```json
{
  "version": "1.0",
  "exported_at": "2025-10-24T08:22:00",
  "count": 10,
  "patents": [
    {
      "patent_code": "JP2019131634",
      "patent_number": "特開2019-131634",
      "kind_code": "A",
      "title": "発明の名称",
      "application_date": "2019-08-08",
      "publication_date": "2019-08-08",
      "registration_date": null,
      "applicant": "出願人名",
      "inventor": "発明者名",
      "summary": "要約",
      "claims": [
        {
          "claim_number": "1",
          "claim_text": "請求項の内容",
          "claim_type": "independent",
          "dependent_claim_numbers": null,
          "summary": "要約",
          "items": [
            {
              "item_number": "1",
              "description": "構成要素の説明",
              "reference_numbers": []
            }
          ]
        }
      ]
    }
  ]
}
```

## ユースケース

### 1. 新しいDBへの初期セットアップ

```bash
# 1. マイグレーション実行
make migrate DB_URL='postgresql://postgres:postgres@test-db:5432/test_import'

# 2. シードデータをインポート
make import DB_URL='postgresql://postgres:postgres@test-db:5432/test_import' INPUT='seeds/patents/patent_seed_data.json'
```

**テスト用DBの起動（Docker Compose）**

```bash
# テスト用DBを起動（mcp-server/docker-compose.yml）
docker compose --profile test-db up -d test-db

# マイグレーション + インポート
make migrate DB_URL='postgresql://postgres:postgres@test-db:5432/test_import'
make import DB_URL='postgresql://postgres:postgres@test-db:5432/test_import' INPUT='seeds/patents/patent_seed_data.json'

# テスト用DBを停止＋ボリューム削除（推奨：次回クリーンな状態から検証）
docker compose --profile test-db down -v test-db

# ボリュームを残す場合（データ保持）
docker compose --profile test-db down test-db
```

### 2. シードデータの更新

```bash
# DBからエクスポート
make export DB_URL="$TARGET_DB_URL" OUTPUT='seeds/patents/patent_seed_data.json'

# Gitにコミット
git add seeds/patents/patent_seed_data.json
git commit -m "Update patent seed data"
```

### 3. 環境間のデータ移行

```bash
# ステージング環境からエクスポート
make export DB_URL="$STAGING_DB_URL" OUTPUT='/tmp/staging_data.json'

# 本番環境にマイグレーション（必要な場合）
make migrate DB_URL="$PROD_DB_URL"

# 本番環境にインポート（ドライランで確認）
make import DB_URL="$PROD_DB_URL" INPUT='/tmp/staging_data.json' DRY_RUN=true

# 問題なければ実行
make import DB_URL="$PROD_DB_URL" INPUT='/tmp/staging_data.json'
```

## 注意事項

- **マイグレーション**: 新しいDBにインポートする前に、必ず`make migrate`でスキーマを作成してください
- **エクスポート/インポート対象**: 特許データ（`patents`, `patent_claims`, `patent_claim_items`）のみを対象とします
- **ID**: インポート時、IDは自動採番されます（元のIDは保持されません）
- **上書き**: `--overwrite`オプションを使用すると、既存の特許データが削除されます
- **トランザクション**: エラー時は自動的にロールバックされます
- **テスト用DB**: `docker-compose.yml`に`test-db`サービスが定義されており、`--profile test-db`で起動できます
