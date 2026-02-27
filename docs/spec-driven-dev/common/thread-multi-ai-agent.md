# Thread 内マルチ AI Agent 対応 実装計画

## 概要

現在のシステムでは、1 つの Thread に 1 つの AI Agent Mode（`NORMAL`, `MARKET_DEEP_RESEARCH`, `PATENT_SEARCH`）が固定で紐づいていますが、これを 1 つの Thread 内で複数の異なる AI Agent を自由に呼び出せるように改修します。

## 現状の問題点

1. **Thread 作成時に Mode を選択する必要がある**

   - ユーザーは事前にどの AI Agent を使うか決める必要がある
   - 途中で別の AI Agent を使いたくなった場合、新しい Thread を作成する必要がある

2. **1 つの Thread で 1 種類の AI Agent しか使えない**

   - 例: Deep Research 中に特許検索をしたい場合、別スレッドに切り替える必要がある
   - 文脈が分断され、ユーザー体験が悪い

3. **データ構造が固定的**
   - `Thread.mode` フィールドが Thread 全体のモードを決定
   - 柔軟性がない

## 目指す状態

1. **Thread 作成時に Mode を選択不要**

   - デフォルトで通常のチャット Thread として作成
   - 必要に応じてメッセージごとに AI Agent を選択できる

2. **1 つの Thread 内で複数の AI Agent を混在使用可能**

   - 通常のチャット → Deep Research → 特許検索 → 通常のチャット という流れが可能
   - すべての会話履歴が 1 つの Thread に集約される

3. **メッセージベースの AI Agent 選択**
   - メッセージごとにどの AI Agent を使うかを指定
   - UI 上で簡単に AI Agent を切り替えられる

---

## 1. データ構造（Entity 設計）の変更

### 1.1 Thread モデルの変更

**変更前:**

```prisma
model Thread {
  threadId String @id @default(uuid(7))
  userId String
  title String
  mode AiAgentMode @default(NORMAL)  // ← この固定Modeを廃止
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt @default(now())
  // ...
}
```

**変更後:**

```prisma
model Thread {
  threadId String @id @default(uuid(7))
  userId String
  title String
  // mode フィールドは削除（互換性のため残す場合はoptionalにする）
  defaultAgentType AIAgentType @default(CHAT_AI) // デフォルトで使用するエージェント
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt @default(now())
  // ...
}
```

### 1.2 AIAgentType 列挙型の定義

```prisma
enum AIAgentType {
  CHAT_AI              // 通常のチャットAI
  DEEP_RESEARCH        // Deep Research AI Agent
  PATENT_SEARCH        // 特許検索AI Agent
  // 将来的に追加可能: DOCUMENT_ANALYSIS, CODE_GENERATION, etc.
}
```

### 1.3 Message モデルの拡張

**変更前:**

```prisma
model Message {
  messageId String @id @default(uuid(7))
  userId    String
  threadId  String
  sender    Sender
  content   String
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt @default(now())
  // ...
}
```

**変更後:**

```prisma
model Message {
  messageId String @id @default(uuid(7))
  userId    String
  threadId  String
  sender    Sender
  content   String

  // 新規追加フィールド
  agentType AIAgentType? @default(CHAT_AI) // このメッセージで使用したAI Agent
  relatedTaskId String? // DeepResearchTask, PatentSearchTaskなどの関連タスクID

  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt @default(now())
  // ...
}
```

### 1.4 既存の Task 系モデルの維持

- `DeepResearchTask`: そのまま維持
- `PatentSearchTask`: そのまま維持
- これらは引き続き専用の進捗管理や結果保存に使用

**変更点:**

- `Message.relatedTaskId` で関連付け
- 1 つの Thread に複数の `DeepResearchTask` や `PatentSearchTask` が紐づく（すでに 1:N の関係）

---

## 2. System Server の改修内容

### 2.1 データベースマイグレーション

**優先度: 高**

1. **マイグレーションファイルの作成**

   ```bash
   # Prismaマイグレーション
   npx prisma migrate dev --name add_multi_agent_support
   ```

