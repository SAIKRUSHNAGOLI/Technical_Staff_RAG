# Types Directory

## 概要

このディレクトリには、Frontend アプリケーション全体で使用する TypeScript 型定義が配置されています。型定義はカテゴリごとに整理され、型安全な開発を支援します。

## ディレクトリ構造

```bash
types/
├── README.md       # このファイル
├── entity/         # エンティティ型（DB モデル対応）
├── enum/           # 列挙型（定数グループ）
├── req/            # リクエスト型（API リクエストボディ）
└── res/            # レスポンス型（API レスポンスボディ）
```

## サブディレクトリの説明

### 1. entity/
データベースモデルに対応するエンティティ型を定義します。

**主要ファイル**:
- `User.ts` - ユーザーエンティティ
- `Thread.ts` - Thread（会話）エンティティ
- `Message.ts` - メッセージエンティティ
- `DeepResearchTask.ts` - Deep Research タスク
- `PatentSearchTask.ts` - 特許検索タスク
- `PatentWordSearchTask.ts` - 特許ワード検索タスク
- `PatentStructureTableTask.ts` - 特許構成表タスク
- `PatentClearanceTask.ts` - 特許クリアランスタスク

**使用例**:
```typescript
import { User } from '@/types/entity/User';

const user: User = {
  id: '123',
  email: 'user@example.com',
  name: 'John Doe',
  createdAt: new Date(),
  updatedAt: new Date(),
};
```

### 2. enum/
列挙型（Enum）を定義します。定数のグループ化と型安全性を提供します。

**主要ファイル**:
- `AIAgentType.ts` - AI Agent タイプ（6 種類）
  - `CHAT_AI`, `DEEP_RESEARCH`, `PATENT_SEARCH`, `PATENT_WORD_SEARCH`, `PATENT_STRUCTURE_TABLE`, `PATENT_CLEARANCE`
- `DeepResearchType.ts` - Deep Research タイプ
- `PatentSearchType.ts` - 特許検索タイプ
- `ResearchPhase.ts` - Research フェーズ
- `PatentWordSearchStatus.ts` - 特許ワード検索ステータス

**使用例**:
```typescript
import { AIAgentType } from '@/types/enum/AIAgentType';

const agentType = AIAgentType.DEEP_RESEARCH;
```

### 3. req/
API リクエストボディの型定義です。

**主要ファイル**:
- `SendMessageWithAgentReq.ts` - メッセージ送信リクエスト
- `CreateThreadReq.ts` - Thread 作成リクエスト
- `LoginReq.ts` - ログインリクエスト

**使用例**:
```typescript
import { SendMessageWithAgentReq } from '@/types/req/SendMessageWithAgentReq';
import { AIAgentType } from '@/types/enum/AIAgentType';

const request: SendMessageWithAgentReq = {
  threadId: 'thread-123',
  content: 'こんにちは',
  agentType: AIAgentType.CHAT_AI,
  agentOptions: {},
};
```

### 4. res/
API レスポンスボディの型定義です。

**主要ファイル**:
- `SendMessageWithAgentRes.ts` - メッセージ送信レスポンス
- `GetThreadsRes.ts` - Thread 一覧レスポンス
- `GetMeRes.ts` - ユーザー情報取得レスポンス

**使用例**:
```typescript
import { SendMessageWithAgentRes } from '@/types/res/SendMessageWithAgentRes';

const response: SendMessageWithAgentRes = {
  message: {
    id: 'msg-123',
    threadId: 'thread-123',
    content: 'こんにちは',
    role: 'user',
    createdAt: new Date(),
  },
};
```

## 型定義のベストプラクティス

### 1. 命名規則
- **Entity**: 単数形の名詞（例: `User`, `Thread`）
- **Enum**: 単数形の名詞 + Type/Status（例: `AIAgentType`, `PatentWordSearchStatus`）
- **Request**: 動詞 + 名詞 + Req（例: `SendMessageWithAgentReq`）
- **Response**: 動詞 + 名詞 + Res（例: `GetThreadsRes`）

### 2. System Server との同期
Frontend の型定義は System Server の型定義と同期する必要があります。特に以下のファイルに注意してください:

**重要な同期対象**:
- `AIAgentType.ts` ⇔ `system-server/src/types/enum/AIAgentType.ts`
- `SendMessageWithAgentReq.ts` ⇔ `system-server/src/types/req/message/SendMessageWithAgentReq.ts`

### 3. Optional vs Required
- 必須フィールドは `required` にする
- オプショナルフィールドは `?` を使用する

### 4. Date 型の扱い
- API レスポンスの日付文字列は、必要に応じて `Date` オブジェクトに変換する

## 型定義の追加手順

新しい API や機能を追加する際は、以下の手順で型定義を追加してください:

1. **Enum の追加** (必要な場合)
   - `enum/` に新しい列挙型ファイルを作成
   - System Server の Enum と一致させる

2. **Entity の追加** (必要な場合)
   - `entity/` に新しいエンティティファイルを作成
   - System Server の Entity と一致させる

3. **Request 型の追加**
   - `req/` に新しいリクエスト型ファイルを作成
   - System Server のバリデーションスキーマと一致させる

4. **Response 型の追加**
   - `res/` に新しいレスポンス型ファイルを作成
   - System Server のレスポンス型と一致させる

## 関連ドキュメント

- [System Server 型定義](../../../system-server/src/types/README.md)
- [バリデーションスキーマルール](../../../CLAUDE.md#validation-schema-rules-必須)
- [API クライアント](../apis/README.md)
