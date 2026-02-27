# Middlewares Directory

## 概要

このディレクトリには、Hono ミドルウェアが配置されています。リクエストの前処理や認証、ロギングなどを担当します。

## ミドルウェアの役割

- **認証**: JWT トークンの検証
- **CORS**: クロスオリジンリクエストの制御
- **ロギング**: リクエスト/レスポンスのログ出力
- **エラーハンドリング**: グローバルエラーハンドラー

## ディレクトリ構造

```bash
middlewares/
├── README.md         # このファイル
├── auth.ts           # 認証ミドルウェア
├── cors.ts           # CORS ミドルウェア
├── logger.ts         # ロギングミドルウェア
└── errorHandler.ts   # エラーハンドリングミドルウェア
```

## 主要ミドルウェアファイル

### 1. auth.ts - 認証ミドルウェア
JWT トークンを検証し、ユーザー情報を取得します。

```typescript
import { createMiddleware } from 'hono/factory';
import { verifyAccessToken } from '@/libs/jwt';
import { getUserById } from '@/services/user';

export const authMiddleware = createMiddleware(async (c, next) => {
  const authHeader = c.req.header('Authorization');

  if (!authHeader || !authHeader.startsWith('Bearer ')) {
    return c.json({ error: 'Unauthorized' }, 401);
  }

  const token = authHeader.substring(7);

  try {
    const payload = await verifyAccessToken(token);
    const user = await getUserById(payload.userId as string);

    if (!user) {
      return c.json({ error: 'User not found' }, 404);
    }

    c.set('user', user);
    await next();
  } catch (error) {
    return c.json({ error: 'Invalid token' }, 401);
  }
});
```

**使用例**:
```typescript
import { authMiddleware } from '@/middlewares/auth';

app.use('/users/me', authMiddleware);
app.get('/users/me', async (c) => {
  const user = c.get('user');
  return c.json(user);
});
```

---

### 2. cors.ts - CORS ミドルウェア
クロスオリジンリクエストを制御します。

```typescript
import { cors } from 'hono/cors';

export const corsMiddleware = cors({
  origin: process.env.FRONTEND_URL || 'http://localhost:3333',
  allowMethods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
  allowHeaders: ['Content-Type', 'Authorization'],
  credentials: true,
});
```

---

### 3. logger.ts - ロギングミドルウェア
リクエスト/レスポンスのログを出力します。

```typescript
import { logger } from 'hono/logger';

export const loggerMiddleware = logger((message) => {
  console.log(`[${new Date().toISOString()}] ${message}`);
});
```

---

### 4. errorHandler.ts - エラーハンドリング
グローバルエラーハンドラーです。

```typescript
import { createMiddleware } from 'hono/factory';

export const errorHandlerMiddleware = createMiddleware(async (c, next) => {
  try {
    await next();
  } catch (error) {
    console.error('Error:', error);
    return c.json(
      {
        error: {
          message: error.message || 'Internal Server Error',
          code: 'INTERNAL_ERROR',
        },
      },
      500
    );
  }
});
```

## ミドルウェアの適用

### 1. グローバル適用
すべてのルートに適用:

```typescript
import { Hono } from 'hono';
import { corsMiddleware } from '@/middlewares/cors';
import { loggerMiddleware } from '@/middlewares/logger';

const app = new Hono();

app.use('*', corsMiddleware);
app.use('*', loggerMiddleware);
```

### 2. 特定のルートに適用
特定のルートのみに適用:

```typescript
import { authMiddleware } from '@/middlewares/auth';

app.use('/users/me', authMiddleware);
app.get('/users/me', async (c) => {
  const user = c.get('user');
  return c.json(user);
});
```

### 3. ルートグループに適用
ルートグループ全体に適用:

```typescript
const protectedRoutes = new Hono();

protectedRoutes.use('*', authMiddleware);
protectedRoutes.get('/me', async (c) => { ... });
protectedRoutes.put('/me', async (c) => { ... });

app.route('/users', protectedRoutes);
```

## ベストプラクティス

### 1. エラーハンドリング
ミドルウェアは適切にエラーをハンドリングし、レスポンスを返す。

### 2. コンテキストへの値の設定
認証情報などはコンテキストに設定:

```typescript
c.set('user', user);
```

### 3. next() の呼び出し
ミドルウェアチェーンを続けるため、必ず `await next()` を呼び出す。

## 関連ドキュメント

- [Hono ミドルウェア公式ドキュメント](https://hono.dev/docs/guides/middleware)
- [認証](../libs/README.md#1-jwtts---jwt-トークン)
- [API ルート](../apis/README.md)
