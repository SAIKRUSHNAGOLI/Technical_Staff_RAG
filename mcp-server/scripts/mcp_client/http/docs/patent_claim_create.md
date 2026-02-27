# 特許請求項作成ツール テストスクリプト

`patent_claim_create` MCPツールの動作確認を行うためのテストスクリプトです。

## 概要

このスクリプトは以下の処理を行います：

1. MCPサーバーに接続
2. `patent_claim_create` ツールが登録されているか確認
3. 参考特許番号と新規発明の説明を送信
4. Azure OpenAI GPT-4oによる特許請求項作成を実行
5. 作成された請求項表をJSON形式で表示

## 前提条件

- MCPサーバーが起動していること（デフォルト: `http://localhost:8020`）
- Azure OpenAI APIキーが設定されていること

## 使用方法

### Makefileターゲットを使う（推奨）

```bash
# scripts/mcp_client/http ディレクトリから実行
cd mcp-server/scripts/mcp_client/http
make tool-patent-claim-create
```

**注**: Makefileターゲットはサンプルデータを使用します。カスタムデータを使う場合は直接スクリプトを実行してください。

### 基本的な使い方

```bash
# Dockerコンテナ内で実行
docker compose exec test-client python scripts/mcp_client/http/test_patent_claim_create.py test \
  --patent-number JP2021-123456 \
  --patent-number JP2020-987654 \
  --description "本発明は、エネルギー効率を向上させる新しい太陽光発電システムに関する。" \
  --title "高効率太陽光発電システム"
```

### 参考特許番号を複数指定

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_claim_create.py test \
  -p JP2021-123456 \
  -p JP2020-987654 \
  -p US10123456 \
  -d "本発明は、AIを活用した特許分析システムに関する。" \
  -t "AI特許分析システム"
```

### 発明の名称なしで実行

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_claim_create.py test \
  -p JP2021-123456 \
  -d "本発明は、機械学習を用いた画像認識システムに関する。画像データから特徴を抽出し、高精度な分類を行う。"
```

### 温度パラメータを変更

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_claim_create.py test \
  -p JP2021-123456 \
  -d "本発明は..." \
  --temperature 0.5
```

### リモートサーバーに接続

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_claim_create.py test \
  --url "https://your-server.example.com" \
  -p JP2021-123456 \
  -d "本発明は..."
```

### ツール一覧チェックをスキップ

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_claim_create.py test \
  -p JP2021-123456 \
  -d "本発明は..." \
  --skip-tool-check
```

## コマンドオプション

| オプション | 短縮形 | デフォルト値 | 説明 |
|-----------|--------|-------------|------|
| `--url` | `-u` | `http://ak-mcp-server:8000` | MCPサーバーのURL |
| `--patent-number` | `-p` | **必須** | 参考特許番号（複数指定可能） |
| `--description` | `-d` | **必須** | 新規発明の詳細説明 |
| `--title` | `-t` | `None` | 発明の名称（オプション） |
| `--temperature` | なし | `0.1` | 温度パラメータ (0.0-2.0) |
| `--skip-tool-check` | なし | `False` | ツール一覧チェックをスキップ |

## 出力例

```
🚀 特許請求項作成ツールのテスト開始

📋 MCPサーバーを初期化中...

📋 initialized通知を送信中...

📋 ツール一覧を取得中...
✅ patent_claim_create ツールが登録されています
   説明: 指定された特許番号リストの特許情報を参考に、新しい特許請求項を作成します。

📦 リクエストパラメータ:
   特許番号: JP2021-123456, JP2020-987654
   発明の説明: 本発明は、エネルギー効率を向上させる新しい太陽光発電システムに関する。...
   発明の名称: 高効率太陽光発電システム
   温度: 0.1

📋 特許請求項作成ツールを実行中...
   ⏳ 特許情報を取得してAzure OpenAI APIを呼び出し中...
   ⏳ (時間がかかります - 通常30秒～2分程度)

✅ ツール実行成功!

📊 作成された請求項表:
{
  "title": "高効率太陽光発電システム",
  "patent_number": "JP-YYYY-XXXXXX",
  "summary": "本発明は、太陽光を効率的に電気エネルギーに変換するシステムに関し...",
  "claims": [
    {
      "claim_number": "1",
      "claim_items": [
        {
          "item_number": "A",
          "description": "太陽光を受光する受光部",
          "reference_numbers": ["10"]
        },
        {
          "item_number": "B",
          "description": "前記受光部で発生した電気エネルギーを変換する変換部",
          "reference_numbers": ["20"]
        }
      ],
      "summary": "基本的なシステム構成を規定"
    }
  ]
}

📈 統計情報:
   発明の名称: 高効率太陽光発電システム
   請求項数: 3 件
   構成要素数: 8 件

📄 請求項1の概要:
   基本的なシステム構成を規定し、受光部と変換部の組み合わせで高効率を実現

🏁 テスト完了
```

## 使用シナリオ

### シナリオ1: 類似特許を参考に新規請求項を作成

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_claim_create.py test \
  -p JP2021-123456 \
  -p JP2020-987654 \
  -d "本発明は、既存の太陽光発電システムに蓄電機能を統合し、エネルギー利用効率を最大化する統合型太陽光発電蓄電システムに関する。特に、AI制御による最適な充放電管理を実現する。" \
  -t "AI制御統合型太陽光発電蓄電システム"
```

### シナリオ2: 技術分野を変えて応用

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_claim_create.py test \
  -p US10123456 \
  -d "本発明は、医療分野における画像診断支援システムに関し、深層学習を用いて病変部位を高精度に検出し、医師の診断を支援する。" \
  -t "AI医療画像診断支援システム"
```

## トラブルシューティング

### MCPサーバーに接続できない

```
❌ 初期化に失敗
```

**対処法:**
- MCPサーバーが起動しているか確認: `docker compose ps`
- URLが正しいか確認: デフォルトは `http://ak-mcp-server:8000`

### ツールが見つからない

```
❌ patent_claim_create ツールが見つかりません
```

**対処法:**
- サーバーが最新のコードでビルドされているか確認
- サーバーを再起動: `docker compose restart app`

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
❌ ツール実行に失敗しました
```

**対処法:**
- Azure OpenAI APIキーが正しく設定されているか確認
- `.env` ファイルの設定を確認
- APIクォータが残っているか確認

### 処理時間が長い

特許請求項作成は複雑な処理のため、通常30秒～2分程度かかります。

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

## その他のコマンド

### ヘルプを表示

```bash
docker compose exec test-client python scripts/mcp_client/http/test_patent_claim_create.py --help
docker compose exec test-client python scripts/mcp_client/http/test_patent_claim_create.py test --help
```
