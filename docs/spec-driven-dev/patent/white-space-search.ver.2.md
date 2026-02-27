# 特許ホワイトスペース探索 AI Agent Ver.2 機能 設計書

- 作成日: 2025-12-16
- 対応要件書: `docs/requirements/patent/white-space-search.ver.2.md`

## 1. 概要

### 1.1 目的

特許出願する際に、発明内容の新規性を確認するための AI Agent 機能 Ver.2 を提供します。
Ver.2 では、比較表形式で仮請求項の構成要件と既存特許の対応状況を視覚的に比較できる機能を提供します。

### 1.2 Ver.1 との主な違い

| 項目             | Ver.1                    | Ver.2                                                      |
| ---------------- | ------------------------ | ---------------------------------------------------------- |
| **出力形式**     | 新規性スコア（0-100 点） | 比較表（○/△/× 判定）                                       |
| **Step1 出力**   | 類似特許リスト           | 比較表（上位 1,000 件、○/△/× + 記載場所）                  |
| **Step2 出力**   | 新規性評価結果           | 比較表（上位 100 件、○/△/× + スコア(%) + 記載場所 + 根拠） |
| **判定基準**     | 新規性スコア             | ○（一致）/△（不確実）/×（不一致）                          |
| **構成要件分解** | なし                     | AI が仮請求項を構成要件に分解                              |
| **表示形式**     | テーブル（特許ごと）     | 比較表（構成要件 × 特許のマトリックス）                    |

### 1.3 主な機能

- **Step1: ホワイトスペース探索の概要リスト**: 類似特許上位 1,000 件に対して、構成要件ごとの ○/△/× 判定と記載場所を表示
- **Step2: ホワイトスペース探索の詳細リスト**: 上位 100 件に対して、スコア(%)と根拠を追加した詳細な比較表を表示
- **構成要件分解**: AI が仮請求項を構成要件（要件 1、要件 2…）に自動分解
- **比較表生成**: 行に構成要件、列に特許を配置したマトリックス形式の比較表
- **記載場所の明示**: 各判定の根拠となった特許文中の箇所（段落・請求項・項目）を特定

### 1.4 処理フロー概要

```
1. ユーザーが仮請求項リストを入力（Ver.1 と同じ）
2. Step1: AI Agent が類似特許を探索（上位1,000件）
3. Step1: 各特許に対して構成要件ごとの ○/△/× 判定と記載場所を抽出
4. Step1: 比較表を表示（構成要件 × 特許のマトリックス）
5. ユーザーが承認 or 仮請求項を修正して再検索
6. Step2: 上位100件に対して詳細な判定を実行
7. Step2: スコア(%)と根拠を追加した詳細比較表を表示
```

### 1.5 ホワイトスペース探索の背景

- 特許出願をする時に必要な機能であり、発明内容が特許出願として可能かどうかを確認する機能
- つまり、新規性があるかどうかを確認する機能
- Ver.2 では、構成要件レベルでの詳細な比較により、より精緻な新規性評価を実現

---

## 2. アーキテクチャ設計

### 2.1 システム構成

```
┌─────────────┐
│   Frontend  │ (React/Vite)
│             │ - AI Agent選択UI（Ver.2用）
│             │ - 仮請求項リスト入力フォーム
│             │ - Step1結果比較表（構成要件 × 特許）
│             │ - Step2結果詳細比較表（スコア・根拠付き）
└──────┬──────┘
       │ REST API
       ↓
┌─────────────┐
│   System    │ (Node.js/Hono)
│   Server    │ - API Gateway
│             │ - Thread/Message管理
│             │ - タスク管理（PatentWhitespaceV2Task）
│             │ - SSE進捗通知
└──────┬──────┘
       │ REST API
       ↓
┌─────────────┐
│ AI Agent    │ (Python/FastAPI)
│   Server    │ - Patent Whitespace V2 AI Agent
│             │ - MCP Server呼び出し（2段階）
│             │ - 進捗通知（SSE）
└──────┬──────┘
       │ REST API
       ↓
┌─────────────┐
│ MCP Server  │ (Python/FastAPI)
│             │ - whitespace-search-v2-phase1() ツール（Step1）
│             │ - whitespace-search-v2-phase2() ツール（Step2）
│             │ - Azure AI Search 統合
│             │ - Azure OpenAI 統合
└─────────────┘
```

### 2.2 設計原則

- **機能の完全分離**: Ver.1 と Ver.2 は機能として完全に分離（Feature Flag で ON/OFF）
- **統合 API 方式の採用**: Thread 内マルチ AI Agent 対応の統合メッセージ API を使用
- **AgentDispatcher パターン**: `agentType` に基づいて適切な AI Agent に処理を振り分け
- **非同期処理パターン**: SSE 進捗通知方式
- **2 段階ワークフロー**: Step1（概要リスト）→ ユーザー承認 → Step2（詳細リスト）
- **関数型プログラミング**: サービス層は関数型で実装
- **専用 API エンドポイント**: Ver.2 専用の API エンドポイントを新規作成
- **専用 Prompt Builder**: Ver.2 専用の Prompt Builder を新規作成
- **共通化**: 処理の使い回しができるところは共通化（BaseClearanceRepository など）

### 2.3 Feature Flag 設計

**環境変数**: `VITE_WHITESPACE_V2_FEATURE`（Frontend）、`WHITESPACE_V2_FEATURE`（Backend）

- **true**: Ver.2 機能を有効化
- **false**: Ver.2 機能を無効化（デフォルト）

**実装箇所**:

- Frontend: `frontend/src/constants/env.ts`
- System Server: 環境変数から読み込み
- AI Agent Server: 環境変数から読み込み

---

## 3. システムフロー

### 3.1 全体フロー

```
[User] → [Frontend] → [System Server] → [AI Agent Server] → [MCP Server]
                            ↓
                    [PostgreSQL]
                    (タスク状態管理)
                            ↓
                    [SSE通知]
                    (進捗リアルタイム表示)
```

### 3.2 2 段階ワークフロー

#### Step1: ホワイトスペース探索の概要リスト

