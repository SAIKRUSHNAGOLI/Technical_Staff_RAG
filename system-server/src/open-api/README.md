# Open-API Directory

## 概要

このディレクトリには、OpenAPI 仕様でAPI のリクエスト/レスポンススキーマを定義するファイルが配置されています。Swagger UI で API ドキュメントを自動生成します。

## OpenAPI の役割

- **API ドキュメント**: Swagger UI で API 仕様を可視化
- **スキーマ定義**: リクエスト/レスポンスの型定義
- **バリデーション**: Zod スキーマとの統合

## ディレクトリ構造

```bash
open-api/
├── README.md         # このファイル
├── message.ts        # メッセージ関連 API スキーマ
├── auth.ts           # 認証関連 API スキーマ
├── user.ts           # ユーザー関連 API スキーマ
└── ...
```

## OpenAPI スキーマ定義

### 基本パターン
```typescript
import { createRoute, z } from '@hono/zod-openapi';

export const sendMessageRoute = createRoute({
  method: 'post',
  path: '/threads/{threadId}/messages',
  request: {
    params: z.object({
      threadId: z.string(),
    }),
    body: {
      content: {
        'application/json': {
          schema: z.object({
            content: z.string(),
            agentType: z.string(),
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
            message: z.object({
              id: z.string(),
              content: z.string(),
            }),
          }),
        },
      },
    },
  },
});
```

## Swagger UI

OpenAPI 仕様は Swagger UI で閲覧できます:

- **Swagger UI**: http://localhost:3755/ui
- **OpenAPI JSON**: http://localhost:3755/doc

## ベストプラクティス

### 1. Zod スキーマを再利用
バリデーションスキーマ（`validations/`）を再利用します。

```typescript
import { sendMessageWithAgentSchema } from '@/validations/message';

export const sendMessageRoute = createRoute({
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
  // ...
});
```

### 2. 説明を追加
API の説明を追加して、ドキュメントをわかりやすくします。

```typescript
export const sendMessageRoute = createRoute({
  method: 'post',
  path: '/threads/{threadId}/messages',
  summary: 'Send message to AI Agent',
  description: 'Send a message to the specified thread with AI Agent',
  tags: ['Messages'],
  // ...
});
```

## 関連ドキュメント

- [OpenAPI Hono 公式ドキュメント](https://github.com/honojs/middleware/tree/main/packages/zod-openapi)
- [バリデーション](../validations/README.md)
- [API ルート](../apis/README.md)
