# 特許請求項作成ツール（patent_claim_extract）

PDFから特許請求項を抽出して構造化データとして返す。

## エンドポイント

- **MCP Tool Name**: `patent_claim_extract`
- **プロトコル**: HTTP, SSE

## パラメータ

| パラメータ | 型 | 必須 | 説明 |
|-----------|-----|------|------|
| pdf_content | str | ○ | Base64エンコードされたPDFファイル（最大10MB） |
| filename | str | × | ファイル名（ログ用） |
| temperature | float | × | 温度パラメータ（0.0-2.0、デフォルト: 0.1） |

## レスポンス

```json
{
  "patent_number": "JP2021-123456",
  "title": "発明の名称",
  "claims": [
    {
      "claim_number": "1",
      "claim_items": [
        {
          "item_number": "1",
          "description": "構成要素の説明",
          "reference_numbers": ["10", "20"]
        }
      ],
      "summary": "請求項の概要"
    }
  ],
  "summary": "全体の概要"
}
```

## 使用例

### MCPプロトコル（HTTP）

```http
POST /mcp-http HTTP/1.1
Host: localhost:8030
Content-Type: application/json

{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "patent_claim_extract",
    "arguments": {
      "pdf_content": "base64_encoded_pdf_string"
    }
  }
}
```

### Claude Desktop設定

ローカル環境の場合：
```json
{
  "mcpServers": {
    "patent-analysis": {
      "command": "docker",
      "args": ["compose", "exec", "app", "python", "-m", "mcp"],
      "transport": {
        "type": "http",
        "url": "http://localhost:8030/mcp-http"
      }
    }
  }
}
```

リモートサーバーの場合：
```json
{
  "mcpServers": {
    "patent-analysis": {
      "transport": {
        "type": "http",
        "url": "https://your-server.example.com/mcp-http"
      }
    }
  }
}
```

### Python（JSONRPC）

```python
import base64
import httpx

with open("patent.pdf", "rb") as f:
    pdf_content = base64.b64encode(f.read()).decode("utf-8")

async with httpx.AsyncClient() as client:
    response = await client.post(
        "http://localhost:8030/mcp-http",
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "patent_claim_extract",
                "arguments": {
                    "pdf_content": pdf_content,
                },
            },
        },
        timeout=300.0,
    )
    
    result = response.json()["result"]
    print(f"特許番号: {result['patent_number']}")
    print(f"請求項数: {len(result['claims'])}")
```

## 制限事項

- **最大ファイルサイズ**: 10MB
- **タイムアウト**: 5分推奨
- **対応言語**: 日本語、英語

## 技術仕様

- **PDF処理**: PyMuPDF（テキスト埋め込み）/ Azure OpenAI Vision API（スキャンPDF）を自動切替
- **抽出**: Azure OpenAI GPT-4o
- **判定ロジック**: 100文字以上抽出できればPyMuPDF、未満ならVision API