```md
1. User: UI 上で「特許ホワイトスペース探索 Ver.2」AI Agent を選択
2. User: 仮請求項リストを入力（Ver.1 と同じ）
3. User: 「類似特許を探索」ボタンをクリック
4. Frontend: 入力バリデーション（最低 1 つの仮請求項が必要）
5. Frontend → System Server: POST /api/threads/:threadId/messages
   {
   content: "ホワイトスペース探索 Ver.2 をお願いします",
   agentType: "PATENT_WHITESPACE_V2",
   agentOptions: {
   provisionalClaims: ["仮請求項 1", "仮請求項 2", ...],
   phase: "STEP1_SEARCH"
   }
   }
6. System Server:
   - ユーザーメッセージを DB に保存
   - AgentDispatcher が agentType に基づいて Patent Whitespace V2 処理を実行
   - PatentWhitespaceV2Task 作成（status: STEP1_SEARCHING）
   - AI Agent Server に Step1 実行リクエスト送信: POST /patent-whitespace-v2/step1
7. AI Agent Server:
   - タスク作成
   - MCP Server の /api/v1/mcp/patent/whitespace-search-v2-phase1 を呼び出し
   - SSE で進捗通知: "類似特許を探索中..."
8. MCP Server:
   - Azure AI Search でベクトル検索実行（上位 1,000 件）
   - 各特許に対して構成要件ごとの ○/△/× 判定と記載場所を抽出
   - レスポンス返却
9. AI Agent Server:
   - 検索結果を受け取り
   - System Server に結果を返却（SSE: phase: "STEP1_COMPLETED"）
10. System Server:
    - PatentWhitespaceV2Task を更新（status: STEP1_COMPLETED, comparisonTable 保存）
    - AI メッセージを作成（"類似特許 1,000 件を発見しました。詳細分析を実行しますか？"）
    - Frontend に応答
11. Frontend:
    - AI メッセージを表示
    - 比較表を表示（構成要件 × 特許のマトリックス、○/△/× + 記載場所）
    - 「詳細分析を実行」ボタンを表示
    - 「仮請求項を修正して再検索」ボタンを表示
12. User: 比較表を確認
    - 承認: 「詳細分析を実行」ボタンをクリック → Step2 へ
    - 修正: 「仮請求項を修正して再検索」ボタンをクリック → Step1 の最初に戻る
```

#### Step2: ホワイトスペース探索の詳細リスト

```md
1. User: 「詳細分析を実行」ボタンをクリック
2. Frontend → System Server: POST /api/threads/:threadId/messages
   {
   content: "詳細分析を実行してください",
   agentType: "PATENT_WHITESPACE_V2",
   agentOptions: {
   phase: "STEP2_DETAILED",
   relatedTaskId: "xxxxxxxx" // Step1 のタスク ID
   }
   }
3. System Server:
   - ユーザーメッセージを DB に保存
   - Step1 の結果から上位 100 件を抽出
   - Step1 の比較表結果（構成要件分解・判定・記載場所を含む）を取得
   - PatentWhitespaceV2Task を更新（status: STEP2_PROCESSING）
   - AI Agent Server に Step2 実行リクエスト送信: POST /patent-whitespace-v2/step2
     - Step1 の比較表結果も一緒に送信
   - タイムアウト: 30 分（1800 秒）
4. AI Agent Server:
   - Step1 の結果から上位 100 件の特許番号リストを抽出
   - Step1 の比較表結果（構成要件分解・判定・記載場所を含む）を取得
   - **バッチ処理開始**: 20 件ずつに分割（例: 100 件 → 5 バッチ）
   - System Server に初期進捗通知（SSE）: バッチ情報送信
   - **バッチループ**:
     - バッチごとに進捗通知（SSE）: "バッチ X/Y を処理中... (20 件)"
     - Step1 の結果から該当バッチの比較結果を抽出
     - MCP Server の /api/v1/mcp/patent/whitespace-search-v2-phase2 を呼び出し（最大 20 件）
       - Step1 の比較表結果も一緒に送信
     - 結果をマージ
   - 全バッチ完了後、System Server に完了通知（SSE: phase: "STEP2_COMPLETED"）
5. MCP Server（各バッチ）:
   - **Step1 の結果を活用**:
     - 構成要件リスト（Step1 で既に分解済み）
     - ○/△/× 判定結果（Step1 で既に判定済み）
     - 記載場所（Step1 で既に抽出済み）
   - 各特許との技術的差異点を詳細に分析（Azure OpenAI 利用）
   - **スコア(%)を算出**（0-100%、Step1 の判定結果を基に算出）
   - **根拠を生成**（判定理由の詳細説明、Step1 の判定結果を基に生成）
   - 記載場所の再確認・補完（Step1 の記載場所を基に詳細化）
   - 比較表 JSON 生成
   - レスポンス返却
6. System Server:
   - **進捗通知受信**（SSE）: リアルタイムでバッチ進捗をメモリストアに保存
   - **SSE 接続**があれば Frontend に進捗通知を送信
   - PatentWhitespaceV2Task を更新（status: STEP2_COMPLETED, detailedComparisonTable 保存）
   - AI メッセージを作成（"詳細分析が完了しました。"）
   - Frontend に応答
7. Frontend:
   - **SSE 接続**（usePatentWhitespaceV2Progress hook）でリアルタイム進捗受信
   - **進捗表示 UI**: スピナー、プログレスバー、バッチ情報（X/Y 件、進捗%）
   - AI メッセージを表示
   - 詳細比較表を表示（構成要件 × 特許のマトリックス、○/△/× + スコア(%) + 記載場所 + 根拠）
8. User: 結果確認
   - 比較表を確認して新規性を評価
```

### 3.3 シーケンス図

