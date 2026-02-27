# Types Directory

## 概要

このディレクトリには、System Server で使用するすべての TypeScript 型定義が配置されています。型定義はカテゴリごとに整理され、型安全な開発を支援します。

## ディレクトリ構造

```bash
types/
├── README.md         # このファイル
├── ai-agent-api/     # AI Agent Server API の型定義
├── entity/           # エンティティ型（DB モデル対応）
├── enum/             # 列挙型（定数グループ）
├── req/              # リクエスト型（API リクエストボディ）
├── res/              # レスポンス型（API レスポンスボディ）
└── service/          # サービス層の型定義
```

## サブディレクトリの説明

### 1. entity/
Prisma モデルに対応するエンティティ型を定義します。

**主要ファイル**:
- `User.ts` - ユーザーエンティティ
- `Thread.ts` - Thread エンティティ
- `Message.ts` - メッセージエンティティ
- `DeepResearchTask.ts` - Deep Research タスク
- `PatentSearchTask.ts` - 特許検索タスク
- `PatentWordSearchTask.ts` - 特許ワード検索タスク
- `PatentStructureTableTask.ts` - 特許構成表タスク
- `PatentClearanceTask.ts` - 特許クリアランスタスク

**型定義例**:
```typescript
// entity/User.ts
export type User = {
  id: string;
  email: string;
  name: string;
  avatarUrl: string | null;
  createdAt: Date;
  updatedAt: Date;
};
```

**Prisma との関係**:
エンティティ型は Prisma モデルから自動生成された型を拡張または再定義します。

---

### 2. enum/
列挙型（Enum）を定義します。

**主要ファイル**:
- `AIAgentType.ts` - AI Agent タイプ（6 種類）
- `DeepResearchType.ts` - Deep Research タイプ
- `PatentSearchType.ts` - 特許検索タイプ
- `ResearchPhase.ts` - Research フェーズ
- `PatentWordSearchStatus.ts` - 特許ワード検索ステータス
- `PatentClearanceStatus.ts` - 特許クリアランスステータス

**型定義例**:
```typescript
// enum/AIAgentType.ts
export enum AIAgentType {
  CHAT_AI = 'CHAT_AI',
  DEEP_RESEARCH = 'DEEP_RESEARCH',
  PATENT_SEARCH = 'PATENT_SEARCH',
  PATENT_WORD_SEARCH = 'PATENT_WORD_SEARCH',
  PATENT_STRUCTURE_TABLE = 'PATENT_STRUCTURE_TABLE',
  PATENT_CLEARANCE = 'PATENT_CLEARANCE',
}
```

**Frontend との同期**:
Frontend の Enum と一致させる必要があります（`frontend/src/types/enum/AIAgentType.ts`）。

---

### 3. req/
API リクエストボディの型定義です。

**ディレクトリ構造**:
```bash
req/
├── message/
│   └── SendMessageWithAgentReq.ts
├── thread/
│   └── CreateThreadReq.ts
├── user/
│   └── UpdateUserReq.ts
└── ...
```

**型定義例**:
```typescript
// req/message/SendMessageWithAgentReq.ts
import { AIAgentType } from '@/types/enum/AIAgentType';

export type SendMessageWithAgentReq = {
  content: string;
  agentType: AIAgentType;
  agentOptions: AgentOptions;
};

export type AgentOptions = {
  researchType?: string;
  searchType?: string;
  relatedTaskId?: string;
  pdfContent?: string;
  filename?: string;
  inventionClaims?: string;
  targetPatentNumbers?: string[];
  keywords?: string[];
  keywordMatchMode?: 'AND' | 'OR';
};
```

**バリデーションスキーマとの対応**:
リクエスト型は Zod スキーマ（`src/validations/`）から推論されます。

---

### 4. res/
API レスポンスボディの型定義です。

**ディレクトリ構造**:
```bash
res/
├── message/
│   └── SendMessageWithAgentRes.ts
├── thread/
│   └── GetThreadsRes.ts
├── user/
│   └── GetMeRes.ts
└── ...
```

**型定義例**:
```typescript
// res/message/SendMessageWithAgentRes.ts
import { Message } from '@/types/entity/Message';

export type SendMessageWithAgentRes = {
  message: Message;
  taskId?: string;
};
```

---

### 5. service/
サービス層で使用する内部型を定義します。

**主要ファイル**:
- `DeepResearchService.ts` - Deep Research サービスの内部型
- `PatentSearchService.ts` - 特許検索サービスの内部型

**型定義例**:
```typescript
// service/DeepResearchService.ts
export type DeepResearchProgress = {
  phase: string;
  status: string;
  message: string;
  timestamp: Date;
};

export type DeepResearchOptions = {
  researchType: string;
};
```

---

### 6. ai-agent-api/
AI Agent Server API のリクエスト・レスポンス型を定義します。

**主要ファイル**:
- `DeepResearchApiReq.ts` - Deep Research API リクエスト
- `DeepResearchApiRes.ts` - Deep Research API レスポンス

**型定義例**:
```typescript
// ai-agent-api/DeepResearchApiReq.ts
export type DeepResearchExecuteReq = {
  threadId: string;
  taskId: string;
  content: string;
  researchType: string;
  systemServerUrl: string;
};
```

## 型定義のベストプラクティス

### 1. Frontend との同期
**重要**: Frontend の型定義と同期してください。特に以下のファイルに注意:

- `AIAgentType.ts` ⇔ `frontend/src/types/enum/AIAgentType.ts`
- `SendMessageWithAgentReq.ts` ⇔ `frontend/src/types/req/SendMessageWithAgentReq.ts`

### 2. Zod スキーマから型を推論
バリデーションスキーマから型を推論することで、型定義の重複を避けます:

```typescript
// validations/message.ts
export const sendMessageWithAgentSchema = z.object({
  content: z.string(),
  agentType: z.nativeEnum(AIAgentType),
  agentOptions: z.object({ ... }),
});

// types/req/message/SendMessageWithAgentReq.ts
import { sendMessageWithAgentSchema } from '@/validations/message';

export type SendMessageWithAgentReq = z.infer<typeof sendMessageWithAgentSchema>;
```

### 3. Prisma モデルから型を取得
Prisma モデルから型を直接取得:

```typescript
import { User as PrismaUser } from '@prisma/client';

export type User = PrismaUser;

// または一部のフィールドを除外
export type UserWithoutPassword = Omit<PrismaUser, 'password'>;
```

### 4. 型のエクスポート
すべての型は export して他のモジュールから使用可能にする:

```typescript
export type User = { ... };
export enum AIAgentType { ... }
```

## 型定義の追加手順

新しい API や機能を追加する際は、以下の手順で型定義を追加してください:

1. **Enum の追加** (必要な場合)
   - `enum/` に新しい列挙型ファイルを作成
   - Frontend の Enum と一致させる

2. **Entity の追加** (必要な場合)
   - `entity/` に新しいエンティティファイルを作成
   - Prisma モデルと一致させる

3. **Request 型の追加**
   - `req/` に新しいリクエスト型ファイルを作成
   - Zod スキーマから型を推論

4. **Response 型の追加**
   - `res/` に新しいレスポンス型ファイルを作成

5. **Service 型の追加** (必要な場合)
   - `service/` にサービス層の内部型を追加

## 関連ドキュメント

- [Frontend 型定義](../../../frontend/src/types/README.md)
- [バリデーションスキーマ](../validations/README.md)
- [Prisma スキーマ](../vendors/README.md)
- [サービス層](../services/README.md)
