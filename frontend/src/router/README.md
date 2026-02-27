# Router Directory

## 概要

このディレクトリには、React Router を使用したアプリケーションのルーティング設定が配置されています。ページ間のナビゲーション、認証制御、動的ルートなどを管理します。

## React Router とは

React Router は、React アプリケーションのための宣言的ルーティングライブラリです。以下の特徴があります:

- **宣言的ルーティング**: JSX でルートを定義
- **動的ルート**: パラメータを含むルート（例: `/talk-room/:threadId`）
- **ネストされたルート**: 階層的なルート構造
- **プログラマティックナビゲーション**: `useNavigate` Hook でナビゲーション

## ディレクトリ構造

```bash
router/
├── README.md              # このファイル
├── AppRouter.tsx          # ルート定義（メインルーター）
└── ProtectedRoute.tsx     # 認証が必要なルートのラッパー
```

## 主要ファイル

### 1. AppRouter.tsx - メインルーター
アプリケーションのすべてのルートを定義します。

**ルート定義**:
```typescript
import { BrowserRouter, Routes, Route } from 'react-router';
import { HomePage } from '@/pages/home';
import { LoginPage } from '@/pages/login';
import { TalkRoomPage } from '@/pages/talk-room';
import { MyPage } from '@/pages/my-page';
import { NotFoundPage } from '@/pages/not-found';
import { ProtectedRoute } from './ProtectedRoute';

export const AppRouter = () => {
  return (
    <BrowserRouter>
      <Routes>
        {/* 公開ルート */}
        <Route path="/" element={<HomePage />} />
        <Route path="/login" element={<LoginPage />} />

        {/* 認証が必要なルート */}
        <Route
          path="/talk-room/:threadId"
          element={
            <ProtectedRoute>
              <TalkRoomPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/my-page"
          element={
            <ProtectedRoute>
              <MyPage />
            </ProtectedRoute>
          }
        />

        {/* 404 ページ */}
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </BrowserRouter>
  );
};
```

---

### 2. ProtectedRoute.tsx - 認証制御
認証が必要なルートをラップし、未認証ユーザーをログインページにリダイレクトします。

**実装例**:
```typescript
import { ReactNode } from 'react';
import { Navigate } from 'react-router';
import { useAuth } from '@/hooks/useAuth';
import { ROUTES } from '@/constants/routes';

type ProtectedRouteProps = {
  children: ReactNode;
};

export const ProtectedRoute = ({ children }: ProtectedRouteProps) => {
  const { isAuthenticated, isLoading } = useAuth();

  // 認証状態を確認中はローディング表示
  if (isLoading) {
    return <div>Loading...</div>;
  }

  // 未認証の場合はログインページにリダイレクト
  if (!isAuthenticated) {
    return <Navigate to={ROUTES.LOGIN} replace />;
  }

  // 認証済みの場合は子コンポーネントを表示
  return <>{children}</>;
};
```

**使用例**:
```typescript
<Route
  path="/my-page"
  element={
    <ProtectedRoute>
      <MyPage />
    </ProtectedRoute>
  }
/>
```

## ルーティングの基本

### 1. 静的ルート
固定されたパスのルート:

```typescript
<Route path="/" element={<HomePage />} />
<Route path="/login" element={<LoginPage />} />
<Route path="/my-page" element={<MyPage />} />
```

### 2. 動的ルート（パラメータ）
URL パラメータを含むルート:

```typescript
<Route path="/talk-room/:threadId" element={<TalkRoomPage />} />
<Route path="/user/:userId" element={<UserPage />} />
```

パラメータの取得:
```typescript
import { useParams } from 'react-router';

const TalkRoomPage = () => {
  const { threadId } = useParams<{ threadId: string }>();
  return <div>Thread ID: {threadId}</div>;
};
```

### 3. クエリパラメータ
URL クエリパラメータの取得:

```typescript
import { useSearchParams } from 'react-router';

const SearchPage = () => {
  const [searchParams] = useSearchParams();
  const query = searchParams.get('q');
  const page = searchParams.get('page');

  return <div>Search: {query}, Page: {page}</div>;
};

// URL: /search?q=keyword&page=2
```

### 4. ワイルドカードルート（404）
すべての未定義ルートをキャッチ:

```typescript
<Route path="*" element={<NotFoundPage />} />
```

## ナビゲーション

### 1. useNavigate Hook
プログラマティックにナビゲーション:

```typescript
import { useNavigate } from 'react-router';
import { ROUTES, createTalkRoomPath } from '@/constants/routes';

const Component = () => {
  const navigate = useNavigate();

  const handleNavigate = (threadId: string) => {
    navigate(createTalkRoomPath(threadId));
  };

  const handleBack = () => {
    navigate(-1); // 1つ前のページに戻る
  };

  const handleHome = () => {
    navigate(ROUTES.HOME, { replace: true }); // 履歴を置き換える
  };

  return (
    <>
      <button onClick={() => handleNavigate('123')}>Go to Talk Room</button>
      <button onClick={handleBack}>Back</button>
      <button onClick={handleHome}>Home</button>
    </>
  );
};
```

### 2. Link コンポーネント
宣言的にナビゲーション:

```typescript
import { Link } from 'react-router';
import { ROUTES, createTalkRoomPath } from '@/constants/routes';

const Navigation = () => {
  return (
    <nav>
      <Link to={ROUTES.HOME}>Home</Link>
      <Link to={ROUTES.MY_PAGE}>My Page</Link>
      <Link to={createTalkRoomPath('123')}>Talk Room</Link>
    </nav>
  );
};
```

