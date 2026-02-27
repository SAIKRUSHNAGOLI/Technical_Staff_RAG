# 特許ワード検索 AI Agent 設計書 Ver.3

**作成日**: 2025-11-03  
**基本設計**: `docs/spec-driven-dev/patent/patent-word-search.md` (Ver.1)  
**前バージョン**: `docs/spec-driven-dev/patent/patent-word-search.ver.2.md` (Ver.2)  
**要件定義**: `docs/requirements/patent/patent-word-search.ver.3.md`

---

## 1. 概要

### 1.1 目的

特許ワード検索機能に対して、以下の改善を実施する：

1. **検索結果の全件表示**: 現在100件に制限されている検索結果を全件表示可能にする
2. **Thread Title の固定フォーマット**: 検索開始時に Thread Title を `特許ワード検索 - キーワード1, キーワード2, ...` の形式で自動保存する

### 1.2 背景

Ver.2 までの実装では、以下の課題がある：

- **検索結果の制限**: BigQuery から全件取得しているが、System Server への通知時に 100 件に制限されており、ユーザーが全件を確認できない
- **Thread Title の未設定**: 現在は ChatAI と同じ自動生成ロジックを使用しており、特許ワード検索専用のタイトルフォーマットがない

### 1.3 Ver.3 の追加要件

| 要件 ID | 要件名 | 説明 |
| ------- | ------ | ---- |
| REQ-V3-1 | 検索結果の全件表示 | BigQuery から取得した検索結果を全件 System Server に送信し、Frontend で全件表示可能にする |
| REQ-V3-2 | Thread Title の固定フォーマット | 検索開始時に Thread Title を `特許ワード検索 - キーワード1, キーワード2, ...` として保存 |

---

## 2. 設計

### 2.1 システムアーキテクチャ

```
Frontend → System Server → AI Agent Server → BigQuery
    ↓              ↓                 ↓
 全件表示    Title更新処理      全件送信 (Ver.3)
```

### 2.2 変更対象ファイル

#### 2.2.1 AI Agent Server

| ファイルパス | 変更内容 |
| ------------ | -------- |
| `ai-agent-server/services/patent_word_search_service.py` | 検索結果の100件制限を削除（全件送信） |

#### 2.2.2 System Server

| ファイルパス | 変更内容 |
| ------------ | -------- |
| `system-server/src/apis/patentWordSearch.ts` | Thread Title 自動生成処理を追加（特許ワード検索専用フォーマット） |

#### 2.2.3 Frontend

変更なし（既に全件表示対応済み）

---

## 3. 詳細設計

### 3.1 検索結果の全件表示 (REQ-V3-1)

#### 3.1.1 現在の実装

**AI Agent Server** (`patent_word_search_service.py`)

- 行880: `execute_search_in_background()` 内で `results[:100]` と制限
- 行1079: `execute_direct_search()` 内で `results[:100]` と制限  
- 行1147: `execute_direct_search()` の戻り値で `results[:100]` と制限

**問題点**:
- BigQuery からは全件取得しているが、System Server への通知時に 100 件に制限されている
- Frontend は全件表示に対応しているが、100 件以上のデータを受け取れない

#### 3.1.2 変更内容

**変更箇所 1**: `execute_search_in_background()` - 行880付近

```python
# Before (Ver.2)
"results": results[:100],  # ❌ 最大100件を送信

# After (Ver.3)
"results": results,  # ✅ 全件を送信
```

**変更箇所 2**: `execute_direct_search()` - 行1079付近

```python
# Before (Ver.2)
"results": results[:100],  # ❌ 最大100件を送信

# After (Ver.3)
"results": results,  # ✅ 全件を送信
```

**変更箇所 3**: `execute_direct_search()` の戻り値 - 行1147付近

```python
# Before (Ver.2)
"results": results[:100],  # ❌ 最大100件を返す

# After (Ver.3)
"results": results,  # ✅ 全件を返す
```

---

### 3.2 Thread Title の固定フォーマット (REQ-V3-2)

#### 3.2.1 現在の実装

**System Server** (`patentWordSearch.ts`)

- 行154-189: `POST /patent-word-search/:threadId/messages` エンドポイント
- ChatAI と同じ `ChatAiLogic.generateThreadTitle()` を使用してタイトルを自動生成

**問題点**:
- ChatAI と同じ自動生成ロジックを使用しており、特許ワード検索専用のタイトルフォーマットがない
- AI による自動生成のため、タイトルが統一されない

#### 3.2.2 変更内容

**変更箇所**: `POST /patent-word-search/:threadId/messages` エンドポイント - 行154-189

