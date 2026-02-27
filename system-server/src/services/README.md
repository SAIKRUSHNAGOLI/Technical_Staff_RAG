# Services Directory

## 概要

このディレクトリには、ビジネスロジック、データアクセス、外部サービスとの連携を行うサービス層が配置されています。API ルートとデータベース/外部 API の間の橋渡しを担当します。

## サービス層の役割

- **ビジネスロジック**: アプリケーションのコアロジックを実装
- **データアクセス**: Prisma を使用したデータベース操作
- **外部 API 連携**: AI Agent Server との通信
- **トランザクション管理**: データの整合性を保証
- **エラーハンドリング**: 適切なエラー処理とログ出力

## ディレクトリ構造

```bash
services/
├── README.md                  # このファイル
├── agentDispatcher.ts         # AI Agent ディスパッチャー（統合 API の核心）
├── deepResearch.ts            # Deep Research サービス
├── message.ts                 # メッセージサービス
├── patentClearance.ts         # 特許クリアランスサービス
├── patentSearch.ts            # 特許検索サービス
├── patentStructureTable.ts    # 特許構成表サービス
├── patentWordSearch.ts        # 特許ワード検索サービス
├── thread.ts                  # Thread 管理サービス
└── user.ts                    # ユーザー管理サービス
```

## 主要サービスファイル

### 1. agentDispatcher.ts - AI Agent ディスパッチャー
**最重要**: 統合 API Pattern の核心を実装します。

**役割**:
- AI Agent タイプに応じて適切なサービスに処理を振り分け
- 6 種類の AI Agent（CHAT_AI, DEEP_RESEARCH, PATENT_SEARCH, PATENT_WORD_SEARCH, PATENT_STRUCTURE_TABLE, PATENT_CLEARANCE）に対応
- 一貫したインターフェースを提供

**実装パターン**:
```typescript
import { AIAgentType } from '@/types/enum/AIAgentType';
import { SendMessageWithAgentReq } from '@/types/req/message/SendMessageWithAgentReq';
import { executeChatAI } from './chatAi';
import { executeDeepResearch } from './deepResearch';
import { executePatentSearch } from './patentSearch';
import { executePatentWordSearch } from './patentWordSearch';
import { executePatentStructureTable } from './patentStructureTable';
import { executePatentClearance } from './patentClearance';

export const agentDispatcher = async (
  threadId: string,
  request: SendMessageWithAgentReq
) => {
  const { agentType, content, agentOptions } = request;

  switch (agentType) {
    case AIAgentType.CHAT_AI:
      return await executeChatAI(threadId, content);

    case AIAgentType.DEEP_RESEARCH:
      return await executeDeepResearch(threadId, content, agentOptions);

    case AIAgentType.PATENT_SEARCH:
      return await executePatentSearch(threadId, content, agentOptions);

    case AIAgentType.PATENT_WORD_SEARCH:
      return await executePatentWordSearch(threadId, content, agentOptions);

    case AIAgentType.PATENT_STRUCTURE_TABLE:
      return await executePatentStructureTable(threadId, content, agentOptions);

    case AIAgentType.PATENT_CLEARANCE:
      return await executePatentClearance(threadId, content, agentOptions);

    default:
      throw new Error(`Unknown agent type: ${agentType}`);
  }
};
```

---

### 2. deepResearch.ts - Deep Research サービス
Deep Research タスクの実行と進行状況管理を行います。

**主要関数**:
```typescript
// Deep Research 実行
export const executeDeepResearch = async (
  threadId: string,
  content: string,
  options: DeepResearchOptions
) => {
  // 1. ユーザーメッセージを保存
  await saveUserMessage(threadId, content);

  // 2. Deep Research タスクを作成
  const task = await prisma.deepResearchTask.create({
    data: {
      threadId,
      researchType: options.researchType,
      status: 'PROCESSING',
    },
  });

  // 3. AI Agent Server に Deep Research 実行をリクエスト
  await requestAIAgentServer('/deep-research/execute', {
    threadId,
    taskId: task.id,
    content,
    options,
  });

  return { taskId: task.id, message: 'Deep Research started' };
};

// 進行状況を受信（AI Agent Server からのコールバック）
export const receiveDeepResearchProgress = async (
  threadId: string,
  progress: DeepResearchProgress
) => {
  // 進行状況を DB に保存
  await prisma.deepResearchProgress.create({
    data: {
      threadId,
      phase: progress.phase,
      status: progress.status,
      message: progress.message,
      timestamp: new Date(),
    },
  });
};

// 進行状況履歴を取得
export const getDeepResearchProgressHistory = async (threadId: string) => {
  return await prisma.deepResearchProgress.findMany({
    where: { threadId },
    orderBy: { timestamp: 'asc' },
  });
};
```

---

