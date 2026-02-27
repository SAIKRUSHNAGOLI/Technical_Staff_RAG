# 特許の構成表作成 AI Agent 機能 設計書

## 1. 概要

### 1.1 目的

特許の PDF ファイルから特許請求項を抽出し、構造化データとして可視化する AI Agent 機能を提供します。
ユーザーは特許 PDF をアップロードするだけで、MCP Server の`patent_claim_extract`ツールを利用して自動的に構成表を作成できます。

### 1.2 主な機能

- **ファイルアップロード機能**: 特許 PDF ファイル（最大 10MB）のアップロード
- **特許請求項抽出**: MCP Server の`patent_claim_extract`ツールを使用した自動抽出
- **構造化データ表示**: 抽出した特許請求項を Table 形式で表示

### 1.3 既存 AI Agent との違い

| 項目               | Patent Word Search      | Patent Search      | **Patent Structure Table**      |
| ------------------ | ----------------------- | ------------------ | ------------------------------- |
| ヒアリングフェーズ | あり                    | なし               | **なし**                        |
| 入力方式           | テキスト入力            | テキスト入力       | **PDF アップロード**            |
| 処理方式           | 非同期（BigQuery 検索） | 同期（検索式生成） | **同期（MCP Server 呼び出し）** |
| AI 連携            | Semantic Kernel         | Semantic Kernel    | **MCP Server 直接**             |
| 結果形式           | 検索結果テーブル        | 検索式テキスト     | **構成表テーブル**              |

---

## 2. アーキテクチャ設計

### 2.1 システム構成

```
┌─────────────┐
│   Frontend  │ (React/Vite)
│             │ - AI Agent選択UI
│             │ - PDFアップロードUI
│             │ - 構成表テーブル表示
└──────┬──────┘
       │ REST API (統合API)
       │ POST /api/threads/:threadId/messages
       │ {agentType: "PATENT_STRUCTURE_TABLE", fileData: "base64..."}
       ↓
┌─────────────┐
│   System    │ (Node.js/Hono)
│   Server    │ - API Gateway
│             │ - AgentDispatcher
│             │ - Thread/Message管理
│             │ - タスク管理
└──────┬──────┘
       │ REST API
       │ POST /patent-structure-table/extract
       ↓
┌─────────────┐
│ AI Agent    │ (Python/FastAPI)
│   Server    │ - Patent Structure Table Service
│             │ - MCP Server連携
└──────┬──────┘
       │ MCP Protocol (HTTP/SSE)
       │ POST /mcp-http
       │ {method: "tools/call", name: "patent_claim_extract"}
       ↓
┌─────────────┐
│ MCP Server  │ (Python/FastAPI)
│             │ - patent_claim_extract ツール
│             │ - Azure OpenAI Vision API
│             │ - PyMuPDF (PDF処理)
└─────────────┘
```

### 2.2 設計原則

- **統合 API 方式の採用**: Thread 内マルチ AI Agent 対応の統合メッセージ API を使用
- **AgentDispatcher パターン**: `agentType`に基づいて適切な AI Agent に処理を振り分け
- **同期処理**: Patent Search と同様に、即座に結果を返す
- **MCP Server 直接連携**: Semantic Kernel を使わず、MCP Server HTTP API を直接呼び出し
- **関数型プログラミング**: サービス層は関数型で実装
- **Base64 エンコード**: PDF ファイルは Base64 エンコードして送信

---

## 3. システムフロー

### 3.1 全体フロー

```
[User] → [Frontend] → [System Server] → [AI Agent Server] → [MCP Server]
                            ↓
                    [PostgreSQL]
                    (タスク状態管理)
```

### 3.2 詳細シーケンス

#### Phase 1: PDF アップロードと処理開始

```md
1. User: UI 上で「特許の構成表作成」AI Agent を選択
2. User: 特許 PDF ファイルを選択・アップロード（最大 10MB）
3. Frontend: PDF ファイルを Base64 エンコード
4. Frontend → System Server: POST /api/threads/:threadId/messages
   {
   content: "特許の構成表を作成してください",
   agentType: "PATENT_STRUCTURE_TABLE",
   agentOptions: {
   pdfContent: "base64_encoded_pdf_string",
   filename: "patent.pdf"
   }
   }
5. System Server:
   - ユーザーメッセージを DB に保存
   - AgentDispatcher が agentType に基づいて Patent Structure Table 処理を実行
   - AI Agent Server に実行リクエスト送信: POST /patent-structure-table/extract
6. AI Agent Server:
   - タスク作成（status: PROCESSING）
   - MCP Server の HTTP API を呼び出し
   - patent_claim_extract ツールを実行
```

#### Phase 2: MCP Server 処理

```md
7. AI Agent Server → MCP Server: POST /mcp-http
   {
   "jsonrpc": "2.0",
   "id": 1,
   "method": "tools/call",
   "params": {
   "name": "patent_claim_extract",
   "arguments": {
   "pdf_content": "base64_encoded_pdf_string",
   "filename": "patent.pdf",
   "temperature": 0.1
   }
   }
   }
8. MCP Server:
   - PDF ファイルをデコード
   - PyMuPDF でテキスト抽出を試行
   - テキストが少ない場合は Azure OpenAI Vision API で処理
   - 特許請求項を構造化データとして抽出
9. MCP Server → AI Agent Server: レスポンス返却
   {
   "result": {
   "patent_number": "JP2021-123456",
   "title": "発明の名称",
   "claims": [...]
   }
   }
```