```typescript
// Before (Ver.2) - ChatAI と同じロジック
if (messageCount === 2) {
  const thread = await globalPrisma.thread.findUnique({
    where: { threadId },
  });

  if (thread && thread.title === "New Thread") {
    const messages = await globalPrisma.message.findMany({
      where: { threadId },
      orderBy: { createdAt: "asc" },
      take: 2,
    });

    if (messages.length === 2) {
      const generatedTitle = await ChatAiLogic.generateThreadTitle([
        { sender: messages[0].sender, content: messages[0].content },
        { sender: messages[1].sender, content: messages[1].content },
      ]);

      await updateThreadTitle(threadId, userId, generatedTitle);
    }
  }
}

// After (Ver.3) - 特許ワード検索専用フォーマット
if (content.includes("【検索結果】") || content.includes("検索が完了しました")) {
  const thread = await globalPrisma.thread.findUnique({
    where: { threadId },
  });

  if (thread && thread.title === "New Thread") {
    const task = await globalPrisma.patentWordSearchTask.findUnique({
      where: { taskId: relatedTaskId },
    });

    if (task && task.keywords.length > 0) {
      const generatedTitle = `特許ワード検索 - ${task.keywords.join(", ")}`;
      await updateThreadTitle(threadId, userId, generatedTitle);

      console.log(
        `✅ スレッドタイトル自動生成完了（特許ワード検索）: threadId=${threadId}, title="${generatedTitle}"`
      );
    }
  }
}
```

#### 3.2.3 タイトル生成ロジックの詳細

**判定条件**:
- AI メッセージの内容に `【検索結果】` または `検索が完了しました` が含まれている
- スレッドのタイトルが `New Thread` である

**タイトル生成フォーマット**:
```
特許ワード検索 - キーワード1, キーワード2, ...
```

**例**:
- 検索キーワード: `["アルコール", "樹脂"]`
- 生成されるタイトル: `特許ワード検索 - アルコール, 樹脂`

---

## 4. データフロー

### 4.1 検索結果の全件表示フロー

```
1. BigQuery 検索実行（AI Agent Server）
   ↓
2. 全件取得（例: 500件）
   ↓
3. System Server に全件送信（Ver.3: 100件制限を削除）
   ↓
4. DB に全件保存（System Server）
   ↓
5. Frontend でページネーション表示（20件/ページ）
```

### 4.2 Thread Title 生成フロー

```
1. 特許ワード検索開始（Frontend）
   ↓
2. AI Agent Server で検索実行
   ↓
3. 検索完了メッセージを System Server に送信
   ↓
4. System Server で検索完了メッセージを受信
   ↓
5. Thread Title を "特許ワード検索 - キーワード1, キーワード2, ..." で更新
   ↓
6. Frontend でタイトル表示
```

---

## 5. テスト計画

### 5.1 検索結果の全件表示

| テストケース ID | テスト内容 | 期待結果 |
| --------------- | ---------- | -------- |
| TEST-V3-1-1 | 100件以下の検索結果を取得 | 全件が System Server に送信され、Frontend で表示される |
| TEST-V3-1-2 | 100件を超える検索結果を取得（例: 500件） | 全件が System Server に送信され、Frontend でページネーション表示される |
| TEST-V3-1-3 | 1000件を超える検索結果を取得（例: 2000件） | 全件が System Server に送信され、Frontend でページネーション表示される |

### 5.2 Thread Title の固定フォーマット

| テストケース ID | テスト内容 | 期待結果 |
| --------------- | ---------- | -------- |
| TEST-V3-2-1 | キーワード1件で検索実行 | Thread Title: `特許ワード検索 - アルコール` |
| TEST-V3-2-2 | キーワード2件で検索実行 | Thread Title: `特許ワード検索 - アルコール, 樹脂` |
| TEST-V3-2-3 | キーワード5件で検索実行 | Thread Title: `特許ワード検索 - アルコール, 樹脂, ポリマー, 耐熱性, 高温` |
| TEST-V3-2-4 | 既にタイトルが設定されている場合 | タイトルは変更されない |

---

## 6. 実装優先順位

| 優先度 | 実装内容 | 理由 |
| ------ | -------- | ---- |
| 高 | 検索結果の全件表示 (REQ-V3-1) | ユーザーが全件を確認できない課題を解決 |
| 高 | Thread Title の固定フォーマット (REQ-V3-2) | 特許ワード検索専用のタイトルフォーマットが必要 |

---

## 7. 制約事項

### 7.1 パフォーマンス

- **検索結果の件数制限**: 現在は 100 件制限を削除するが、将来的に検索結果が数万件に達する場合は、以下の対策を検討する必要がある
  - BigQuery の結果を分割取得（ページネーション）
  - System Server への送信を分割（ストリーミング）
  - Frontend での仮想スクロール実装

### 7.2 互換性

- Ver.2 以前のタスクについては、既存のタイトル生成ロジックが適用済みのため、Ver.3 のタイトルフォーマットは適用されない

---

## 8. 参考ドキュメント

- **要件定義**: `docs/requirements/patent/patent-word-search.ver.3.md`
- **基本設計**: `docs/spec-driven-dev/patent/patent-word-search.md`
- **前バージョン設計**: `docs/spec-driven-dev/patent/patent-word-search.ver.2.md`
- **前々バージョン要件**: `docs/requirements/patent/patent-word-search.ver.2.md`
- **初期要件**: `docs/requirements/patent/patent-word-search.md`

---

## 9. 変更履歴

| バージョン | 日付 | 変更内容 |
| ---------- | ---- | -------- |
| Ver.3 | 2025-11-03 | 検索結果の全件表示、Thread Title の固定フォーマット対応 |
| Ver.2 | 2025-10-28 | フィルタリング条件追加（出願年、特許ステータス） |
| Ver.1 | 2025-10-15 | 初版作成（1キーワード1Input方式、カラム別キーワード指定） |