### 3. user.ts - ユーザー管理サービス
ユーザーの作成、取得、更新、認証を行います。

**主要関数**:
```typescript
// ユーザー作成または取得
export const findOrCreateUser = async (googleUser: GoogleUser) => {
  let user = await prisma.user.findUnique({
    where: { email: googleUser.email },
  });

  if (!user) {
    user = await prisma.user.create({
      data: {
        email: googleUser.email,
        name: googleUser.name,
        avatarUrl: googleUser.picture,
      },
    });
  }

  return user;
};

// JWT トークン生成
export const generateTokens = async (user: User) => {
  const accessToken = await new SignJWT({ userId: user.id })
    .setProtectedHeader({ alg: 'HS256' })
    .setExpirationTime('1h')
    .sign(new TextEncoder().encode(process.env.JWT_SECRET));

  const refreshToken = await new SignJWT({ userId: user.id })
    .setProtectedHeader({ alg: 'HS256' })
    .setExpirationTime('7d')
    .sign(new TextEncoder().encode(process.env.REFRESH_TOKEN_SECRET));

  return { accessToken, refreshToken };
};

// ユーザー情報取得
export const getUserById = async (userId: string) => {
  return await prisma.user.findUnique({
    where: { id: userId },
  });
};

// ユーザー情報更新
export const updateUser = async (userId: string, data: UpdateUserData) => {
  return await prisma.user.update({
    where: { id: userId },
    data,
  });
};
```

---

### 4. thread.ts - Thread 管理サービス
Thread（会話）の作成、取得、削除を行います。

**主要関数**:
```typescript
// Thread 作成
export const createThread = async (userId: string, title: string, agentType: AIAgentType) => {
  return await prisma.thread.create({
    data: {
      userId,
      title,
      agentType,
    },
  });
};

// Thread 一覧取得
export const getThreadsByUserId = async (userId: string) => {
  return await prisma.thread.findMany({
    where: { userId },
    orderBy: { createdAt: 'desc' },
  });
};

// Thread 詳細取得
export const getThreadById = async (threadId: string) => {
  return await prisma.thread.findUnique({
    where: { id: threadId },
    include: {
      messages: {
        orderBy: { createdAt: 'asc' },
      },
    },
  });
};

// Thread 削除
export const deleteThread = async (threadId: string) => {
  return await prisma.thread.delete({
    where: { id: threadId },
  });
};
```

---

### 5. message.ts - メッセージサービス
メッセージの保存、取得を行います。

**主要関数**:
```typescript
// ユーザーメッセージ保存
export const saveUserMessage = async (threadId: string, content: string) => {
  return await prisma.message.create({
    data: {
      threadId,
      role: 'user',
      content,
    },
  });
};

// AI メッセージ保存
export const saveAIMessage = async (threadId: string, content: string) => {
  return await prisma.message.create({
    data: {
      threadId,
      role: 'assistant',
      content,
    },
  });
};

// Thread のメッセージ一覧取得
export const getMessagesByThreadId = async (threadId: string) => {
  return await prisma.message.findMany({
    where: { threadId },
    orderBy: { createdAt: 'asc' },
  });
};
```

---

### 6. patentSearch.ts - 特許検索サービス
特許検索式生成タスクの管理を行います。

---

### 7. patentWordSearch.ts - 特許ワード検索サービス
特許ワード検索タスクの実行と結果管理を行います。

**主要関数**:
```typescript
// 特許ワード検索実行
export const executePatentWordSearchDirect = async (
  threadId: string,
  content: string,
  options: PatentWordSearchOptions
) => {
  // 1. ユーザーメッセージを保存
  await saveUserMessage(threadId, content);

  // 2. 特許ワード検索タスクを作成
  const task = await prisma.patentWordSearchTask.create({
    data: {
      threadId,
      keywords: options.keywords,
      status: 'SEARCHING',
    },
  });

  // 3. AI Agent Server に検索をリクエスト
  const result = await requestAIAgentServer('/patent-word-search/search', {
    threadId,
    taskId: task.id,
    keywords: options.keywords,
    keywordMatchMode: options.keywordMatchMode,
  });

  // 4. 結果を保存
  await prisma.patentWordSearchTask.update({
    where: { id: task.id },
    data: {
      searchResults: result.searchResults,
      status: 'COMPLETED',
    },
  });

  return { taskId: task.id, searchResults: result.searchResults };
};
```

---

### 8. patentStructureTable.ts - 特許構成表サービス
特許構成表作成タスクの実行と結果管理を行います。

---

### 9. patentClearance.ts - 特許クリアランスサービス
特許クリアランスタスクの実行と結果管理を行います。

## サービス層の設計パターン

### 1. 関数の責務
1 つの関数は 1 つの責務のみを持つ:

```typescript
// ✅ Good: 単一責務
export const createUser = async (data: CreateUserData) => {
  return await prisma.user.create({ data });
};

export const hashPassword = async (password: string) => {
  return await hash(password, 10);
};

// ❌ Bad: 複数の責務
export const createUserAndHash = async (data: CreateUserData) => {
  const hashedPassword = await hash(data.password, 10);
  return await prisma.user.create({
    data: { ...data, password: hashedPassword },
  });
};
```

### 2. トランザクション
複数の DB 操作は トランザクションでラップ:

```typescript
export const createThreadWithMessage = async (
  userId: string,
  title: string,
  content: string
) => {
  return await prisma.$transaction(async (tx) => {
    const thread = await tx.thread.create({
      data: { userId, title },
    });

    const message = await tx.message.create({
      data: {
        threadId: thread.id,
        role: 'user',
        content,
      },
    });

    return { thread, message };
  });
};
```

### 3. エラーハンドリング
適切なエラーをスローし、上位層でハンドリング:

```typescript
export const getUserById = async (userId: string) => {
  const user = await prisma.user.findUnique({
    where: { id: userId },
  });

  if (!user) {
    throw new Error('User not found');
  }

  return user;
};
```

### 4. AI Agent Server との通信
AI Agent Server への HTTP リクエスト:

```typescript
const AI_AGENT_SERVER_URL = process.env.AI_AGENT_SERVER_URL || 'http://localhost:8222';

export const requestAIAgentServer = async (path: string, data: any) => {
  const response = await fetch(`${AI_AGENT_SERVER_URL}${path}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    throw new Error(`AI Agent Server request failed: ${response.statusText}`);
  }

  return await response.json();
};
```

## ベストプラクティス

### 1. 型安全性
すべての関数に型定義を追加:

```typescript
type CreateThreadParams = {
  userId: string;
  title: string;
  agentType: AIAgentType;
};

type CreateThreadResult = Thread;

export const createThread = async (
  params: CreateThreadParams
): Promise<CreateThreadResult> => {
  // ...
};
```

### 2. バリデーション
サービス層でもバリデーションを行う:

```typescript
export const updateUser = async (userId: string, data: UpdateUserData) => {
  if (!userId) {
    throw new Error('User ID is required');
  }

  if (data.email && !isValidEmail(data.email)) {
    throw new Error('Invalid email format');
  }

  return await prisma.user.update({
    where: { id: userId },
    data,
  });
};
```

### 3. ログ出力
重要な処理はログを出力:

```typescript
export const executeDeepResearch = async (...) => {
  console.log(`[DeepResearch] Starting research for thread ${threadId}`);

  try {
    const result = await requestAIAgentServer(...);
    console.log(`[DeepResearch] Research started successfully: ${result.taskId}`);
    return result;
  } catch (error) {
    console.error(`[DeepResearch] Failed to start research:`, error);
    throw error;
  }
};
```

### 4. 再利用性
共通処理は別関数に切り出す:

```typescript
// 共通: メッセージ保存
export const saveMessage = async (
  threadId: string,
  role: 'user' | 'assistant',
  content: string
) => {
  return await prisma.message.create({
    data: { threadId, role, content },
  });
};

// ユーザーメッセージ保存
export const saveUserMessage = async (threadId: string, content: string) => {
  return await saveMessage(threadId, 'user', content);
};

// AI メッセージ保存
export const saveAIMessage = async (threadId: string, content: string) => {
  return await saveMessage(threadId, 'assistant', content);
};
```

## テスト

サービス層の単体テストは `src/tests/unit/services/` に配置:

```typescript
// src/tests/unit/services/user.test.ts
import { describe, it, expect, beforeEach } from 'vitest';
import { createUser, getUserById } from '@/services/user';
import { prisma } from '@/vendors/prisma/client';

describe('user service', () => {
  beforeEach(async () => {
    await prisma.user.deleteMany();
  });

  it('should create a new user', async () => {
    const userData = {
      email: 'test@example.com',
      name: 'Test User',
    };

    const user = await createUser(userData);

    expect(user).toBeDefined();
    expect(user.email).toBe(userData.email);
    expect(user.name).toBe(userData.name);
  });

  it('should get user by id', async () => {
    const user = await createUser({
      email: 'test@example.com',
      name: 'Test User',
    });

    const foundUser = await getUserById(user.id);

    expect(foundUser).toBeDefined();
    expect(foundUser.id).toBe(user.id);
  });
});
```

## 関連ドキュメント

- [API ルート](../apis/README.md)
- [バリデーション](../validations/README.md)
- [型定義](../types/README.md)
- [Prisma スキーマ](../vendors/README.md)
- [テスト](../tests/README.md)
- [AgentDispatcher 統合 API 設計書](../../../docs/spec-driven-dev/common/multi-ai-agent.md)
