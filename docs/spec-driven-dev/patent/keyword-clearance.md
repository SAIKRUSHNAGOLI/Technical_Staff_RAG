# キーワード特許クリアランス (Keyword Patent Clearance) 設計書

- 作成日: 2025-12-12
- 対応要件書: `docs/requirements/patent/keyword-clearance.md`

## 1. 概要

### 1.1 目的

キーワードを軸に特許クリアランスを実施する AI Agent 機能を提供します。
AI Agent は MCP Server の `keyword-clearance()` 機能を利用して、キーワードベースの特許クリアランス分析を実行します。

### 1.2 主な機能

- **キーワードベース特許クリアランス分析**: キーワードを軸に発明製品と対象特許を比較
- **キーワード評価**: ベース、上位概念、下位概念、同義語を考慮した評価
- **重要度ベースソート**: キーワードの重要度に基づいた結果の並び替え
- **対比表（サマリー表）生成**: キーワードを軸に評価した対比表を生成
- **請求項・構成要件ごとの評価リスト**: 詳細な評価結果を提供

### 1.3 処理フロー概要

```
1. ユーザーがキーワード情報（記載名、カテゴリー、キーワード、重要度）を入力
2. ユーザーが対象特許番号リストのCSVファイルをアップロード
3. System Server が CSV をパースして特許番号リストを抽出
4. System Server が AI Agent Server に処理をリクエスト
5. AI Agent Server が MCP Server の keyword-clearance() を呼び出し
6. MCP Server がキーワードベースで各特許を分析
7. AI Agent Server が結果を System Server に返却
8. System Server が結果を DB に保存
9. Frontend が対比表と詳細評価リストを表示
```

### 1.4 通常の特許クリアランスとの違い

- **機能の完全分離**: 通常の特許クリアランス機能とは独立した実装
- **専用 API エンドポイント**: `/keyword-clearance/execute` を新規作成
- **専用 Prompt Builder**: `KeywordClearancePromptBuilder` を新規作成
- **キーワードベース評価**: キーワードの有無を判定基準に含める
- **重要度ベースソート**: キーワードの重要度に基づいて結果を並び替え

---

## 2. アーキテクチャ設計

### 2.1 システム構成

```
┌─────────────┐
│   Frontend  │ (React/Vite)
│             │ - AI Agent選択UI
│             │ - キーワード入力フォーム（6カテゴリー）
│             │ - 特許番号CSVアップロード
│             │ - 対比表（サマリー表）表示
│             │ - 請求項・構成要件ごとの評価リスト表示
└──────┬──────┘
       │ REST API
       ↓
┌─────────────┐
│   System    │ (Node.js/Hono)
│   Server    │ - API Gateway
│             │ - Thread/Message管理
│             │ - タスク管理（KeywordClearanceTask）
└──────┬──────┘
       │ REST API
       ↓
┌─────────────┐
│ AI Agent    │ (Python/FastAPI)
│   Server    │ - Keyword Clearance AI Agent
│             │ - MCP Server呼び出し
└──────┬──────┘
       │ REST API
       ↓
┌─────────────┐
│ MCP Server  │ (Python/FastAPI)
│             │ - keyword-clearance() ツール
│             │ - キーワードベース特許分析
│             │ - JSON形式で結果返却
└─────────────┘
```

### 2.2 設計原則

- **統合 API 方式の採用**: Thread 内マルチ AI Agent 対応の統合メッセージ API を使用
- **AgentDispatcher パターン**: `agentType` に基づいて適切な AI Agent に処理を振り分け
- **同期処理パターン**: 特許構成表作成と同様の同期処理（ヒアリング不要）
- **関数型プログラミング**: サービス層は関数型で実装
- **機能分離**: 通常の特許クリアランス機能とは完全に分離
- **共通化**: 処理の使い回しができるところは共通化（BaseClearanceRepository など）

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

#### キーワード特許クリアランス実行フロー

