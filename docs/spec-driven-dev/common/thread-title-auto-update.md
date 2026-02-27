# Thread タイトル自動更新機能 - 仕様書

## 概要

Thread のタイトルを会話内容から自動的に更新する機能の詳細仕様。

会話が進むにつれて、AI Agent の種類に応じた最適なタイトルを生成し、定期的にタイトルを更新します。

## 背景・目的

### 課題

- 従来は初回の会話（2 件目のメッセージ）のみタイトルが自動生成され、2 回目以降の会話では更新されない
- タイトルが "New Thread" のままになってしまい、ユーザーが会話内容を把握しにくい
- AI Agent の種類（CHAT_AI、PATENT_SEARCH 等）に関わらず同じプロンプトでタイトル生成されていた

### 目的

- 会話の進展に応じてタイトルを定期的に更新し、常に最新の会話内容を反映
- AI Agent の種類に応じた最適なタイトルを生成（例: 特許検索なら「〜の特許検索」、特許クリアランスなら「〜のクリアランス」）
- ユーザーが Thread 一覧でどの会話か一目で分かるようにする

## 機能仕様

### タイトル自動更新のタイミング

以下のタイミングでタイトルを自動更新します：

1. **初回の会話（2 件目のメッセージ）** - タイトルが "New Thread" の場合のみ
2. **5 往復目（10 件目のメッセージ）** - 会話が進展したタイミングで再更新
3. **10 往復目（20 件目のメッセージ）** - さらに会話が進展したタイミングで再更新

**更新条件の実装:**

```typescript
const shouldUpdateTitle =
  (messageCount === 2 && thread.title === "New Thread") ||
  messageCount === 10 ||
  messageCount === 20;
```

### AI Agent 別のタイトル生成プロンプト

各 AI Agent の種類に応じて、最適なタイトル生成プロンプトを使用します。

| AI Agent 種別                  | プロンプトの特徴                               | 例                                  |
| ------------------------------ | ---------------------------------------------- | ----------------------------------- |
| **CHAT_AI**                    | 会話の主要トピックを要約                       | 「バイオマスプラスチックについて」  |
| **PATENT_SEARCH**              | 検索対象の技術分野を抽出（「〜の特許検索」形式）| 「バイオマスプラスチックの特許検索」|
| **PATENT_WORD_SEARCH**         | 検索キーワードを要約（「〜のキーワード検索」形式）| 「アルコール樹脂のキーワード検索」  |
| **PATENT_STRUCTURE_TABLE**     | 対象特許の情報を抽出（「〜の構成表」形式）     | 「特許 12345678 の構成表」          |
| **PATENT_CLEARANCE**           | クリアランス対象を抽出（「〜のクリアランス」形式）| 「新規発明のクリアランス」          |
| **PATENT_WHITESPACE**          | ホワイトスペース探索対象を抽出（「〜の特許ホワイトスペース探索」形式）| 「新規樹脂の特許ホワイトスペース探索」|

### タイトル生成に使用する会話履歴

**直近 6 件（3 往復分）** の会話履歴を使用してタイトルを生成します。

- 理由: 最新の会話内容を反映しつつ、文脈を保つため
- 古い会話内容に引きずられず、現在の話題を的確に表現できる

**実装:**

```typescript
const recentMessages = await globalPrisma.message.findMany({
  where: { threadId },
  orderBy: { createdAt: "desc" },
  take: 6, // 3往復分
});

const messages = recentMessages.reverse().map((m) => ({
  sender: m.sender,
  content: m.content,
}));
```

### エラーハンドリング

タイトル生成に失敗した場合でも、**メッセージ送信は成功として扱います**（ベストエフォート方式）。

- タイトル生成処理を `try-catch` で囲み、エラー時はログ出力のみ
- メッセージ送信処理には影響を与えない

**実装:**

