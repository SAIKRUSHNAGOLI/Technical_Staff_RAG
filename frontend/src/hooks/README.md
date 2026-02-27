# Hooks Directory

## 概要

このディレクトリには、アプリケーション全体で共有される**グローバルなカスタム React Hooks** が配置されています。UI ロジックとビジネスロジックを分離し、再利用可能な関数として提供します。

## カスタム Hooks とは

カスタム Hooks は、React の組み込み Hooks（`useState`, `useEffect` など）を組み合わせて、特定の機能やロジックを再利用可能な形にカプセル化したものです。

## ディレクトリ構造

```bash
hooks/
├── README.md              # このファイル
├── useAuth.ts             # 認証関連の Hook
├── useThread.ts           # Thread 管理の Hook
├── useAgent.ts            # AI Agent 関連の Hook
├── useApi.ts              # API 呼び出しの Hook
└── useLocalStorage.ts     # LocalStorage 操作の Hook
```

## 主要カスタム Hooks

### 1. useAuth.ts - 認証関連
ユーザー認証に関するロジックをカプセル化します。

**機能**:
- ログイン/ログアウト
- ユーザー情報の取得・更新
- トークン管理
- 認証状態の監視

**使用例**:
```typescript
import { useAuth } from '@/hooks/useAuth';

const Component = () => {
  const { user, isAuthenticated, login, logout } = useAuth();

  if (!isAuthenticated) {
    return <button onClick={() => login(email, password)}>Login</button>;
  }

  return (
    <div>
      <p>Welcome, {user?.name}</p>
      <button onClick={logout}>Logout</button>
    </div>
  );
};
```

---

### 2. useThread.ts - Thread 管理
Thread（会話）の作成、取得、メッセージ送信などを管理します。

**機能**:
- Thread の作成
- Thread 一覧の取得
- メッセージの送信
- メッセージ一覧の取得

**使用例**:
```typescript
import { useThread } from '@/hooks/useThread';

const ChatComponent = () => {
  const {
    currentThread,
    messages,
    sendMessage,
    createThread,
    isLoading,
  } = useThread(threadId);

  return (
    <div>
      <MessageList messages={messages} />
      <MessageInput
        onSend={(content) => sendMessage(content)}
        disabled={isLoading}
      />
    </div>
  );
};
```

---

### 3. useAgent.ts - AI Agent 関連
AI Agent の選択、オプション管理を行います。

**機能**:
- AI Agent タイプの選択
- Agent オプションの設定
- Agent 固有の処理

**使用例**:
```typescript
import { useAgent } from '@/hooks/useAgent';
import { AIAgentType } from '@/types/enum/AIAgentType';

const AgentSelector = () => {
  const { selectedAgentType, setAgentType, agentOptions, setAgentOptions } =
    useAgent();

  return (
    <div>
      <select
        value={selectedAgentType}
        onChange={(e) => setAgentType(e.target.value as AIAgentType)}
      >
        <option value={AIAgentType.CHAT_AI}>Chat AI</option>
        <option value={AIAgentType.DEEP_RESEARCH}>Deep Research</option>
      </select>
    </div>
  );
};
```

---

### 4. useApi.ts - API 呼び出し
API 呼び出しの共通ロジック（ローディング状態、エラーハンドリング）を提供します。

**機能**:
- API 呼び出しのラッパー
- ローディング状態の管理
- エラーハンドリング
- リトライロジック

**使用例**:
```typescript
import { useApi } from '@/hooks/useApi';
import { getThreads } from '@/apis/threadApi';

const ThreadList = () => {
  const { data: threads, isLoading, error, execute } = useApi(getThreads);

  useEffect(() => {
    execute();
  }, []);

  if (isLoading) return <div>Loading...</div>;
  if (error) return <div>Error: {error.message}</div>;

  return (
    <ul>
      {threads?.map((thread) => (
        <li key={thread.id}>{thread.title}</li>
      ))}
    </ul>
  );
};
```

---

### 5. useLocalStorage.ts - LocalStorage 操作
LocalStorage への読み書きを型安全に行います。

**機能**:
- LocalStorage からの読み取り
- LocalStorage への書き込み
- 型安全な操作