```md
1. User: UI 上で「キーワード特許クリアランス」AI Agent を選択
2. User: キーワード情報を入力（記載名、カテゴリー、キーワード、重要度）
3. User: 対象特許番号リストの CSV ファイルをアップロード（必須）
4. Frontend: CSV ファイルを読み込み、特許番号リストをパース
5. Frontend → System Server: POST /api/threads/:threadId/messages
   {
   content: "キーワード特許クリアランス分析をお願いします",
   agentType: "KEYWORD_CLEARANCE",
   agentOptions: {
   keywords: [
   {
   title: "記載名",
   category: "MOLECULAR_STRUCTURE",
   keyword: {
   base: "ベースキーワード",
   topConcept: ["上位概念 1", "上位概念 2"],
   bottomConcept: ["下位概念 1", "下位概念 2"],
   synonym: ["同義語 1", "同義語 2"]
   },
   importance: 0.8
   }
   ],
   targetPatentNumbers: ["JP2021-123456", "JP2020-987654"],
   csvFileName: "patent_list.csv"
   }
   }
6. System Server:
   - ユーザーメッセージを DB に保存
   - AgentDispatcher が agentType に基づいて Keyword Clearance 処理を実行
   - AI Agent Server に実行リクエスト送信: POST /keyword-clearance/execute
7. AI Agent Server:
   - タスク作成（KeywordClearanceTask）
   - MCP Server の /api/v1/mcp/patent/keyword-clearance を呼び出し（同期処理）
8. MCP Server:
   - キーワードが一切含まれない場合は × として判定
   - キーワードが含まれる場合は、キーワードを軸に特許クリアランスを実行
   - 各対象特許をキーワードベースで分析（Azure OpenAI 利用）
   - 一致可能性を算出（キーワードの有無を判定基準に含める）
   - 重要度に基づいて結果をソート
   - レスポンス返却
9. AI Agent Server:
   - 結果を受け取り、タスクを完了状態に更新
   - System Server に結果を返却
10. System Server:
    - 結果を DB に保存
    - AI メッセージを作成（"キーワード特許クリアランス分析が完了しました"）
    - Frontend に応答
11. Frontend:
    - AI メッセージを表示
    - 対比表（サマリー表）をテーブル形式で表示
    - 請求項・構成要件ごとの評価リストを表示
```

### 3.3 シーケンス図

```mermaid
sequenceDiagram
    actor User
    participant Frontend
    participant SystemServer as System Server<br/>(AgentDispatcher)
    participant AIServer as AI Agent Server
    participant MCPServer as MCP Server

    Note over User,MCPServer: キーワード特許クリアランス実行フロー

    User->>Frontend: 1. AI Agent選択「キーワード特許クリアランス」
    User->>Frontend: 2. キーワード情報入力<br/>3. 特許番号CSVファイルアップロード
    Frontend->>Frontend: 4. CSVファイルをパース<br/>特許番号リスト抽出
    Frontend->>SystemServer: 5. POST /api/threads/:threadId/messages<br/>{content, agentType: KEYWORD_CLEARANCE,<br/>agentOptions: {keywords, targetPatentNumbers}}

    SystemServer->>SystemServer: 6. ユーザーメッセージをDB保存
    SystemServer->>SystemServer: 7. AgentDispatcher起動<br/>agentTypeに基づいて振り分け

    SystemServer->>AIServer: 8. POST /keyword-clearance/execute<br/>{userId, threadId, keywords, targetPatentNumbers}

    AIServer->>AIServer: 9. タスク作成<br/>KeywordClearanceTask

    AIServer->>MCPServer: 10. POST /api/v1/mcp/patent/keyword-clearance<br/>{invention_claims, keywords, target_patent_numbers}

    MCPServer->>MCPServer: 11. キーワードチェック<br/>（キーワードが含まれない場合は×判定）
    MCPServer->>MCPServer: 12. キーワードベースで各特許を分析<br/>(Azure OpenAI利用)
    MCPServer->>MCPServer: 13. 一致可能性算出<br/>重要度ベースでソート

    MCPServer-->>AIServer: 14. レスポンス返却<br/>{summary_table, claim_evaluations, ...}

    AIServer->>AIServer: 15. タスク完了<br/>結果保存

    AIServer-->>SystemServer: 16. 結果返却<br/>{status: completed, ...}

    SystemServer->>SystemServer: 17. 結果をDB保存<br/>AIメッセージ作成

    SystemServer-->>Frontend: 18. AIメッセージ表示<br/>対比表データ送信

    Frontend->>Frontend: 19. 対比表（サマリー表）表示<br/>請求項・構成要件ごとの評価リスト表示

    Frontend-->>User: 20. 結果表示
```

---

## 4. データモデル設計

### 4.1 KeywordClearanceTask (PostgreSQL)

