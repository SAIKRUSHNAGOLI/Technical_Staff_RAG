# Pages Directory

## 概要

このディレクトリには、アプリケーションの各ページコンポーネントが配置されています。各ページは React Router でルーティングされ、独立した機能を提供します。

## ディレクトリ構造

```bash
pages/
├── README.md       # このファイル
├── home/           # ホームページ
├── login/          # ログインページ
├── my-page/        # マイページ
├── not-found/      # 404 ページ
└── talk-room/      # AI Agent 対話ページ（メイン機能）
```

## 各ページの説明

### 1. home/ - ホームページ
アプリケーションのエントリーポイント。

**役割**:
- アプリケーションの概要表示
- 主要機能へのナビゲーション

**ルート**: `/`

**認証**: 不要

---

### 2. login/ - ログインページ
ユーザー認証を行うページ。

**役割**:
- Basic 認証（メール/パスワード）
- Google OAuth 認証
- 新規登録へのリンク

**ルート**: `/login`

**認証**: 不要

**主要機能**:
- ログインフォーム
- Google OAuth ボタン
- パスワードリセット

---

### 3. my-page/ - マイページ
ユーザー情報管理ページ。

**役割**:
- ユーザー情報の表示
- プロフィール編集
- アカウント設定

**ルート**: `/my-page`

**認証**: 必要

**主要機能**:
- ユーザー情報表示
- プロフィール編集フォーム
- パスワード変更
- アカウント削除

---

### 4. not-found/ - 404 ページ
存在しないページにアクセスした際の表示ページ。

**役割**:
- 404 エラーメッセージ表示
- ホームページへのリンク

**ルート**: `*` (すべての未定義ルート)

**認証**: 不要

---

### 5. talk-room/ - AI Agent 対話ページ（メイン機能）
AI Agent との対話を行うメインページ。

**役割**:
- 6 種類の AI Agent との対話
- Thread（会話）管理
- リアルタイム進行状況表示（SSE）
- 検索結果表示（特許検索、特許ワード検索、特許構成表、特許クリアランス）

**ルート**: `/talk-room/:threadId`

**認証**: 必要

**主要機能**:
1. **AI Agent 選択**:
   - Chat AI（通常チャット）
   - Deep Research（化学市場調査）
   - Patent Search（特許検索式生成）
   - Patent Word Search（特許ワード検索）
   - Patent Structure Table（特許構成表作成）
   - Patent Clearance（特許クリアランス）

2. **メッセージ送受信**:
   - ユーザーメッセージ入力
   - AI Agent レスポンス表示
   - Markdown レンダリング

3. **進行状況表示**:
   - Deep Research の進行状況（SSE）
   - 各 Agent の処理ステータス

4. **検索結果表示**:
   - 特許ワード検索結果テーブル
   - 特許構成表テーブル
   - 特許クリアランス対比表

5. **PDF エクスポート**:
   - Deep Research レポート
   - 特許クリアランス対比表

**ディレクトリ構造**:
```bash
talk-room/
├── index.tsx       # メインページコンポーネント
├── hooks/          # ページ固有の Custom Hooks
├── parts/          # ページ固有のパーツコンポーネント
└── ...
```

## ページコンポーネントのベストプラクティス

### 1. ディレクトリ構造
各ページは以下の構造に従ってください:

```bash
page-name/
├── index.tsx       # メインページコンポーネント
├── hooks/          # ページ固有の Custom Hooks
│   ├── usePageData.ts
│   └── usePageLogic.ts
└── parts/          # ページ固有のパーツコンポーネント
    ├── Header.tsx
    └── Footer.tsx
```

### 2. 責務の分離
- **index.tsx**: ページ全体のレイアウトとデータフロー
- **hooks/**: データ取得、状態管理、ビジネスロジック
- **parts/**: UI コンポーネント（再利用可能な部品）

### 3. 状態管理
- ローカル状態: `useState`、`useReducer`
- グローバル状態: Jotai Atoms（`src/stores/` 参照）
- サーバー状態: React Query（将来的な導入を検討）

### 4. ルーティング
ページのルーティングは `src/router/AppRouter.tsx` で定義されています。

```typescript
// 例: talk-room ページのルート定義
{
  path: '/talk-room/:threadId',
  element: <TalkRoomPage />,
}
```

### 5. 認証制御
認証が必要なページは、`ProtectedRoute` コンポーネントでラップしてください。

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

## 新しいページの追加手順

1. **ディレクトリ作成**:
   ```bash
   mkdir src/pages/new-page
   ```

2. **index.tsx 作成**:
   ```typescript
   export const NewPage = () => {
     return <div>New Page</div>;
   };
   ```

3. **ルート追加**:
   `src/router/AppRouter.tsx` にルートを追加

4. **ナビゲーション追加**:
   必要に応じて、ヘッダーやサイドバーにリンクを追加

## 関連ドキュメント

- [コンポーネント作成ルール](../components/README.md)
- [ルーティング設定](../router/README.md)
- [カスタム Hooks](../hooks/README.md)
- [グローバル状態管理](../stores/README.md)