```typescript
if (shouldUpdateTitle && aiMessage) {
  try {
    // タイトル生成・更新処理
  } catch (error) {
    // タイトル生成に失敗してもメッセージ送信は成功として扱う
    console.error("スレッドタイトルの自動生成に失敗しました:", error);
  }
}
```

### タイトル文字長制限

各 AI Agent のプロンプトで文字長制限を指示：

- **CHAT_AI**: 最大 20 文字以内
- **その他の Agent**: 最大 30 文字以内（検索対象や調査テーマなど、やや長めのタイトルを許容）

Azure OpenAI の `max_completion_tokens` は 100 に設定。

## アーキテクチャ

### 処理フロー

```
[Frontend] メッセージ送信
    ↓
[System Server] POST /threads/:threadId/messages
    ↓
[message.ts] createMessageWithAgent()
    ↓
1. ユーザーメッセージをDBに保存
    ↓
2. AgentDispatcher.processMessage() 呼び出し
    ↓
3. AI応答メッセージをDBに保存
    ↓
4. Thread.updatedAt と Thread.defaultAgentType を更新
    ↓
5. メッセージ数をチェック
    ↓
6. shouldUpdateTitle が true なら:
   - 直近6件の会話履歴を取得
   - ChatAiLogic.generateThreadTitle(messages, agentType) 呼び出し
   - updateThreadTitle() でタイトル更新
    ↓
[ChatAiLogic] AI Agent Server に HTTP リクエスト
    ↓
[AI Agent Server] POST /chat-ai/generate-title
    ↓
[chat_ai.py] generate_thread_title(messages, agent_type)
    ↓
Agent Type に応じたプロンプトを選択
    ↓
[Azure OpenAI API] タイトル生成
    ↓
[System Server] updateThreadTitle() でDB更新
    ↓
[Frontend] Thread一覧を自動更新（'thread-list-refresh' イベント）
```

### 主要コンポーネント

#### 1. AI Agent Server

**ファイル:**

- `ai-agent-server/prompts/thread_title/` - Agent 別プロンプト定義
  - `chat_ai.py`
  - `patent_search.py`
  - `patent_word_search.py`
  - `patent_structure_table.py`
  - `patent_clearance.py`
  - `patent_whitespace.py`
- `ai-agent-server/services/chat_ai.py` - タイトル生成ロジック
- `ai-agent-server/api/routes/chat_ai.py` - API エンドポイント
- `ai-agent-server/scheme/req/chat_request.py` - リクエストスキーマ
- `ai-agent-server/app_types/ai_agent_type.py` - AI Agent Type enum

**主要関数:**

```python
async def generate_thread_title(
    messages: List[Dict[str, str]],
    agent_type: Optional[AIAgentType] = None
) -> str:
    # Agent Type に応じたプロンプトを選択
    if agent_type == AIAgentType.CHAT_AI:
        full_prompt = get_chat_ai_title_prompt(messages_text)
    elif agent_type == AIAgentType.PATENT_SEARCH:
        full_prompt = get_patent_search_title_prompt(messages_text)
    # ...他のAgent Type

    # Azure OpenAI でタイトル生成
    response = await chat_completion.get_chat_message_content(...)
    return title.strip()
```

**API エンドポイント:**

```
POST /chat-ai/generate-title
Request Body:
{
  "messages": [{"sender": "user", "content": "..."}],
  "agent_type": "PATENT_SEARCH"  // optional, default: CHAT_AI
}

Response:
{
  "title": "バイオマスプラスチックの特許検索",
  "status": "success"
}
```

#### 2. System Server

**ファイル:**

- `system-server/src/services/message.ts` - メッセージ処理・タイトル更新ロジック
- `system-server/src/logics/chatAI.ts` - AI Agent Server API 呼び出し
- `system-server/src/services/thread.ts` - スレッド管理（updateThreadTitle）
- `system-server/src/types/enum/AIAgentType.ts` - AI Agent Type enum

**主要関数:**