```prisma
/* キーワード特許クリアランスのステータス */
enum KeywordClearanceStatus {
  PROCESSING  // 処理中
  COMPLETED   // 完了
  ERROR       // エラー
}

/* キーワード特許クリアランスタスク */
model KeywordClearanceTask {
  keywordClearanceTaskId String @id @default(uuid(7))
  threadId String
  userId String
  taskId String @unique

  // 入力データ
  keywords Json  // キーワード情報のリスト（JSON形式）
  targetPatentNumbers String[]  // クリアランス対象特許番号リスト
  csvFileName String?  // アップロードされたCSVファイル名（オプション）

  // ステータス
  status KeywordClearanceStatus @default(PROCESSING)

  // 分析結果
  summaryTable Json?  // 対比表（サマリー表）データ（JSON形式）
  claimEvaluations Json?  // 請求項・構成要件ごとの評価リスト（JSON形式）
  totalPatents Int?  // 分析した特許の総数
  matchCount Int?  // 一致可能性あり（○）の特許数
  uncertainCount Int?  // 不確実（△）の特許数
  mismatchCount Int?  // 不一致（×）の特許数

  // エラー情報
  errorMessage String?
  errorDetails String?

  // 処理時間
  processingTimeMs Int?

  // タイムスタンプ
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt

  @@map("keyword_clearance_task")

  // Relation関係
  thread Thread @relation(fields: [threadId], references: [threadId], onDelete: Cascade)
  user User @relation(fields: [userId], references: [userId], onDelete: Cascade)

  @@index([threadId])
  @@index([userId])
  @@index([status])
}
```

### 4.2 キーワードデータ構造

```typescript
enum ClearanceCategory {
  MOLECULAR_STRUCTURE = "MOLECULAR_STRUCTURE", // 分子構造
  COMPOSITION = "COMPOSITION", // 組成
  MORPHOLOGICAL_STRUCTURE = "MORPHOLOGICAL_STRUCTURE", // 形態・外観構造
  PROPERTY = "PROPERTY", // 物性・特性
  PROCESS = "PROCESS", // 製法
  OTHER = "OTHER", // その他
}

interface KeywordClearance {
  title: string; // 記載名
  category: ClearanceCategory; // カテゴリー
  keyword: {
    base: string; // ベースキーワード
    topConcept: string[]; // 上位概念
    bottomConcept: string[]; // 下位概念
    synonym: string[]; // 同義語
  };
  importance: number; // 重要度（0.0-1.0）
}

type KeywordClearanceRequest = KeywordClearance[];
```

### 4.3 対比表（サマリー表）データ構造

```typescript
interface SummaryTableItem {
  patent_number: string; // 特許番号
  patent_code: string; // 特許コード
  patent_title: string; // 特許の名称
  overall_judgment: "○" | "△" | "×"; // 総合判定
  judgment_reason: string; // 総合判定理由
  matched_keywords: string[]; // 一致したキーワード
  matched_locations: string[]; // キーワードが含まれていた箇所
  google_patents_url: string; // Google Patents URL
  importance_score: number; // 重要度スコア（重要度の合計）
}
```

### 4.4 請求項・構成要件ごとの評価リストデータ構造

```typescript
interface ClaimEvaluationItem {
  patent_number: string; // 特許番号
  claim_number: string; // 請求項番号
  claim_content: string; // 請求項内容
  claim_item_evaluations: ClaimItemEvaluation[]; // 構成要件ごとの評価
}

interface ClaimItemEvaluation {
  item_number: string; // 構成要件番号
  item_description: string; // 構成要件の説明
  evaluation: "○" | "△" | "×"; // 評価基準
  base_keyword: string; // ベースキーワード
  matched_word: string; // 請求項の要件に含まれている具体的なキーワード
  explanation: string; // 説明
  // ○の場合: 含まれている特許箇所
  // △の場合: 何のワードが含まれていないので判定できないか
  // ×の場合: 記載なし
}
```

---

## 5. API 設計

### 5.1 System Server API（統合 API 方式）

#### 5.1.1 統合メッセージ API（メイン）

**Endpoint**: `POST /api/threads/:threadId/messages`

**Request Body**:

```typescript
interface SendMessageRequest {
  content: string; // ユーザーメッセージ
  agentType: AIAgentType; // "KEYWORD_CLEARANCE"
  agentOptions?: {
    keywords?: KeywordClearance[]; // キーワード情報のリスト
    targetPatentNumbers?: string[]; // 対象特許番号リスト（CSVからパースして抽出、必須）
    csvFileName?: string; // アップロードされたCSVファイル名（オプション）
  };
}

enum AIAgentType {
  CHAT_AI = "CHAT_AI",
  DEEP_RESEARCH = "DEEP_RESEARCH",
  PATENT_SEARCH = "PATENT_SEARCH",
  PATENT_WORD_SEARCH = "PATENT_WORD_SEARCH",
  PATENT_STRUCTURE_TABLE = "PATENT_STRUCTURE_TABLE",
  PATENT_CLEARANCE = "PATENT_CLEARANCE",
  KEYWORD_CLEARANCE = "KEYWORD_CLEARANCE", // 追加
}
```

**Response**:

```typescript
interface SendMessageResponse {
  userMessage: MessageRes; // 保存されたユーザーメッセージ
  aiMessage?: MessageRes; // AI の即座の応答
  taskId?: string; // タスク ID
  status: "completed" | "processing" | "error";
}
```

#### 5.1.2 AgentDispatcher の Keyword Clearance 処理

**実装**: `system-server/src/services/agentDispatcher.ts`

```typescript
case AIAgentType.KEYWORD_CLEARANCE:
  return await this.processKeywordClearance(
    threadId,
    userId,
    content,
    options?.keywords,
    options?.targetPatentNumbers
  );

private async processKeywordClearance(
  threadId: string,
  userId: string,
  content: string,
  keywords?: KeywordClearance[],
  targetPatentNumbers?: string[]
): Promise<AgentProcessResult> {
  try {
    if (!keywords || keywords.length === 0) {
      throw new Error("キーワード情報が指定されていません");
    }
    if (!targetPatentNumbers || targetPatentNumbers.length === 0) {
      throw new Error("対象特許番号リストが指定されていません");
    }

    // キーワード特許クリアランス処理を実行（同期処理）
    const result = await executeKeywordClearance(
      threadId,
      userId,
      keywords,
      targetPatentNumbers
    );

    if (result.status === "completed") {
      const totalPatents = result.totalPatents || 0;
      const matchCount = result.matchCount || 0;
      const aiResponse = `キーワード特許クリアランス分析が完了しました。\n\n📊 分析特許数: ${totalPatents}件\n✅ 一致可能性あり（○）: ${matchCount}件\n⚠️ 不確実（△）: ${result.uncertainCount || 0}件\n❌ 不一致（×）: ${result.mismatchCount || 0}件\n\n詳細は対比表と評価リストをご確認ください。`;

      return {
        aiResponse,
        taskId: result.taskId,
        status: "completed",
      };
    } else {
      throw new Error(
        result.errorMessage || "キーワード特許クリアランス分析に失敗しました"
      );
    }
  } catch (error) {
    console.error("Keyword Clearance処理エラー:", error);
    throw new Error(
      `キーワード特許クリアランス処理に失敗しました: ${
        error instanceof Error ? error.message : "Unknown error"
      }`
    );
  }
}
```

### 5.2 AI Agent Server API

#### 5.2.1 キーワード特許クリアランス実行

**Endpoint**: `POST /keyword-clearance/execute`

**Request Body**:

```python
class KeywordClearanceRequest(BaseModel):
    task_id: str
    thread_id: str
    user_id: str
    keywords: list[KeywordClearanceSchema]  # キーワード情報のリスト
    target_patent_numbers: list[str]  # 対象特許番号リスト
    temperature: float = 0.1  # 温度パラメータ

class KeywordClearanceSchema(BaseModel):
    title: str  # 記載名
    category: str  # カテゴリー（MOLECULAR_STRUCTURE, COMPOSITION, など）
    keyword: KeywordSchema
    importance: float  # 重要度（0.0-1.0）

class KeywordSchema(BaseModel):
    base: str  # ベースキーワード
    top_concept: list[str]  # 上位概念
    bottom_concept: list[str]  # 下位概念
    synonym: list[str]  # 同義語
```

**Response**:

