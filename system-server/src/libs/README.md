# Libs Directory

## 概要

このディレクトリには、共通ライブラリやユーティリティ関数が配置されています。アプリケーション全体で使用される汎用的な関数を提供します。

## ライブラリの役割

- **共通関数**: 複数の場所で使用される関数
- **ヘルパー関数**: データの変換、フォーマット
- **ユーティリティ**: 日付操作、文字列操作など

## ディレクトリ構造

```bash
libs/
├── README.md         # このファイル
├── jwt.ts            # JWT トークン関連
├── hash.ts           # パスワードハッシュ化
├── date.ts           # 日付操作
└── ...
```

## 主要ライブラリファイル

### 1. jwt.ts - JWT トークン
JWT トークンの生成と検証を行います。

```typescript
import { SignJWT, jwtVerify } from 'jose';

export const generateAccessToken = async (userId: string) => {
  return await new SignJWT({ userId })
    .setProtectedHeader({ alg: 'HS256' })
    .setExpirationTime('1h')
    .sign(new TextEncoder().encode(process.env.JWT_SECRET));
};

export const verifyAccessToken = async (token: string) => {
  const { payload } = await jwtVerify(
    token,
    new TextEncoder().encode(process.env.JWT_SECRET)
  );
  return payload;
};
```

---

### 2. hash.ts - パスワードハッシュ化
パスワードのハッシュ化と検証を行います。

```typescript
import { hash, verify } from 'argon2';

export const hashPassword = async (password: string) => {
  return await hash(password);
};

export const verifyPassword = async (hashedPassword: string, password: string) => {
  return await verify(hashedPassword, password);
};
```

---

### 3. date.ts - 日付操作
日付のフォーマットや計算を行います。

```typescript
export const formatDate = (date: Date, format: string = 'YYYY-MM-DD') => {
  // ...
};

export const addDays = (date: Date, days: number) => {
  const result = new Date(date);
  result.setDate(result.getDate() + days);
  return result;
};
```

## ベストプラクティス

### 1. 純粋関数
副作用を持たない純粋関数として実装。

### 2. 型定義
引数と戻り値の型を明示的に定義。

### 3. テスト
ライブラリ関数は単体テストを追加。

## 関連ドキュメント

- [ユーティリティ](../utils/README.md)
- [サービス層](../services/README.md)
