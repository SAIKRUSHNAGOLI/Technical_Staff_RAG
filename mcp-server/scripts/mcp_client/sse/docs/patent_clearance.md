# 特許クリアランス分析ツール テストスクリプト（SSE 版）

`patent_clearance` MCP ツールの動作確認を行うためのテストスクリプト（SSE 版）です。

## 概要

このスクリプトは以下の処理を行います：

1. MCP サーバーに SSE 接続
2. セッション ID を取得
3. `patent_clearance` ツールが登録されているか確認
4. 発明製品の請求項と対象特許番号リストを送信
5. Azure OpenAI GPT-4o による一致可能性分析を実行
6. 返却された CSV（Base64 エンコード）を SSE ストリーム経由で受信・デコードして表形式で表示

## SSE 版の特徴

- **リアルタイムストリーミング**: 結果が SSE（Server-Sent Events）経由でリアルタイムに配信されます
- **セッション管理**: セッション ID を取得してステートフルな通信を行います
- **長時間接続対応**: クリアランス分析のような時間がかかる処理に最適化されています

## 前提条件

- MCP サーバーが起動していること（デフォルト: `http://localhost:8020`）
- Azure OpenAI API キーが設定されていること

## 使用方法

### Makefile ターゲットを使う（推奨）

```bash
# scripts/mcp_client/sse ディレクトリから実行
cd mcp-server/scripts/mcp_client/sse
make tool-patent-clearance

# クイック実行（ツール一覧チェックスキップ）
make tool-patent-clearance-quick
```

### 基本的な使い方（サンプルデータで実行）

```bash
# Dockerコンテナ内で実行
docker compose exec test-client python scripts/mcp_client/sse/test_patent_clearance.py test

# または、ホストから実行
python scripts/mcp_client/sse/test_patent_clearance.py test
```

### カスタム特許番号を指定

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_clearance.py test \
  --patents "JP2021-123456,JP2020-987654,JP2019-555555"
```

### カスタム請求項を指定

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_clearance.py test \
  --claims "【請求項1】太陽光を受光する受光部と、前記受光部で発生した電気エネルギーを蓄積する蓄電部と..."
```

### 温度パラメータを変更

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_clearance.py test \
  --temperature 0.5
```

### リモートサーバーに接続

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_clearance.py test \
  --url "https://your-server.example.com"
```

### ツール一覧チェックをスキップ

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_clearance.py test \
  --skip-tool-check
```

## コマンドオプション

| オプション          | 短縮形 | デフォルト値            | 説明                         |
| ------------------- | ------ | ----------------------- | ---------------------------- |
| `--url`             | `-u`   | `http://localhost:8020` | MCP サーバーの URL           |
| `--claims`          | `-c`   | サンプル請求項          | 発明製品の請求項テキスト     |
| `--patents`         | `-p`   | サンプル特許番号        | 対象特許番号（カンマ区切り） |
| `--temperature`     | `-t`   | `0.1`                   | 温度パラメータ (0.0-2.0)     |
| `--skip-tool-check` | なし   | `False`                 | ツール一覧チェックをスキップ |

## 出力例

```
🚀 特許クリアランス分析ツールのテスト開始（SSE版）

📋 SSE接続を開始中...
SSE接続中... ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100%
✅ セッションID取得完了

📋 MCPサーバーを初期化中...

📋 initialized通知を送信中...

📋 ツール一覧を取得中...
   ℹ️  SSEではツール一覧がSSE経由で配信されます

📝 入力データ:
   発明請求項: 234 文字
   対象特許数: 3 件
   特許番号: JP2021-123456, JP2020-987654, JP2019-555555

📋 特許クリアランス分析ツールを実行中...
   ⏳ Azure OpenAI APIを呼び出し中... (時間がかかります)
   ℹ️  SSEでは結果がSSE経由で配信されます

⏳ 結果を待機中...
   ℹ️  結果はSSEストリームで配信されます（上記のログを確認してください）

📊 分析結果サマリー:
   分析特許数: 3 件
   高一致性特許: 1 件 (スコア70以上)

┏━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 特許番号      ┃ 特許名                   ┃ 一致可能性┃ 要約                            ┃ Google Patents URL                          ┃
┡━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ JP2021-123456 │ 高効率エネルギー変換装置 │         85 │ 構成要素が完全に一致し、権利... │ https://patents.google.com/patent/JP2021123456│
│ JP2020-987654 │ データ処理システム       │          0 │ 技術分野が異なり、一致可能性は...│ https://patents.google.com/patent/JP2020987654│
│ JP2019-555555 │ 医療用センサー装置       │          0 │ 構成要素が一致せず、技術的特徴...│ https://patents.google.com/patent/JP2019555555│
└───────────────┴──────────────────────────┴───────────┴─────────────────────────────────┴───────────────────────────────────────────────┘

✅ テスト完了（結果は上記のSSEログで確認してください）

🏁 テスト完了
```

