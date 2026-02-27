# 特許クリアランス分析ツール テストスクリプト

`patent_clearance` MCP ツールの動作確認を行うためのテストスクリプトです。

## 概要

このスクリプトは以下の処理を行います：

1. MCP サーバーに接続
2. `patent_clearance` ツールが登録されているか確認
3. 発明製品の請求項と対象特許番号リストを送信
4. Azure OpenAI GPT-4o による一致可能性分析を実行
5. 返却された CSV（Base64 エンコード）をデコードして表形式で表示

## 前提条件

- MCP サーバーが起動していること（デフォルト: `http://localhost:8020`）
- Azure OpenAI API キーが設定されていること

## 使用方法

### Makefile ターゲットを使う（推奨）

```bash
# scripts/mcp_client/http ディレクトリから実行
cd mcp-server/scripts/mcp_client/http
make tool-patent-clearance

# クイック実行（ツール一覧チェックスキップ）
make tool-patent-clearance-quick
```

### 基本的な使い方（サンプルデータで実行）

```bash
# Dockerコンテナ内で実行
docker compose exec test-client python scripts/mcp_client/http/test_patent_clearance.py test

# または、ホストから実行
python scripts/mcp_client/http/test_patent_clearance.py test
```

### カスタム特許番号を指定

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_clearance.py test \
  --patents "JP2021-123456,JP2020-987654,JP2019-555555"
```

### カスタム請求項を指定

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_clearance.py test \
  --claims "【請求項1】太陽光を受光する受光部と、前記受光部で発生した電気エネルギーを蓄積する蓄電部と..."
```

### 温度パラメータを変更

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_clearance.py test \
  --temperature 0.5
```

### リモートサーバーに接続

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_clearance.py test \
  --url "https://your-server.example.com"
```

### ツール一覧チェックをスキップ

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_clearance.py test \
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
🚀 特許クリアランス分析ツールのテスト開始

📋 MCPサーバーを初期化中...

📋 initialized通知を送信中...

📋 ツール一覧を取得中...
✅ patent_clearance ツールが登録されています
   説明: 発明製品の請求項と比較対象特許を比較し、一致可能性を分析します。対比表をCSV形式（Base64エンコード）で返却します。

📝 入力データ:
   発明請求項: 234 文字
   対象特許数: 3 件
   特許番号: JP2021-123456, JP2020-987654, JP2019-555555

📋 特許クリアランス分析ツールを実行中...
   ⏳ Azure OpenAI APIを呼び出し中... (時間がかかります)

✅ ツール実行成功!

📊 分析結果サマリー:
   分析特許数: 3 件
   高一致性特許: 1 件 (スコア70以上)

┏━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ 特許番号      ┃ 特許名              ┃ 一致可能性┃ 要約                            ┃ Google Patents URL                          ┃
┡━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ JP2021-123456 │ 高効率エネルギー変換│         85 │ 請求項の構成要素が高度に一致... │ https://patents.google.com/patent/JP2021123456│
│ JP2020-987654 │ データ処理システム  │         42 │ 部分的な類似性が見られるが...   │ https://patents.google.com/patent/JP2020987654│
│ JP2019-555555 │ 医療用センサー装置  │         28 │ 技術分野が異なり一致可能性は... │ https://patents.google.com/patent/JP2019555555│
└───────────────┴─────────────────────┴───────────┴─────────────────────────────────┴───────────────────────────────────────────────┘

🏁 テスト完了
```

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

### MCP サーバーに接続できない

```
❌ 初期化に失敗
```

**対処法:**

- MCP サーバーが起動しているか確認: `docker compose ps`
- URL が正しいか確認: デフォルトは `http://localhost:8020`

### ツールが見つからない

```
❌ patent_clearance ツールが見つかりません
```

**対処法:**

- サーバーが最新のコードでビルドされているか確認
- サーバーを再起動: `docker compose restart app`

### Azure OpenAI API エラー

```
❌ ツール実行に失敗しました
```

**対処法:**

- Azure OpenAI API キーが正しく設定されているか確認
- `.env` ファイルの設定を確認
- API クォータが残っているか確認

## その他のコマンド

### ヘルプを表示

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_clearance.py --help
docker compose exec test-client python scripts/mcp_client/http/test_patent_clearance.py test --help
```