2. **マイグレーション内容:**
   - `Thread.mode` を削除（または optional 化）
   - `Thread.defaultAgentType` を追加（デフォルト: `CHAT_AI`）
   - `Message.agentType` を追加（デフォルト: `CHAT_AI`）
   - `Message.relatedTaskId` を追加（nullable）
   - 既存データの移行:
     ```sql
     -- 既存のThreadのmodeをdefaultAgentTypeに移行
     UPDATE thread SET defaultAgentType =
       CASE mode
         WHEN 'NORMAL' THEN 'CHAT_AI'
         WHEN 'MARKET_DEEP_RESEARCH' THEN 'DEEP_RESEARCH'
         WHEN 'PATENT_SEARCH' THEN 'PATENT_SEARCH'
       END;
     ```

### 2.2 API 設計の変更

#### 2.2.1 Thread 作成 API

**エンドポイント:** `POST /api/threads`

**変更前:**

```typescript
interface CreateThreadRequest {
  title?: string;
  mode: AiAgentMode; // 必須
}
```

**変更後:**

```typescript
interface CreateThreadRequest {
  title?: string;
  defaultAgentType?: AIAgentType; // オプション（デフォルト: CHAT_AI）
}
```

#### 2.2.2 メッセージ送信 API（統合）

**エンドポイント:** `POST /api/threads/:threadId/messages`

**リクエスト:**

```typescript
interface SendMessageRequest {
  content: string;
  agentType: AIAgentType; // どのAI Agentを使うか
  agentOptions?: {
    // AI Agent固有のオプション
    researchType?: string; // Deep Research用
    searchType?: PatentSearchType; // 特許検索用
  };
}
```

**レスポンス:**

```typescript
interface SendMessageResponse {
  userMessage: MessageRes;
  aiMessage?: MessageRes; // CHAT_AIの場合は即座に返答
  taskId?: string; // Deep Research / Patent Searchの場合はタスクID
  status: "completed" | "processing";
}
```

#### 2.2.3 既存のエンドポイントの扱い

**互換性のため残す:**

- `POST /api/deep-research/:threadId/execute`
- `POST /api/patent-search/:threadId/generate`

**推奨される使い方:**

- 新しい統合 API `POST /api/threads/:threadId/messages` を優先
- 既存 API は内部的に統合 API を呼び出すように変更

### 2.3 サービス層の実装

#### 2.3.1 AgentDispatcher サービス

**新規作成:** `system-server/src/services/agentDispatcher.ts`

```typescript
/**
 * AI Agentディスパッチャー
 * メッセージとagentTypeに応じて、適切なAI Agentを呼び出す
 */
export class AgentDispatcher {
  /**
   * メッセージを処理し、適切なAI Agentを呼び出す
   */
  async processMessage(
    threadId: string,
    userId: string,
    content: string,
    agentType: AIAgentType,
    options?: AgentOptions
  ): Promise<ProcessResult> {
    switch (agentType) {
      case AIAgentType.CHAT_AI:
        return await this.processChatAI(threadId, userId, content);

      case AIAgentType.DEEP_RESEARCH:
        return await this.processDeepResearch(
          threadId,
          userId,
          content,
          options?.researchType
        );

      case AIAgentType.PATENT_SEARCH:
        return await this.processPatentSearch(
          threadId,
          userId,
          content,
          options?.searchType
        );

      default:
        throw new Error(`Unknown agent type: ${agentType}`);
    }
  }

  private async processChatAI(...): Promise<ProcessResult> {
    // 既存のchat_ai.tsのロジックを呼び出し
  }

  private async processDeepResearch(...): Promise<ProcessResult> {
    // 既存のdeepResearch.tsのロジックを呼び出し
  }

  private async processPatentSearch(...): Promise<ProcessResult> {
    // 既存のpatentSearch.tsのロジックを呼び出し
  }
}
```

#### 2.3.2 Message サービスの拡張

**変更:** `system-server/src/services/message.ts`

```typescript
export async function createMessageWithAgent(
  threadId: string,
  userId: string,
  content: string,
  agentType: AIAgentType,
  options?: AgentOptions
): Promise<CreateMessageWithAgentResult> {
  // 1. ユーザーメッセージをDBに保存
  const userMessage = await prisma.message.create({
    data: {
      userId,
      threadId,
      sender: Sender.USER,
      content,
      agentType, // AI Agent種別を保存
    },
  });

  // 2. AgentDispatcherを使ってAI Agentを呼び出す
  const dispatcher = new AgentDispatcher();
  const result = await dispatcher.processMessage(
    threadId,
    userId,
    content,
    agentType,
    options
  );

  // 3. AI応答メッセージをDBに保存（即座に返答がある場合）
  if (result.aiResponse) {
    const aiMessage = await prisma.message.create({
      data: {
        userId,
        threadId,
        sender: Sender.AI,
        content: result.aiResponse,
        agentType,
        relatedTaskId: result.taskId, // タスクIDを関連付け
      },
    });

    return {
      userMessage,
      aiMessage,
      taskId: result.taskId,
      status: result.status,
    };
  }

  return {
    userMessage,
    taskId: result.taskId,
    status: result.status,
  };
}
```

