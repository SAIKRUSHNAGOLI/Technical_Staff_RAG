# Constants Directory

## 概要

このディレクトリには、アプリケーション全体で使用される定数が配置されています。定数を一元管理することで、コードの保守性と可読性を向上させます。

## 定数とは

アプリケーション内で変更されない固定値です。以下の特徴があります:

- **不変**: 実行時に変更されない
- **一元管理**: 1 箇所で定義し、複数箇所で参照
- **型安全**: TypeScript の `const` や `as const` を使用
- **意味のある名前**: マジックナンバーを避ける

## ディレクトリ構造

```bash
constants/
├── README.md           # このファイル
├── api.ts              # API 関連定数（エンドポイント、タイムアウトなど）
├── routes.ts           # ルート定義（パス定数）
├── colors.ts           # カラーパレット
├── config.ts           # アプリケーション設定
└── messages.ts         # メッセージ定数（エラーメッセージなど）
```

## 主要定数ファイル

### 1. api.ts - API 関連定数
API エンドポイント、タイムアウト、リトライ設定などを定義します。

**定数定義**:
```typescript
export const API_BASE_URL = import.meta.env.VITE_SERVER_URL || 'http://localhost:3755';

export const API_ENDPOINTS = {
  AUTH: {
    LOGIN: '/auth/login',
    REGISTER: '/auth/register',
    LOGOUT: '/auth/logout',
    REFRESH: '/auth/refresh',
  },
  THREADS: {
    LIST: '/threads',
    CREATE: '/threads',
    GET: (threadId: string) => `/threads/${threadId}`,
    MESSAGES: (threadId: string) => `/threads/${threadId}/messages`,
  },
  DEEP_RESEARCH: {
    PROGRESS_STREAM: (threadId: string) => `/deep-research/${threadId}/progress/stream`,
    PROGRESS_HISTORY: (threadId: string) => `/deep-research/${threadId}/progress/history`,
  },
} as const;

export const API_TIMEOUT = 30000; // 30秒
export const API_RETRY_COUNT = 3;
export const API_RETRY_DELAY = 1000; // 1秒
```

**使用例**:
```typescript
import { API_ENDPOINTS } from '@/constants/api';

const response = await fetch(`${API_BASE_URL}${API_ENDPOINTS.AUTH.LOGIN}`, {
  method: 'POST',
  body: JSON.stringify(credentials),
});
```

---

### 2. routes.ts - ルート定義
アプリケーションのルートパスを定義します。

**定数定義**:
```typescript
export const ROUTES = {
  HOME: '/',
  LOGIN: '/login',
  REGISTER: '/register',
  MY_PAGE: '/my-page',
  TALK_ROOM: '/talk-room/:threadId',
  NOT_FOUND: '/404',
} as const;

// ルートパスを生成するヘルパー関数
export const createTalkRoomPath = (threadId: string) => {
  return `/talk-room/${threadId}`;
};
```

**使用例**:
```typescript
import { useNavigate } from 'react-router';
import { ROUTES, createTalkRoomPath } from '@/constants/routes';

const Component = () => {
  const navigate = useNavigate();

  const handleNavigate = (threadId: string) => {
    navigate(createTalkRoomPath(threadId));
  };

  return <button onClick={() => handleNavigate('123')}>Go to Talk Room</button>;
};
```

---

### 3. colors.ts - カラーパレット
アプリケーションで使用するカラーを定義します。

**定数定義**:
```typescript
export const COLORS = {
  PRIMARY: '#3B82F6',
  SECONDARY: '#8B5CF6',
  SUCCESS: '#10B981',
  WARNING: '#F59E0B',
  ERROR: '#EF4444',
  INFO: '#3B82F6',
  TEXT: {
    PRIMARY: '#1F2937',
    SECONDARY: '#6B7280',
    DISABLED: '#9CA3AF',
  },
  BACKGROUND: {
    PRIMARY: '#FFFFFF',
    SECONDARY: '#F3F4F6',
    TERTIARY: '#E5E7EB',
  },
  BORDER: '#D1D5DB',
} as const;
```

**使用例**:
```typescript
import { COLORS } from '@/constants/colors';

const Button = styled.button`
  background-color: ${COLORS.PRIMARY};
  color: ${COLORS.TEXT.PRIMARY};
  border: 1px solid ${COLORS.BORDER};
`;
```

---

### 4. config.ts - アプリケーション設定
アプリケーション全体の設定値を定義します。

**定数定義**:
```typescript
export const APP_NAME = 'Acompany ODC AI Agent';
export const APP_VERSION = '1.0.0';

export const PAGINATION = {
  DEFAULT_PAGE_SIZE: 20,
  MAX_PAGE_SIZE: 100,
} as const;

export const FILE_UPLOAD = {
  MAX_FILE_SIZE: 10 * 1024 * 1024, // 10MB
  ALLOWED_EXTENSIONS: ['.pdf', '.png', '.jpg', '.jpeg'],
  ALLOWED_MIME_TYPES: ['application/pdf', 'image/png', 'image/jpeg'],
} as const;

export const VALIDATION = {
  MIN_PASSWORD_LENGTH: 8,
  MAX_PASSWORD_LENGTH: 128,
  MIN_NAME_LENGTH: 1,
  MAX_NAME_LENGTH: 50,
} as const;

export const LOCAL_STORAGE_KEYS = {
  ACCESS_TOKEN: 'accessToken',
  REFRESH_TOKEN: 'refreshToken',
  USER: 'user',
  THEME: 'theme',
} as const;
```

