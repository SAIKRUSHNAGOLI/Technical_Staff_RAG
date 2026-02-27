# Form Schemas Directory

## 概要

このディレクトリには、React Hook Form と連携する Zod バリデーションスキーマが配置されています。フォームの入力値を型安全に検証し、エラーメッセージを提供します。

## Zod とは

Zod は TypeScript のための型安全なスキーマ検証ライブラリです。以下の特徴があります:

- **TypeScript ファースト**: 型推論が強力
- **シンプルな API**: 直感的なスキーマ定義
- **エラーメッセージ**: カスタマイズ可能
- **React Hook Form 連携**: `@hookform/resolvers` で簡単に統合

## ディレクトリ構造

```bash
form-schemas/
├── README.md                  # このファイル
├── loginFormSchema.ts         # ログインフォームスキーマ
├── registerFormSchema.ts      # 新規登録フォームスキーマ
├── userProfileFormSchema.ts   # ユーザープロフィール編集スキーマ
└── patentSearchFormSchema.ts  # 特許検索フォームスキーマ
```

## 主要スキーマファイル

### 1. loginFormSchema.ts - ログインフォーム
ログインフォームの入力値を検証します。

**スキーマ定義**:
```typescript
import { z } from 'zod';

export const loginFormSchema = z.object({
  email: z
    .string()
    .min(1, { message: 'メールアドレスを入力してください' })
    .email({ message: '有効なメールアドレスを入力してください' }),
  password: z
    .string()
    .min(8, { message: 'パスワードは8文字以上で入力してください' }),
});

// スキーマから型を推論
export type LoginFormData = z.infer<typeof loginFormSchema>;
```

**使用例**:
```typescript
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { loginFormSchema, LoginFormData } from '@/form-schemas/loginFormSchema';

const LoginForm = () => {
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginFormData>({
    resolver: zodResolver(loginFormSchema),
  });

  const onSubmit = (data: LoginFormData) => {
    console.log(data);
    // { email: "user@example.com", password: "password123" }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      <input {...register('email')} />
      {errors.email && <span>{errors.email.message}</span>}

      <input type="password" {...register('password')} />
      {errors.password && <span>{errors.password.message}</span>}

      <button type="submit">Login</button>
    </form>
  );
};
```

---

### 2. registerFormSchema.ts - 新規登録フォーム
新規登録フォームの入力値を検証します。

**スキーマ定義**:
```typescript
import { z } from 'zod';

export const registerFormSchema = z
  .object({
    name: z
      .string()
      .min(1, { message: '名前を入力してください' })
      .max(50, { message: '名前は50文字以内で入力してください' }),
    email: z
      .string()
      .min(1, { message: 'メールアドレスを入力してください' })
      .email({ message: '有効なメールアドレスを入力してください' }),
    password: z
      .string()
      .min(8, { message: 'パスワードは8文字以上で入力してください' })
      .regex(/[A-Z]/, { message: 'パスワードには大文字を含めてください' })
      .regex(/[a-z]/, { message: 'パスワードには小文字を含めてください' })
      .regex(/[0-9]/, { message: 'パスワードには数字を含めてください' }),
    confirmPassword: z
      .string()
      .min(1, { message: 'パスワード（確認）を入力してください' }),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: 'パスワードが一致しません',
    path: ['confirmPassword'],
  });

export type RegisterFormData = z.infer<typeof registerFormSchema>;
```

---

### 3. userProfileFormSchema.ts - ユーザープロフィール編集
ユーザープロフィール編集フォームの入力値を検証します。

**スキーマ定義**:
```typescript
import { z } from 'zod';

export const userProfileFormSchema = z.object({
  name: z
    .string()
    .min(1, { message: '名前を入力してください' })
    .max(50, { message: '名前は50文字以内で入力してください' }),
  bio: z
    .string()
    .max(200, { message: '自己紹介は200文字以内で入力してください' })
    .optional(),
  avatarUrl: z
    .string()
    .url({ message: '有効なURLを入力してください' })
    .optional(),
});

export type UserProfileFormData = z.infer<typeof userProfileFormSchema>;
```

---

### 4. patentSearchFormSchema.ts - 特許検索フォーム
特許検索フォームの入力値を検証します。

**スキーマ定義**:
```typescript
import { z } from 'zod';
import { PatentSearchType } from '@/types/enum/PatentSearchType';

export const patentSearchFormSchema = z.object({
  inventionDescription: z
    .string()
    .min(10, { message: '発明の説明は10文字以上で入力してください' }),
  searchType: z.nativeEnum(PatentSearchType, {
    errorMap: () => ({ message: '検索タイプを選択してください' }),
  }),
  keywords: z
    .array(z.string())
    .min(1, { message: 'キーワードを1つ以上入力してください' })
    .optional(),
});

export type PatentSearchFormData = z.infer<typeof patentSearchFormSchema>;
```