#### Phase 3: 結果保存と返却

```md
10. AI Agent Server:
    - 構造化データをタスクに保存
    - タスクステータスを COMPLETED に更新
    - System Server にレスポンス返却
11. System Server:
    - AI メッセージを DB に保存（構造化データを含む）
    - Frontend にレスポンス返却
12. Frontend:
    - 構成表テーブルコンポーネントで表示
13. User: 構成表を確認
```

---

## 4. シーケンス図

### 4.1 全体シーケンス図（統合 API 方式）

```mermaid
sequenceDiagram
    actor User
    participant Frontend
    participant SystemServer as System Server<br/>(AgentDispatcher)
    participant AIServer as AI Agent Server
    participant MCPServer as MCP Server<br/>(patent_claim_extract)

    Note over User,MCPServer: Phase 1: PDFアップロードと処理開始

    User->>Frontend: 1. AI Agent選択「特許の構成表作成」
    User->>Frontend: 2. PDFファイル選択・アップロード
    Frontend->>Frontend: 3. PDFをBase64エンコード

    Frontend->>SystemServer: 4. POST /api/threads/:threadId/messages<br/>{content, agentType: PATENT_STRUCTURE_TABLE, pdfContent}

    SystemServer->>SystemServer: 5. ユーザーメッセージをDB保存<br/>(agentType付き)
    SystemServer->>SystemServer: 6. AgentDispatcher起動<br/>agentTypeに基づいて振り分け

    SystemServer->>AIServer: 7. POST /patent-structure-table/extract<br/>{userId, threadId, pdfContent, filename}

    AIServer->>AIServer: 8. タスク作成<br/>(status: PROCESSING)

    Note over User,MCPServer: Phase 2: MCP Server処理

    AIServer->>MCPServer: 9. POST /mcp-http<br/>{"method": "tools/call", "name": "patent_claim_extract"}

    MCPServer->>MCPServer: 10. PDFデコード・テキスト抽出<br/>(PyMuPDF or Vision API)
    MCPServer->>MCPServer: 11. Azure OpenAI GPT-4o<br/>特許請求項を構造化データに抽出

    MCPServer-->>AIServer: 12. 構造化データ返却<br/>{patent_number, title, claims[]}

    Note over User,MCPServer: Phase 3: 結果保存と返却

    AIServer->>AIServer: 13. 構造化データをタスクに保存<br/>(status: COMPLETED)
    AIServer-->>SystemServer: 14. 結果返却

    SystemServer->>SystemServer: 15. AIメッセージをDB保存<br/>(構造化データ含む)
    SystemServer-->>Frontend: 16. レスポンス返却<br/>(構造化データ含む)

    Frontend->>Frontend: 17. 構成表テーブル表示
    Frontend-->>User: 18. 構成表確認
```

### 4.2 AgentDispatcher 処理フロー

```mermaid
flowchart TD
    Start([統合API受信<br/>POST /api/threads/:threadId/messages]) --> SaveMsg[ユーザーメッセージをDB保存<br/>agentType, pdfContent記録]
    SaveMsg --> Dispatcher{AgentDispatcher<br/>agentTypeで振り分け}

    Dispatcher -->|CHAT_AI| ChatAI[通常チャット処理]
    Dispatcher -->|DEEP_RESEARCH| DeepResearch[Deep Research処理]
    Dispatcher -->|PATENT_WORD_SEARCH| PatentWordSearch[Patent Word Search処理]
    Dispatcher -->|PATENT_STRUCTURE_TABLE| PatentStructure[Patent Structure Table処理<br/>processPatentStructureTable]

    PatentStructure --> ValidatePDF{PDFデータ検証<br/>サイズ・形式チェック}
    ValidatePDF -->|エラー| ErrorResponse[エラーレスポンス返却]
    ValidatePDF -->|OK| CallAI[AI Agent Server呼び出し<br/>POST /patent-structure-table/extract]

    CallAI --> SaveResult[構造化データをDB保存<br/>AIメッセージ作成]

    ChatAI --> Return[レスポンス返却]
    DeepResearch --> Return
    PatentWordSearch --> Return
    SaveResult --> Return
    ErrorResponse --> Return

    Return --> End([Frontend へ返却])
```

---

## 5. データモデル設計

### 5.1 PatentStructureTableTask (PostgreSQL)

```prisma
model PatentStructureTableTask {
  patentStructureTableTaskId String @id @default(uuid(7)) // UUID v7を指定する。
  threadId String // スレッドを特定するための外部キー
  userId String // ユーザーを特定するための外部キー
  taskId String @unique // AI Agent Serverから送信されるタスクID

  // アップロードファイル情報
  filename String // アップロードされたPDFのファイル名
  fileSizeBytes Int // ファイルサイズ（バイト）

  // ステータス
  status PatentStructureTableStatus @default(PROCESSING) // タスクのステータス

  // 抽出結果
  patentNumber String? // 特許番号
  title String? // 発明の名称
  claims Json? // 請求項データ (構造化JSON)
  summary String? // 全体の概要

  // エラー情報
  errorMessage String? // エラーメッセージ
  errorDetails String? // エラー詳細

  // 処理時間
  processingTimeMs Int? // 処理時間（ミリ秒）

  // タイムスタンプ
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt @default(now())

  @@map("patent_structure_table_task") // テーブル名を指定する。

  // Relation関係
  thread Thread @relation(fields: [threadId], references: [threadId], onDelete: Cascade)
  user User @relation(fields: [userId], references: [userId], onDelete: Cascade)

  @@index([threadId])
  @@index([userId])
  @@index([status])
}

enum PatentStructureTableStatus {
  PROCESSING  // 処理中
  COMPLETED   // 完了
  ERROR       // エラー
}
```

