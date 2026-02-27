# APIs Directory

## 概要

このディレクトリには、System Server（Port 3755）との通信を行う API クライアント関数が配置されています。各 API クライアントは TypeScript で実装され、型安全な通信を提供します。

## ディレクトリ構造

```bash
apis/
├── README.md                    # このファイル
├── common/                      # 共通 API 関数（BaseURL 設定、共通ヘッダーなど）
├── agentApi.ts                  # AI Agent 関連 API
├── basicAuthApi.ts              # Basic 認証 API
├── deepResearchApi.ts           # Deep Research API
├── patentClearanceApi.ts        # 特許クリアランス API
├── patentSearchApi.ts           # 特許検索 API
├── patentStructureTableApi.ts   # 特許構成表 API
├── patentWordSearchApi.ts       # 特許ワード検索 API
├── threadApi.ts                 # Thread 管理 API
└── userApi.ts                   # ユーザー管理 API
```

## 主要 API ファイル

### 1. agentApi.ts
AI Agent との対話を管理する API:
- `sendMessageWithAgent()` - 統合 API でメッセージ送信（6 種類の AI Agent に対応）
- Agent Types: `CHAT_AI`, `DEEP_RESEARCH`, `PATENT_SEARCH`, `PATENT_WORD_SEARCH`, `PATENT_STRUCTURE_TABLE`, `PATENT_CLEARANCE`

### 2. deepResearchApi.ts
Deep Research の進行状況管理 API:
- `streamDeepResearchProgress()` - SSE でリアルタイム進行状況取得
- `getDeepResearchProgressHistory()` - 進行状況履歴取得
- `clearDeepResearchProgress()` - 進行状況クリア

### 3. patentClearanceApi.ts
特許クリアランス関連 API:
- `getPatentClearanceTaskDetail()` - 対比表詳細取得

### 4. patentSearchApi.ts
特許検索式生成 API:
- 特許検索タスクの結果取得

### 5. patentStructureTableApi.ts
特許構成表作成 API:
- 特許構成表タスクの結果取得

### 6. patentWordSearchApi.ts
特許ワード検索 API:
- キーワードとカラムを指定して BigQuery から特許データを検索
- AND/OR マッチモード対応

### 7. threadApi.ts
Thread（会話）管理 API:
- `createThread()` - 新規 Thread 作成
- `getThreads()` - Thread 一覧取得
- `getThreadMessages()` - Thread のメッセージ一覧取得

### 8. userApi.ts
ユーザー管理 API:
- `getMe()` - 自分のユーザー情報取得
- `updateUser()` - ユーザー情報更新

### 9. basicAuthApi.ts
Basic 認証 API:
- `login()` - ログイン
- `register()` - 新規登録
- `refreshAccessToken()` - アクセストークン更新

## 使用方法

### 基本的な使い方

```typescript
import { sendMessageWithAgent } from '@/apis/agentApi';
import { AIAgentType } from '@/types/enum/AIAgentType';

// AI Agent にメッセージを送信
const response = await sendMessageWithAgent({
  threadId: 'thread-123',
  content: 'こんにちは',
  agentType: AIAgentType.CHAT_AI,
  agentOptions: {},
});
```

### SSE を使用したリアルタイム通信

```typescript
import { streamDeepResearchProgress } from '@/apis/deepResearchApi';

// Deep Research の進行状況をリアルタイムで取得
streamDeepResearchProgress(threadId, (data) => {
  console.log('Progress:', data);
});
```

## ベストプラクティス

1. **エラーハンドリング**: すべての API 呼び出しで try-catch を使用してエラーをハンドリングしてください
2. **型安全性**: TypeScript の型定義を活用して、型安全な API 呼び出しを行ってください
3. **認証**: JWT トークンは自動的にヘッダーに付与されます（`common/` 内の設定を参照）
4. **環境変数**: `VITE_SERVER_URL` で System Server の URL を設定してください

## 関連ドキュメント

- [System Server API ドキュメント](../../../system-server/README.md#api-ドキュメント)
- [統合 API 設計書](../../../docs/spec-driven-dev/common/multi-ai-agent.md)
- [型定義](../types/README.md)