```mermaid
sequenceDiagram
    actor User
    participant Frontend
    participant SystemServer as System Server<br/>(AgentDispatcher)
    participant AIServer as AI Agent Server
    participant MCPServer as MCP Server
    participant DB as PostgreSQL

    Note over User,DB: Step1: ホワイトスペース探索の概要リスト

    User->>Frontend: 1. AI Agent選択「ホワイトスペース探索 Ver.2」
    User->>Frontend: 2. 仮請求項リスト入力
    Frontend->>Frontend: 3. バリデーション
    Frontend->>SystemServer: 4. POST /api/threads/:threadId/messages<br/>{agentType: PATENT_WHITESPACE_V2, phase: STEP1_SEARCH}

    SystemServer->>DB: 5. PatentWhitespaceV2Task作成<br/>status: STEP1_SEARCHING
    SystemServer->>AIServer: 6. POST /patent-whitespace-v2/step1

    AIServer->>MCPServer: 7. POST /api/v1/mcp/patent/whitespace-search-v2-phase1<br/>{provisional_claims, top: 1000}

    MCPServer->>MCPServer: 8. Azure AI Searchで<br/>ベクトル検索実行
    MCPServer->>MCPServer: 9. 類似度上位1000件取得<br/>構成要件分解<br/>○/△/×判定と記載場所抽出

    MCPServer-->>AIServer: 10. レスポンス返却<br/>{comparison_table: {...}, total_count: 1000}

    AIServer->>SystemServer: 11. SSE進捗通知<br/>phase: STEP1_COMPLETED

    SystemServer->>DB: 12. PatentWhitespaceV2Task更新<br/>status: STEP1_COMPLETED
    SystemServer-->>Frontend: 13. 比較表データ送信

    Frontend->>Frontend: 14. 比較表表示（構成要件 × 特許）
    Frontend-->>User: 15. 「詳細分析を実行」ボタン表示

    Note over User,DB: Step2: ホワイトスペース探索の詳細リスト

    User->>Frontend: 16. 「詳細分析を実行」クリック
    Frontend->>SystemServer: 17. POST /api/threads/:threadId/messages<br/>{phase: STEP2_DETAILED, relatedTaskId}

    SystemServer->>DB: 18. Step1結果取得<br/>上位100件抽出<br/>PatentWhitespaceV2Task更新<br/>status: STEP2_PROCESSING
    SystemServer->>AIServer: 19. POST /patent-whitespace-v2/step2

    AIServer->>MCPServer: 20. POST /api/v1/mcp/patent/whitespace-search-v2-phase2<br/>{provisional_claims, target_patent_numbers}

    MCPServer->>MCPServer: 21. 構成要件リスト生成<br/>技術的差異点詳細分析<br/>スコア(%)算出<br/>根拠生成

    MCPServer-->>AIServer: 22. 詳細比較表JSON返却<br/>{comparison_table: {...}, total_patents: 100}

    AIServer->>SystemServer: 23. SSE進捗通知<br/>phase: STEP2_COMPLETED

    SystemServer->>DB: 24. PatentWhitespaceV2Task更新<br/>status: STEP2_COMPLETED
    SystemServer-->>Frontend: 25. 詳細比較表データ送信

    Frontend->>Frontend: 26. 詳細比較表表示
    Frontend-->>User: 27. 結果表示
```

---

## 4. データモデル設計

### 4.1 PatentWhitespaceV2Task (PostgreSQL)

```prisma
/* 特許ホワイトスペース探索 Ver.2 のステータス */
enum PatentWhitespaceV2Status {
  STEP1_SEARCHING     // Step1: 類似特許探索中
  STEP1_COMPLETED     // Step1: 類似特許探索完了（ユーザー承認待ち）
  STEP2_PROCESSING    // Step2: 詳細分析処理中
  STEP2_COMPLETED     // Step2: 詳細分析完了
  ERROR               // エラー
}

/* 特許ホワイトスペース探索 Ver.2 タスク */
model PatentWhitespaceV2Task {
  patentWhitespaceV2TaskId String @id @default(uuid(7)) // UUID v7を指定する。
  threadId String // スレッドを特定するための外部キー
  userId String // ユーザーを特定するための外部キー
  taskId String @unique // AI Agent Serverから送信されるタスクID

  // 入力データ
  provisionalClaims String[] // 仮請求項リスト

  // ステータス
  status PatentWhitespaceV2Status @default(STEP1_SEARCHING) // タスクのステータス

  // Step1結果（概要リスト）
  comparisonTable Json? // 比較表データ（JSON形式）
  /*
  {
    "provisional_claims": [
      {
        "claim_number": "1",
        "claim_content": "仮請求項1の内容",
        "claim_items": [
          {
            "item_number": "1",
            "item_description": "構成要件1の説明"
          },
          {
            "item_number": "2",
            "item_description": "構成要件2の説明"
          }
        ]
      }
    ],
    "patents": [
      {
        "patent_number": "JP2024-123456",
        "patent_title": "...",
        "comparison_results": [
          {
            "claim_number": "1",
            "claim_item_number": "1",
            "judgment": "○", // "○" | "△" | "×"
            "reference_location": "請求項1、段落[0010]"
          }
        ]
      }
    ],
    "total_count": 1000
  }
  */

  // Step2結果（詳細リスト）
  detailedComparisonTable Json? // 詳細比較表データ（JSON形式）
  /*
  {
    "provisional_claims": [...], // Step1と同じ構造
    "patents": [
      {
        "patent_number": "JP2024-123456",
        "patent_title": "...",
        "comparison_results": [
          {
            "claim_number": "1",
            "claim_item_number": "1",
            "judgment": "○", // "○" | "△" | "×"
            "score": 85, // 0-100%
            "reference_location": "請求項1、段落[0010]",
            "rationale": "判定の根拠となる詳細な説明..."
          }
        ]
      }
    ],
    "total_count": 100
  }
  */

  // 統計情報
  totalPatents Int? // 分析した特許の総数
  matchCount Int? // 一致（○）の数
  uncertainCount Int? // 不確実（△）の数
  mismatchCount Int? // 不一致（×）の数

  // エラー情報
  errorMessage String? // エラーメッセージ
  errorDetails String? // エラー詳細

  // 処理時間
  processingTimeMs Int? // 処理時間（ミリ秒）

  // タイムスタンプ
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt @default(now())

  @@map("patent_whitespace_v2_task") // テーブル名を指定する。

  // Relation関係
  thread Thread @relation(fields: [threadId], references: [threadId], onDelete: Cascade)
  user User @relation(fields: [userId], references: [userId], onDelete: Cascade)

  @@index([threadId])
  @@index([userId])
  @@index([status])
}
```

### 4.2 判定基準

#### ○（一致）

- ユーザーが入力した請求項の構成要件の文章が特許の下記文章と一致すると AI が判断した場合に付与される
- 参照箇所: 1)請求項、2)本文を見なければわからない請求項の補足情報

