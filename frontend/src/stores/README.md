# Stores Directory

## 概要

このディレクトリには、Jotai を使用したグローバル状態管理（Atoms）が配置されています。アプリケーション全体で共有する状態を Atoms として定義し、型安全な状態管理を提供します。

## Jotai とは

Jotai は、React のための軽量でシンプルな状態管理ライブラリです。以下の特徴があります:

- **Atomic State**: 状態を小さな Atom に分割
- **TypeScript サポート**: 完全な型安全性
- **ボトムアップアプローチ**: グローバル Provider 不要
- **パフォーマンス**: 必要な部分のみ再レンダリング

## ディレクトリ構造

```bash
stores/
├── README.md          # このファイル
├── authAtom.ts        # 認証状態（ユーザー情報、JWT トークン）
├── threadAtom.ts      # Thread 状態（現在の Thread、メッセージ一覧）
├── agentAtom.ts       # AI Agent 状態（選択中の Agent タイプ）
└── uiAtom.ts          # UI 状態（モーダル、ローディングなど）
```

## 主要 Atom ファイル

### 1. authAtom.ts - 認証状態
ユーザーの認証状態を管理します。

**Atoms**:
```typescript
// ユーザー情報 Atom
export const userAtom = atom<User | null>(null);

// アクセストークン Atom
export const accessTokenAtom = atom<string | null>(
  localStorage.getItem('accessToken')
);

// リフレッシュトークン Atom
export const refreshTokenAtom = atom<string | null>(
  localStorage.getItem('refreshToken')
);

// ログイン状態 Atom（派生 Atom）
export const isAuthenticatedAtom = atom((get) => {
  return get(accessTokenAtom) !== null;
});
```

**使用例**:
```typescript
import { useAtom } from 'jotai';
import { userAtom, isAuthenticatedAtom } from '@/stores/authAtom';

const Component = () => {
  const [user, setUser] = useAtom(userAtom);
  const [isAuthenticated] = useAtom(isAuthenticatedAtom);

  if (!isAuthenticated) {
    return <div>Please login</div>;
  }

  return <div>Welcome, {user?.name}</div>;
};
```

---

### 2. threadAtom.ts - Thread 状態
Thread（会話）とメッセージの状態を管理します。

**Atoms**:
```typescript
// 現在の Thread Atom
export const currentThreadAtom = atom<Thread | null>(null);

// Thread 一覧 Atom
export const threadsAtom = atom<Thread[]>([]);

// 現在の Thread のメッセージ一覧 Atom
export const messagesAtom = atom<Message[]>([]);

// メッセージ送信中フラグ Atom
export const isSendingMessageAtom = atom<boolean>(false);
```

**使用例**:
```typescript
import { useAtom } from 'jotai';
import { currentThreadAtom, messagesAtom } from '@/stores/threadAtom';

const ChatComponent = () => {
  const [currentThread] = useAtom(currentThreadAtom);
  const [messages, setMessages] = useAtom(messagesAtom);

  return (
    <div>
      <h1>{currentThread?.title}</h1>
      {messages.map((msg) => (
        <div key={msg.id}>{msg.content}</div>
      ))}
    </div>
  );
};
```

---

### 3. agentAtom.ts - AI Agent 状態
選択中の AI Agent タイプを管理します。

**Atoms**:
```typescript
// 選択中の AI Agent タイプ Atom
export const selectedAgentTypeAtom = atom<AIAgentType>(
  AIAgentType.CHAT_AI
);

// Agent オプション Atom
export const agentOptionsAtom = atom<AgentOptions>({});
```

**使用例**:
```typescript
import { useAtom } from 'jotai';
import { selectedAgentTypeAtom } from '@/stores/agentAtom';
import { AIAgentType } from '@/types/enum/AIAgentType';

const AgentSelector = () => {
  const [selectedAgentType, setSelectedAgentType] = useAtom(
    selectedAgentTypeAtom
  );

  return (
    <select
      value={selectedAgentType}
      onChange={(e) => setSelectedAgentType(e.target.value as AIAgentType)}
    >
      <option value={AIAgentType.CHAT_AI}>Chat AI</option>
      <option value={AIAgentType.DEEP_RESEARCH}>Deep Research</option>
      {/* ... */}
    </select>
  );
};
```

