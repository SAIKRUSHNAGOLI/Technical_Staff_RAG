# APIs Directory

## 概要

このディレクトリには、Hono フレームワークを使用した API ルート・エンドポイントの定義が配置されています。各 API ファイルは特定のリソースやドメインに対応し、HTTP リクエストを処理します。

## ディレクトリ構造

```bash
apis/
├── README.md                    # このファイル
├── auth.ts                      # 認証 API（Google OAuth）
├── basicAuth.ts                 # Basic 認証 API（メール/パスワード）
├── deepResearch.ts              # Deep Research API（進行状況管理）
├── message.ts                   # メッセージ送信 API（統合 API）
├── patentClearance.ts           # 特許クリアランス API
├── patentSearch.ts              # 特許検索 API
├── patentStructureTable.ts      # 特許構成表 API
├── patentWordSearch.ts          # 特許ワード検索 API
├── thread.ts                    # Thread 管理 API
└── user.ts                      # ユーザー管理 API
```

## 主要 API ファイル

### 1. message.ts - メッセージ送信（統合 API）
**統合 API Pattern (AgentDispatcher)** を実装した最重要エンドポイント。

**エンドポイント**:
- `POST /threads/:threadId/messages` - メッセージ送信（すべての AI Agent 処理を統一）

**特徴**:
- 6 種類の AI Agent タイプに対応
- Thread 内で複数の AI Agent を切り替え可能
- 一貫したインターフェース

**実装例**:
```typescript
import { OpenAPIHono } from '@hono/zod-openapi';
import { sendMessageWithAgentSchema } from '@/validations/message';
import { agentDispatcher } from '@/services/agentDispatcher';

const app = new OpenAPIHono();

app.openapi(
  {
    method: 'post',
    path: '/threads/{threadId}/messages',
    request: {
      params: z.object({ threadId: z.string() }),
      body: {
        content: sendMessageWithAgentSchema,
      },
    },
    responses: {
      200: {
        description: 'Success',
      },
    },
  },
  async (c) => {
    const { threadId } = c.req.valid('param');
    const body = c.req.valid('json');

    // AgentDispatcher を使用して適切な Agent に振り分け
    const result = await agentDispatcher(threadId, body);

    return c.json(result);
  }
);

export default app;
```

---

### 2. auth.ts - Google OAuth 認証
Google OAuth 2.0 を使用した認証を提供します。

**エンドポイント**:
- `POST /auth/google` - Google OAuth トークン検証
- `POST /auth/refresh` - アクセストークン更新
- `POST /auth/logout` - ログアウト

**実装パターン**:
```typescript
import { OpenAPIHono } from '@hono/zod-openapi';
import { googleAuthSchema } from '@/validations/auth';
import { verifyGoogleToken, generateTokens } from '@/services/user';

const app = new OpenAPIHono();

app.openapi(
  {
    method: 'post',
    path: '/auth/google',
    request: {
      body: {
        content: googleAuthSchema,
      },
    },
    responses: {
      200: {
        description: 'Success',
      },
    },
  },
  async (c) => {
    const { idToken } = c.req.valid('json');

    // Google トークンを検証
    const googleUser = await verifyGoogleToken(idToken);

    // ユーザーを作成または取得
    const user = await findOrCreateUser(googleUser);

    // JWT トークンを生成
    const tokens = await generateTokens(user);

    return c.json(tokens);
  }
);

export default app;
```

---

### 3. basicAuth.ts - Basic 認証
メールアドレスとパスワードを使用した認証を提供します。

**エンドポイント**:
- `POST /basic-auth/register` - 新規登録
- `POST /basic-auth/login` - ログイン
- `POST /basic-auth/refresh` - アクセストークン更新

---

### 4. deepResearch.ts - Deep Research API
Deep Research の進行状況管理を行います。

**エンドポイント**:
- `POST /deep-research/:threadId/progress` - AI Agent Server からの進行状況受信（コールバック）
- `GET /deep-research/:threadId/progress/stream` - SSE で進行状況をストリーミング
- `GET /deep-research/:threadId/progress/history` - 進行状況履歴取得
- `DELETE /deep-research/:threadId/progress` - 進行状況クリア

**SSE 実装例**:
```typescript
app.get('/deep-research/:threadId/progress/stream', async (c) => {
  const { threadId } = c.req.param();

  return streamSSE(c, async (stream) => {
    // 進行状況を取得してストリーミング
    const progressList = await getDeepResearchProgress(threadId);

    for (const progress of progressList) {
      await stream.writeSSE({
        data: JSON.stringify(progress),
      });
    }
  });
});
```

---

### 5. thread.ts - Thread 管理
Thread（会話）の作成、取得を行います。

**エンドポイント**:
- `POST /threads` - 新規 Thread 作成
- `GET /threads` - Thread 一覧取得
- `GET /threads/:threadId` - Thread 詳細取得
- `GET /threads/:threadId/messages` - Thread のメッセージ一覧取得
- `DELETE /threads/:threadId` - Thread 削除

---

### 6. user.ts - ユーザー管理
ユーザー情報の取得・更新を行います。

**エンドポイント**:
- `GET /users/me` - 自分のユーザー情報取得
- `PUT /users/me` - ユーザー情報更新
- `DELETE /users/me` - ユーザー削除

---

### 7. patentSearch.ts - 特許検索
特許検索式生成タスクの管理を行います。

**エンドポイント**:
- `GET /patent-search/:taskId` - 特許検索タスク取得

---