```python
class KeywordClearanceResponse(BaseModel):
    status: str  # "completed" | "error"
    message: str
    task_id: str
    thread_id: str
    summary_table: list[SummaryTableItemSchema] | None = None  # 対比表（サマリー表）
    claim_evaluations: list[ClaimEvaluationItemSchema] | None = None  # 請求項・構成要件ごとの評価リスト
    total_patents: int | None = None
    match_count: int | None = None  # 一致可能性あり（○）の特許数
    uncertain_count: int | None = None  # 不確実（△）の特許数
    mismatch_count: int | None = None  # 不一致（×）の特許数
    error_message: str | None = None
```

### 5.3 MCP Server API

#### 5.3.1 キーワード特許クリアランス分析

**Endpoint**: `POST /api/v1/mcp/patent/keyword-clearance`

**Request Body**:

```python
class KeywordClearanceRequest(BaseModel):
    invention_claims: str  # 発明製品の請求項（オプション、キーワードのみで評価する場合は空文字列）
    keywords: list[KeywordClearanceSchema]  # キーワード情報のリスト
    target_patent_numbers: list[str]  # 対象特許番号リスト
    temperature: float = 0.1  # 温度パラメータ
```

**Response**:

```python
class KeywordClearanceResponse(BaseModel):
    summary_table: list[SummaryTableItemSchema]  # 対比表（サマリー表）
    claim_evaluations: list[ClaimEvaluationItemSchema]  # 請求項・構成要件ごとの評価リスト
    total_patents: int  # 分析した特許の総数
    match_count: int  # 一致可能性あり（○）の特許数
    uncertain_count: int  # 不確実（△）の特許数
    mismatch_count: int  # 不一致（×）の特許数
```

---

## 6. UI 設計

### 6.1 AI Agent 選択 UI

**場所**: `frontend/src/components/pages/talk-room/parts/agent-selector/`

**追加項目**:

```typescript
<SelectItem value="KEYWORD_CLEARANCE">🔑 キーワード特許クリアランス</SelectItem>
```

**Enum 更新**: `frontend/src/types/enum/AIAgentType.ts`

```typescript
export enum AIAgentType {
  CHAT_AI = "CHAT_AI",
  DEEP_RESEARCH = "DEEP_RESEARCH",
  PATENT_SEARCH = "PATENT_SEARCH",
  PATENT_WORD_SEARCH = "PATENT_WORD_SEARCH",
  PATENT_STRUCTURE_TABLE = "PATENT_STRUCTURE_TABLE",
  PATENT_CLEARANCE = "PATENT_CLEARANCE",
  KEYWORD_CLEARANCE = "KEYWORD_CLEARANCE", // 追加
}

export const AI_AGENT_TYPE_LABELS: Record<AIAgentType, string> = {
  // ... 既存のラベル ...
  [AIAgentType.KEYWORD_CLEARANCE]: "🔑 キーワード特許クリアランス",
};
```

### 6.2 キーワード入力フォーム UI

**場所**: `frontend/src/components/pages/talk-room/parts/keyword-clearance-input/`

**主要機能**:

- **キーワード入力フォーム**:
  - 記載名入力（Free Input な Text 入力フォーム）
  - 特徴選択（6 つのカテゴリーから Pull Down で選択）
    - [分子構造], [組成], [形態・外観構造], [物性・特性], [製法], [その他]
  - キーワード入力:
    - ベース: Free Input な Text 入力フォーム
    - 上位概念: Free Input な Text 入力フォーム（複数入力可）
    - 下位概念: Free Input な Text 入力フォーム（複数入力可）
    - 同義語: Free Input な Text 入力フォーム（複数入力可）
  - 重要度入力（小数点で指定可能、0.0-1.0）
- **キーワード追加ボタン**: 複数のキーワードを追加可能
- **対象特許番号リストの CSV ファイルアップロード**（必須）
- **クリアランス分析実行ボタン**

### 6.3 対比表（サマリー表）表示コンポーネント

**場所**: `frontend/src/components/pages/talk-room/parts/keyword-clearance-summary-table/`

**主要機能**:

- 対比表（サマリー表）テーブル表示
  - 特許番号、特許名、総合判定（○/△/×）、総合判定理由、一致したキーワード、重要度スコア
- 総合判定バッジ（色分け: ○=緑、△=黄、×=赤）
- 統計情報バッジ（総特許数、○/△/× の件数）
- 重要度スコアでソート（降順）

### 6.4 請求項・構成要件ごとの評価リスト表示コンポーネント

**場所**: `frontend/src/components/pages/talk-room/parts/keyword-clearance-claim-evaluations/`

**主要機能**:

