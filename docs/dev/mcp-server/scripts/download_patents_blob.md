# 特許 XML ファイルダウンロードスクリプト

## 概要

Azure Blob Storage から特許 XML ファイルをダウンロードするスクリプトです。

## Blob Storage に Upload したデータを Download する方法

`mcp-server/scripts/data/download/download_patents_blob.py` を使用して、Azure Blob Storage からデータをダウンロードできます。

**基本的な使い方**:

```bash
cd mcp-server

# デフォルト設定でダウンロード
# - ダウンロード先: /Users/sudamasahiro/Desktop/azure-blob-data/
# - プレフィックス: v2/xmls
# - 既存ファイルはスキップ
uv run python scripts/data/download/download_patents_blob.py


# カスタム設定でダウンロード
uv run python scripts/data/download/download_patents_blob.py \
  --output-dir /custom/path \
  --prefix v2/xmls/specific-folder \
  --max-concurrent 10
```

**カスタム設定でダウンロード**:

```bash
# ダウンロード先とプレフィックスを指定
uv run python scripts/data/download/download_patents_blob.py \
  --output-dir /custom/path \
  --prefix v2/xmls/specific-folder \
  --max-concurrent 10

# 既存ファイルを上書き
uv run python scripts/data/download/download_patents_blob.py --overwrite

# テストモード（最大10ファイル）
uv run python scripts/data/download/download_patents_blob.py --max-files 10
```

**オプション**:

- `--output-dir`: ダウンロード先ディレクトリ（デフォルト: `/Users/sudamasahiro/Desktop/azure-blob-data/`）
- `--container`: Blob Storage コンテナ名（デフォルト: `dataset`）
- `--prefix`: ダウンロード対象の Blob プレフィックス（デフォルト: `v2/xmls`）
- `--overwrite`: 既存ファイルを上書き（デフォルト: `False` = スキップ）
- `--max-concurrent`: 最大同時ダウンロード数（デフォルト: `5`）
- `--max-files`: 処理する最大ファイル数（テスト用、デフォルト: `None` = 全件）

**機能**:

- セミパラレルダウンロード（同時実行数制限）
- 既存ファイルの自動スキップ
- ネットワークエラー時の自動リトライ（最大 3 回、指数バックオフ）
- ディレクトリ構造の保持
- 詳細なログ出力と統計情報
