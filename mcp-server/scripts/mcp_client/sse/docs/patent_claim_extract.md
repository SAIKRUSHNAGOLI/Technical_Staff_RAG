# 特許請求項抽出ツール テストスクリプト（SSE版）

`patent_claim_extract` MCPツールの動作確認を行うためのテストスクリプト（SSE版）です。

## 概要

このスクリプトは以下の処理を行います：

1. MCPサーバーにSSE接続
2. セッションIDを取得
3. `patent_claim_extract` ツールが登録されているか確認
4. PDFファイルをBase64エンコードして送信
5. Azure OpenAI GPT-4oによる特許請求項抽出を実行
6. 抽出された請求項表をSSEストリーム経由で受信・表示

## SSE版の特徴

- **リアルタイムストリーミング**: 結果がSSE（Server-Sent Events）経由でリアルタイムに配信されます
- **セッション管理**: セッションIDを取得してステートフルな通信を行います
- **長時間接続対応**: PDF解析のような時間がかかる処理に最適化されています

## 前提条件

- MCPサーバーが起動していること（デフォルト: `http://localhost:8020`）
- Azure OpenAI APIキーが設定されていること

## 使用方法

### Makefileターゲットを使う（推奨）

```bash
# scripts/mcp_client/sse ディレクトリから実行
cd mcp-server/scripts/mcp_client/sse
make tool-patent-claim-extract

# クイック実行（ツール一覧チェックスキップ）
make tool-patent-claim-extract-quick
```

### 基本的な使い方（サンプルPDFで実行）

```bash
# Dockerコンテナ内で実行
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_extract.py test

# または、ホストから実行
python scripts/mcp_client/sse/test_patent_claim_extract.py test
```

### カスタムPDFファイルを指定

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_extract.py test \
  --pdf-path "/path/to/patent.pdf"
```

### 温度パラメータを変更

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_extract.py test \
  --temperature 0.5
```

### リモートサーバーに接続

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_extract.py test \
  --url "https://your-server.example.com"
```

### ツール一覧チェックをスキップ

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_extract.py test \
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
🚀 特許請求項抽出ツールのテスト開始（SSE版）

📋 SSE接続を開始中...
SSE接続中... ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100%
✅ セッションID取得完了

📋 MCPサーバーを初期化中...

📋 initialized通知を送信中...

📋 ツール一覧を取得中...
   ℹ️  SSEではツール一覧がSSE経由で配信されます

📄 サンプルPDFを生成中...
✅ サンプルPDF生成完了 (2458 bytes)
📦 Base64エンコード完了 (3278 chars)

📋 特許請求項抽出ツールを実行中...
   ⏳ Azure OpenAI APIを呼び出し中... (時間がかかります)
   ℹ️  SSEでは結果がSSE経由で配信されます

⏳ 結果を待機中...
   ℹ️  結果はSSEストリームで配信されます（上記のログを確認してください）

✅ テスト完了（結果は上記のSSEログで確認してください）

💡 ヒント: SSEログに含まれるJSON形式の請求項データを確認できます

🏁 テスト完了
```

### SSE版の出力の特徴

- **リアルタイムログ**: SSE接続のイベントがリアルタイムでコンソールに表示されます
- **セッション管理**: セッションIDが取得され、通信全体で使用されます
- **ストリーム配信**: 結果がSSEストリーム経由で順次配信されます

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

### SSE接続が確立できない

```
❌ セッションIDの取得に失敗
```

**対処法:**
- MCPサーバーが起動しているか確認: `docker compose ps`
- URLが正しいか確認: デフォルトは `http://localhost:8020`
- サーバーのSSEエンドポイント（`/mcp`）が有効か確認

### セッションIDが取得できない

```
❌ セッションIDが取得されていません
```

**対処法:**
- SSE接続のタイムアウト時間を延長（デフォルト: 30秒）
- ネットワーク接続を確認
- サーバーログを確認: `docker compose logs app`

### ツールが見つからない

```
ℹ️  SSEではツール一覧がSSE経由で配信されます
```

**対処法:**
- サーバーが最新のコードでビルドされているか確認
- サーバーを再起動: `docker compose restart app`
- `--skip-tool-check` オプションでスキップも可能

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
❌ エラー: ...
```

**対処法:**
- Azure OpenAI APIキーが正しく設定されているか確認
- `.env` ファイルの設定を確認
- APIクォータが残っているか確認
- サーバーログで詳細なエラーを確認: `docker compose logs app`

### タイムアウトエラー

PDF解析は時間がかかる処理のため、デフォルトでタイムアウトを5分（300秒）に設定しています。

**対処法:**
- ネットワーク接続が安定しているか確認
- PDFファイルサイズを確認（最大10MB）
- サーバーのリソース（CPU、メモリ）が十分か確認

## HTTP版との違い

| 特徴 | SSE版 | HTTP版 |
|------|-------|--------|
| **接続方式** | Server-Sent Events（ストリーム） | リクエスト/レスポンス |
| **通信パターン** | 長時間接続、双方向通信 | 単発リクエスト |
| **セッション管理** | セッションIDで管理 | ステートレス |
| **結果の受信** | SSEストリーム経由で順次配信 | 一括でレスポンス |
| **適用シーン** | リアルタイム処理、長時間処理 | 短時間処理、シンプルな処理 |

## その他のコマンド

### バージョン情報を表示

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_extract.py version
```

### ヘルプを表示

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_extract.py --help
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_extract.py test --help
```