- 請求項・構成要件ごとの評価リスト表示
  - 特許番号、請求項番号、請求項内容
  - 構成要件ごとの評価:
    - 構成要件番号、構成要件の説明
    - 評価基準（○/△/×）
    - ベースキーワード
    - マッチしたワード
    - 説明（○ の場合: 含まれている特許箇所、△ の場合: 判定できない理由、× の場合: 記載なし）

---

## 7. Prompt Builder 設計

### 7.1 KeywordClearancePromptBuilder

**ファイル**: `mcp-server/app/api/application/prompt_builders/patent/keyword_clearance_prompt_builder.py`

**用途**: キーワードを軸に特許クリアランス分析を実行するためのプロンプトを構築します。

**主な機能**:

- キーワード情報（ベース、上位概念、下位概念、同義語）を整理
- キーワードが請求項の要件内容の文中に含まれているかを判定
- 判定できない修飾語がある場合は △ と判定
- キーワードが一切含まれない場合は × と判定
- 総合判定理由を生成

**評価基準**:

- **○（一致可能性あり）**: 入力に記載したワードが請求項の要件内容の文中に含まれている場合で、かつ、その要件内容の文中に"判定できない修飾語が無い場合"
- **×（不一致）**: 入力に記載したワードが請求項の要件内容の文中に含まれていない場合
- **△（不確実）**: ○、× 以外の場合

**出力形式**:

```json
{
  "summary_table": [
    {
      "patent_number": "特許番号",
      "patent_code": "特許コード",
      "patent_title": "特許の名称",
      "overall_judgment": "○",
      "judgment_reason": "総合判定理由",
      "matched_keywords": ["一致したキーワード1", "一致したキーワード2"],
      "matched_locations": ["請求項1", "請求項2の構成要件1"],
      "google_patents_url": "https://patents.google.com/...",
      "importance_score": 1.5
    }
  ],
  "claim_evaluations": [
    {
      "patent_number": "特許番号",
      "claim_number": "1",
      "claim_content": "請求項の詳細内容",
      "claim_item_evaluations": [
        {
          "item_number": "1",
          "item_description": "構成要件の説明",
          "evaluation": "○",
          "base_keyword": "ベースキーワード",
          "matched_word": "請求項の要件に含まれている具体的なキーワード",
          "explanation": "含まれている特許箇所"
        }
      ]
    }
  ]
}
```

---

## 8. エラーハンドリング

### 8.1 エラー種別と対応

#### 8.1.1 キーワード未入力エラー

**エラーコード**: `KEYWORDS_REQUIRED`

**原因**: キーワード情報が入力されていない

**対応**:

- Frontend でのバリデーション: キーワードが入力されていない場合、実行ボタンを無効化
- ユーザーへの通知: "キーワード情報を入力してください。"

#### 8.1.2 特許番号不正エラー

**エラーコード**: `INVALID_PATENT_NUMBER`

**原因**: 特許番号の形式が不正、存在しない特許番号

**対応**:

- HTTP 404 エラー: "指定された特許番号のデータが見つかりませんでした。"
- 詳細なエラーメッセージと確認事項を表示

#### 8.1.3 タイムアウトエラー

**エラーコード**: `KEYWORD_CLEARANCE_TIMEOUT`

**原因**: 対象特許数が多すぎる、分析処理に時間がかかりすぎる

**対応**:

- System Server 側: 30 分タイムアウト
- AI Agent Server 側: バッチ単位で 5 分タイムアウト
- エラーメッセージ: "処理がタイムアウトしました。対象特許数を減らしてお試しください（推奨: 20 件以下）"

---

## 9. Feature フラグ

### 9.1 環境変数設定

**Frontend**: `.env`

```bash
# キーワード特許クリアランス機能の有効/無効
VITE_KEYWORD_CLEARANCE_FEATURE=true
```

**System Server**: `.env`

```bash
# キーワード特許クリアランス機能の有効/無効
KEYWORD_CLEARANCE_FEATURE=true
```

### 9.2 実装

**Frontend**: `frontend/src/types/enum/AIAgentType.ts`

```typescript
import { KEYWORD_CLEARANCE_FEATURE } from "@/constants/env";

export const keywordClearanceFeatureEnabled =
  KEYWORD_CLEARANCE_FEATURE === "true";

// AI Agent Type の選択肢に追加
if (keywordClearanceFeatureEnabled) {
  // KEYWORD_CLEARANCE を追加
}
```