---

### 4. uiAtom.ts - UI 状態
モーダル、ローディング、通知などの UI 状態を管理します。

**Atoms**:
```typescript
// ローディング状態 Atom
export const isLoadingAtom = atom<boolean>(false);

// モーダル表示状態 Atom
export const isModalOpenAtom = atom<boolean>(false);

// 通知メッセージ Atom
export const notificationAtom = atom<{
  message: string;
  type: 'info' | 'success' | 'error';
} | null>(null);
```

**使用例**:
```typescript
import { useAtom } from 'jotai';
import { isLoadingAtom, notificationAtom } from '@/stores/uiAtom';

const App = () => {
  const [isLoading] = useAtom(isLoadingAtom);
  const [notification] = useAtom(notificationAtom);

  return (
    <div>
      {isLoading && <LoadingSpinner />}
      {notification && (
        <Notification message={notification.message} type={notification.type} />
      )}
    </div>
  );
};
```

## Atom の使用パターン

### 1. Atom の読み取り（Read-only）
```typescript
import { useAtomValue } from 'jotai';
import { userAtom } from '@/stores/authAtom';

const Component = () => {
  const user = useAtomValue(userAtom);
  return <div>{user?.name}</div>;
};
```

### 2. Atom の更新（Write-only）
```typescript
import { useSetAtom } from 'jotai';
import { userAtom } from '@/stores/authAtom';

const Component = () => {
  const setUser = useSetAtom(userAtom);

  const handleLogin = (user: User) => {
    setUser(user);
  };

  return <button onClick={() => handleLogin(newUser)}>Login</button>;
};
```

### 3. Atom の読み取りと更新（Read-Write）
```typescript
import { useAtom } from 'jotai';
import { userAtom } from '@/stores/authAtom';

const Component = () => {
  const [user, setUser] = useAtom(userAtom);

  return (
    <div>
      <p>{user?.name}</p>
      <button onClick={() => setUser(newUser)}>Update</button>
    </div>
  );
};
```

### 4. 派生 Atom（Derived Atom）
他の Atom から計算される Atom:

```typescript
import { atom } from 'jotai';
import { userAtom, accessTokenAtom } from '@/stores/authAtom';

// 派生 Atom: ユーザーがログイン済みかどうか
export const isAuthenticatedAtom = atom((get) => {
  return get(accessTokenAtom) !== null && get(userAtom) !== null;
});
```

## ベストプラクティス

### 1. Atom の粒度
- Atom は小さく、単一責任にする
- 関連する状態は同じファイルにまとめる
- 派生 Atom を活用して計算ロジックを分離する

### 2. 永続化
localStorage や sessionStorage に永続化する場合:

```typescript
import { atomWithStorage } from 'jotai/utils';

export const accessTokenAtom = atomWithStorage<string | null>(
  'accessToken',
  null
);
```

### 3. 非同期 Atom
非同期データを扱う場合:

```typescript
import { atom } from 'jotai';

export const userDataAtom = atom(async (get) => {
  const userId = get(userIdAtom);
  const response = await fetchUser(userId);
  return response.data;
});
```

### 4. Atom の命名規則
- Atom 変数名は `xxxAtom` という命名規則に従う
- 例: `userAtom`, `isLoadingAtom`, `selectedAgentTypeAtom`

## 新しい Atom の追加手順

1. **ファイル作成**: `stores/` に新しい Atom ファイルを作成
2. **Atom 定義**: `atom()` を使用して Atom を定義
3. **エクスポート**: `export const xxxAtom = atom(...)`
4. **型定義**: TypeScript の型を明示的に指定
5. **使用**: コンポーネントで `useAtom()`, `useAtomValue()`, `useSetAtom()` を使用

## 関連ドキュメント

- [Jotai 公式ドキュメント](https://jotai.org/)
- [型定義](../types/README.md)
- [カスタム Hooks](../hooks/README.md)