### 8. patentWordSearch.ts - 特許ワード検索
特許ワード検索タスクの管理を行います。

**エンドポイント**:
- `GET /patent-word-search/:taskId` - 特許ワード検索タスク取得

---

### 9. patentStructureTable.ts - 特許構成表
特許構成表作成タスクの管理を行います。

**エンドポイント**:
- `GET /patent-structure-table/:taskId` - 特許構成表タスク取得

---

### 10. patentClearance.ts - 特許クリアランス
特許クリアランスタスクの管理を行います。

**エンドポイント**:
- `GET /patent-clearance/:taskId` - 特許クリアランスタスク取得
- `GET /patent-clearance/:taskId/details/:comparisonId` - 対比表詳細取得

## Hono の基本パターン

### 1. OpenAPI 統合
Zod スキーマを使用した型安全な API 定義:

```typescript
import { OpenAPIHono } from '@hono/zod-openapi';
import { z } from 'zod';

const app = new OpenAPIHono();

app.openapi(
  {
    method: 'post',
    path: '/users',
    request: {
      body: {
        content: {
          'application/json': {
            schema: z.object({
              name: z.string(),
              email: z.string().email(),
            }),
          },
        },
      },
    },
    responses: {
      200: {
        description: 'Success',
        content: {
          'application/json': {
            schema: z.object({
              id: z.string(),
              name: z.string(),
              email: z.string(),
            }),
          },
        },
      },
    },
  },
  async (c) => {
    const body = c.req.valid('json');
    const user = await createUser(body);
    return c.json(user);
  }
);
```

### 2. バリデーション
Zod スキーマでリクエストボディを検証:

```typescript
import { zValidator } from '@hono/zod-validator';
import { loginSchema } from '@/validations/auth';

app.post('/login', zValidator('json', loginSchema), async (c) => {
  const body = c.req.valid('json');
  // body は型安全
});
```

### 3. ミドルウェア
認証ミドルウェアの適用:

```typescript
import { authMiddleware } from '@/middlewares/auth';

app.use('/users/me', authMiddleware);
app.get('/users/me', async (c) => {
  const user = c.get('user'); // ミドルウェアから取得
  return c.json(user);
});
```

### 4. エラーハンドリング
エラーレスポンスの返却:

```typescript
app.post('/login', async (c) => {
  try {
    const result = await login(body);
    return c.json(result);
  } catch (error) {
    return c.json({ error: error.message }, 400);
  }
});
```

## API 設計のベストプラクティス

### 1. RESTful な設計
HTTP メソッドとリソースを適切に対応させる:

- `GET /resources` - 一覧取得
- `GET /resources/:id` - 詳細取得
- `POST /resources` - 新規作成
- `PUT /resources/:id` - 更新
- `DELETE /resources/:id` - 削除

### 2. 統合 API Pattern
関連する処理は統合 API で一元管理:

```typescript
// ✅ Good: 統合 API
POST /threads/:threadId/messages
{
  "content": "こんにちは",
  "agentType": "CHAT_AI",
  "agentOptions": {}
}

// ❌ Bad: 個別エンドポイント
POST /threads/:threadId/chat-ai
POST /threads/:threadId/deep-research
POST /threads/:threadId/patent-search
```

### 3. バリデーション必須
**重要**: すべてのリクエストボディは Zod スキーマで検証してください。

```typescript
// validations/message.ts
export const sendMessageWithAgentSchema = z.object({
  content: z.string().min(1),
  agentType: z.nativeEnum(AIAgentType),
  agentOptions: z.object({
    // Agent 固有のオプション
  }),
});

// apis/message.ts
app.post('/messages', zValidator('json', sendMessageWithAgentSchema), async (c) => {
  // ...
});
```

### 4. サービス層の分離
API ルートはサービス層を呼び出すだけ:

```typescript
// ✅ Good: サービス層に処理を委譲
app.post('/users', async (c) => {
  const body = c.req.valid('json');
  const user = await userService.createUser(body);
  return c.json(user);
});

// ❌ Bad: API ルートに処理を直接記述
app.post('/users', async (c) => {
  const body = c.req.valid('json');
  const hashedPassword = await hash(body.password);
  const user = await prisma.user.create({
    data: { ...body, password: hashedPassword },
  });
  return c.json(user);
});
```

### 5. エラーレスポンスの統一
エラーレスポンスは一貫した形式で返す:

```typescript
{
  "error": {
    "message": "Validation error",
    "code": "VALIDATION_ERROR",
    "details": [...]
  }
}
```

## 新しい API の追加手順

1. **バリデーションスキーマ作成**: `src/validations/` に Zod スキーマを追加
2. **サービス層実装**: `src/services/` にビジネスロジックを実装
3. **API ルート定義**: `src/apis/` に新しい API ファイルを作成
4. **OpenAPI 定義**: `app.openapi()` でエンドポイントを定義
5. **テスト追加**: `src/tests/integration/apis/` にテストを追加
6. **メインルーターに登録**: `src/index.ts` でルートを登録

## 関連ドキュメント

- [Hono 公式ドキュメント](https://hono.dev/)
- [OpenAPI Hono](https://github.com/honojs/middleware/tree/main/packages/zod-openapi)
- [バリデーションスキーマ](../validations/README.md)
- [サービス層](../services/README.md)
- [ミドルウェア](../middlewares/README.md)
- [AgentDispatcher 統合 API](../services/README.md#1-agentdispatcherts---ai-agent-ディスパッチャー)
