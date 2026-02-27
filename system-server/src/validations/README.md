# Validations Directory

## 概要

このディレクトリには、API リクエストボディのバリデーションスキーマ（Zod）が配置されています。すべての API エンドポイントで入力値を検証し、型安全性とデータの整合性を保証します。

## Zod バリデーションの重要性

**重要**: Frontend と System Server 間の通信では、**必ずバリデーションスキーマを定義してください**。バリデーションを省略すると、実行時にエラーが発生します。

## ディレクトリ構造

```bash
validations/
├── README.md          # このファイル
├── message.ts         # メッセージ送信バリデーション（統合 API）
├── auth.ts            # 認証バリデーション
├── user.ts            # ユーザー関連バリデーション
├── thread.ts          # Thread 関連バリデーション
└── ...
```

## 主要バリデーションファイル

### 1. message.ts - メッセージ送信（最重要）
統合 API のバリデーションスキーマです。

**スキーマ定義**:
```typescript
import { z } from 'zod';
import { AIAgentType } from '@/types/enum/AIAgentType';

export const sendMessageWithAgentSchema = z.object({
  content: z.string().min(1),
  agentType: z.nativeEnum(AIAgentType),
  agentOptions: z.object({
    // Deep Research
    researchType: z.string().optional(),

    // Patent Search
    searchType: z.string().optional(),
    relatedTaskId: z.string().optional(),

    // Patent Structure Table
    pdfContent: z.string().optional(),
    filename: z.string().optional(),

    // Patent Clearance
    inventionClaims: z.string().optional(),
    targetPatentNumbers: z.array(z.string()).optional(),

    // Patent Word Search
    keywords: z.array(z.string()).optional(),
    keywordMatchMode: z.enum(['AND', 'OR']).optional(),
  }),
});
```

**新しい AI Agent を追加する際のチェックリスト**:
- [ ] Zod スキーマに新しいフィールドを追加したか？
- [ ] TypeScript 型定義に新しいフィールドを追加したか？（`types/req/message/SendMessageWithAgentReq.ts`）
- [ ] Frontend の Enum が一致しているか？（`frontend/src/types/enum/AIAgentType.ts`）
- [ ] `npm run build` でビルドエラーが出ないか？

---

### 2. auth.ts - 認証バリデーション
認証関連のバリデーションスキーマです。

**スキーマ定義**:
```typescript
import { z } from 'zod';

export const googleAuthSchema = z.object({
  idToken: z.string().min(1),
});

export const loginSchema = z.object({
  email: z.string().email(),
  password: z.string().min(8),
});

export const registerSchema = z.object({
  name: z.string().min(1).max(50),
  email: z.string().email(),
  password: z.string().min(8),
});
```

---

### 3. user.ts - ユーザーバリデーション
ユーザー情報の更新バリデーションです。

**スキーマ定義**:
```typescript
import { z } from 'zod';

export const updateUserSchema = z.object({
  name: z.string().min(1).max(50).optional(),
  avatarUrl: z.string().url().optional(),
});
```

---

### 4. thread.ts - Thread バリデーション
Thread 作成のバリデーションです。

**スキーマ定義**:
```typescript
import { z } from 'zod';
import { AIAgentType } from '@/types/enum/AIAgentType';

export const createThreadSchema = z.object({
  title: z.string().min(1).max(100),
  agentType: z.nativeEnum(AIAgentType),
});
```

## バリデーションスキーマの使用方法

### 1. Hono での使用
```typescript
import { zValidator } from '@hono/zod-validator';
import { sendMessageWithAgentSchema } from '@/validations/message';

app.post(
  '/threads/:threadId/messages',
  zValidator('json', sendMessageWithAgentSchema),
  async (c) => {
    const body = c.req.valid('json'); // 型安全
    // ...
  }
);
```

### 2. OpenAPI Hono での使用
```typescript
import { createRoute } from '@hono/zod-openapi';
import { sendMessageWithAgentSchema } from '@/validations/message';

const route = createRoute({
  method: 'post',
  path: '/threads/{threadId}/messages',
  request: {
    body: {
      content: {
        'application/json': {
          schema: sendMessageWithAgentSchema,
        },
      },
    },
  },
  responses: {
    200: { description: 'Success' },
  },
});
```

## ベストプラクティス

### 1. Frontend との同期
Frontend のバリデーションスキーマ（`frontend/src/form-schemas/`）と一致させてください。

### 2. エラーメッセージの日本語化
エラーメッセージは日本語で提供します。

```typescript
export const loginSchema = z.object({
  email: z
    .string()
    .min(1, { message: 'メールアドレスを入力してください' })
    .email({ message: '有効なメールアドレスを入力してください' }),
  password: z
    .string()
    .min(8, { message: 'パスワードは8文字以上で入力してください' }),
});
```

### 3. 型の推論
Zod スキーマから型を推論します。

```typescript
import { z } from 'zod';

export const sendMessageWithAgentSchema = z.object({
  // ...
});

export type SendMessageWithAgentReq = z.infer<typeof sendMessageWithAgentSchema>;
```

## 新しいバリデーションスキーマの追加手順

1. **スキーマファイル作成**: `validations/` に新しいスキーマファイルを作成
2. **Zod スキーマ定義**: `z.object()` でスキーマを定義
3. **型推論**: `z.infer<typeof schema>` で型を推論
4. **エクスポート**: スキーマと型をエクスポート
5. **API ルートで使用**: `zValidator` でバリデーションを適用

## 関連ドキュメント

- [Zod 公式ドキュメント](https://zod.dev/)
- [Hono バリデーション](https://hono.dev/docs/guides/validation)
- [Frontend バリデーション](../../../frontend/src/form-schemas/README.md)
- [型定義](../types/README.md)
- [API ルート](../apis/README.md)
- [CLAUDE.md - バリデーションスキーマルール](../../../CLAUDE.md#validation-schema-rules-必須)