**使用例**:
```typescript
import { useLocalStorage } from '@/hooks/useLocalStorage';

const Component = () => {
  const [theme, setTheme] = useLocalStorage<'light' | 'dark'>('theme', 'light');

  return (
    <div>
      <p>Current theme: {theme}</p>
      <button onClick={() => setTheme(theme === 'light' ? 'dark' : 'light')}>
        Toggle Theme
      </button>
    </div>
  );
};
```

## カスタム Hooks の作成ルール

### 1. 命名規則
カスタム Hooks は必ず `use` で始める:
- ✅ `useAuth`, `useThread`, `useApi`
- ❌ `authHook`, `getThread`, `apiHelper`

### 2. 責務の分離
1 つのカスタム Hook は 1 つの責務を持つ:
- ✅ `useAuth` - 認証のみ
- ❌ `useAuthAndThread` - 認証と Thread 管理を混在させない

### 3. 戻り値の型
戻り値はオブジェクトで返す（配列ではなく）:

```typescript
// ✅ Good: オブジェクトで返す
export const useAuth = () => {
  return {
    user,
    isAuthenticated,
    login,
    logout,
  };
};

// ❌ Bad: 配列で返す（useState の場合を除く）
export const useAuth = () => {
  return [user, isAuthenticated, login, logout];
};
```

### 4. TypeScript の型定義
戻り値の型を明示的に定義する:

```typescript
type UseAuthReturn = {
  user: User | null;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
};

export const useAuth = (): UseAuthReturn => {
  // ...
};
```

### 5. エラーハンドリング
エラーは適切にハンドリングし、呼び出し側に返す:

```typescript
export const useApi = <T>(apiFunc: () => Promise<T>) => {
  const [error, setError] = useState<Error | null>(null);

  const execute = async () => {
    try {
      const result = await apiFunc();
      return result;
    } catch (err) {
      setError(err as Error);
      throw err;
    }
  };

  return { execute, error };
};
```

## グローバル vs ローカル Hooks

### グローバル Hooks（このディレクトリ）
複数のページやコンポーネントで共有される Hooks:
- `useAuth` - アプリ全体の認証
- `useApi` - すべての API 呼び出しで使用
- `useLocalStorage` - どこでも LocalStorage を使う

**配置場所**: `src/hooks/`

### ローカル Hooks（ページ固有）
特定のページやコンポーネントでのみ使用される Hooks:
- `useTalkRoomLogic` - talk-room ページ専用
- `usePatentSearchForm` - Patent Search フォーム専用

**配置場所**: `src/pages/{page-name}/hooks/` または `src/components/pages/{component-name}/hooks/`

**詳細は [コンポーネント作成ルール](../components/README.md) を参照**

## ベストプラクティス

### 1. React Hooks のルールを守る
- カスタム Hooks 内でのみ React Hooks を呼び出す
- Hooks は条件分岐の中で呼び出さない
- ループの中で Hooks を呼び出さない

### 2. 依存配列を適切に管理
`useEffect`, `useCallback`, `useMemo` の依存配列を正しく設定:

```typescript
useEffect(() => {
  fetchData(userId);
}, [userId]); // userId が変更されたときのみ実行
```

### 3. パフォーマンス最適化
不要な再レンダリングを避けるため、`useMemo`, `useCallback` を活用:

```typescript
const memoizedValue = useMemo(() => computeExpensiveValue(a, b), [a, b]);
const memoizedCallback = useCallback(() => doSomething(a, b), [a, b]);
```

### 4. クリーンアップ
`useEffect` のクリーンアップ関数を適切に実装:

```typescript
useEffect(() => {
  const subscription = api.subscribe();

  return () => {
    subscription.unsubscribe(); // クリーンアップ
  };
}, []);
```

## 新しいカスタム Hook の追加手順

1. **ファイル作成**: `hooks/` に新しい Hook ファイルを作成（`useXxx.ts`）
2. **Hook 定義**: `use` で始まる関数を定義
3. **型定義**: 戻り値の型を定義
4. **エクスポート**: `export const useXxx = () => { ... }`
5. **ドキュメント**: JSDoc コメントで使用方法を記述
6. **テスト**: 必要に応じてテストを追加

## 関連ドキュメント

- [React Hooks 公式ドキュメント](https://react.dev/reference/react)
- [コンポーネント作成ルール](../components/README.md)
- [グローバル状態管理](../stores/README.md)
- [API クライアント](../apis/README.md)