```typescript
// message.ts
export const createMessageWithAgent = async (
  threadId: string,
  userId: string,
  content: string,
  agentType: AIAgentType,
  options?: AgentOptions
) => {
  // ... メッセージ処理

  // タイトル自動更新のタイミング判定
  const shouldUpdateTitle =
    (messageCount === 2 && thread.title === "New Thread") ||
    messageCount === 10 ||
    messageCount === 20;

  if (shouldUpdateTitle && aiMessage) {
    // 直近6件の会話履歴を取得
    const recentMessages = await globalPrisma.message.findMany({...});

    // タイトル生成
    const generatedTitle = await ChatAiLogic.generateThreadTitle(
      messages,
      agentType
    );

    // タイトル更新
    await updateThreadTitle(threadId, userId, generatedTitle);
  }
};
```

```typescript
// chatAI.ts
export class ChatAiLogic {
  public static async generateThreadTitle(
    messages: { sender: any; content: string }[],
    agentType: AIAgentType = AIAgentType.CHAT_AI
  ): Promise<string> {
    const response = await fetch(
      `${AI_AGENT_SERVER_URL}/chat-ai/generate-title`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          messages: messages,
          agent_type: agentType,
        }),
      }
    );

    const data = await response.json();
    return data.title;
  }
}
```

#### 3. Database

**Thread モデル:**

```prisma
model Thread {
  threadId String @id @default(uuid(7))
  userId String
  title String  // タイトル（自動更新される）
  defaultAgentType AIAgentType @default(CHAT_AI)  // 最後に使用したAI Agent
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt @default(now())

  messages Message[]
  user User @relation(fields: [userId], references: [userId])
}
```

**Message モデル:**

```prisma
model Message {
  messageId String @id @default(uuid(7))
  userId String
  threadId String
  sender Sender  // USER or AI
  content String
  agentType AIAgentType @default(CHAT_AI)
  relatedTaskId String?
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt @default(now())
}
```

## 実装詳細

### Agent 別プロンプトの設計

各 Agent のプロンプトファイル（`ai-agent-server/prompts/thread_title/*.py`）には、以下の要素が含まれます：

1. **SYSTEM_PROMPT**: AI の役割と制約条件
2. **USER_PROMPT_TEMPLATE**: ユーザープロンプトテンプレート
3. **get_*_title_prompt()**: プロンプト生成関数

**例: PATENT_SEARCH Agent のプロンプト**

```python
SYSTEM_PROMPT = """
あなたは、特許検索に関するやり取りから検索対象の技術分野を抽出してスレッドタイトルを生成するアシスタントです。

制約条件:
  - タイトルは最大30文字以内にしてください。
  - 検索対象の技術分野、製品、または課題を明確に示してください。
  - 日本語で返答してください。
  - タイトルのみを返してください。（説明や前置きは不要です）
  - 「〜の特許検索」のような形式が望ましいです。
"""
```

### タイトル更新のトリガー条件

| メッセージ数 | 更新条件                   | 理由                                 |
| ------------ | -------------------------- | ------------------------------------ |
| 2 件         | `thread.title === "New Thread"` | 初回の会話でデフォルトタイトルを更新 |
| 10 件        | 常に更新                   | 5 往復後、会話が進展したため再更新   |
| 20 件        | 常に更新                   | 10 往復後、さらに会話が進展したため再更新 |

### パフォーマンス最適化

1. **API 呼び出しの削減**: タイトル更新頻度を制限（2, 10, 20 件のみ）
2. **非同期・ベストエフォート**: タイトル生成に失敗してもメッセージ送信は成功
3. **会話履歴の制限**: 直近 6 件（3 往復分）のみ使用してトークン消費を抑制
4. **max_completion_tokens**: 100 に設定してコスト削減

## テスト仕様

### AI Agent Server のテスト

**ファイル:** `ai-agent-server/tests/service_tests/test_chat_ai.py`

**テストケース:**

