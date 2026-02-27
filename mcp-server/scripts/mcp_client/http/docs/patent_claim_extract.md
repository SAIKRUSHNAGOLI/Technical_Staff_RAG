# 特許請求項抽出ツール テストスクリプト

`patent_claim_extract` MCPツールの動作確認を行うためのテストスクリプトです。

## 概要

このスクリプトは以下の処理を行います：

1. MCPサーバーに接続
2. `patent_claim_extract` ツールが登録されているか確認
3. PDFファイルをBase64エンコードして送信
4. Azure OpenAI GPT-4oによる特許請求項抽出を実行
5. 抽出された請求項表をJSON形式で表示

## 前提条件

- MCPサーバーが起動していること（デフォルト: `http://localhost:8020`）
- Azure OpenAI APIキーが設定されていること

## 使用方法

### Makefileターゲットを使う（推奨）

```bash
# scripts/mcp_client/http ディレクトリから実行
cd mcp-server/scripts/mcp_client/http
make tool-patent-claim-extract

# クイック実行（ツール一覧チェックスキップ）
make tool-patent-claim-extract-quick
```

### 基本的な使い方（サンプルPDFで実行）

```bash
# Dockerコンテナ内で実行
docker compose exec test-client python scripts/mcp_client/http/test_patent_claim_extract.py test

# または、ホストから実行
python scripts/mcp_client/http/test_patent_claim_extract.py test
```

### カスタムPDFファイルを指定

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_claim_extract.py test \
  --pdf-path "/path/to/patent.pdf"
```

### 温度パラメータを変更

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_claim_extract.py test \
  --temperature 0.5
```

### リモートサーバーに接続

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_claim_extract.py test \
  --url "https://your-server.example.com"
```

### ツール一覧チェックをスキップ

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_claim_extract.py test \
  --skip-tool-check
```

## コマンドオプション

| オプション | 短縮形 | デフォルト値 | 説明 |
|-----------|--------|-------------|------|
| `--url` | `-u` | `http://localhost:8020` | MCPサーバーのURL |
| `--pdf-path` | `-p` | サンプルPDF生成 | PDFファイルのパス |
| `--temperature` | `-t` | `0.1` | 温度パラメータ (0.0-2.0) |
| `--skip-tool-check` | なし | `False` | ツール一覧チェックをスキップ |

## 出力例

```
🚀 特許請求項抽出ツールのテスト開始

📋 MCPサーバーを初期化中...

📋 initialized通知を送信中...

📋 ツール一覧を取得中...
✅ patent_claim_extract ツールが登録されています
   説明: PDFファイルから特許のクレーム（請求項）を抽出します。

📄 サンプルPDFを生成中...
✅ サンプルPDF生成完了 (2458 bytes)
📦 Base64エンコード完了 (3278 chars)

📋 特許請求項抽出ツールを実行中...
   ⏳ Azure OpenAI APIを呼び出し中... (時間がかかります)

✅ ツール実行成功!

📊 抽出された請求項表:
{
  "claims": [
    {
      "claim_number": "1",
      "claim_items": [
        {
          "item_number": "A",
          "description": "充電可能なバッテリー",
          "reference_numbers": []
        },
        {
          "item_number": "B",
          "description": "前記バッテリーに接続された充電回路",
          "reference_numbers": ["10"]
        },
        {
          "item_number": "C",
          "description": "前記充電回路の動作を制御する制御部",
          "reference_numbers": ["20"]
        }
      ]
    }
  ]
}

📈 統計: 3 件の請求項, 8 件の構成要素を抽出

🏁 テスト完了
```

## サンプルPDF生成機能

PDFファイルパスを指定しない場合、スクリプトは自動的にサンプルPDFを生成します。

### 生成されるサンプル内容

```
【請求項1】
充電可能なバッテリーと、
前記バッテリーに接続された充電回路[10]と、
前記充電回路の動作を制御する制御部[20]と、
を備える充電装置。

【請求項2】
請求項1に記載の充電装置であって、
前記制御部[20]は、温度センサー[30]からの信号に基づいて
充電電流を調整する、充電装置。

【請求項3】
請求項1または2に記載の充電装置であって、
前記バッテリーの残量を表示する表示部[40]を更に備える、
充電装置。
```

## トラブルシューティング

### MCPサーバーに接続できない

```
❌ 初期化に失敗
```

**対処法:**
- MCPサーバーが起動しているか確認: `docker compose ps`
- URLが正しいか確認: デフォルトは `http://localhost:8020`

### ツールが見つからない

```
❌ patent_claim_extract ツールが見つかりません
```

**対処法:**
- サーバーが最新のコードでビルドされているか確認
- サーバーを再起動: `docker compose restart app`

### PDFファイルが読み込めない

```
❌ エラー: [Errno 2] No such file or directory
```

**対処法:**
- PDFファイルのパスが正しいか確認
- ファイルが存在するか確認
- 絶対パスを使用してみる

### Azure OpenAI APIエラー

```
❌ ツール実行に失敗しました
```

**対処法:**
- Azure OpenAI APIキーが正しく設定されているか確認
- `.env` ファイルの設定を確認
- APIクォータが残っているか確認

### PDFが大きすぎる

PDFファイルは最大10MBまでサポートされています。

**対処法:**
- PDFファイルのサイズを確認
- 必要なページのみを抽出
- PDFを圧縮

## その他のコマンド

### ヘルプを表示

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_claim_extract.py --help
docker compose exec test-client python scripts/mcp_client/http/test_patent_claim_extract.py test --help
```