#### ×（不一致）

- ユーザーが入力した請求項の構成要件の文章が特許の 1)請求項、2)本文を見なければわからない請求項の補足情報と比較して一致しないと AI が判断した場合に付与される

#### △（不確実）

- ○、× 以外の場合
- 例として以下の条件に該当し、要件との一致が確定できない場合に付与される:
  1. パラメータや数値情報が不明瞭で一致可否が判断困難な場合
  2. 特許中に特殊または未知の表現が含まれる場合
  3. 実施例や明細書を参照しても要件との対応が特定しづらい場合
  4. AI による判断根拠の抽出が不十分な場合

### 4.3 データ構造（TypeScript 型定義）

```typescript
interface PatentWhitespaceV2Task {
  // 基本情報
  patentWhitespaceV2TaskId: string;
  threadId: string;
  userId: string;
  taskId: string;

  // 入力データ
  provisionalClaims: string[];

  // ステータス
  status: PatentWhitespaceV2Status;

  // Step1結果（概要リスト）
  comparisonTable?: {
    provisional_claims: {
      claim_number: string;
      claim_content: string;
      claim_items: {
        item_number: string;
        item_description: string;
      }[];
    }[];
    patents: {
      patent_number: string;
      patent_title: string;
      comparison_results: {
        claim_number: string;
        claim_item_number: string;
        judgment: "○" | "△" | "×";
        reference_location: string;
      }[];
    }[];
    total_count: number;
  };

  // Step2結果（詳細リスト）
  detailedComparisonTable?: {
    provisional_claims: {
      claim_number: string;
      claim_content: string;
      claim_items: {
        item_number: string;
        item_description: string;
      }[];
    }[];
    patents: {
      patent_number: string;
      patent_title: string;
      comparison_results: {
        claim_number: string;
        claim_item_number: string;
        judgment: "○" | "△" | "×";
        score: number; // 0-100%
        reference_location: string;
        rationale: string;
      }[];
    }[];
    total_count: number;
  };

  // 統計情報
  totalPatents?: number;
  matchCount?: number;
  uncertainCount?: number;
  mismatchCount?: number;

  // エラー情報
  errorMessage?: string;
  errorDetails?: string;

  // 処理時間
  processingTimeMs?: number;

  // タイムスタンプ
  createdAt: Date;
  updatedAt: Date;
}

enum PatentWhitespaceV2Status {
  STEP1_SEARCHING = "STEP1_SEARCHING",
  STEP1_COMPLETED = "STEP1_COMPLETED",
  STEP2_PROCESSING = "STEP2_PROCESSING",
  STEP2_COMPLETED = "STEP2_COMPLETED",
  ERROR = "ERROR",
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
  agentType: AIAgentType; // "PATENT_WHITESPACE_V2"
  agentOptions?: {
    provisionalClaims?: string[]; // 仮請求項リスト（Step1用）
    phase?: "STEP1_SEARCH" | "STEP2_DETAILED"; // 実行フェーズ
    relatedTaskId?: string; // Step2で使用（Step1のタスクID）
  };
}

enum AIAgentType {
  CHAT_AI = "CHAT_AI",
  DEEP_RESEARCH = "DEEP_RESEARCH",
  PATENT_SEARCH = "PATENT_SEARCH",
  PATENT_WORD_SEARCH = "PATENT_WORD_SEARCH",
  PATENT_STRUCTURE_TABLE = "PATENT_STRUCTURE_TABLE",
  PATENT_CLEARANCE = "PATENT_CLEARANCE",
  PATENT_WHITESPACE = "PATENT_WHITESPACE",
  PATENT_WHITESPACE_V2 = "PATENT_WHITESPACE_V2", // 追加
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

#### 5.1.2 AgentDispatcher の Patent Whitespace V2 処理

**実装**: `system-server/src/services/agentDispatcher.ts`

```typescript
case AIAgentType.PATENT_WHITESPACE_V2:
  return await this.processPatentWhitespaceV2(
    threadId,
    userId,
    content,
    options?.provisionalClaims,
    options?.phase,
    options?.relatedTaskId
  );

private async processPatentWhitespaceV2(
  threadId: string,
  userId: string,
  content: string,
  provisionalClaims?: string[],
  phase?: "STEP1_SEARCH" | "STEP2_DETAILED",
  relatedTaskId?: string
): Promise<AgentProcessResult> {
  try {
    if (phase === "STEP1_SEARCH") {
      // Step1: 類似特許探索と概要リスト生成
      if (!provisionalClaims || provisionalClaims.length === 0) {
        throw new Error("仮請求項リストが指定されていません");
      }

      const result = await executeWhitespaceV2Step1(
        threadId,
        userId,
        provisionalClaims
      );

      return {
        aiResponse: result.message,
        taskId: result.taskId,
        status: result.status,
      };
    } else if (phase === "STEP2_DETAILED") {
      // Step2: 詳細リスト生成
      if (!relatedTaskId) {
        throw new Error("Step1のタスクIDが指定されていません");
      }

      const result = await executeWhitespaceV2Step2(
        threadId,
        userId,
        relatedTaskId
      );

      return {
        aiResponse: result.message,
        taskId: result.taskId,
        status: result.status,
      };
    } else {
      throw new Error("phase パラメータが不正です");
    }
  } catch (error) {
    console.error("Patent Whitespace V2処理エラー:", error);
    throw new Error(
      `特許ホワイトスペース探索 Ver.2 処理に失敗しました: ${
        error instanceof Error ? error.message : "Unknown error"
      }`
    );
  }
}
```

### 5.2 AI Agent Server API

#### 5.2.1 Step1: 類似特許探索と概要リスト生成

**Endpoint**: `POST /patent-whitespace-v2/step1`

**Request Body**:

```python
class PatentWhitespaceV2Step1Request(BaseModel):
    task_id: str
    thread_id: str
    user_id: str
    provisional_claims: list[str]  # 仮請求項リスト
    top: int = 1000  # 取得する類似特許の最大件数
```

**Response**:

```python
class PatentWhitespaceV2Step1Response(BaseModel):
    status: str  # "step1_completed" | "error"
    message: str
    task_id: str
    thread_id: str
    comparison_table: dict | None = None  # Step1結果（比較表）
    total_count: int | None = None
    error_message: str | None = None