### 3. NavLink コンポーネント
アクティブなリンクにスタイルを適用:

```typescript
import { NavLink } from 'react-router';

const Navigation = () => {
  return (
    <nav>
      <NavLink
        to="/home"
        className={({ isActive }) => (isActive ? 'active' : '')}
      >
        Home
      </NavLink>
      <NavLink
        to="/my-page"
        style={({ isActive }) => ({
          color: isActive ? 'red' : 'black',
        })}
      >
        My Page
      </NavLink>
    </nav>
  );
};
```

## ルート定義のパターン

### 1. ネストされたルート
親子関係のあるルート:

```typescript
<Route path="/admin" element={<AdminLayout />}>
  <Route index element={<AdminDashboard />} />
  <Route path="users" element={<AdminUsers />} />
  <Route path="settings" element={<AdminSettings />} />
</Route>

// /admin => AdminDashboard
// /admin/users => AdminUsers
// /admin/settings => AdminSettings
```

親コンポーネントで `<Outlet />` を使用:
```typescript
import { Outlet } from 'react-router';

const AdminLayout = () => {
  return (
    <div>
      <AdminHeader />
      <Outlet /> {/* 子ルートがここにレンダリングされる */}
      <AdminFooter />
    </div>
  );
};
```

### 2. リダイレクト
特定のルートから別のルートへリダイレクト:

```typescript
import { Navigate } from 'react-router';

<Route path="/old-path" element={<Navigate to="/new-path" replace />} />
```

### 3. レイアウトルート
共通レイアウトを適用:

```typescript
<Route element={<MainLayout />}>
  <Route path="/" element={<HomePage />} />
  <Route path="/about" element={<AboutPage />} />
  <Route path="/contact" element={<ContactPage />} />
</Route>
```

## 認証制御のパターン

### 1. ProtectedRoute（認証が必要）
認証済みユーザーのみアクセス可能:

```typescript
<Route
  path="/my-page"
  element={
    <ProtectedRoute>
      <MyPage />
    </ProtectedRoute>
  }
/>
```

### 2. PublicRoute（認証済みユーザーはリダイレクト）
未認証ユーザーのみアクセス可能（例: ログインページ）:

```typescript
type PublicRouteProps = {
  children: ReactNode;
};

export const PublicRoute = ({ children }: PublicRouteProps) => {
  const { isAuthenticated } = useAuth();

  if (isAuthenticated) {
    return <Navigate to={ROUTES.HOME} replace />;
  }

  return <>{children}</>;
};
```

使用例:
```typescript
<Route
  path="/login"
  element={
    <PublicRoute>
      <LoginPage />
    </PublicRoute>
  }
/>
```

### 3. RoleBasedRoute（ロールベース認証）
特定のロールを持つユーザーのみアクセス可能:

```typescript
type RoleBasedRouteProps = {
  children: ReactNode;
  allowedRoles: string[];
};

export const RoleBasedRoute = ({
  children,
  allowedRoles,
}: RoleBasedRouteProps) => {
  const { user, isAuthenticated } = useAuth();

  if (!isAuthenticated) {
    return <Navigate to={ROUTES.LOGIN} replace />;
  }

  if (!allowedRoles.includes(user.role)) {
    return <Navigate to={ROUTES.NOT_FOUND} replace />;
  }

  return <>{children}</>;
};
```

使用例:
```typescript
<Route
  path="/admin"
  element={
    <RoleBasedRoute allowedRoles={['admin']}>
      <AdminPage />
    </RoleBasedRoute>
  }
/>
```

## ベストプラクティス

### 1. ルート定数を使用
ハードコードされたパスではなく、定数を使用:

```typescript
// ✅ Good: 定数を使用
import { ROUTES } from '@/constants/routes';
navigate(ROUTES.HOME);

// ❌ Bad: ハードコード
navigate('/');
```

### 2. 型安全なパラメータ
`useParams` の型を明示:

```typescript
const { threadId } = useParams<{ threadId: string }>();
```

### 3. Lazy Loading（コード分割）
ページコンポーネントを遅延ロード:

```typescript
import { lazy, Suspense } from 'react';

const TalkRoomPage = lazy(() => import('@/pages/talk-room'));

<Route
  path="/talk-room/:threadId"
  element={
    <Suspense fallback={<div>Loading...</div>}>
      <TalkRoomPage />
    </Suspense>
  }
/>
```

### 4. エラーバウンダリー
ルートレベルでエラーをキャッチ:

```typescript
import { ErrorBoundary } from 'react-error-boundary';

<Route
  path="/"
  element={
    <ErrorBoundary fallback={<ErrorPage />}>
      <HomePage />
    </ErrorBoundary>
  }
/>
```

## ルートの追加手順

1. **ページコンポーネント作成**: `src/pages/` に新しいページを作成
2. **ルート追加**: `AppRouter.tsx` に新しいルートを追加
3. **定数追加**: `src/constants/routes.ts` にルートパスを追加
4. **認証制御**: 必要に応じて `ProtectedRoute` でラップ
5. **ナビゲーション**: ヘッダーやサイドバーにリンクを追加

## 関連ドキュメント

- [React Router 公式ドキュメント](https://reactrouter.com/)
- [ページコンポーネント](../pages/README.md)
- [ルート定数](../constants/README.md)
- [認証 Hook](../hooks/README.md#useauthts---認証関連)