1. CHAT_AI Agent でタイトル生成が正しく動作することを確認
2. PATENT_SEARCH Agent でタイトル生成が正しく動作することを確認
3. PATENT_WORD_SEARCH Agent でタイトル生成が正しく動作することを確認
4. agent_type を省略した場合、CHAT_AI がデフォルトになることを確認
5. エラー時に適切なフォールバックタイトル（"新しい会話"）を返すことを確認
6. タイトルの前後の空白が削除されることを確認

### System Server のテスト

**推奨テストケース:**

1. メッセージ数が 2, 10, 20 件のタイミングでタイトルが更新されることを確認
2. 直近 6 件の会話履歴が使用されることを確認
3. agentType が ChatAiLogic.generateThreadTitle() に正しく渡されることを確認
4. タイトル生成に失敗してもメッセージ送信は成功することを確認

## 制約事項・注意点

### 1. タイトル更新頻度の制限

- 毎回のメッセージでタイトルを更新すると、Azure OpenAI API のコストが増加
- 定期的なタイミング（2, 10, 20 件）に限定して更新

### 2. 会話履歴の制限

- 直近 6 件（3 往復分）のみ使用
- 長い会話では古い内容が反映されない可能性がある

### 3. 文字長制限

- プロンプトで文字長を指示しているが、AI が従わない可能性がある
- 必要に応じて、System Server 側で切り詰め処理を追加可能

### 4. 多言語対応

- プロンプトで「必ず日本語で生成」と指示
- 英語の会話でも日本語タイトルが生成される可能性がある

### 5. プライバシー・セキュリティ

- タイトルにセンシティブ情報が含まれる可能性がある
- プロンプトで「個人情報を含めない」よう指示することを推奨

### 6. 非同期処理の制約

- 現在の実装は同期処理（メッセージ送信時にタイトル生成）
- 将来的に非同期化（バックグラウンド処理）を検討可能

## 今後の拡張案

### 1. 手動タイトル更新機能

**概要:** ユーザーが任意のタイミングで「タイトル再生成」ボタンをクリック

**実装:**

- Frontend: Thread 一覧に編集アイコンを追加 → モーダル表示 → 「AI で自動生成」ボタン
- Backend: 新規エンドポイント `POST /threads/:threadId/generate-title`

### 2. タイトル更新タイミングのカスタマイズ

**概要:** 管理者が更新タイミング（メッセージ数）を設定可能に

**実装:**

- 環境変数で更新タイミングを設定（例: `TITLE_UPDATE_INTERVALS=2,10,20,30`）

### 3. タイトル生成のキャッシュ

**概要:** 同じ会話内容なら再生成しない

**実装:**

- 会話履歴のハッシュ値を計算 → キャッシュに保存 → 同じハッシュなら再利用

### 4. タイトル履歴管理

**概要:** タイトルの変更履歴を保存し、ユーザーが以前のタイトルに戻せる

**実装:**

- `ThreadTitleHistory` テーブルを追加 → タイトル変更時に履歴を保存

### 5. 非同期タイトル生成

**概要:** メッセージ送信と並列でタイトル生成を実行

**実装:**

- バックグラウンドジョブ（キュー）でタイトル生成 → 完了後に DB 更新 → Frontend に通知

## 参考資料

- [CLAUDE.md - Thread タイトル自動更新機能](../../../CLAUDE.md)
- [AI Agent Server - Chat AI Service](../../../ai-agent-server/services/chat_ai.py)
- [System Server - Message Service](../../../system-server/src/services/message.ts)
- [System Server - ChatAiLogic](../../../system-server/src/logics/chatAI.ts)
- [Thread 管理とマルチ AI Agent 仕様書](./thread-management-multi-agent.md)

## 変更履歴

| 日付       | バージョン | 変更内容                                       | 担当者 |
| ---------- | ---------- | ---------------------------------------------- | ------ |
| 2025-01-06 | 1.0        | 初版作成（Thread タイトル自動更新機能の実装） | Claude |
