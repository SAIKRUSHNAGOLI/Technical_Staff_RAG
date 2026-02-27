# 特許請求項作成ツール テストスクリプト（SSE版）

`patent_claim_create` MCPツールの動作確認を行うためのテストスクリプト（SSE版）です。

## 概要

このスクリプトは以下の処理を行います：

1. MCPサーバーにSSE接続
2. セッションIDを取得
3. `patent_claim_create` ツールが登録されているか確認
4. 参考特許番号と新規発明の説明を送信
5. Azure OpenAI GPT-4oによる特許請求項作成を実行
6. 作成された請求項表をSSEストリーム経由で受信・表示

## SSE版の特徴

- **リアルタイムストリーミング**: 結果がSSE（Server-Sent Events）経由でリアルタイムに配信されます
- **セッション管理**: セッションIDを取得してステートフルな通信を行います
- **長時間接続対応**: 請求項作成のような時間がかかる処理に最適化されています（通常30秒～2分）

## 前提条件

- MCPサーバーが起動していること（デフォルト: `http://localhost:8020`）
- Azure OpenAI APIキーが設定されていること

## 使用方法

### Makefileターゲットを使う（推奨）

```bash
# scripts/mcp_client/sse ディレクトリから実行
cd mcp-server/scripts/mcp_client/sse
make tool-patent-claim-create
```

**注**: Makefileターゲットはサンプルデータを使用します。カスタムデータを使う場合は直接スクリプトを実行してください。

### 基本的な使い方

```bash
# Dockerコンテナ内で実行
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_create.py test \
  --patent-number JP2021-123456 \
  --patent-number JP2020-987654 \
  --description "本発明は、エネルギー効率を向上させる新しい太陽光発電システムに関する。" \
  --title "高効率太陽光発電システム"
```

### 参考特許番号を複数指定

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_create.py test \
  -p JP2021-123456 \
  -p JP2020-987654 \
  -p US10123456 \
  -d "本発明は、AIを活用した特許分析システムに関する。" \
  -t "AI特許分析システム"
```

### 発明の名称なしで実行

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_create.py test \
  -p JP2021-123456 \
  -d "本発明は、機械学習を用いた画像認識システムに関する。画像データから特徴を抽出し、高精度な分類を行う。"
```

### 温度パラメータを変更

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_create.py test \
  -p JP2021-123456 \
  -d "本発明は..." \
  --temperature 0.5
```

### リモートサーバーに接続

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_create.py test \
  --url "https://your-server.example.com" \
  -p JP2021-123456 \
  -d "本発明は..."
```

### ツール一覧チェックをスキップ

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_create.py test \
  -p JP2021-123456 \
  -d "本発明は..." \
  --skip-tool-check
```

## コマンドオプション

| オプション | 短縮形 | デフォルト値 | 説明 |
|-----------|--------|-------------|------|
| `--url` | `-u` | `http://localhost:8020` | MCPサーバーのURL |
| `--patent-number` | `-p` | **必須** | 参考特許番号（複数指定可能） |
| `--description` | `-d` | **必須** | 新規発明の詳細説明 |
| `--title` | `-t` | `None` | 発明の名称（オプション） |
| `--temperature` | なし | `0.1` | 温度パラメータ (0.0-2.0) |
| `--skip-tool-check` | なし | `False` | ツール一覧チェックをスキップ |

## 出力例

```
🚀 特許請求項作成ツールのテスト開始（SSE版）

📋 SSE接続を開始中...
SSE接続中... ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100%
✅ セッションID取得完了

📋 MCPサーバーを初期化中...

📋 initialized通知を送信中...

📋 ツール一覧を取得中...
   ℹ️  SSEではツール一覧がSSE経由で配信されます

📦 リクエストパラメータ:
   特許番号: JP2021-123456, JP2020-987654
   発明の説明: 本発明は、エネルギー効率を向上させる新しい太陽光発電システムに関する。...
   発明の名称: 高効率太陽光発電システム
   温度: 0.1

📋 特許請求項作成ツールを実行中...
   ⏳ 特許情報を取得してAzure OpenAI APIを呼び出し中...
   ⏳ (時間がかかります - 通常30秒～2分程度)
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
- **長時間処理対応**: 特許請求項作成は複雑な処理のため、タイムアウトが10分に設定されています

## 使用シナリオ

### シナリオ1: 類似特許を参考に新規請求項を作成

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_create.py test \
  -p JP2021-123456 \
  -p JP2020-987654 \
  -d "本発明は、既存の太陽光発電システムに蓄電機能を統合し、エネルギー利用効率を最大化する統合型太陽光発電蓄電システムに関する。特に、AI制御による最適な充放電管理を実現する。" \
  -t "AI制御統合型太陽光発電蓄電システム"
```

### シナリオ2: 技術分野を変えて応用

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_create.py test \
  -p US10123456 \
  -d "本発明は、医療分野における画像診断支援システムに関し、深層学習を用いて病変部位を高精度に検出し、医師の診断を支援する。" \
  -t "AI医療画像診断支援システム"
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

### 必須パラメータが不足

```
Error: Missing option '--patent-number' / '-p'.
Error: Missing option '--description' / '-d'.
```

**対処法:**
- 参考特許番号（`-p`）と発明の説明（`-d`）は必須です
- 少なくとも1つの参考特許番号を指定してください
- 発明の説明は10文字以上必要です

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

特許請求項作成は複雑な処理のため、デフォルトでタイムアウトを10分（600秒）に設定しています。

**対処法:**
- ネットワーク接続が安定しているか確認
- サーバーのリソース（CPU、メモリ）が十分か確認
- 参考特許の数を減らしてみる（1-3件程度が推奨）

## 発明の説明の書き方のヒント

### 良い例

```
本発明は、機械学習を用いた画像認識システムに関する。
具体的には、畳み込みニューラルネットワークを用いて画像データから特徴を抽出し、
複数のカテゴリに高精度に分類する。従来技術と比較して、
計算コストを50%削減しながら認識精度を10%向上させる。
```

### 改善が必要な例

```
AIを使った画像認識
```

**改善点:**
- 技術の詳細を具体的に記述
- 従来技術との差異を明確に
- 効果や特徴を具体的な数値で示す

## HTTP版との違い

| 特徴 | SSE版 | HTTP版 |
|------|-------|--------|
| **接続方式** | Server-Sent Events（ストリーム） | リクエスト/レスポンス |
| **通信パターン** | 長時間接続、双方向通信 | 単発リクエスト |
| **セッション管理** | セッションIDで管理 | ステートレス |
| **結果の受信** | SSEストリーム経由で順次配信 | 一括でレスポンス |
| **適用シーン** | リアルタイム処理、長時間処理 | 短時間処理、シンプルな処理 |
| **タイムアウト** | 10分（600秒） | 5分（300秒） |

## その他のコマンド

### バージョン情報を表示

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_create.py version
```

### ヘルプを表示

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_create.py --help
docker compose exec test-client python scripts/mcp_client/sse/test_patent_claim_create.py test --help
```