### 5.2 構造化データ構造

#### 5.2.1 MCP Server レスポンス形式

```typescript
interface PatentClaimExtractResult {
  patent_number: string; // 特許番号（例: "JP2021-123456"）
  title: string; // 発明の名称
  claims: PatentClaim[]; // 請求項リスト
  summary: string; // 全体の概要
}

interface PatentClaim {
  claim_number: string; // 請求項番号（例: "1"）
  claim_items: PatentClaimItem[]; // 請求項の構成要素リスト
  summary: string; // 請求項の概要
}

interface PatentClaimItem {
  item_number: string; // 構成要素番号（例: "1", "1-1", "2"）
  description: string; // 構成要素の説明
  reference_numbers: string[]; // 参照符号リスト（例: ["10", "20"]）
}
```

#### 5.2.2 データベース保存形式

`claims` カラムに以下の JSON 形式で保存:

```json
[
  {
    "claim_number": "1",
    "claim_items": [
      {
        "item_number": "1",
        "description": "基板（10）と、",
        "reference_numbers": ["10"]
      },
      {
        "item_number": "2",
        "description": "前記基板上に配置された半導体層（20）と、",
        "reference_numbers": ["20"]
      }
    ],
    "summary": "半導体装置に関する請求項"
  }
]
```

---

## 6. API 設計

### 6.1 System Server API（統合 API 方式）

#### 6.1.1 統合メッセージ API（メイン）

**Endpoint**: `POST /api/threads/:threadId/messages`

**Request Body**:

```typescript
interface SendMessageRequest {
  content: string; // ユーザーメッセージ（例: "特許の構成表を作成してください"）
  agentType: AIAgentType; // "PATENT_STRUCTURE_TABLE"
  agentOptions?: {
    pdfContent: string; // Base64エンコードされたPDFデータ
    filename: string; // ファイル名（例: "patent.pdf"）
  };
}

enum AIAgentType {
  CHAT_AI = "CHAT_AI",
  DEEP_RESEARCH = "DEEP_RESEARCH",
  PATENT_SEARCH = "PATENT_SEARCH",
  PATENT_WORD_SEARCH = "PATENT_WORD_SEARCH",
  PATENT_STRUCTURE_TABLE = "PATENT_STRUCTURE_TABLE", // 追加
}
```

**Response**:

```typescript
interface SendMessageResponse {
  userMessage: MessageRes; // 保存されたユーザーメッセージ
  aiMessage?: MessageRes; // AIの応答メッセージ（構造化データを含む）
  taskId?: string; // タスクID
  status: "completed" | "processing" | "error";
  structuredData?: PatentClaimExtractResult; // 構造化データ
}
```

**処理フロー**:

1. リクエストバリデーション（ファイルサイズ・形式チェック）
2. ユーザーメッセージを DB に保存（`agentType`と`pdfContent`を記録）
3. **AgentDispatcher**を呼び出し
   ```typescript
   const dispatcher = new AgentDispatcher();
   const result = await dispatcher.processMessage(
     threadId,
     userId,
     content,
     agentType, // "PATENT_STRUCTURE_TABLE"
     agentOptions // { pdfContent, filename }
   );
   ```
4. AgentDispatcher が`agentType`に基づいて適切な処理を実行:
   - `CHAT_AI` → 通常チャット処理
   - `DEEP_RESEARCH` → Deep Research 処理
   - `PATENT_WORD_SEARCH` → Patent Word Search 処理
   - `PATENT_STRUCTURE_TABLE` → **Patent Structure Table 処理** ← New
5. AI 応答メッセージと構造化データを DB に保存
6. 応答を返却

#### 6.1.2 AgentDispatcher の Patent Structure Table 処理

**実装**: `system-server/src/services/agentDispatcher.ts`

```typescript
export class AgentDispatcher {
  async processMessage(
    threadId: string,
    userId: string,
    content: string,
    agentType: AIAgentType,
    options?: AgentOptions
  ): Promise<ProcessResult> {
    switch (agentType) {
      case AIAgentType.CHAT_AI:
        return await this.processChatAI(threadId, userId, content);

      case AIAgentType.DEEP_RESEARCH:
        return await this.processDeepResearch(
          threadId,
          userId,
          content,
          options?.researchType
        );

      case AIAgentType.PATENT_WORD_SEARCH:
        return await this.processPatentWordSearch(
          threadId,
          userId,
          content,
          options?.relatedTaskId
        );

      case AIAgentType.PATENT_STRUCTURE_TABLE: // 追加
        return await this.processPatentStructureTable(
          threadId,
          userId,
          content,
          options?.pdfContent,
          options?.filename
        );

      default:
        throw new Error(`Unknown agent type: ${agentType}`);
    }
  }

  private async processPatentStructureTable(
    threadId: string,
    userId: string,
    content: string,
    pdfContent?: string,
    filename?: string
  ): Promise<ProcessResult> {
    // PDFデータ検証
    if (!pdfContent) {
      throw new Error("PDFファイルが指定されていません");
    }

    // ファイルサイズチェック（Base64デコード後のサイズを計算）
    const fileSizeBytes = (pdfContent.length * 3) / 4;
    const maxSizeBytes = 10 * 1024 * 1024; // 10MB
    if (fileSizeBytes > maxSizeBytes) {
      throw new Error(
        `ファイルサイズが大きすぎます（最大10MB）。現在のサイズ: ${(
          fileSizeBytes /
          1024 /
          1024
        ).toFixed(2)}MB`
      );
    }

    // AI Agent Serverに処理を依頼
    return await patentStructureTable.extract(
      threadId,
      userId,
      content,
      pdfContent,
      filename || "patent.pdf"
    );
  }
}
```