```

#### 5.2.2 Step2: 詳細リスト生成（バッチ処理対応）

**Endpoint**: `POST /patent-whitespace-v2/step2`

**重要**: バッチ処理により 20 件ずつ分割して処理します。MCP Server の制約（max_length=20）に対応。

**Request Body**:

```python
class PatentWhitespaceV2Step2Request(BaseModel):
    task_id: str
    thread_id: str
    user_id: str
    provisional_claims: list[str]  # 仮請求項リスト
    target_patent_numbers: list[str]  # Step1で取得した特許番号リスト（上位100件）
    step1_comparison_table: dict  # Step1の比較表結果（構成要件分解・判定・記載場所を含む）
    temperature: float = 0.1  # 温度パラメータ
```

**Response**:

```python
class PatentWhitespaceV2Step2Response(BaseModel):
    status: str  # "step2_completed" | "error"
    message: str
    task_id: str
    thread_id: str
    detailed_comparison_table: dict | None = None  # Step2結果（詳細比較表）
    total_patents: int | None = None
    match_count: int | None = None
    uncertain_count: int | None = None
    mismatch_count: int | None = None
    error_message: str | None = None
```

**バッチ処理設定**:

- **BATCH_SIZE**: 20 件（MCP Server の最大制約）
- **タイムアウト**: 1800 秒（30 分）
- **進捗通知**: System Server への SSE 通知（各バッチ完了時）
- **エラーハンドリング**: 部分成功を許容（一部バッチが失敗しても処理継続）

### 5.3 MCP Server API（新規作成）

#### 5.3.1 Step1: 類似特許探索と概要リスト生成

**Endpoint**: `POST /api/v1/mcp/patent/whitespace-search-v2-phase1`

**Request Body**:

```python
class WhitespaceSearchV2Phase1Request(BaseModel):
    provisional_claims: list[str]  # 仮請求項リスト
    top: int = 1000  # 取得する類似特許の最大件数（デフォルト: 1000）
```

**Response**:

```python
class WhitespaceSearchV2Phase1Response(BaseModel):
    comparison_table: dict  # 比較表データ
    total_count: int  # 取得した特許の総数
```

**比較表データ構造**:

```python
{
  "provisional_claims": [
    {
      "claim_number": "1",
      "claim_content": "仮請求項1の内容",
      "claim_items": [
        {
          "item_number": "1",
          "item_description": "構成要件1の説明"
        }
      ]
    }
  ],
  "patents": [
    {
      "patent_number": "JP2024-123456",
      "patent_title": "...",
      "comparison_results": [
        {
          "claim_number": "1",
          "claim_item_number": "1",
          "judgment": "○",  # "○" | "△" | "×"
          "reference_location": "請求項1、段落[0010]"
        }
      ]
    }
  ],
  "total_count": 1000
}
```

#### 5.3.2 Step2: 詳細リスト生成

**Endpoint**: `POST /api/v1/mcp/patent/whitespace-search-v2-phase2`

**重要制約**: `target_patent_numbers` は最大 20 件まで（Azure OpenAI API のトークン制限）

**Request Body**:

```python
class WhitespaceSearchV2Phase2Request(BaseModel):
    provisional_claims: list[str]  # 仮請求項リスト
    target_patent_numbers: list[str]  # 対象特許番号リスト（最大20件）
    step1_comparison_table: dict  # Step1の比較表結果（構成要件分解・判定・記載場所を含む）
    temperature: float = 0.1  # 温度パラメータ
```

**Step1 の比較表データ構造**:

```python
{
  "provisional_claims": [
    {
      "claim_number": "1",
      "claim_content": "仮請求項1の内容",
      "claim_items": [
        {
          "item_number": "1",
          "item_description": "構成要件1の説明"
        }
      ]
    }
  ],
  "patents": [
    {
      "patent_number": "JP2024-123456",
      "patent_title": "...",
      "comparison_results": [
        {
          "claim_number": "1",
          "claim_item_number": "1",
          "judgment": "○",  # "○" | "△" | "×"
          "reference_location": "請求項1、段落[0010]"
        }
      ]
    }
  ]
}
```

**Response**:

```python
class WhitespaceSearchV2Phase2Response(BaseModel):
    detailed_comparison_table: dict  # 詳細比較表データ
    total_patents: int  # 分析した特許の総数
    match_count: int  # 一致（○）の数
    uncertain_count: int  # 不確実（△）の数
    mismatch_count: int  # 不一致（×）の数
