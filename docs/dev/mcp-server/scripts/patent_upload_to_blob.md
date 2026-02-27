# 特許XMLファイルアップロードスクリプト

## 概要

複数のデータソース（ローカル/S3/GCS/Google Drive）からJ-PlatPat XMLファイルをAzure Blob Storageにアップロードするスクリプトです。

## 必要な環境変数

### 必須

```bash
# Azure Blob Storage
AZURE_STORAGE_CONNECTION_STRING=<your-connection-string>
AZURE_STORAGE_CONTAINER_NAME=patent-xml
```

### オプション（データソース毎に必要）

#### AWS S3を使用する場合

```bash
AWS_ACCESS_KEY_ID=<your-access-key>
AWS_SECRET_ACCESS_KEY=<your-secret-key>
```

#### GCSを使用する場合

```bash
GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
```

#### Google Driveを使用する場合

```bash
GOOGLE_DRIVE_CREDENTIALS=/path/to/credentials.json
```

## 使用方法

### 基本的な使用方法

#### ローカルディレクトリからアップロード（環境変数から自動取得 - 推奨）

```bash
cd mcp-server
# クリアランス用コンテナにアップロード
PYTHONPATH=. uv run python scripts/data/upload/upload_patents_to_blob.py \
  --source-type local \
  --source-path /path/to/xml_files \
  --purpose clearance

# ホワイトスペース用コンテナにアップロード
PYTHONPATH=. uv run python scripts/data/upload/upload_patents_to_blob.py \
  --source-type local \
  --source-path /path/to/xml_files \
  --purpose whitespace
```

#### ローカルディレクトリからアップロード（従来の方法）

```bash
cd mcp-server/scripts/data
make upload-local SOURCE=/path/to/xml_files
```

または：

```bash
cd mcp-server
PYTHONPATH=. uv run python scripts/data/upload/upload_patents_to_blob.py \
  --source-type local \
  --source-path /path/to/xml_files
```

#### S3からアップロード

```bash
cd mcp-server/scripts/data
make upload-s3 SOURCE=s3://my-bucket/xml-files/
```

または：

```bash
cd mcp-server
PYTHONPATH=. uv run python scripts/data/upload/upload_patents_to_blob.py \
  --source-type s3 \
  --source-path s3://my-bucket/xml-files/
```

#### GCSからアップロード

```bash
cd mcp-server/scripts/data
make upload-gcs SOURCE=gs://my-bucket/xml-files/
```

または：

```bash
cd mcp-server
PYTHONPATH=. uv run python scripts/data/upload/upload_patents_to_blob.py \
  --source-type gcs \
  --source-path gs://my-bucket/xml-files/
```

#### Google Driveからアップロード

```bash
cd mcp-server/scripts/data
make upload-gdrive SOURCE=1234567890abcdef
```

または：

```bash
cd mcp-server
PYTHONPATH=. uv run python scripts/data/upload/upload_patents_to_blob.py \
  --source-type gdrive \
  --source-path 1234567890abcdef \
  --gdrive-credentials /path/to/credentials.json
```

### オプション: Blob Storage内のフォルダを指定

```bash
# v2/xmls/フォルダ配下にアップロード
make upload-local SOURCE=/path/to/xml_files PREFIX=v2/xmls/
```

### テストモード（10件のみ処理）

```bash
make upload-test SOURCE=/path/to/xml_files
```

または：

```bash
PYTHONPATH=. uv run python scripts/data/upload/upload_patents_to_blob.py \
  --source-type local \
  --source-path /path/to/xml_files \
  --max-files 10
```

## コマンドラインオプション

| オプション | 説明 | デフォルト値 |
|-----------|------|------------|
| `--source-type` | データソースタイプ (local/s3/gcs/gdrive) | `local` |
| `--source-path` | ソースパス | **必須** |
| `--container` | Blob Storageコンテナ名（明示的に指定する場合） | `None` |
| `--purpose, -p` | 用途 (`clearance` / `whitespace`) - 環境変数から自動取得 | `None` |
| `--prefix` | アップロード先プレフィックス | `""` (ルート) |
| `--file-type` | ファイルタイプ（xml/pdf/both） | `both` |
| `--overwrite` | 既存ファイルを上書き | `False` (スキップ) |
| `--max-files` | 処理する最大ファイル数（テスト用） | `None` (全て) |
| `--aws-access-key` | AWS Access Key（S3用） | 環境変数 `AWS_ACCESS_KEY_ID` |
| `--aws-secret-key` | AWS Secret Key（S3用） | 環境変数 `AWS_SECRET_ACCESS_KEY` |
| `--gcs-credentials` | GCS認証情報JSONファイルパス | 環境変数 `GOOGLE_APPLICATION_CREDENTIALS` |
| `--gdrive-credentials` | Google Drive認証情報JSONファイルパス | 環境変数 `GOOGLE_DRIVE_CREDENTIALS` |