### 2.4 型定義の追加

**新規作成:** `system-server/src/types/enum/AIAgentType.ts`

```typescript
export enum AIAgentType {
  CHAT_AI = "CHAT_AI",
  DEEP_RESEARCH = "DEEP_RESEARCH",
  PATENT_SEARCH = "PATENT_SEARCH",
}
```

---

## 3. AI Agent Server の改修内容

### 3.1 基本方針

- **各 AI Agent の API は基本的に変更なし**
- 既存のエンドポイントをそのまま維持:
  - `/chat-ai/generate`
  - `/deep-research/execute`
  - `/patent-search/generate`

### 3.2 必要に応じた調整

#### 3.2.1 タスク管理の強化

**既存の問題:**

- 1 つの Thread に対して 1 つの Deep Research タスクしか実行できない想定になっている可能性

**改修:**

- 複数のタスクを並行実行できるように、タスク管理を強化
- タスク ID による適切な状態管理

#### 3.2.2 進捗通知の拡張

**Deep Research / Patent Search の進捗通知に追加情報:**

```python
# System Serverへの進捗通知ペイロード
{
  "threadId": "thread_xxx",
  "taskId": "task_yyy",
  "agentType": "DEEP_RESEARCH",  # 追加
  "phase": "RESEARCH",
  "message": "調査中...",
  "progressPercentage": 50,
  # ...
}
```

---

## 4. Frontend の改修内容

### 4.1 UI/UX 設計の変更

#### 4.1.1 スレッド作成フロー

**変更前:**

- スレッド作成時に必ず Mode（AI Agent）を選択
- セレクトボックスで「通常チャット」「Deep Research」「特許検索」を選択

**変更後:**

- スレッド作成時は Mode 選択不要
- デフォルトで通常チャット Thread として作成
- 「+ 新しいスレッド」ボタンをクリック → 即座に新規 Thread 作成

#### 4.1.2 メッセージ入力欄の UI

**追加機能: AI Agent 選択ドロップダウン**

```typescript
// メッセージ入力欄の上部に追加
<div className="flex items-center gap-2 mb-2">
  <Select
    value={selectedAgentType}
    onValueChange={setSelectedAgentType}
  >
    <SelectTrigger className="w-48">
      <SelectValue placeholder="AI Agentを選択" />
    </SelectTrigger>
    <SelectContent>
      <SelectItem value="CHAT_AI">
        💬 通常チャット
      </SelectItem>
      <SelectItem value="DEEP_RESEARCH">
        🔍 Deep Research
      </SelectItem>
      <SelectItem value="PATENT_SEARCH">
        📄 特許検索
      </SelectItem>
    </SelectContent>
  </Select>

  {/* AI Agent固有のオプション選択 */}
  {selectedAgentType === 'PATENT_SEARCH' && (
    <PatentSearchTypeSelector
      onSelect={setPatentSearchType}
    />
  )}
</div>

<Textarea
  placeholder={getPlaceholderText(selectedAgentType)}
  // ...
/>
```

#### 4.1.3 メッセージ表示の拡張

**各メッセージに AI Agent バッジを表示:**

```typescript
interface MessageWithAgent extends MessageRes {
  agentType: AIAgentType;
  relatedTaskId?: string;
}

// メッセージUI
<div className="message">
  <Badge variant="outline">
    {getAgentIcon(message.agentType)} {getAgentLabel(message.agentType)}
  </Badge>
  <p>{message.content}</p>
</div>;
```

**AI Agent 種別ごとのアイコン:**

- 💬 CHAT_AI
- 🔍 DEEP_RESEARCH
- 📄 PATENT_SEARCH

### 4.2 コンポーネント設計

#### 4.2.1 新規コンポーネント