```

**詳細比較表データ構造**:

```python
{
  "provisional_claims": [...],  # Step1と同じ構造
  "patents": [
    {
      "patent_number": "JP2024-123456",
      "patent_title": "...",
      "comparison_results": [
        {
          "claim_number": "1",
          "claim_item_number": "1",
          "judgment": "○",  # "○" | "△" | "×"
          "score": 85,  # 0-100%
          "reference_location": "請求項1、段落[0010]",
          "rationale": "判定の根拠となる詳細な説明..."
        }
      ]
    }
  ],
  "total_count": 20
}
```

---

## 6. UI 設計

### 6.1 AI Agent 選択 UI

**場所**: `frontend/src/components/pages/talk-room/parts/agent-selector/`

**追加項目**:

```typescript
{
  whitespaceV2FeatureEnabled && (
    <SelectItem value="PATENT_WHITESPACE_V2">
      🔍 特許ホワイトスペース探索 Ver.2
    </SelectItem>
  );
}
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
  PATENT_WHITESPACE = "PATENT_WHITESPACE",
  PATENT_WHITESPACE_V2 = "PATENT_WHITESPACE_V2", // 追加
}
```

### 6.2 Step1 結果: 比較表 UI

**場所**: `frontend/src/components/pages/talk-room/parts/patent-whitespace-v2-step1-result-table/`

**主要機能**:

- 比較表表示（構成要件 × 特許のマトリックス）
- 各セルに ○/△/× 判定と記載場所を表示
- 統計情報バッジ（総特許数、一致数、不確実数、不一致数）
- 「詳細分析を実行」ボタン
- 「仮請求項を修正して再検索」ボタン

**テーブル構造**:

| 仮請求項 | 構成要件 | 特許 1           | 特許 2           | ... | 特許 1000        |
| -------- | -------- | ---------------- | ---------------- | --- | ---------------- |
| 請求項 1 | 要件 1   | ○<br/>[記載場所] | ×<br/>[記載場所] | ... | △<br/>[記載場所] |
| 請求項 1 | 要件 2   | ×<br/>[記載場所] | ○<br/>[記載場所] | ... | ×<br/>[記載場所] |
| 請求項 2 | 要件 1   | △<br/>[記載場所] | ×<br/>[記載場所] | ... | ○<br/>[記載場所] |

### 6.3 Step2 結果: 詳細比較表 UI

**場所**: `frontend/src/components/pages/talk-room/parts/patent-whitespace-v2-step2-result-table/`

**主要機能**:

- 詳細比較表表示（構成要件 × 特許のマトリックス）
- 各セルに ○/△/× 判定、スコア(%)、記載場所、根拠を表示
- 統計情報バッジ（総特許数、一致数、不確実数、不一致数）

**テーブル構造**:

| 仮請求項 | 構成要件 | 特許 1                              | 特許 2                              | ... | 特許 100                            |
| -------- | -------- | ----------------------------------- | ----------------------------------- | --- | ----------------------------------- |
| 請求項 1 | 要件 1   | ○<br/>85%<br/>[記載場所]<br/>[根拠] | ×<br/>20%<br/>[記載場所]<br/>[根拠] | ... | △<br/>50%<br/>[記載場所]<br/>[根拠] |

---

## 7. MCP Server 連携設計

### 7.1 Step1: whitespace-search-v2-phase1 ツール

**呼び出し**: `ai-agent-server/services/patent_whitespace_v2_service.py`

**処理フロー**:

```python
# MCP Server呼び出し
response = await call_mcp_whitespace_search_v2_phase1(
    provisional_claims=provisional_claims,
    top=1000
)

# レスポンス処理
comparison_table = response["comparison_table"]
total_count = response["total_count"]

# System Serverに結果を返却
return {
    "status": "step1_completed",
    "comparison_table": comparison_table,
    "total_count": total_count
}
```

**MCP Server 側の処理**:

1. Azure AI Search でベクトル検索実行（上位 1,000 件）
2. 仮請求項を構成要件に分解（AI が自動実行）
3. 各特許に対して構成要件ごとの ○/△/× 判定を実行
4. 記載場所を抽出（段落・請求項・項目）
5. 比較表 JSON を生成

### 7.2 Step2: whitespace-search-v2-phase2 ツール（バッチ処理対応）

**呼び出し**: `ai-agent-server/services/patent_whitespace_v2_service.py`

**処理フロー**:

# Step1 の結果から上位 100 件の特許番号リストを抽出

target_patent_numbers = [p["patent_number"] for p in top_100_patents]
total_patents = len(target_patent_numbers)

# Step1 の比較表結果を取得（構成要件分解・判定・記載場所を含む）

step1_comparison_table = step1_result["comparison_table"]

# バッチ処理の準備

BATCH_SIZE = 20 # MCP Server の制約: 最大 20 件まで
batch_count = (total_patents + BATCH_SIZE - 1) // BATCH_SIZE

# バッチ処理ループ

all_patents = []
for batch_index in range(batch_count):
start_idx = batch_index \* BATCH_SIZE
end_idx = min(start_idx + BATCH_SIZE, total_patents)
batch_patent_numbers = target_patent_numbers[start_idx:end_idx]

    # Step1の結果から該当する特許の比較結果を抽出
    batch_step1_results = {
        "provisional_claims": step1_comparison_table["provisional_claims"],
        "patents": [
            p for p in step1_comparison_table["patents"]
            if p["patent_number"] in batch_patent_numbers
        ]
    }

    # MCP Server呼び出し（最大20件、Step1の結果を渡す）
    batch_result = await call_mcp_whitespace_search_v2_phase2(
        provisional_claims=provisional_claims,
        target_patent_numbers=batch_patent_numbers,
        step1_comparison_table=batch_step1_results,  # Step1の結果を渡す
        temperature=0.1
    )

    # 結果をマージ
    all_patents.extend(batch_result.get("patents", []))

# 統計情報を算出

match_count = sum(1 for p in all_patents for r in p["comparison_results"] if r["judgment"] == "○")
uncertain_count = sum(1 for p in all_patents for r in p["comparison_results"] if r["judgment"] == "△")
mismatch_count = sum(1 for p in all_patents for r in p["comparison_results"] if r["judgment"] == "×")

# System Server に結果を返却

return {
"status": "step2_completed",
"detailed_comparison_table": {
"provisional_claims": comparison_table["provisional_claims"],
"patents": all_patents,
"total_count": len(all_patents)
},
"total_patents": len(all_patents),
"match_count": match_count,
"uncertain_count": uncertain_count,
"mismatch_count": mismatch_count
}

```

**MCP Server 側の処理**:

1. **Step1 の結果を活用**:
   - 構成要件リスト（Step1 で既に分解済み、再利用）
   - ○/△/× 判定結果（Step1 で既に判定済み、再利用）
   - 記載場所（Step1 で既に抽出済み、再利用）
2. 各特許との技術的差異点を詳細に分析（Azure OpenAI 利用）
   - Step1 の判定結果を基に、より詳細な分析を実行
3. **スコア(%)を算出**（0-100%）
   - Step1 の判定結果（○/△/×）を基に算出
   - ○: 100%、△: 20%、40%、60%、80%のいずれか、×: 0% で算出
4. **根拠を生成**（判定理由の詳細説明）
   - Step1 の判定結果と記載場所を基に、詳細な根拠を生成
5. 記載場所の再確認・補完
   - Step1 の記載場所を基に、必要に応じて詳細化
6. 詳細比較表 JSON を生成

---

## 8. プロンプトビルダー設計

### 8.1 WhitespaceSearchV2Phase1PromptBuilder

**ファイル**: `mcp-server/app/api/application/prompt_builders/patent/whitespace_search_v2_phase1_prompt_builder.py`

**役割**: Step1 用のプロンプトを構築

**主要機能**:

- 仮請求項を構成要件に分解するプロンプト
- 各特許に対して構成要件ごとの ○/△/× 判定を実行するプロンプト
- 記載場所を抽出するプロンプト

### 8.2 WhitespaceSearchV2Phase2PromptBuilder

**ファイル**: `mcp-server/app/api/application/prompt_builders/patent/whitespace_search_v2_phase2_prompt_builder.py`

**役割**: Step2 用のプロンプトを構築（Step1 の結果を活用）

**主要機能**:

- **Step1 の結果を活用**:
  - 構成要件リスト（Step1 で既に分解済み、再利用）
  - ○/△/× 判定結果（Step1 で既に判定済み、再利用）
  - 記載場所（Step1 で既に抽出済み、再利用）
- 各特許に対して構成要件ごとの詳細な判定を実行するプロンプト
  - Step1 の判定結果を基に、より詳細な分析を実行
- **スコア(%)を算出するプロンプト**
  - Step1 の判定結果（○/△/×）を基に算出
  - ○: 100%、△: 20%、40%、60%、80%のいずれか、×: 0% で算出
- **根拠を生成するプロンプト**
  - Step1 の判定結果と記載場所を基に、詳細な根拠を生成
- 記載場所の再確認・補完プロンプト
  - Step1 の記載場所を基に、必要に応じて詳細化

**プロンプト設計のポイント**:

- Step1 の結果を明示的にプロンプトに含める
- 「Step1 で既に判定済みの結果を基に、スコア(%)と根拠を追加してください」という指示を明確化
- 構成要件分解や判定の再実行を避け、効率的に処理

---

## 9. エラーハンドリング

### 9.1 エラー種別と対応

#### 9.1.1 MCP Server 接続エラー

**エラーコード**: `MCP_SERVER_CONNECTION_ERROR`

**対応**:

- リトライ処理（最大 3 回）
- タイムアウト設定（Step1: 10 分、Step2: 30 分）
- ユーザーへの通知

#### 9.1.2 仮請求項リスト未入力エラー

**エラーコード**: `PROVISIONAL_CLAIMS_REQUIRED`

**対応**:

- Frontend でのバリデーション
- ユーザーへの通知: "最低 1 つの仮請求項を入力してください。"

#### 9.1.3 類似特許検索結果 0 件エラー

**エラーコード**: `NO_SIMILAR_PATENTS_FOUND`

**対応**:

- ユーザーへの通知: "類似特許が見つかりませんでした。仮請求項の内容を見直してください。"

#### 9.1.4 Step1 タスク ID 不正エラー

**エラーコード**: `INVALID_STEP1_TASK_ID`

**対応**:

- タスク ID のバリデーション
- ユーザーへの通知: "Step1 の結果が見つかりません。最初から検索をやり直してください。"

#### 9.1.5 バッチ処理エラー（Step2）

**エラーコード**: `BATCH_PROCESSING_ERROR`

**対応**:

- エラーログに記録
- 進捗通知でエラーバッチを通知
- 処理を継続（次のバッチに進む）
- 完了したバッチの結果は保持

---

## 10. 実装タスク

### Phase 1: データベース設計・マイグレーション

**優先度**: 最高

- [ ] Prisma スキーマに `PatentWhitespaceV2Task` モデル追加
- [ ] `PatentWhitespaceV2Status` enum 追加
- [ ] マイグレーションファイル作成・実行
- [ ] User/Thread とのリレーション設定

**成果物**: `system-server/src/vendors/prisma/schema.prisma` (更新)、マイグレーションファイル

---

### Phase 2: MCP Server 実装

**優先度**: 最高

#### 2.1 Prompt Builder 実装

- [ ] `whitespace_search_v2_phase1_prompt_builder.py` 作成
- [ ] `whitespace_search_v2_phase2_prompt_builder.py` 作成

#### 2.2 Repository 実装

- [ ] `whitespace_search_v2_phase1_repository.py` 作成
- [ ] `whitespace_search_v2_phase2_repository.py` 作成

#### 2.3 Usecase 実装

- [ ] `whitespace_search_v2_phase1_usecase.py` 作成
- [ ] `whitespace_search_v2_phase2_usecase.py` 作成

#### 2.4 API 実装

- [ ] `api/v1/mcp/routers/patent.py` にエンドポイント追加
  - `POST /api/v1/mcp/patent/whitespace-search-v2-phase1`
  - `POST /api/v1/mcp/patent/whitespace-search-v2-phase2`

**成果物**: MCP Server 実装一式、ユニットテスト

---

### Phase 3: AI Agent Server 実装

**優先度**: 高

#### 3.1 サービス層実装

- [ ] `services/patent_whitespace_v2_service.py` 作成
  - タスク管理関数
  - MCP Server 呼び出し関数
  - Step1 実行関数
  - Step2 実行関数（バッチ処理対応）
  - SSE 進捗通知関数

#### 3.2 API 実装

- [ ] `api/routes/patent_whitespace_v2.py` 作成
  - `POST /patent-whitespace-v2/step1` エンドポイント
  - `POST /patent-whitespace-v2/step2` エンドポイント（SSE ストリーミング対応）

#### 3.3 スキーマ定義

- [ ] `scheme/req/patent_whitespace_v2_request.py` 作成
- [ ] `scheme/res/patent_whitespace_v2_response.py` 作成

**成果物**: AI Agent Server 実装一式、ユニットテスト

---

### Phase 4: System Server 実装（統合 API 対応）

**優先度**: 高

#### 4.1 AgentDispatcher 拡張

- [ ] `src/services/agentDispatcher.ts` 更新
  - `processPatentWhitespaceV2()` メソッド追加
  - `AIAgentType.PATENT_WHITESPACE_V2` case 追加
  - Phase 判定ロジック実装

#### 4.2 サービス層実装

- [ ] `src/services/patentWhitespaceV2.ts` 作成
  - `executeWhitespaceV2Step1()` 関数
  - `executeWhitespaceV2Step2()` 関数（SSE ストリーミング対応）
  - AI Agent Server 呼び出し関数
  - タスク結果取得関数

#### 4.3 型定義

- [ ] `src/types/enum/AIAgentType.ts` 更新
- [ ] `src/types/entity/PatentWhitespaceV2Task.ts` 作成
- [ ] `src/types/enum/PatentWhitespaceV2Status.ts` 作成