#### 6.1.3 タスク取得（オプション）

**Endpoint**: `GET /api/patent-structure-table/tasks/:taskId`

**Response**:

```typescript
interface GetTaskResponse {
  taskId: string;
  status: PatentStructureTableStatus;
  patentNumber?: string;
  title?: string;
  claims?: PatentClaim[];
  summary?: string;
  errorMessage?: string;
}
```

### 6.2 AI Agent Server API

#### 6.2.1 特許構成表抽出

**Endpoint**: `POST /patent-structure-table/extract`

**Request Body**:

```python
class PatentStructureTableExtractRequest(BaseModel):
    task_id: str
    thread_id: str
    user_id: str
    pdf_content: str  # Base64エンコードされたPDFデータ
    filename: str
```

**Response**:

```python
class PatentStructureTableExtractResponse(BaseModel):
    status: str  # "completed" or "error"
    message: str
    task_id: str
    thread_id: str
    structured_data: Optional[Dict[str, Any]] = None  # 構造化データ
    error_message: Optional[str] = None
```

**処理内容**:

1. タスク作成・状態管理開始（status: PROCESSING）
2. MCP Server の HTTP API を呼び出し
   - エンドポイント: `POST /mcp-http`
   - メソッド: `tools/call`
   - ツール名: `patent_claim_extract`
3. MCP Server からの応答を受け取る
4. 構造化データをタスクに保存
5. タスクステータスを COMPLETED に更新
6. System Server にレスポンス返却

#### 6.2.2 MCP Server 呼び出し処理

**実装**: `ai-agent-server/services/patent_structure_table_service.py`

```python
import httpx
import json
from typing import Dict, Any, Optional

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8030")


async def call_mcp_patent_claim_extract(
    pdf_content: str,
    filename: str,
    temperature: float = 0.1
) -> Dict[str, Any]:
    """
    MCP Serverのpatent_claim_extractツールを呼び出す

    Args:
        pdf_content: Base64エンコードされたPDFデータ
        filename: ファイル名
        temperature: 温度パラメータ（0.0-2.0）

    Returns:
        構造化された特許請求項データ

    Raises:
        httpx.HTTPError: MCP Server呼び出しエラー
    """
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "patent_claim_extract",
            "arguments": {
                "pdf_content": pdf_content,
                "filename": filename,
                "temperature": temperature,
            },
        },
    }

    async with httpx.AsyncClient(timeout=300.0) as client:
        response = await client.post(
            f"{MCP_SERVER_URL}/mcp-http",
            json=payload,
            headers={"Content-Type": "application/json"},
        )

        response.raise_for_status()

        result = response.json()

        if "error" in result:
            raise Exception(f"MCP Server error: {result['error']}")

        return result["result"]
```

---

## 7. UI 設計

### 7.1 AI Agent 選択 UI

**場所**: `frontend/src/types/enum/AIAgentType.ts`

**追加項目**:

```typescript
export enum AIAgentType {
  CHAT_AI = "CHAT_AI",
  DEEP_RESEARCH = "DEEP_RESEARCH",
  PATENT_SEARCH = "PATENT_SEARCH",
  PATENT_WORD_SEARCH = "PATENT_WORD_SEARCH",
  PATENT_STRUCTURE_TABLE = "PATENT_STRUCTURE_TABLE", // 追加
}

export const AI_AGENT_TYPE_LABELS: Record<AIAgentType, string> = {
  [AIAgentType.CHAT_AI]: "💬 通常チャット",
  [AIAgentType.DEEP_RESEARCH]: "🔍 Deep Research",
  [AIAgentType.PATENT_SEARCH]: "📄 特許検索式作成",
  [AIAgentType.PATENT_WORD_SEARCH]: "🔎 特許ワード検索",
  [AIAgentType.PATENT_STRUCTURE_TABLE]: "📋 特許の構成表作成", // 追加
};

export const AI_AGENT_TYPE_OPTIONS = [
  {
    value: AIAgentType.CHAT_AI,
    label: "💬 通常チャット",
    description: "一般的な会話や質問応答",
  },
  {
    value: AIAgentType.DEEP_RESEARCH,
    label: "🔍 Deep Research",
    description: "化学市場の詳細調査",
  },
  {
    value: AIAgentType.PATENT_SEARCH,
    label: "📄 特許検索式作成",
    description: "J-PlatPat等の特許検索式を生成",
  },
  {
    value: AIAgentType.PATENT_WORD_SEARCH,
    label: "🔎 特許ワード検索",
    description: "特許データをワード検索",
  },
  {
    value: AIAgentType.PATENT_STRUCTURE_TABLE, // 追加
    label: "📋 特許の構成表作成",
    description: "PDFから特許請求項を抽出",
  },
] as const;
```

