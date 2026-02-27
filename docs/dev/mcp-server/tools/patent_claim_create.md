# 特許請求項作成ツール（patent_claim_create）

参考特許を基に新しい特許請求項を作成する。

## エンドポイント

- **MCP Tool Name**: `patent_claim_create`
- **プロトコル**: HTTP, SSE

## パラメータ

| パラメータ | 型 | 必須 | 説明 |
|-----------|-----|------|------|
| patent_numbers | list[str] | ○ | 参考特許番号のリスト |
| invention_description | str | ○ | 新規発明の詳細説明（最低10文字） |
| invention_title | str | × | 発明の名称 |
| temperature | float | × | 温度パラメータ（0.0-2.0、デフォルト: 0.1） |

## レスポンス

```json
{
  "patent_number": null,
  "title": "発明の名称",
  "claims": [
    {
      "claim_number": "1",
      "claim_items": [
        {
          "item_number": "1",
          "description": "構成要素の説明",
          "reference_numbers": []
        }
      ],
      "summary": "請求項の概要"
    }
  ],
  "summary": "発明の全体概要"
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
    "name": "patent_claim_create",
    "arguments": {
      "patent_numbers": ["JP2021-123456"],
      "invention_description": "AIを活用した特許分析システム"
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
import httpx

async with httpx.AsyncClient() as client:
    response = await client.post(
        "http://localhost:8030/mcp-http",
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "patent_claim_create",
                "arguments": {
                    "patent_numbers": ["JP2021-123456"],
                    "invention_description": "AIを活用した特許分析システム。処理速度が10倍向上。",
                },
            },
        },
        timeout=300.0,
    )
    
    result = response.json()["result"]
    print(f"請求項数: {len(result['claims'])}")
```

## 技術仕様

- **特許情報取得**: SerpApi経由でGoogle Patentsから取得
- **生成**: Azure OpenAI GPT-4o
- **対応特許**: JP, US, EP, CN, KR, WO等（Google Patents対応の全特許）

## 注意事項

生成された請求項は専門家によるレビューが必須です。
このツールは初稿作成を支援するものであり、特許侵害回避を保証するものではありません。