#### 4.4 バリデーションスキーマ

- [ ] `src/validations/message.ts` 更新
  - `agentOptions.provisionalClaims` 追加
  - `agentOptions.phase` 追加
  - `agentOptions.relatedTaskId` 追加

**成果物**: AgentDispatcher 拡張、Patent Whitespace V2 サービス層実装、統合テスト

---

### Phase 5: Frontend 実装

**優先度**: 高

#### 5.1 型定義

- [ ] `src/types/enum/AIAgentType.ts` 更新
- [ ] `src/types/entity/PatentWhitespaceV2Task.ts` 作成
- [ ] `src/types/enum/PatentWhitespaceV2Status.ts` 作成

#### 5.2 コンポーネント実装

- [ ] `src/components/pages/talk-room/parts/agent-selector/index.tsx` 更新
- [ ] `src/components/pages/talk-room/parts/patent-whitespace-v2-input/index.tsx` 作成
  - 仮請求項リスト入力フォーム（Ver.1 と同じ）
- [ ] `src/components/pages/talk-room/parts/patent-whitespace-v2-step1-result-table/index.tsx` 作成
  - 比較表表示（構成要件 × 特許のマトリックス）
  - ○/△/× 判定と記載場所表示
  - 「詳細分析を実行」ボタン
- [ ] `src/components/pages/talk-room/parts/patent-whitespace-v2-step2-result-table/index.tsx` 作成
  - 詳細比較表表示（構成要件 × 特許のマトリックス）
  - ○/△/× 判定、スコア(%)、記載場所、根拠表示

#### 5.3 フック実装

- [ ] `src/hooks/usePatentWhitespaceV2.ts` 作成
- [ ] `src/hooks/usePatentWhitespaceV2Progress.ts` 作成（SSE 進捗通知用）

**成果物**: Frontend 統合 API 対応、コンポーネントテスト

---

### Phase 6: Feature Flag 実装

**優先度**: 中

- [ ] Frontend: `src/constants/env.ts` に `WHITESPACE_V2_FEATURE` 追加
- [ ] System Server: 環境変数から読み込み
- [ ] AI Agent Server: 環境変数から読み込み
- [ ] `docker-compose.yml` に環境変数追加

**成果物**: Feature Flag 実装一式

---

### Phase 7: テスト・ドキュメント

**優先度**: 中

- [ ] MCP Server ユニットテスト
- [ ] AI Agent Server ユニットテスト
- [ ] System Server 統合テスト
- [ ] E2E テスト
- [ ] `CLAUDE.md` 更新（Patent Whitespace V2 Module 追加）

**成果物**: テストコード一式、ドキュメント

---

## 11. まとめ

本設計書では、特許ホワイトスペース探索 AI Agent 機能 Ver.2 の詳細設計を定義しました。

### 11.1 主要な設計ポイント

1. **機能の完全分離**: Ver.1 と Ver.2 は機能として完全に分離（Feature Flag で ON/OFF）
2. **統合 API 方式の採用**: Thread 内マルチ AI Agent 対応
3. **AgentDispatcher パターン**: `agentType` ベースの処理振り分け
4. **2 段階ワークフロー**: Step1（概要リスト）→ ユーザー承認 → Step2（詳細リスト）
5. **比較表形式**: 構成要件 × 特許のマトリックス形式で視覚的に比較
6. **判定基準**: ○（一致）/△（不確実）/×（不一致）の 3 段階判定
7. **記載場所の明示**: 各判定の根拠となった特許文中の箇所を特定
8. **専用 API エンドポイント**: Ver.2 専用の API エンドポイントを新規作成
9. **専用 Prompt Builder**: Ver.2 専用の Prompt Builder を新規作成
10. **共通化**: 処理の使い回しができるところは共通化
11. **Step1 結果の活用**: Step2 では Step1 の結果（構成要件分解・判定・記載場所）を活用し、スコア(%)と根拠の生成に集中することで効率化

### 11.2 実装の優先順位

1. **Phase 1-2**: データベース・MCP Server (最高優先度)
2. **Phase 3-4**: AI Agent Server・System Server (高優先度)
3. **Phase 5-6**: Frontend・Feature Flag (高優先度)
4. **Phase 7**: テスト・ドキュメント (中優先度)

### 11.3 成功基準

- ✅ 統合 API（`POST /api/threads/:threadId/messages`）で特許ホワイトスペース探索 Ver.2 を実行できる
- ✅ Feature Flag で Ver.2 機能を ON/OFF できる
- ✅ Step1 で比較表（構成要件 × 特許のマトリックス）を表示できる
- ✅ Step1 で ○/△/× 判定と記載場所を表示できる
- ✅ Step2 で詳細比較表（スコア(%)・根拠付き）を表示できる
- ✅ 仮請求項を構成要件に自動分解できる
- ✅ バッチ処理により Step2 を効率的に実行できる
- ✅ SSE ストリーミングによりリアルタイム進捗通知ができる
- ✅ エラーが適切にハンドリングされ、ユーザーに通知される

この設計に基づいて段階的に実装を進めることで、Ver.1 とは独立した高品質な特許ホワイトスペース探索 AI Agent 機能 Ver.2 を実現します。

---

## 12. 付録

### 12.1 参考資料

- **要件書**: `docs/requirements/patent/white-space-search.ver.2.md`
- **Ver.1 設計書**: `docs/spec-driven-dev/patent/patent-white-space-search.md`
- **キーワードクリアランス設計書**: `docs/spec-driven-dev/patent/keyword-clearance.md`

### 12.2 用語集

- **構成要件**: 仮請求項を AI が分解した技術的要件（要件 1、要件 2…）
- **比較表**: 構成要件 × 特許のマトリックス形式の表
- **記載場所**: 判定の根拠となった特許文中の箇所（段落・請求項・項目）
- **根拠**: 判定理由の詳細説明
- **スコア(%)**: 0-100% の範囲で示す一致度スコア

### 12.3 改訂履歴

| バージョン | 日付       | 変更内容           | 担当者      |
| ---------- | ---------- | ------------------ | ----------- |
| 1.0        | 2025-12-16 | 初版作成           | Claude Code |
|            |            | - Ver.2 設計書作成 |             |
```
