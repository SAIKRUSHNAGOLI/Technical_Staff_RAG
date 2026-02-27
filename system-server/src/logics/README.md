# Logics Directory

## 概要

このディレクトリには、ビジネスロジックの実装が配置されています。サービス層よりも複雑な処理や、複数のサービスを組み合わせた処理を担当します。

## ロジック層の役割

- **複雑なビジネスロジック**: 複数のサービスを組み合わせた処理
- **ドメインロジック**: アプリケーション固有のビジネスルール
- **データ変換**: 外部 API のデータを内部形式に変換

## ディレクトリ構造

```bash
logics/
├── README.md             # このファイル
├── authLogic.ts          # 認証ロジック
├── threadLogic.ts        # Thread ロジック
└── ...
```

## ロジック層 vs サービス層

### サービス層
- シンプルなデータアクセス
- 1 つのリソースに対する CRUD 操作
- 外部 API の呼び出し

### ロジック層
- 複数のサービスを組み合わせた処理
- 複雑なビジネスルール
- データ変換と計算

## 使用例

```typescript
// logics/authLogic.ts
import { verifyGoogleToken, findOrCreateUser, generateTokens } from '@/services/user';

export const googleLogin = async (idToken: string) => {
  // 1. Google トークンを検証
  const googleUser = await verifyGoogleToken(idToken);

  // 2. ユーザーを作成または取得
  const user = await findOrCreateUser(googleUser);

  // 3. JWT トークンを生成
  const tokens = await generateTokens(user);

  return { user, tokens };
};
```

## ベストプラクティス

### 1. サービス層の組み合わせ
ロジック層は複数のサービスを呼び出します。

```typescript
import { createThread } from '@/services/thread';
import { saveMessage } from '@/services/message';

export const createThreadWithFirstMessage = async (
  userId: string,
  title: string,
  content: string
) => {
  const thread = await createThread({ userId, title });
  const message = await saveMessage(thread.id, 'user', content);
  return { thread, message };
};
```

### 2. トランザクション
複数の DB 操作はトランザクションでラップ。

### 3. エラーハンドリング
適切なエラーをスローし、上位層でハンドリング。

## 関連ドキュメント

- [サービス層](../services/README.md)
- [API ルート](../apis/README.md)
