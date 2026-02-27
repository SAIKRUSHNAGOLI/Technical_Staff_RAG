# スクリプト集

MCPサーバーのセットアップ、テスト、運用スクリプト

## ディレクトリ構成

```
scripts/
├── setup/          # セットアップ（RSA鍵生成等）
├── mcp_client/     # MCPクライアント（HTTP/SSE）
├── tests/          # 統合テスト（E2E）
└── dev_tools/      # 開発用ツール（一時的）
```

## セットアップ

```bash
# RSA鍵ペア生成（JWT認証用）
python scripts/setup/generate_rsa_keys.py

# 詳細: scripts/setup/README.md
```

## MCPクライアント

HTTPとSSEプロトコルのテストクライアント

```bash
# HTTPクライアント
docker compose exec app python scripts/mcp_client/http/cli.py --help

# SSEクライアント
docker compose exec app python scripts/mcp_client/sse/cli.py --help

# 詳細: scripts/mcp_client/http/README.md, scripts/mcp_client/sse/README.md
```

## 統合テスト

エンドポイントのE2Eテスト（実際のサービス連携）

```bash
# 特許請求項作成テスト
docker compose exec app python scripts/tests/mcp_tools/test_patent_claim_create.py \
  --patent-number JP2021123456 \
  --invention-description "発明の説明"

# 詳細: scripts/tests/README.md
```

## 開発用ツール

ライブラリ動作確認用の一時的なツール（削除可能）

```bash
# PDF構造分析
docker compose exec app python scripts/dev_tools/pdf/analyze_pdf_structure.py <PDF_PATH>

# PDF生成
docker compose exec app python scripts/dev_tools/pdf/create_japanese_embedded_pdf.py -o output.pdf

# テキスト抽出確認
docker compose exec app python scripts/dev_tools/pdf/check_pymupdf_extraction.py <PDF_PATH>
```