### 7.2 PDF アップロードコンポーネント

**新規作成**: `frontend/src/components/pages/talk-room/parts/pdf-upload/`

```typescript
interface PdfUploadProps {
  onFileSelect: (file: File, base64Content: string) => void;
  maxSizeMB?: number; // デフォルト: 10MB
}

export const PdfUpload: React.FC<PdfUploadProps> = ({
  onFileSelect,
  maxSizeMB = 10,
}) => {
  const [isDragging, setIsDragging] = React.useState(false);
  const [selectedFile, setSelectedFile] = React.useState<File | null>(null);
  const fileInputRef = React.useRef<HTMLInputElement>(null);

  const handleFileChange = async (
    event: React.ChangeEvent<HTMLInputElement>
  ) => {
    const file = event.target.files?.[0];
    if (!file) return;

    // ファイルサイズチェック
    const maxSizeBytes = maxSizeMB * 1024 * 1024;
    if (file.size > maxSizeBytes) {
      alert(`ファイルサイズが大きすぎます。最大${maxSizeMB}MBまでです。`);
      return;
    }

    // ファイル形式チェック
    if (file.type !== "application/pdf") {
      alert("PDFファイルのみアップロード可能です。");
      return;
    }

    setSelectedFile(file);

    // Base64エンコード
    const reader = new FileReader();
    reader.onload = () => {
      const base64Content = (reader.result as string).split(",")[1]; // "data:application/pdf;base64," を除去
      onFileSelect(file, base64Content);
    };
    reader.readAsDataURL(file);
  };

  const handleDrop = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDragging(false);

    const file = event.dataTransfer.files?.[0];
    if (file) {
      // ファイル選択と同じ処理を実行
      const input = fileInputRef.current;
      if (input) {
        const dataTransfer = new DataTransfer();
        dataTransfer.items.add(file);
        input.files = dataTransfer.files;
        input.dispatchEvent(new Event("change", { bubbles: true }));
      }
    }
  };

  return (
    <div
      className={`border-2 border-dashed rounded-lg p-6 text-center transition-colors ${
        isDragging
          ? "border-blue-500 bg-blue-50"
          : "border-gray-300 hover:border-gray-400"
      }`}
      onDragOver={(e) => {
        e.preventDefault();
        setIsDragging(true);
      }}
      onDragLeave={() => setIsDragging(false)}
      onDrop={handleDrop}
    >
      <input
        ref={fileInputRef}
        type="file"
        accept="application/pdf"
        onChange={handleFileChange}
        className="hidden"
      />
      <div className="flex flex-col items-center gap-2">
        <FileText className="w-12 h-12 text-gray-400" />
        <p className="text-sm text-gray-600">
          {selectedFile ? (
            <>
              <strong>{selectedFile.name}</strong>
              <br />
              サイズ: {(selectedFile.size / 1024 / 1024).toFixed(2)} MB
            </>
          ) : (
            <>
              PDFファイルをドラッグ&ドロップ
              <br />
              または
            </>
          )}
        </p>
        <Button onClick={() => fileInputRef.current?.click()} variant="outline">
          ファイルを選択
        </Button>
        <p className="text-xs text-gray-500">
          最大ファイルサイズ: {maxSizeMB}MB
        </p>
      </div>
    </div>
  );
};
```

### 7.3 構成表テーブルコンポーネント

**新規作成**: `frontend/src/components/pages/talk-room/parts/patent-structure-table/`

```typescript
interface PatentStructureTableProps {
  structuredData: PatentClaimExtractResult;
}

export const PatentStructureTable: React.FC<PatentStructureTableProps> = ({
  structuredData,
}) => {
  return (
    <Card className="mt-4">
      <CardHeader>
        <CardTitle>特許の構成表</CardTitle>
        <CardDescription>
          特許番号: {structuredData.patent_number} | タイトル:{" "}
          {structuredData.title}
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="mb-4 p-3 bg-blue-50 rounded-md">
          <p className="text-sm">
            <strong>概要:</strong> {structuredData.summary}
          </p>
        </div>

        {structuredData.claims.map((claim, claimIndex) => (
          <div key={claimIndex} className="mb-6">
            <h3 className="text-lg font-semibold mb-2">
              請求項 {claim.claim_number}
            </h3>
            <p className="text-sm text-gray-600 mb-3">{claim.summary}</p>

            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="w-20">項番</TableHead>
                  <TableHead>構成要素の説明</TableHead>
                  <TableHead className="w-32">参照符号</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {claim.claim_items.map((item, itemIndex) => (
                  <TableRow key={itemIndex}>
                    <TableCell className="font-medium">
                      {item.item_number}
                    </TableCell>
                    <TableCell>{item.description}</TableCell>
                    <TableCell>
                      {item.reference_numbers.length > 0 ? (
                        <div className="flex gap-1 flex-wrap">
                          {item.reference_numbers.map((ref, refIndex) => (
                            <Badge key={refIndex} variant="outline">
                              {ref}
                            </Badge>
                          ))}
                        </div>
                      ) : (
                        <span className="text-gray-400">-</span>
                      )}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        ))}
      </CardContent>
      <CardFooter>
        <Button variant="outline" className="mr-2">
          <Download className="w-4 h-4 mr-2" />
          CSVエクスポート
        </Button>
        <Button variant="outline">
          <Download className="w-4 h-4 mr-2" />
          Excelエクスポート
        </Button>
      </CardFooter>
    </Card>
  );
};
```