## Zod スキーマの基本

### 1. 基本的な型
```typescript
import { z } from 'zod';

// 文字列
z.string();

// 数値
z.number();

// 真偽値
z.boolean();

// 日付
z.date();

// オブジェクト
z.object({
  name: z.string(),
  age: z.number(),
});

// 配列
z.array(z.string());

// Enum
z.enum(['option1', 'option2']);

// ネイティブ Enum
z.nativeEnum(MyEnum);
```

### 2. バリデーションルール
```typescript
// 必須
z.string().min(1);

// 最小・最大長
z.string().min(8).max(50);

// 正規表現
z.string().regex(/^[A-Z]/);

// メールアドレス
z.string().email();

// URL
z.string().url();

// オプショナル
z.string().optional();

// デフォルト値
z.string().default('default value');

// カスタムバリデーション
z.string().refine((val) => val.length > 5, {
  message: '5文字以上で入力してください',
});
```

### 3. エラーメッセージのカスタマイズ
```typescript
z.string().min(1, { message: 'この項目は必須です' });
z.string().email({ message: '有効なメールアドレスを入力してください' });
```

### 4. オブジェクト間のバリデーション
```typescript
const schema = z
  .object({
    password: z.string().min(8),
    confirmPassword: z.string(),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: 'パスワードが一致しません',
    path: ['confirmPassword'], // エラーを表示するフィールド
  });
```

## React Hook Form との連携

### 基本的な使い方
```typescript
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { loginFormSchema, LoginFormData } from '@/form-schemas/loginFormSchema';

const Form = () => {
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormData>({
    resolver: zodResolver(loginFormSchema),
    defaultValues: {
      email: '',
      password: '',
    },
  });

  const onSubmit = async (data: LoginFormData) => {
    await login(data);
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      <input {...register('email')} />
      {errors.email && <span>{errors.email.message}</span>}

      <input type="password" {...register('password')} />
      {errors.password && <span>{errors.password.message}</span>}

      <button type="submit" disabled={isSubmitting}>
        Submit
      </button>
    </form>
  );
};
```

## ベストプラクティス

### 1. スキーマとフォームを分離
スキーマ定義はフォームコンポーネントと分離し、`form-schemas/` に配置します。

### 2. 型推論を活用
`z.infer<typeof schema>` で型を推論し、型安全性を保ちます。

```typescript
export type LoginFormData = z.infer<typeof loginFormSchema>;
```

### 3. エラーメッセージは日本語で
ユーザーフレンドリーなエラーメッセージを提供します。

```typescript
z.string().min(1, { message: 'この項目は必須です' });
```

### 4. System Server のバリデーションと同期
Frontend のバリデーションは System Server のバリデーション（Zod スキーマ）と一致させます。

**System Server**: `system-server/src/validations/message.ts`

```typescript
export const sendMessageWithAgentSchema = z.object({
  threadId: z.string().uuid(),
  content: z.string().min(1),
  agentType: z.nativeEnum(AIAgentType),
  agentOptions: z.object({ ... }),
});
```

**Frontend**: `frontend/src/form-schemas/sendMessageFormSchema.ts`

```typescript
export const sendMessageFormSchema = z.object({
  content: z.string().min(1, { message: 'メッセージを入力してください' }),
  agentType: z.nativeEnum(AIAgentType),
  agentOptions: z.object({ ... }),
});
```

### 5. 再利用可能なスキーマ
共通のバリデーションルールは再利用します。

```typescript
// 共通スキーマ
export const emailSchema = z
  .string()
  .email({ message: '有効なメールアドレスを入力してください' });

export const passwordSchema = z
  .string()
  .min(8, { message: 'パスワードは8文字以上で入力してください' });

// 再利用
export const loginFormSchema = z.object({
  email: emailSchema,
  password: passwordSchema,
});

export const registerFormSchema = z.object({
  email: emailSchema,
  password: passwordSchema,
  confirmPassword: passwordSchema,
});
```

## 新しいスキーマの追加手順

1. **ファイル作成**: `form-schemas/` に新しいスキーマファイルを作成
2. **スキーマ定義**: Zod を使用してスキーマを定義
3. **型推論**: `z.infer<typeof schema>` で型を推論
4. **エクスポート**: スキーマと型をエクスポート
5. **フォームで使用**: React Hook Form の `resolver` に設定

## 関連ドキュメント

- [Zod 公式ドキュメント](https://zod.dev/)
- [React Hook Form 公式ドキュメント](https://react-hook-form.com/)
- [System Server バリデーション](../../../system-server/src/validations/README.md)
- [型定義](../types/README.md)
