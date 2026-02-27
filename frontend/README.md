# Frontend

## 概要

Acompany ODC AI Agent Application の Frontend サービスです。React 19 と Vite を使用した高速な Web アプリケーションで、AI Agent との対話、Deep Research、特許検索・分析などの機能を提供します。

## 技術スタック

- **UI Framework**: React 19
- **Build Tool**: Vite 6
- **Language**: TypeScript 5.7
- **Styling**: TailwindCSS 4, shadcn/ui
- **State Management**: Jotai
- **Routing**: React Router 7
- **Form**: React Hook Form + Zod
- **Markdown**: React Markdown, remark-gfm, rehype-highlight
- **Authentication**: Google OAuth
- **HTTP Client**: fetch API

## プロジェクト構造

```bash
frontend/src/
├── apis/              # API クライアント（System Server との通信）
│   └── common/        # 共通 API 関数
├── assets/            # 静的アセット（画像、アイコンなど）
├── components/        # React コンポーネント
│   ├── layouts/       # レイアウトコンポーネント
│   ├── pages/         # ページ固有のコンポーネント
│   └── shared/        # 共有コンポーネント（UI 部品）
├── constants/         # 定数定義
├── form-schemas/      # フォームバリデーションスキーマ（Zod）
├── hooks/             # カスタム React Hooks
├── libs/              # ライブラリの拡張・ユーティリティ
├── pages/             # ページコンポーネント
│   ├── home/          # ホームページ
│   ├── login/         # ログインページ
│   ├── my-page/       # マイページ
│   ├── not-found/     # 404 ページ
│   └── talk-room/     # AI Agent 対話ページ（メイン機能）
├── router/            # ルーティング設定
├── stores/            # グローバル状態管理（Jotai）
├── types/             # TypeScript 型定義
│   ├── entity/        # エンティティ型
│   ├── enum/          # 列挙型
│   ├── req/           # リクエスト型
│   └── res/           # レスポンス型
└── utils/             # ユーティリティ関数
```

## 主要機能

### 1. AI Agent 対話（Talk Room）

6 種類の AI Agent を切り替えて対話できます:

- **Chat AI**: 通常のチャット AI
- **Deep Research**: 化学市場の Deep Research 調査
- **Patent Search**: 特許検索式作成（J-PlatPat、Google Patents 等）
- **Patent Word Search**: 特許ワード検索（BigQuery から検索）
- **Patent Structure Table**: 特許の構成表作成（PDF から請求項抽出）
- **Patent Clearance**: 特許クリアランス（発明製品と既存特許の一致可能性分析）

### 2. リアルタイム進行状況表示

Server-Sent Events (SSE) を使用して、AI Agent の処理進行状況をリアルタイムで表示します。

### 3. PDF エクスポート

Deep Research や Patent Clearance の分析結果を PDF 形式でエクスポートできます。

### 4. Google OAuth 認証

Google アカウントでのログイン・認証機能を提供します。

## 環境構築

### 前提条件

- Node.js 20 以上
- pnpm（パッケージマネージャー）

### セットアップ手順

1. **依存関係のインストール**

```bash
cd frontend
pnpm install
```

2. **環境変数の設定**

```bash
# .env ファイルを作成
cp .env.example .env
```

`.env` ファイルに以下を設定:

```bash
# System Server の URL（API エンドポイント）
VITE_SERVER_URL=http://localhost:3755

# Google OAuth 設定（オプション）
VITE_GOOGLE_CLIENT_ID=your-google-client-id
```

3. **開発サーバーの起動**

```bash
pnpm dev
```

ブラウザで以下にアクセス:

```bash
open http://localhost:3333
```

## 開発コマンド

```bash
# 開発サーバー起動（ホット リロード有効）
pnpm dev

# プロダクションビルド
pnpm build

# ビルド結果のプレビュー
pnpm preview

# ESLint によるコードチェック
pnpm lint
```

## shadcn/ui の Component の追加

新しい UI コンポーネントを追加する場合:

- [shadcn/ui の Component 一覧](https://ui.shadcn.com/docs/components)

```bash
# button Component の追加例
pnpm dlx shadcn@latest add button

# または canary バージョン
pnpm dlx shadcn@canary add button
```

## API 通信

Frontend は System Server (Port 3755) と通信します:

- **認証**: `/auth/*`, `/basic-auth/*`
- **Thread 管理**: `/threads/*`
- **メッセージ送信**: `POST /threads/:threadId/messages`（統合 API）
- **Deep Research**: `/deep-research/*`（進行状況取得）
- **Patent Search**: `/patent-search/*`
- **Patent Word Search**: `/patent-word-search/*`
- **Patent Structure Table**: `/patent-structure-table/*`
- **Patent Clearance**: `/patent-clearance/*`

## Docker での起動

プロジェクトルートで:

```bash
# 全サービスを起動
docker-compose up --build

# Frontend のみ起動
docker-compose up frontend
```

## トラブルシューティング

### ポート競合

ポート 3333 が使用されている場合は、`package.json` の `dev` スクリプトでポートを変更:

```json
"dev": "vite --host 0.0.0.0 --port 3334"
```

### API 接続エラー

System Server が起動しているか確認:

```bash
curl http://localhost:3755
```

### CORS エラー

System Server の `.env.dev` で `FRONTEND_URL` が正しく設定されているか確認してください。

## 関連ドキュメント

- [プロジェクト全体の README](../README.md)
- [System Server README](../system-server/README.md)
- [AI Agent Server README](../ai-agent-server/README.md)
- [CLAUDE.md](../CLAUDE.md) - 開発ガイドライン