### 7.4 メッセージ表示での統合

**場所**: `frontend/src/components/pages/talk-room/parts/chat-box/`

```typescript
// AIメッセージ表示時、agentTypeに応じて異なるコンポーネントを表示
{
  message.agentType === AIAgentType.PATENT_STRUCTURE_TABLE &&
    message.structuredData && (
      <PatentStructureTable structuredData={message.structuredData} />
    );
}
```

---

## 8. エラーハンドリング

### 8.1 エラー種別と対応

#### 8.1.1 ファイルサイズ超過エラー

**エラーコード**: `FILE_SIZE_EXCEEDED`

**原因**:

- アップロードされた PDF ファイルが 10MB を超えている

**対応**:

```typescript
// Frontend
if (file.size > 10 * 1024 * 1024) {
  alert("ファイルサイズが大きすぎます。最大10MBまでです。");
  return;
}
```

**ユーザーへの通知**:

```
「ファイルサイズが大きすぎます。
最大10MBまでアップロード可能です。現在のサイズ: {size}MB」
```

#### 8.1.2 ファイル形式エラー

**エラーコード**: `INVALID_FILE_TYPE`

**原因**:

- PDF 以外のファイルがアップロードされた

**対応**:

```typescript
// Frontend
if (file.type !== "application/pdf") {
  alert("PDFファイルのみアップロード可能です。");
  return;
}
```

**ユーザーへの通知**:

```
「PDFファイルのみアップロード可能です。
選択されたファイル形式: {fileType}」
```

#### 8.1.3 MCP Server 接続エラー

**エラーコード**: `MCP_SERVER_CONNECTION_ERROR`

**原因**:

- MCP Server への接続に失敗
- ネットワークエラー
- タイムアウト

**対応**:

```python
try:
    result = await call_mcp_patent_claim_extract(...)
except httpx.HTTPError as e:
    logger.error(f"MCP Server接続エラー: {str(e)}")
    raise Exception(
        "MCP Serverへの接続に失敗しました。時間をおいて再度お試しください。"
    )
```

**ユーザーへの通知**:

```
「特許請求項の抽出中にエラーが発生しました。
時間をおいて再度お試しください。」
```

#### 8.1.4 PDF 処理エラー

**エラーコード**: `PDF_PROCESSING_ERROR`

**原因**:

- PDF ファイルが破損している
- PDF からテキストを抽出できない
- スキャン PDF で画像品質が悪い

**対応**:

```python
try:
    result = await call_mcp_patent_claim_extract(...)
except Exception as e:
    if "PDF processing failed" in str(e):
        logger.error(f"PDF処理エラー: {str(e)}")
        raise Exception(
            "PDFファイルの処理に失敗しました。ファイルが破損していないか確認してください。"
        )
```

**ユーザーへの通知**:

```
「PDFファイルの処理に失敗しました。
ファイルが破損していないか、またはテキストが読み取れるか確認してください。」
```

#### 8.1.5 タイムアウトエラー

**エラーコード**: `PROCESSING_TIMEOUT`

**原因**:

- 処理に 5 分以上かかっている
- PDF ファイルが大きい・複雑

**対応**:

```python
import asyncio

try:
    result = await asyncio.wait_for(
        call_mcp_patent_claim_extract(...),
        timeout=300.0  # 5分タイムアウト
    )
except asyncio.TimeoutError:
    logger.error("処理タイムアウト")
    raise Exception(
        "処理がタイムアウトしました。PDFファイルのサイズを確認してください。"
    )
```

**ユーザーへの通知**:

```
「処理がタイムアウトしました。
PDFファイルが大きすぎる可能性があります。より小さいファイルをお試しください。」
```

#### 8.1.6 Azure OpenAI API エラー

**エラーコード**: `AI_API_ERROR`

**原因**:

- Azure OpenAI API 呼び出しエラー
- トークン制限超過
- レート制限

**対応**:

```python
try:
    result = await call_mcp_patent_claim_extract(...)
except Exception as e:
    if "Azure OpenAI" in str(e) or "API error" in str(e):
        logger.error(f"Azure OpenAI APIエラー: {str(e)}")
        raise Exception(
            "AI処理中にエラーが発生しました。時間をおいて再度お試しください。"
        )
```

**ユーザーへの通知**:

```
「AI処理中にエラーが発生しました。
時間をおいて再度お試しください。」
```

### 8.2 リトライ戦略

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type(httpx.HTTPError)
)
async def call_mcp_patent_claim_extract_with_retry(...):
    """リトライ付きMCP Server呼び出し"""
    return await call_mcp_patent_claim_extract(...)