**1. `AgentSelector` コンポーネント**

- パス: `frontend/src/components/pages/talk-room/parts/agent-selector/index.tsx`
- 役割: AI Agent 選択 UI
- Props:
  ```typescript
  interface AgentSelectorProps {
    selectedAgent: AIAgentType;
    onAgentChange: (agent: AIAgentType) => void;
    availableAgents?: AIAgentType[]; // 利用可能なエージェント
  }
  ```

**2. `MessageWithAgentBadge` コンポーネント**

- パス: `frontend/src/components/pages/talk-room/parts/message-with-badge/index.tsx`
- 役割: AI Agent バッジ付きメッセージ表示
- Props:
  ```typescript
  interface MessageWithAgentBadgeProps {
    message: MessageWithAgent;
  }
  ```

#### 4.2.2 既存コンポーネントの改修

**1. `MessageInput` コンポーネント**

**変更:** `frontend/src/components/pages/talk-room/parts/chat-box/parts/message-input/index.tsx`

```typescript
export const MessageInput = ({ user, onMessageSent }: MessageInputProps) => {
  const [message, setMessage] = useState("");
  const [selectedAgent, setSelectedAgent] = useState<AIAgentType>(
    AIAgentType.CHAT_AI
  );
  const [agentOptions, setAgentOptions] = useState<AgentOptions>({});

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!message.trim() || !threadId) return;

    try {
      setIsLoading(true);

      // 統合APIを呼び出し
      await MessageApi.sendMessageWithAgent({
        threadId,
        userId: user.userId,
        content: message,
        agentType: selectedAgent,
        agentOptions,
      });

      setMessage("");
      onMessageSent();
    } catch (error) {
      console.error("メッセージ送信エラー:", error);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="w-full space-y-2">
      {/* AI Agent選択UI */}
      <AgentSelector
        selectedAgent={selectedAgent}
        onAgentChange={setSelectedAgent}
      />

      {/* AI Agent固有のオプション */}
      {selectedAgent === AIAgentType.PATENT_SEARCH && (
        <PatentSearchOptions
          options={agentOptions}
          onChange={setAgentOptions}
        />
      )}

      {/* メッセージ入力 */}
      <Textarea
        value={message}
        onChange={(e) => setMessage(e.target.value)}
        placeholder={getPlaceholderForAgent(selectedAgent)}
      />

      <Button type="submit" disabled={isLoading || !message.trim()}>
        送信
      </Button>
    </form>
  );
};
```

**2. `ChatBox` コンポーネント**

**変更:** `frontend/src/components/pages/talk-room/parts/chat-box/index.tsx`

- Thread Mode ベースの条件分岐を削除
- メッセージごとの agentType に基づいて表示を制御

```typescript
export const ChatBox = ({ user }: ChatBoxProps) => {
  // Thread Modeに依存しない実装に変更

  return (
    <Card>
      <CardContent>
        {messages.map((message) => (
          <MessageWithAgentBadge key={message.messageId} message={message} />
        ))}

        {/* Agent種別ごとの進捗表示 */}
        {getActiveDeepResearchTasks().map((task) => (
          <DeepResearchProgressComponent key={task.taskId} task={task} />
        ))}

        {getActivePatentSearchTasks().map((task) => (
          <PatentSearchResult key={task.taskId} task={task} />
        ))}
      </CardContent>

      <CardFooter>
        <MessageInput user={user} onMessageSent={handleMessageSent} />
      </CardFooter>
    </Card>
  );
};
```

**3. `ThreadList` コンポーネント**

**変更:** `frontend/src/components/pages/talk-room/parts/thread-list/index.tsx`

- スレッド作成時の Mode 選択を削除
- シンプルな「+ 新しいスレッド」ボタンに変更

```typescript
export const ThreadList = ({ user }: ThreadListProps) => {
  const handleCreateNewThread = async () => {
    // Modeを指定せず、デフォルトスレッドを作成
    const newThread = await ThreadApi.createThread(user.userId, {
      title: "New Thread",
      // defaultAgentType は指定しない（サーバー側でデフォルト設定）
    });

    navigate(`/talk-room/${newThread.threadId}`);
  };

  return (
    <div className="thread-list">
      <Button onClick={handleCreateNewThread} className="w-full">
        + 新しいスレッド
      </Button>

      {/* スレッド一覧 */}
      <ul>
        {threads.map((thread) => (
          <ThreadListItem
            key={thread.threadId}
            thread={thread}
            // Modeバッジは表示しない（メッセージごとにバッジ表示するため）
          />
        ))}
      </ul>
    </div>
  );
};
```