**使用例**:
```typescript
import { FILE_UPLOAD, LOCAL_STORAGE_KEYS } from '@/constants/config';

const validateFile = (file: File) => {
  if (file.size > FILE_UPLOAD.MAX_FILE_SIZE) {
    throw new Error('ファイルサイズが大きすぎます');
  }

  const extension = file.name.split('.').pop();
  if (!FILE_UPLOAD.ALLOWED_EXTENSIONS.includes(`.${extension}`)) {
    throw new Error('許可されていないファイル形式です');
  }
};

// LocalStorage キーの使用
const accessToken = localStorage.getItem(LOCAL_STORAGE_KEYS.ACCESS_TOKEN);
```

---

### 5. messages.ts - メッセージ定数
エラーメッセージ、成功メッセージ、通知メッセージなどを定義します。

**定数定義**:
```typescript
export const ERROR_MESSAGES = {
  NETWORK_ERROR: 'ネットワークエラーが発生しました',
  SERVER_ERROR: 'サーバーエラーが発生しました',
  UNAUTHORIZED: '認証エラーです。再度ログインしてください',
  FORBIDDEN: 'この操作を実行する権限がありません',
  NOT_FOUND: 'リソースが見つかりませんでした',
  VALIDATION_ERROR: '入力内容に誤りがあります',
} as const;

export const SUCCESS_MESSAGES = {
  LOGIN_SUCCESS: 'ログインに成功しました',
  LOGOUT_SUCCESS: 'ログアウトしました',
  SAVE_SUCCESS: '保存しました',
  DELETE_SUCCESS: '削除しました',
  UPDATE_SUCCESS: '更新しました',
} as const;

export const CONFIRM_MESSAGES = {
  DELETE_CONFIRM: '本当に削除しますか?',
  LOGOUT_CONFIRM: 'ログアウトしますか?',
  DISCARD_CHANGES: '変更を破棄しますか?',
} as const;
```

**使用例**:
```typescript
import { ERROR_MESSAGES, SUCCESS_MESSAGES } from '@/constants/messages';

const handleLogin = async (credentials: LoginCredentials) => {
  try {
    await login(credentials);
    toast.success(SUCCESS_MESSAGES.LOGIN_SUCCESS);
  } catch (error) {
    if (error.status === 401) {
      toast.error(ERROR_MESSAGES.UNAUTHORIZED);
    } else {
      toast.error(ERROR_MESSAGES.NETWORK_ERROR);
    }
  }
};
```

## 定数定義のベストプラクティス

### 1. `as const` を使用
TypeScript の `as const` を使用して、より厳密な型推論を行います。

```typescript
// ✅ Good: as const を使用
export const API_ENDPOINTS = {
  LOGIN: '/auth/login',
  LOGOUT: '/auth/logout',
} as const;
// 型: { readonly LOGIN: "/auth/login"; readonly LOGOUT: "/auth/logout" }

// ❌ Bad: as const なし
export const API_ENDPOINTS = {
  LOGIN: '/auth/login',
  LOGOUT: '/auth/logout',
};
// 型: { LOGIN: string; LOGOUT: string }
```

### 2. 大文字のスネークケース
定数名は大文字のスネークケースを使用します。

```typescript
export const API_BASE_URL = 'http://localhost:3755';
export const MAX_FILE_SIZE = 10 * 1024 * 1024;
export const DEFAULT_PAGE_SIZE = 20;
```

### 3. グループ化
関連する定数はオブジェクトでグループ化します。

```typescript
export const VALIDATION = {
  MIN_PASSWORD_LENGTH: 8,
  MAX_PASSWORD_LENGTH: 128,
  MIN_NAME_LENGTH: 1,
  MAX_NAME_LENGTH: 50,
} as const;
```

### 4. マジックナンバーを避ける
ハードコードされた数値ではなく、意味のある定数名を使用します。

```typescript
// ✅ Good: 意味のある定数名
const isLongText = text.length > MAX_TEXT_LENGTH;

// ❌ Bad: マジックナンバー
const isLongText = text.length > 100;
```

### 5. 環境変数の使用
環境依存の値は `.env` ファイルから取得します。

```typescript
export const API_BASE_URL =
  import.meta.env.VITE_SERVER_URL || 'http://localhost:3755';
```

## Enum vs 定数オブジェクト

### Enum を使用する場合
- 型として使用する必要がある場合
- 値が少数で固定されている場合

```typescript
// types/enum/AIAgentType.ts
export enum AIAgentType {
  CHAT_AI = 'CHAT_AI',
  DEEP_RESEARCH = 'DEEP_RESEARCH',
}
```

### 定数オブジェクトを使用する場合
- 設定値やメッセージなど、グループ化された値
- ネストした構造が必要な場合

```typescript
// constants/api.ts
export const API_ENDPOINTS = {
  AUTH: {
    LOGIN: '/auth/login',
    LOGOUT: '/auth/logout',
  },
} as const;
```

## 新しい定数の追加手順

1. **ファイル選択**: 既存のファイルに追加するか、新しいファイルを作成
2. **定数定義**: `export const` で定数を定義
3. **型安全性**: `as const` を使用して型を厳密化
4. **ドキュメント**: JSDoc コメントで説明を追加（必要に応じて）
5. **使用**: コンポーネントや関数で定数を参照

## 関連ドキュメント

- [型定義](../types/README.md)
- [環境変数設定](../../../frontend/README.md#環境変数)
- [ルーティング](../router/README.md)
