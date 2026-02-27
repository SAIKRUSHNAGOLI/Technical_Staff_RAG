# Vendors Directory

## 概要

このディレクトリには、外部ライブラリの拡張や統合が配置されています。Prisma クライアントの設定やその他の外部サービス設定を管理します。

## ディレクトリ構造

```bash
vendors/
├── README.md           # このファイル
└── prisma/             # Prisma ORM 設定
    ├── schema.prisma   # Prisma スキーマ定義
    ├── migrations/     # マイグレーションファイル
    └── seed.ts         # シードデータ
```

## Prisma ORM

### schema.prisma - データベーススキーマ
データベースのテーブル構造を定義します。

**主要モデル**:
```prisma
model User {
  id        String   @id @default(uuid())
  email     String   @unique
  name      String
  avatarUrl String?
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt

  threads Thread[]
}

model Thread {
  id        String   @id @default(uuid())
  userId    String
  title     String
  agentType String
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt

  user     User      @relation(fields: [userId], references: [id])
  messages Message[]
}

model Message {
  id        String   @id @default(uuid())
  threadId  String
  role      String
  content   String   @db.Text
  createdAt DateTime @default(now())

  thread Thread @relation(fields: [threadId], references: [id])
}
```

### Prisma コマンド

```bash
# Prisma Client 生成
npx prisma generate

# マイグレーション作成
npx prisma migrate dev --name <migration-name>

# マイグレーション実行
npx prisma migrate deploy

# データベースリセット（開発環境のみ）
npx prisma migrate reset

# Prisma Studio（GUI ツール）
npx prisma studio

# マイグレーション状態確認
npx prisma migrate status
```

### Prisma Client の使用

```typescript
import { PrismaClient } from '@prisma/client';

const prisma = new PrismaClient();

// ユーザー作成
const user = await prisma.user.create({
  data: {
    email: 'user@example.com',
    name: 'John Doe',
  },
});

// ユーザー取得
const users = await prisma.user.findMany({
  where: {
    email: {
      contains: '@example.com',
    },
  },
  include: {
    threads: true,
  },
});

// ユーザー更新
await prisma.user.update({
  where: { id: userId },
  data: { name: 'Jane Doe' },
});

// ユーザー削除
await prisma.user.delete({
  where: { id: userId },
});
```

## ベストプラクティス

### 1. トランザクション
複数の DB 操作はトランザクションでラップ:

```typescript
await prisma.$transaction(async (tx) => {
  const thread = await tx.thread.create({ data: { ... } });
  const message = await tx.message.create({ data: { ... } });
  return { thread, message };
});
```

### 2. 型安全性
Prisma は自動的に TypeScript 型を生成します。

### 3. マイグレーション管理
スキーマ変更時は必ずマイグレーションを作成してください。

## 関連ドキュメント

- [Prisma 公式ドキュメント](https://www.prisma.io/docs)
- [サービス層](../services/README.md)
- [型定義](../types/README.md)