### 4.3 API クライアントの実装

**新規作成:** `frontend/src/apis/agentApi.ts`

```typescript
/**
 * AI Agent統合API クライアント
 */
export class AgentApi {
  /**
   * メッセージを送信し、指定したAI Agentで処理
   */
  static async sendMessageWithAgent(params: {
    threadId: string;
    userId: string;
    content: string;
    agentType: AIAgentType;
    agentOptions?: AgentOptions;
  }): Promise<SendMessageWithAgentResponse> {
    const response = await fetch(
      `${API_BASE_URL}/api/threads/${params.threadId}/messages`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        credentials: "include",
        body: JSON.stringify({
          content: params.content,
          agentType: params.agentType,
          agentOptions: params.agentOptions,
        }),
      }
    );

    if (!response.ok) {
      throw new Error("メッセージ送信に失敗しました");
    }

    return await response.json();
  }
}
```

### 4.4 型定義の追加

**新規作成:** `frontend/src/types/enum/AIAgentType.ts`

```typescript
export enum AIAgentType {
  CHAT_AI = "CHAT_AI",
  DEEP_RESEARCH = "DEEP_RESEARCH",
  PATENT_SEARCH = "PATENT_SEARCH",
}
```

**追加:** `frontend/src/types/entity/Message.ts`

```typescript
export interface MessageWithAgent extends Message {
  agentType: AIAgentType;
  relatedTaskId?: string;
}
```

---

## 5. 実装手順

### Phase 1: データベース・バックエンド基盤（System Server）

**優先度: 最高**

1. **Prisma スキーマ変更**

   - [ ] `AIAgentType` enum 追加
   - [ ] `Thread.defaultAgentType` 追加
   - [ ] `Message.agentType` 追加
   - [ ] `Message.relatedTaskId` 追加
   - [ ] マイグレーションファイル作成・実行

2. **型定義追加**

   - [ ] `system-server/src/types/enum/AIAgentType.ts`
   - [ ] 関連する型定義の更新

3. **AgentDispatcher サービス実装**

   - [ ] `system-server/src/services/agentDispatcher.ts` 作成
   - [ ] 各 AI Agent の呼び出しロジック実装

4. **統合 API 実装**

   - [ ] `POST /api/threads/:threadId/messages` エンドポイント追加
   - [ ] リクエスト/レスポンス型定義
   - [ ] バリデーション実装

5. **既存 API の互換性対応**
   - [ ] Thread 作成 API: `mode` → `defaultAgentType` 変換
   - [ ] Message 取得 API: `agentType` 情報を含める

### Phase 2: AI Agent Server 調整

**優先度: 中**

1. **進捗通知の拡張**

   - [ ] Deep Research 進捗通知に `agentType` 追加
   - [ ] Patent Search 結果通知に `agentType` 追加

2. **複数タスク並行実行対応**
   - [ ] タスク管理の強化（既に対応済みの可能性あり）

### Phase 3: Frontend 実装

**優先度: 高**

1. **型定義追加**

   - [ ] `frontend/src/types/enum/AIAgentType.ts`
   - [ ] `MessageWithAgent` 型定義

2. **新規コンポーネント作成**

   - [ ] `AgentSelector` コンポーネント
   - [ ] `MessageWithAgentBadge` コンポーネント

3. **既存コンポーネント改修**

   - [ ] `ThreadList`: Mode 選択削除、シンプルな作成ボタン化
   - [ ] `MessageInput`: AI Agent 選択 UI 追加
   - [ ] `ChatBox`: Mode 依存ロジック削除、Agent 別表示対応
   - [ ] `Message`: Agent バッジ表示追加

4. **API クライアント実装**

   - [ ] `AgentApi.sendMessageWithAgent()` 実装
   - [ ] 既存 API クライアントの更新

5. **統合・テスト**
   - [ ] 各 AI Agent の動作確認
   - [ ] Thread 内での切り替えテスト
   - [ ] 進捗表示の確認

### Phase 4: テスト・リファクタリング

**優先度: 中**