**System Server**: `system-server/src/services/agentDispatcher.ts`

```typescript
if (process.env.KEYWORD_CLEARANCE_FEATURE === "true") {
  case AIAgentType.KEYWORD_CLEARANCE:
    return await this.processKeywordClearance(...);
}
```

---

## 10. 実装タスク

### Phase 1: データベース設計・マイグレーション

**優先度**: 最高

- [ ] Prisma スキーマに `KeywordClearanceTask` モデル追加
- [ ] `KeywordClearanceStatus` enum 追加
- [ ] マイグレーションファイル作成・実行
- [ ] User/Thread とのリレーション設定

**成果物**: `system-server/src/vendors/prisma/schema.prisma` (更新)、マイグレーションファイル

---

### Phase 2: MCP Server 実装

**優先度**: 最高

#### 2.1 Prompt Builder 実装

- [ ] `app/api/application/prompt_builders/patent/keyword_clearance_prompt_builder.py` 作成
  - キーワードベースの評価プロンプトを構築

#### 2.2 Repository 実装

- [ ] `app/api/infra/repositories/mcp/patent/keyword_clearance_repository.py` 作成
  - `BaseClearanceRepository` を継承
  - キーワードベースの分析ロジックを実装

#### 2.3 Usecase 実装

- [ ] `app/api/application/usecases/mcp/patent/keyword_clearance_usecase.py` 作成

#### 2.4 API 実装

- [ ] `app/api/api_v1/mcp/routers/patent.py` に `keyword-clearance` エンドポイント追加

#### 2.5 スキーマ定義

- [ ] `app/api/presentation/request/mcp/patent/keyword_clearance_request.py` 作成
- [ ] `app/api/presentation/response/mcp/patent/keyword_clearance_response.py` 作成

**成果物**: MCP Server 実装一式、ユニットテスト

---

### Phase 3: AI Agent Server 実装

**優先度**: 高

#### 3.1 サービス層実装

- [ ] `services/keyword_clearance_service.py` 作成
  - タスク管理関数（`create_task`, `get_task`, `update_task_status`）
  - MCP Server 呼び出し関数（`call_mcp_keyword_clearance`）
  - クリアランス実行関数（`execute_keyword_clearance_analysis`）

#### 3.2 API 実装

- [ ] `api/routes/keyword_clearance.py` 作成
  - `POST /keyword-clearance/execute` エンドポイント
  - `GET /keyword-clearance/tasks/{task_id}` エンドポイント

#### 3.3 スキーマ定義

- [ ] `scheme/req/keyword_clearance_request.py` 作成
- [ ] `scheme/res/keyword_clearance_response.py` 作成

**成果物**: AI Agent Server 実装一式、ユニットテスト

---

### Phase 4: System Server 実装（統合 API 対応）

**優先度**: 高

#### 4.1 AgentDispatcher 拡張

- [ ] `src/services/agentDispatcher.ts` 更新
  - `processKeywordClearance()` メソッド追加
  - `AIAgentType.KEYWORD_CLEARANCE` case 追加

#### 4.2 サービス層実装

- [ ] `src/services/keywordClearance.ts` 作成
  - `executeKeywordClearance()` 関数（同期処理）
  - AI Agent Server 呼び出し関数
  - タスク結果取得関数

#### 4.3 型定義

- [ ] `src/types/enum/AIAgentType.ts` 更新
- [ ] `src/types/entity/KeywordClearanceTask.ts` 作成
- [ ] `src/types/enum/KeywordClearanceStatus.ts` 作成

**成果物**: AgentDispatcher 拡張、Keyword Clearance サービス層実装、統合テスト

---

### Phase 5: Frontend 実装

**優先度**: 高

#### 5.1 型定義

- [ ] `src/types/enum/AIAgentType.ts` 更新
- [ ] `src/types/entity/KeywordClearanceTask.ts` 作成

#### 5.2 コンポーネント実装

- [ ] `src/components/pages/talk-room/parts/agent-selector/index.tsx` 更新
- [ ] `src/components/pages/talk-room/parts/keyword-clearance-input/index.tsx` 作成
  - キーワード入力フォーム（6 カテゴリー対応）
  - CSV ファイルアップロード機能
  - CSV パース処理（特許番号リスト抽出）
  - バリデーション