### SSE 版の出力の特徴

- **リアルタイムログ**: SSE 接続のイベントがリアルタイムでコンソールに表示されます
- **セッション管理**: セッション ID が取得され、通信全体で使用されます
- **ストリーム配信**: 結果が SSE ストリーム経由で順次配信されます

## サンプルデータ

### デフォルトの発明請求項

```
【請求項1】
太陽光を受光する受光部と、
前記受光部で発生した電気エネルギーを蓄積する蓄電部と、
前記蓄電部から電力を出力する出力部と、
を備えることを特徴とするエネルギー変換装置。

【請求項2】
請求項1に記載のエネルギー変換装置において、
前記受光部は、多層構造の太陽電池セルを含むことを特徴とするエネルギー変換装置。

【請求項3】
請求項1または2に記載のエネルギー変換装置において、
前記蓄電部は、リチウムイオン電池を含むことを特徴とするエネルギー変換装置。
```

### デフォルトの対象特許番号

- `JP2021-123456` - 高効率エネルギー変換装置（モックデータ）
- `JP2020-987654` - データ処理システム（モックデータ）
- `JP2019-555555` - 医療用センサー装置（モックデータ）

## トラブルシューティング

### SSE 接続が確立できない

```
❌ セッションIDの取得に失敗
```

**対処法:**

- MCP サーバーが起動しているか確認: `docker compose ps`
- URL が正しいか確認: デフォルトは `http://localhost:8020`
- サーバーの SSE エンドポイント（`/mcp`）が有効か確認

### セッション ID が取得できない

```
❌ セッションIDが取得されていません
```

**対処法:**

- SSE 接続のタイムアウト時間を延長（デフォルト: 30 秒）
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

### Azure OpenAI API エラー

```
❌ エラー: ...
```

**対処法:**

- Azure OpenAI API キーが正しく設定されているか確認
- `.env` ファイルの設定を確認
- API クォータが残っているか確認
- サーバーログで詳細なエラーを確認: `docker compose logs app`

### タイムアウトエラー

クリアランス分析は時間がかかる処理のため、デフォルトでタイムアウトを 10 分（600 秒）に設定しています。

**対処法:**

- ネットワーク接続が安定しているか確認
- 対象特許数を減らして再試行
- サーバーのリソース（CPU、メモリ）が十分か確認

## HTTP 版との違い

| 特徴               | SSE 版                           | HTTP 版                    |
| ------------------ | -------------------------------- | -------------------------- |
| **接続方式**       | Server-Sent Events（ストリーム） | リクエスト/レスポンス      |
| **通信パターン**   | 長時間接続、双方向通信           | 単発リクエスト             |
| **セッション管理** | セッション ID で管理             | ステートレス               |
| **結果の受信**     | SSE ストリーム経由で順次配信     | 一括でレスポンス           |
| **適用シーン**     | リアルタイム処理、長時間処理     | 短時間処理、シンプルな処理 |

## その他のコマンド

### バージョン情報を表示

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_clearance.py version
```

### ヘルプを表示

```bash
docker compose exec test-client python scripts/mcp_client/sse/test_patent_clearance.py --help
docker compose exec test-client python scripts/mcp_client/sse/test_patent_clearance.py test --help
```