**優先順位:** `--container` > `--purpose` > 環境変数 `AZURE_STORAGE_CONTAINER_NAME`

### オプションの詳細

#### --source-type

処理対象のデータソースタイプを指定します。

- `local`: ローカルファイルシステム
- `s3`: AWS S3
- `gcs`: Google Cloud Storage
- `gdrive`: Google Drive

#### --source-path

データソースのパスを指定します。

| ソースタイプ | パス形式 | 例 |
|------------|---------|---|
| `local` | ローカルディレクトリパス | `/path/to/xml_files` |
| `s3` | S3 URI | `s3://bucket-name/path/` |
| `gcs` | GCS URI | `gs://bucket-name/path/` |
| `gdrive` | Google Drive Folder ID | `1234567890abcdef` |

#### --prefix

Azure Blob Storageのアップロード先プレフィックスを指定します。

```bash
# v2/xmls/フォルダ配下にアップロード
PYTHONPATH=. uv run python scripts/data/upload/upload_patents_to_blob.py \
  --source-type local \
  --source-path /path/to/xml_files \
  --prefix v2/xmls/
```

#### --overwrite

既存ファイルの上書き動作を指定します。

```bash
# 既存ファイルを上書き
PYTHONPATH=. uv run python scripts/data/upload/upload_patents_to_blob.py \
  --source-type local \
  --source-path /path/to/xml_files \
  --overwrite
```

デフォルトは `False`（既存ファイルはスキップ）です。

## 処理フロー

このスクリプトは、**複数データソース → Azure Blob Storage** へのアップロードを自動化します。

```
データソース (Local/S3/GCS/Google Drive)
  ├── patent1.xml
  ├── patent2.xml
  └── ...
       ↓ (1) ファイル一覧取得
       ↓ (2) 既存ファイルチェック
       ↓ (3) ダウンロード
       ↓ (4) Blob Storageにアップロード
Azure Blob Storage (patent-xml)
```

### 詳細ステップ

1. **ファイル一覧取得**: データソースからXMLファイル一覧を取得
2. **既存ファイルチェック**: Blob Storage上の既存ファイルをチェック（`--overwrite`でスキップ）
3. **ダウンロード**: ソースからファイルをダウンロード
4. **アップロード**: Azure Blob Storageにアップロード（リトライ付き）

## Makefileコマンド一覧

### ローカル環境

| コマンド | 説明 |
|---------|------|
| `make upload-local SOURCE=/path/to/dir` | ローカルディレクトリからアップロード |
| `make upload-s3 SOURCE=s3://bucket/path` | S3からアップロード |
| `make upload-gcs SOURCE=gs://bucket/path` | GCSからアップロード |
| `make upload-gdrive SOURCE=folder_id` | Google Driveからアップロード |
| `make upload-test SOURCE=/path/to/dir` | テスト（10件のみ） |

### Docker環境

| コマンド | 説明 |
|---------|------|
| `make upload-docker-local SOURCE=/path/to/dir` | Docker環境でローカルからアップロード |
| `make upload-docker-s3 SOURCE=s3://bucket/path` | Docker環境でS3からアップロード |
| `make upload-docker-gcs SOURCE=gs://bucket/path` | Docker環境でGCSからアップロード |

## Google Drive認証情報の取得

### 1. Google Cloud Consoleでサービスアカウントを作成