- [ ] `src/components/pages/talk-room/parts/keyword-clearance-summary-table/index.tsx` 作成
- [ ] `src/components/pages/talk-room/parts/keyword-clearance-claim-evaluations/index.tsx` 作成

#### 5.3 Feature フラグ実装

- [ ] `src/constants/env.ts` に `KEYWORD_CLEARANCE_FEATURE` 追加
- [ ] Feature フラグに基づいて UI の表示/非表示を制御

**成果物**: Frontend 統合 API 対応、コンポーネントテスト

---

### Phase 6: テスト・ドキュメント

**優先度**: 中

- [ ] AI Agent Server ユニットテスト
- [ ] System Server 統合テスト
- [ ] E2E テスト
- [ ] `CLAUDE.md` 更新

**成果物**: テストコード一式、ドキュメント

---

## 11. まとめ

本設計書では、キーワード特許クリアランス AI Agent 機能の詳細設計を定義しました。

### 11.1 主要な設計ポイント

1. **統合 API 方式の採用**: Thread 内マルチ AI Agent 対応
2. **AgentDispatcher パターン**: `agentType` ベースの処理振り分け
3. **同期処理パターン**: 特許構成表作成と同様の同期処理
4. **機能分離**: 通常の特許クリアランス機能とは完全に分離
5. **共通化**: 処理の使い回しができるところは共通化（BaseClearanceRepository など）
6. **キーワードベース評価**: キーワードの有無を判定基準に含める
7. **重要度ベースソート**: キーワードの重要度に基づいて結果を並び替え

### 11.2 実装の優先順位

1. **Phase 1-2**: データベース・MCP Server (最高優先度)
2. **Phase 3-4**: AI Agent Server・System Server (高優先度)
3. **Phase 5**: Frontend (高優先度)
4. **Phase 6**: テスト・ドキュメント (中優先度)

### 11.3 成功基準

- ✅ 統合 API（`POST /api/threads/:threadId/messages`）でキーワード特許クリアランスを実行できる
- ✅ 1 つの Thread 内で通常の特許クリアランスとキーワード特許クリアランスを切り替えて使用できる
- ✅ ユーザーがキーワード情報（記載名、カテゴリー、キーワード、重要度）を入力できる
- ✅ ユーザーが対象特許番号リストの CSV ファイルをアップロードできる（必須）
- ✅ キーワードが一切含まれない場合は × として判定される
- ✅ キーワードが含まれる場合は、キーワードを軸に特許クリアランスが実行される
- ✅ 対比表（サマリー表）がテーブル形式で見やすく表示される
- ✅ 請求項・構成要件ごとの評価リストが表示される
- ✅ 重要度に基づいて結果がソートされる
- ✅ Feature フラグで ON/OFF できる
- ✅ エラーが適切にハンドリングされ、ユーザーに通知される
- ✅ AgentDispatcher による処理振り分けが正しく動作する
- ✅ 既存の AI Agent 機能と共存できる

この設計に基づいて段階的に実装を進めることで、統合 API 方式に準拠した高品質なキーワード特許クリアランス AI Agent 機能を実現します。

---

## 12. 付録

### 12.1 参考資料

- **要件書**: `docs/requirements/patent/keyword-clearance.md`
- **特許クリアランス設計書**: `docs/spec-driven-dev/patent/patent-clearance.md`
- **特許クリアランス処理フロー分析**: `docs/analysis/patent-clearance-flow-analysis.md`
- **特許クリアランス Prompt Builder 分析**: `docs/analysis/patent-clearance-prompt-builders.md`

### 12.2 用語集

- **キーワード特許クリアランス**: キーワードを軸に特許クリアランスを実施する機能
- **ベースキーワード**: 製品特長を表す基本となるキーワード
- **上位概念**: ベースキーワードのより抽象的な概念
- **下位概念**: ベースキーワードのより具体的な概念
- **同義語**: ベースキーワードと同じ意味を持つ語
- **重要度**: キーワードが請求項要件に含まれている場合に、特許クリアランス結果の出力表の中で"より上位"に出現させるための値
- **総合判定**: キーワードベースの評価結果（○/△/×）

### 12.3 改訂履歴

| バージョン | 日付       | 変更内容 | 担当者      |
| ---------- | ---------- | -------- | ----------- |
| 1.0        | 2025-12-12 | 初版作成 | Claude Code |
