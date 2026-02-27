# 特許データインポート

特許データ（XML/PDF）のインポート処理を統合管理するディレクトリです。

## ディレクトリ構成

```
patent_import/
├── Makefile           # 統合Makefile
├── README.md          # このファイル
├── xml/
│   └── Makefile      # XMLインポート専用
└── pdf/
    └── Makefile      # PDFインポート専用
```

## クイックスタート

### XMLインポート（推奨）

```bash
# 差分XMLインポート（定期実行向け）
cd /path/to/mcp-server/scripts/patent_import
make xml-import-incremental

# または
cd xml/
make import-incremental
```

### PDFインポート

```bash
# ローカルPDFをインポート
cd /path/to/mcp-server/scripts/patent_import
make pdf-local-import pdf_path='/path/to/patent.pdf'

# または
cd pdf/
make local-import pdf_path='/path/to/patent.pdf'
```

## 使い方

### 統合Makefile（推奨）

統合Makefileからすべてのコマンドにアクセスできます：

```bash
cd /path/to/mcp-server/scripts/patent_import

# ヘルプを表示
make help

# XML関連コマンド
make xml-help                    # XMLインポートのヘルプ
make xml-explore                 # Blob Storage探索
make xml-import-incremental      # 差分インポート
make xml-import-batch prefix='v1/xmls/'  # 一括インポート

# PDF関連コマンド
make pdf-help                    # PDFインポートのヘルプ
make pdf-local-import pdf_path='...'     # ローカルPDF
make pdf-gcs-import-single bucket='...' blob='...'  # GCS単一ファイル
```

### 個別Makefile

より詳細な制御が必要な場合は、個別のMakefileを直接使用：

```bash
# XML専用Makefile
cd xml/
make help
make explore
make import-single blob='v1/xmls/0007748603.xml'

# PDF専用Makefile
cd pdf/
make help
make local-import pdf_path='/path/to/patent.pdf'
make gcs-import-batch bucket='your-bucket' prefix='patents/'
```

## よく使うコマンド

### XMLインポート

| コマンド | 説明 | 用途 |
|---------|------|------|
| `make xml-explore` | Blob Storageを探索 | XMLファイルの確認 |
| `make xml-import-incremental` | 差分インポート | 定期実行（cron） |
| `make xml-import-batch prefix='...'` | 一括インポート | 初回データ投入 |
| `make xml-import-recheck` | 全件再チェック | データ整合性確認 |
| `make xml-import-force` | 強制再インポート | データ修正後 |

### PDFインポート

| コマンド | 説明 | 用途 |
|---------|------|------|
| `make pdf-local-import pdf_path='...'` | ローカルPDF | 開発・テスト |
| `make pdf-gcs-import-single bucket='...' blob='...'` | GCS単一ファイル | 個別ファイル処理 |
| `make pdf-gcs-import-batch bucket='...' prefix='...'` | GCS一括 | 本番データ投入 |

## パラメータ

### 共通パラメータ

- `overwrite`: 既存データを上書き（デフォルト: `false`）
  ```bash
  make xml-import-batch prefix='v1/xmls/' overwrite=true
  ```

### XML固有

- `prefix`: Blob Storageのプレフィックス（デフォルト: `v1/xmls/`）
- `blob`: Blob Storage内のXMLファイルパス

### PDF固有

- `pdf_path`: ローカルPDFファイルパス
- `bucket`: GCSバケット名
- `blob`: GCS内のファイルパス
- `prefix`: GCS内のプレフィックス
- `mode`: 抽出モード（`text` or `vision`、デフォルト: `text`）
- `temperature`: 温度パラメータ（デフォルト: `0.0`）
- `credentials`: GCP認証情報パス

## データフロー

```
Azure Blob Storage (v1/xmls/)        GCS / ローカル (PDFs)
         ↓                                    ↓
   XML Parser                           PDF Extractor
  (JplatpatXmlParser)                  (OCR/Vision API)
         ↓                                    ↓
    ┌────────────────────────────────────────┐
    │     PostgreSQL (patents DB)            │
    └────────────────────────────────────────┘
                     ↓
         Azure AI Search (Vector Index)
                     ↓
        MCP Tools (検索・クリアランス)
```

## トラブルシューティング

### エラー: `エラー: blob を指定してください`

パラメータが不足しています：

```bash
# ❌ 間違い
make xml-import-single

# ✅ 正しい
make xml-import-single blob='v1/xmls/0007748603.xml'
```

### エラー: `docker exec ... command not found`

Docker Composeサービスが起動していません：

```bash
cd /path/to/mcp-server
docker compose ps
docker compose --profile test up -d test-client
```

### コマンドが見つからない

統合Makefileを使用していますか？：

```bash
# ✅ 正しい（統合Makefile）
cd patent_import/
make xml-import-incremental

# または（個別Makefile）
cd patent_import/xml/
make import-incremental
```

## 関連ドキュメント

- [特許XMLインポートスクリプト](../mcp_client/http/docs/patent_xml_import.md)
- [特許PDFインポートスクリプト](../mcp_client/http/docs/patent_pdf_import.md)
- [差分投入機能 設計書](../mcp_client/http/docs/incremental_ingest_design.md)