1. [Google Cloud Console](https://console.cloud.google.com/) にアクセス
2. プロジェクトを選択または作成
3. 「APIとサービス」→「認証情報」に移動
4. 「認証情報を作成」→「サービス アカウント」を選択
5. サービスアカウント名を入力して作成
6. 「キー」タブ →「鍵を追加」→「新しい鍵を作成」→「JSON」を選択
7. ダウンロードしたJSONファイルを安全な場所に保存

### 2. Google Drive APIを有効化

1. Google Cloud Consoleで「APIとサービス」→「ライブラリ」に移動
2. 「Google Drive API」を検索
3. 「有効にする」をクリック

### 3. フォルダへのアクセス権限を付与

1. Google Driveで対象フォルダを開く
2. フォルダを右クリック →「共有」を選択
3. サービスアカウントのメールアドレス（`xxx@xxx.iam.gserviceaccount.com`）を追加
4. 権限を「閲覧者」または「編集者」に設定

### 4. フォルダIDを取得

Google DriveでフォルダのURLを確認：

```
https://drive.google.com/drive/folders/1234567890abcdef
                                          ^^^^^^^^^^^^^^^^
                                          これがフォルダID
```

## エラーハンドリング

### アップロードエラー

アップロードに失敗した場合、最大3回リトライします。
3回失敗した場合、エラーログを出力してスキップします。

### データソース接続エラー

S3/GCS/Google Driveへの接続に失敗した場合、処理を停止します。
認証情報や権限設定を確認してください。

## ログ出力

処理中は以下の情報がリアルタイムで出力されます：

```
============================================================
特許XMLファイルアップロード処理を開始します
============================================================
ソースタイプ: local
ソースパス: /path/to/xml_files
コンテナ: patent-xml
プレフィックス: v2/xmls/
上書き: False
============================================================
XMLファイル一覧を取得中...
処理対象ファイル数: 150件
[1/150] 処理中: /path/to/patent1.xml
✅ アップロード完了: v2/xmls/patent1.xml
[2/150] 処理中: /path/to/patent2.xml
⏭️  スキップ（既存）: v2/xmls/patent2.xml
...
============================================================
処理完了
============================================================
処理時間: 125.43秒
対象ファイル数: 150件
アップロード成功: 148件
スキップ: 1件
失敗: 1件
============================================================
```

## トラブルシューティング

### エラー: `AZURE_STORAGE_CONNECTION_STRING is not set`

環境変数が設定されていません。`.env`ファイルに接続文字列を追加してください。

### エラー: `Source directory not found`

指定したローカルディレクトリが存在しません。パスを確認してください。

### エラー: `Invalid S3 path`

S3パスの形式が正しくありません。`s3://bucket-name/path/`の形式で指定してください。

### エラー: `Invalid GCS path`

GCSパスの形式が正しくありません。`gs://bucket-name/path/`の形式で指定してください。

### エラー: `Google Drive credentials path is required`

Google Drive認証情報のパスが指定されていません。`--gdrive-credentials`オプションまたは環境変数`GOOGLE_DRIVE_CREDENTIALS`を設定してください。

### エラー: `アップロードに失敗しました`

Azure Blob Storageへのアップロードに失敗しています。以下を確認してください：

- Azure Storageの接続文字列が正しいか
- コンテナが存在するか
- ネットワーク接続が正常か

## パフォーマンス

### 処理速度の目安

- **ローカル**: 約0.5秒/ファイル
- **S3**: 約1-2秒/ファイル（ネットワーク速度に依存）
- **GCS**: 約1-2秒/ファイル（ネットワーク速度に依存）
- **Google Drive**: 約2-3秒/ファイル（Drive API制限に依存）

### 推奨設定

- **小規模（~100件）**: デフォルト設定で問題なし
- **中規模（100~1,000件）**: バッチ処理を検討
- **大規模（1,000件~）**: 複数回に分けて実行、または並列化を検討

## Docker環境での実行

Docker環境で実行する場合：

```bash
cd mcp-server/scripts/data

# ローカルから
make upload-docker-local SOURCE=/app/xml_files

# S3から
make upload-docker-s3 SOURCE=s3://bucket/path

# GCSから
make upload-docker-gcs SOURCE=gs://bucket/path
```

## 関連ドキュメント

- [特許インデックス作成スクリプト](./patent_index_creation.md)
- [特許データ投入スクリプト](./patent_ingestion.md)
- [Azure Blob Storageドキュメント](https://docs.microsoft.com/azure/storage/blobs/)