```

---

## 9. 実装タスク

### Phase 1: データベース設計・マイグレーション

**優先度**: 最高

- [ ] Prisma スキーマに`PatentStructureTableTask`モデル追加
- [ ] `PatentStructureTableStatus` enum 追加
- [ ] `AIAgentType`に`PATENT_STRUCTURE_TABLE`を追加
- [ ] User/Thread とのリレーション設定
- [ ] マイグレーションファイル作成・実行

**成果物**:

- `system-server/src/vendors/prisma/schema.prisma` (更新)
- マイグレーションファイル

---

### Phase 2: AI Agent Server 実装

**優先度**: 最高

#### 2.1 サービス層実装

- [ ] `services/patent_structure_table_service.py` 作成
  - [ ] タスク管理関数（create_task, get_task, update_task）
  - [ ] MCP Server 呼び出し関数（call_mcp_patent_claim_extract）
  - [ ] エラーハンドリング関数
  - [ ] System Server 通知関数

#### 2.2 API 実装

- [ ] `api/routes/patent_structure_table.py` 作成
  - [ ] `POST /patent-structure-table/extract` エンドポイント
  - [ ] `GET /patent-structure-table/tasks/{task_id}` エンドポイント

#### 2.3 スキーマ定義

- [ ] `scheme/req/patent_structure_table_request.py` 作成

  - [ ] `PatentStructureTableExtractRequest`

- [ ] `scheme/res/patent_structure_table_response.py` 作成
  - [ ] `PatentStructureTableExtractResponse`

#### 2.4 MCP Server 統合

- [ ] MCP Server HTTP API 呼び出しロジック実装
- [ ] エラーハンドリング強化
- [ ] リトライロジック実装

**成果物**:

- AI Agent Server 実装一式
- ユニットテスト

---

### Phase 3: System Server 実装（統合 API 対応）

**優先度**: 高

#### 3.1 AgentDispatcher 拡張

- [ ] `src/services/agentDispatcher.ts` 更新
  - [ ] `processPatentStructureTable()` メソッド追加
  - [ ] `AIAgentType.PATENT_STRUCTURE_TABLE` case 追加
  - [ ] PDF データ検証ロジック

#### 3.2 サービス層実装

- [ ] `src/services/patentStructureTable.ts` 作成
  - [ ] `extract()` 関数（特許請求項抽出）
  - [ ] AI Agent Server 呼び出し関数
  - [ ] メッセージ保存関数（`agentType`と構造化データを記録）

#### 3.3 型定義

- [ ] `src/types/enum/AIAgentType.ts` 更新
  - [ ] `PATENT_STRUCTURE_TABLE`を enum に追加
- [ ] `src/types/entity/PatentStructureTableTask.ts` 作成
- [ ] `src/types/enum/PatentStructureTableStatus.ts` 作成
- [ ] `src/types/entity/Message.ts` 更新
  - [ ] `structuredData`フィールド追加（構造化データ保存用）

#### 3.4 Prisma Client 更新

- [ ] `npx prisma generate` 実行
- [ ] PatentStructureTableTask CRUD 操作実装

**成果物**:

- AgentDispatcher 拡張
- Patent Structure Table サービス層実装
- 統合テスト

---

### Phase 4: Frontend 実装（統合 API + ファイルアップロード対応）

**優先度**: 高

#### 4.1 API クライアント（統合 API 使用）

- [ ] `src/apis/messageApi.ts` 更新（既存の統合 API クライアント）
  - [ ] `PATENT_STRUCTURE_TABLE` agentType 対応確認
  - [ ] `agentOptions.pdfContent`, `agentOptions.filename`パラメータ対応

**実装例**:

```typescript
// PDFアップロード + 構成表作成
await MessageApi.sendMessageWithAgent({
  threadId,
  userId,
  content: "特許の構成表を作成してください",
  agentType: AIAgentType.PATENT_STRUCTURE_TABLE,
  agentOptions: {
    pdfContent: base64EncodedPdfString,
    filename: "patent.pdf",
  },
});
```

- [ ] `src/apis/patentStructureTableApi.ts` 作成（オプション）
  - [ ] `getTaskStatus()`（タスク状態取得用）

#### 4.2 型定義

- [ ] `src/types/enum/AIAgentType.ts` 更新
  - [ ] `PATENT_STRUCTURE_TABLE`を enum に追加
- [ ] `src/types/entity/PatentStructureTableTask.ts` 作成
- [ ] `src/types/enum/PatentStructureTableStatus.ts` 作成
- [ ] 構造化データ型定義追加（`PatentClaimExtractResult`）

#### 4.3 コンポーネント実装

- [ ] `src/components/pages/talk-room/parts/agent-selector/index.tsx` 更新

  - [ ] `PATENT_STRUCTURE_TABLE`オプション追加

  ```typescript
  <SelectItem value="PATENT_STRUCTURE_TABLE">📋 特許の構成表作成</SelectItem>
  ```

- [ ] `src/components/pages/talk-room/parts/pdf-upload/index.tsx` 作成

  - [ ] ファイルアップロード機能
  - [ ] ドラッグ&ドロップ対応
  - [ ] Base64 エンコード処理
  - [ ] ファイルサイズ・形式検証

- [ ] `src/components/pages/talk-room/parts/patent-structure-table/index.tsx` 作成

  - [ ] 構成表テーブル表示
  - [ ] 請求項ごとの構成要素表示
  - [ ] CSV エクスポート機能（将来的に）
  - [ ] Excel エクスポート機能（将来的に）

- [ ] `src/components/pages/talk-room/parts/chat-box/index.tsx` 更新
  - [ ] 構成表表示統合
  - [ ] `agentType`ごとの表示切り替え対応
  - [ ] PDF アップロード UI の統合

#### 4.4 状態管理

- [ ] `MessageInput`コンポーネント更新
  - [ ] 選択された`agentType`の管理
  - [ ] PDF アップロード時の状態管理
  - [ ] Base64 エンコード処理
- [ ] Patent Structure Table タスク状態管理
- [ ] 構造化データキャッシュ

**成果物**:

- Frontend 統合 API 対応
- PDF アップロードコンポーネント
- 構成表表示コンポーネント
- コンポーネントテスト

---

### Phase 5: テスト・ドキュメント

**優先度**: 中

#### 5.1 テストコード

- [ ] AI Agent Server

  - [ ] `tests/services/test_patent_structure_table_service.py`
  - [ ] MCP Server 統合テスト（モック使用）
  - [ ] エラーハンドリングテスト

- [ ] System Server

  - [ ] `src/tests/unit/services/patentStructureTable.test.ts`
  - [ ] `src/tests/integration/patentStructureTable.test.ts`

- [ ] Frontend
  - [ ] `src/components/pages/talk-room/parts/pdf-upload/index.test.tsx`
  - [ ] `src/components/pages/talk-room/parts/patent-structure-table/index.test.tsx`

#### 5.2 E2E テスト

- [ ] UI 操作から MCP Server 呼び出しまで一気通貫テスト
- [ ] エラーケーステスト

#### 5.3 ドキュメント更新

- [ ] `CLAUDE.md` 更新（特許の構成表作成機能の説明）
- [ ] API 仕様書更新
- [ ] ユーザーマニュアル作成

**成果物**:

- テストコード一式
- ドキュメント

---

### Phase 6: 環境構築・デプロイ

**優先度**: 中

#### 6.1 環境変数設定

- [ ] `.env`に MCP Server URL 設定追加
- [ ] Docker 環境での動作確認

#### 6.2 デプロイ

- [ ] 開発環境デプロイ
- [ ] ステージング環境デプロイ
- [ ] 本番環境デプロイ

#### 6.3 モニタリング

- [ ] ログ設定
- [ ] エラー通知設定
- [ ] MCP Server 使用量モニタリング

**成果物**:

- デプロイ手順書
- モニタリングダッシュボード

---

## 10. 将来的な拡張

### 10.1 エクスポート機能の拡張

- **CSV/Excel エクスポート**: 構成表データのダウンロード
- **PDF レポート生成**: 構成表を PDF 形式でエクスポート
- **画像エクスポート**: 構成表を画像として保存

### 10.2 編集機能の追加

- **構成要素の編集**: 抽出された構成要素を手動で編集
- **項目の追加・削除**: 構成要素の追加・削除
- **参照符号の編集**: 参照符号の追加・変更

### 10.3 AI 機能の拡張

- **複数 PDF の一括処理**: 複数の特許 PDF を一度に処理
- **比較機能**: 複数の特許の構成表を比較
- **類似特許検索**: 構成表から類似特許を検索
- **構成要素の自動分類**: AI による構成要素のカテゴリ分類

### 10.4 パフォーマンス最適化

- **キャッシュ**: 頻繁に処理される PDF のキャッシュ
- **並列処理**: 複数 PDF の並列処理
- **プログレス表示**: 処理進捗のリアルタイム表示

---

## 11. まとめ

本設計書では、特許の構成表作成 AI Agent 機能の詳細設計を定義しました。

### 11.1 主要な設計ポイント

1. **統合 API 方式の採用**: Thread 内マルチ AI Agent 対応により、1 つの Thread で複数 AI Agent を切り替え可能
2. **AgentDispatcher パターン**: `agentType`ベースの処理振り分けで、拡張性の高い設計
3. **MCP Server 直接連携**: Semantic Kernel を使わず、MCP Server HTTP API を直接呼び出し
4. **シンプルなフロー**: ヒアリングフェーズなし、PDF アップロード → 処理 → 結果表示
5. **同期処理**: Patent Search と同様に、即座に結果を返す
6. **ファイルアップロード対応**: Base64 エンコードで PDF ファイルを送信

### 11.2 実装の優先順位

1. **Phase 1-2**: データベース・AI Agent Server（最高優先度）
2. **Phase 3-4**: System Server・Frontend（高優先度）
3. **Phase 5-6**: テスト・デプロイ（中優先度）

### 11.3 成功基準

- ✅ 統合 API（`POST /api/threads/:threadId/messages`）で特許の構成表作成を実行できる
- ✅ 1 つの Thread 内で他の AI Agent と構成表作成を切り替えて使用できる
- ✅ ユーザーが PDF ファイルをアップロードして構成表を作成できる
- ✅ MCP Server から特許請求項を正しく抽出できる
- ✅ 構造化データがテーブル形式で見やすく表示される
- ✅ エラーが適切にハンドリングされ、ユーザーに通知される
- ✅ AgentDispatcher による処理振り分けが正しく動作する
- ✅ 既存の Deep Research、Patent Word Search 機能と共存できる

この設計に基づいて段階的に実装を進めることで、統合 API 方式に準拠した高品質な特許の構成表作成 AI Agent 機能を実現します。