1. **テストコード作成**

   - [ ] AgentDispatcher のユニットテスト
   - [ ] 統合 API の統合テスト
   - [ ] フロントエンドのコンポーネントテスト

2. **ドキュメント更新**

   - [ ] API 仕様書更新
   - [ ] README 更新
   - [ ] アーキテクチャ図更新

3. **既存コードのクリーンアップ**
   - [ ] 不要になった `AiAgentMode` 依存コードの削除
   - [ ] 型定義の統一

---

## 6. 互換性・移行戦略

### 6.1 後方互換性の維持

**既存スレッドの扱い:**

- `Thread.mode` フィールドは残す（deprecated として）
- 既存のスレッドは `mode` → `defaultAgentType` に自動変換
- 既存のメッセージには `agentType` をデフォルト値（Thread.mode から推測）で設定

**移行 SQL:**

```sql
-- 既存メッセージのagentTypeを設定
UPDATE message m
SET agentType = (
  SELECT
    CASE t.mode
      WHEN 'NORMAL' THEN 'CHAT_AI'
      WHEN 'MARKET_DEEP_RESEARCH' THEN 'DEEP_RESEARCH'
      WHEN 'PATENT_SEARCH' THEN 'PATENT_SEARCH'
    END
  FROM thread t
  WHERE t.threadId = m.threadId
)
WHERE m.agentType IS NULL;
```

### 6.2 段階的な移行

1. **Phase 1: 新 API と旧 API 併存**

   - 新しい統合 API 追加
   - 既存 API 維持（内部的に新 API を呼び出す）

2. **Phase 2: フロントエンド移行**

   - 新 UI ロールアウト
   - 旧 UI も一時的に使用可能（フィーチャーフラグ）

3. **Phase 3: 旧 API 廃止**
   - 十分な移行期間後、旧 API を廃止予定としてマーク
   - 最終的に削除

---

## 7. 想定される課題と対策

### 7.1 UI/UX の複雑化

**課題:**

- メッセージごとに AI Agent を選択する UI が煩雑になる可能性

**対策:**

- デフォルトの AI Agent を記憶（直前の選択を維持）
- 「同じ AI Agent で続ける」をデフォルト動作に
- ショートカットキーの提供（例: Ctrl+1 で Chat AI、Ctrl+2 で Deep Research）

### 7.2 進捗表示の複雑化

**課題:**

- 複数の Deep Research や Patent Search が並行実行される場合、進捗表示が煩雑

**対策:**

- タスクごとに折りたたみ可能な UI
- 完了したタスクは自動的に折りたたむ
- 現在実行中のタスクのみハイライト表示

### 7.3 パフォーマンス

**課題:**

- 1 つの Thread に多数のメッセージ・タスクが蓄積された場合のパフォーマンス低下

**対策:**

- メッセージの遅延ロード（ページネーション）
- 古いタスクの進捗情報は自動アーカイブ
- インデックス最適化

---

## 8. 将来的な拡張性

この設計により、以下のような拡張が容易になります：

1. **新しい AI Agent の追加**

   - `AIAgentType` enum に新しい値を追加
   - `AgentDispatcher` に処理ロジックを追加
   - フロントエンドに選択肢を追加

2. **カスタム AI Agent の作成**

   - ユーザーが独自の AI Agent 設定を保存
   - `CustomAgentConfig` モデルの追加

3. **AI Agent 連携**

   - 複数の AI Agent を組み合わせたワークフロー
   - 「Deep Research → 特許検索」のような自動連携

4. **AI Agent 推奨機能**
   - メッセージ内容から最適な AI Agent を推奨
   - 「このメッセージは Deep Research に適しています」などの提案

---

## 9. まとめ

この実装計画により、以下のメリットが得られます：

### ユーザー視点

- ✅ 1 つのスレッドで複数の AI Agent を自由に使える
- ✅ スレッド作成時にモードを決める必要がない
- ✅ 文脈を保ちながら異なるタスクを実行できる

### 開発者視点

- ✅ 拡張性の高いアーキテクチャ
- ✅ 新しい AI Agent の追加が容易
- ✅ 既存機能との互換性を維持

### システム視点

- ✅ スケーラブルなデータ設計
- ✅ 保守性の向上
- ✅ テストしやすい構造

この計画に基づいて段階的に実装を進めることで、安全かつ効率的にマルチ AI Agent 対応を実現できます。
