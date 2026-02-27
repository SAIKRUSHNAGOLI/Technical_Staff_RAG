# 特許ワード検索 AI Agent 機能 設計書

## 1. 概要

### 1.1 目的

BigQuery に格納された特許データベースから、ユーザーが直接指定したキーワードでワード検索を行う機能を提供します。
ユーザーは UI 上でカラムごとにキーワードを入力し、即座に検索を実行できます。

### 1.2 主な機能

- **カラム別キーワード直接入力**: UI 上で各カラム（構成要素、実施例、タイトル、請求項、使用用途）にキーワードを直接入力
- **1キーワード1Input方式**: 各カラムに対して複数のInputフィールドを動的に追加可能（カンマ区切り廃止）
- **Input動的追加/削除**: 「+」ボタンでInputフィールド追加、「×」ボタンで削除
- **マッチモード選択**: AND / OR 検索の選択
- **BigQuery 検索**: 複数カラム・複数キーワードでの柔軟な検索
- **カラム別キーワード指定**: キーワードごとに異なるカラムを指定できる高度な検索
- **結果表示**: テーブル形式での検索結果表示

### 1.3 検索対象

**BigQuery テーブル**: `main-design-387806.usage_analysis.bi_data_ver3`

**検索対象カラム**:

- `material_text` (構成要素)
- `example_name` (実施例)
- `title` (タイトル)
- `claim_text` (請求項)
- `usage_text` (使用用途)

---

## 2. アーキテクチャ設計

### 2.1 システム構成

```
┌─────────────┐
│   Frontend  │ (React/Vite)
│             │ - AI Agent選択UI
│             │ - カラム別入力フォームUI
│             │ - 検索結果テーブル
└──────┬──────┘
       │ REST API
       ↓
┌─────────────┐
│   System    │ (Node.js/Hono)
│   Server    │ - API Gateway
│             │ - パラメータバリデーション
│             │ - タスク管理
└──────┬──────┘
       │ REST API
       ↓
┌─────────────┐
│ AI Agent    │ (Python/FastAPI)
│   Server    │ - BigQuery検索実行
│             │ (ヒアリングAI削除)
└──────┬──────┘
       │
       ↓
┌─────────────┐
│  BigQuery   │
│             │ - 特許データベース
│             │ - bi_data_ver3
└─────────────┘
```

### 2.2 設計原則

- **直接入力方式の採用**: ヒアリングAIを廃止し、UI上で直接キーワード入力
- **シンプルなワークフロー**: UI入力 → 検索実行 → 結果表示の3ステップ
- **関数型プログラミング**: サービス層は関数型で実装
- **SSE 通信**: 進捗通知は Server-Sent Events を使用
- **非同期処理**: バックグラウンドタスクで検索を実行

---

## 3. システムフロー

### 3.1 全体フロー

```
[User] → [Frontend (入力フォーム)] → [System Server] → [AI Agent Server] → [BigQuery]
                                           ↓
                                   [PostgreSQL]
                                   (タスク状態管理)
```

### 3.2 詳細シーケンス

#### フロー全体

```md
1. User: UI 上で「特許ワード検索」AI Agent を選択
2. User: カラム別入力フォームでキーワードを入力（1キーワード1Input方式）
   - 構成要素:
     - Input 1: ポリマー
     - Input 2: 樹脂 (「+」ボタンで追加)
   - 請求項:
     - Input 1: アルコール
   - 使用用途:
     - Input 1: 耐熱性
     - Input 2: 高温 (「+」ボタンで追加)
   - マッチモード: OR
3. User: 検索ボタンをクリック
4. Frontend: 入力バリデーション
   - 最低1つのキーワードが入力されているか確認
   - エラーがあればエラーメッセージ表示
5. Frontend → System Server: POST /api/patent-word-search/execute
   {
     keywordColumnMappings: [
       { keyword: "ポリマー", targetColumns: ["material_text"] },
       { keyword: "樹脂", targetColumns: ["material_text"] },
       { keyword: "アルコール", targetColumns: ["claim_text"] },
       { keyword: "耐熱性", targetColumns: ["usage_text"] },
       { keyword: "高温", targetColumns: ["usage_text"] }
     ],
     keywordMatchMode: "OR"
   }
6. System Server:
   - パラメータバリデーション
   - タスク作成
   - AI Agent Server に検索リクエスト送信: POST /patent-word-search/search
7. AI Agent Server:
   - BigQuery 検索実行
   - 検索ロジック: `search_keywords_with_column_mapping()`
8. AI Agent Server → System Server: SSE で進捗通知 (phase: "SEARCHING")
9. BigQuery: 検索実行
10. AI Agent Server:
    - 検索結果を取得
    - タスクを完了状態に更新
11. AI Agent Server → System Server: 検索結果送信 (phase: "COMPLETED")
12. System Server → Frontend: 検索結果返却
13. Frontend: テーブル形式で検索結果を表示
14. User: 結果確認
    - 必要に応じて検索条件を変更して再検索
```

---

## 4. UI設計（カラム別入力フォーム - 1キーワード1Input方式）

### 4.1 概要

特許ワード検索では、**1キーワード1Input方式**を採用します。従来のカンマ区切り入力を廃止し、各カラムに対して複数のInputフィールドを動的に追加できるUIを提供します。

### 4.2 State管理

**TypeScript型定義**:

```typescript
// カラムごとのキーワードリストを管理
interface ColumnKeywords {
  material_text: string[];  // 構成要素のキーワードリスト
  example_name: string[];   // 実施例のキーワードリスト
  title: string[];          // タイトルのキーワードリスト
  claim_text: string[];     // 請求項のキーワードリスト
  usage_text: string[];     // 使用用途のキーワードリスト
}

// 初期State
const initialState: ColumnKeywords = {
  material_text: [""],
  example_name: [""],
  title: [""],
  claim_text: [""],
  usage_text: [""],
};

// マッチモード
type MatchMode = "AND" | "OR";
```

### 4.3 Reactコンポーネント設計

**コンポーネント構成**:

```typescript
// メインコンポーネント
function PatentWordSearchForm() {
  const [columnKeywords, setColumnKeywords] = useState<ColumnKeywords>(initialState);
  const [matchMode, setMatchMode] = useState<MatchMode>("OR");

  // Input追加ハンドラー
  const handleAddInput = (column: keyof ColumnKeywords) => {
    setColumnKeywords(prev => ({
      ...prev,
      [column]: [...prev[column], ""]
    }));
  };

  // Input削除ハンドラー（2個目以降のみ削除可能）
  const handleRemoveInput = (column: keyof ColumnKeywords, index: number) => {
    if (index === 0) return; // 最初の1つは削除不可
    setColumnKeywords(prev => ({
      ...prev,
      [column]: prev[column].filter((_, i) => i !== index)
    }));
  };

  // Input変更ハンドラー
  const handleInputChange = (column: keyof ColumnKeywords, index: number, value: string) => {
    setColumnKeywords(prev => ({
      ...prev,
      [column]: prev[column].map((kw, i) => i === index ? value : kw)
    }));
  };

  // 送信時のデータ変換（ColumnKeywords → KeywordColumnMapping[]）
  const handleSubmit = () => {
    const mappings: KeywordColumnMapping[] = [];

    Object.entries(columnKeywords).forEach(([column, keywords]) => {
      keywords
        .filter(kw => kw.trim() !== "") // 空文字列を除外
        .forEach(keyword => {
          mappings.push({
            keyword: keyword.trim(),
            targetColumns: [column]
          });
        });
    });

    // バリデーション: 最低1つのキーワードが必要
    if (mappings.length === 0) {
      alert("最低1つのキーワードを入力してください");
      return;
    }

    // API送信
    sendSearchRequest(mappings, matchMode);
  };

  return (
    <form>
      {/* 各カラムの入力フィールド */}
      <ColumnInputGroup
        label="構成要素"
        column="material_text"
        keywords={columnKeywords.material_text}
        onAdd={handleAddInput}
        onRemove={handleRemoveInput}
        onChange={handleInputChange}
        placeholder="例: ポリマー"
      />
      {/* 他のカラムも同様 */}

      {/* マッチモード選択 */}
      <MatchModeSelector value={matchMode} onChange={setMatchMode} />

      {/* 検索ボタン */}
      <button onClick={handleSubmit}>検索実行</button>
    </form>
  );
}

// カラム入力グループコンポーネント
function ColumnInputGroup({
  label,
  column,
  keywords,
  onAdd,
  onRemove,
  onChange,
  placeholder
}: {
  label: string;
  column: keyof ColumnKeywords;
  keywords: string[];
  onAdd: (column: keyof ColumnKeywords) => void;
  onRemove: (column: keyof ColumnKeywords, index: number) => void;
  onChange: (column: keyof ColumnKeywords, index: number, value: string) => void;
  placeholder: string;
}) {
  return (
    <div>
      <label>{label}</label>
      {keywords.map((keyword, index) => (
        <div key={index}>
          <input
            type="text"
            value={keyword}
            onChange={(e) => onChange(column, index, e.target.value)}
            placeholder={placeholder}
          />
          {index > 0 && (
            <button onClick={() => onRemove(column, index)}>×</button>
          )}
        </div>
      ))}
      <button onClick={() => onAdd(column)}>+ 追加</button>
    </div>
  );
}
```

### 4.4 UI例

```
┌─────────────────────────────────────────────────┐
│ 特許ワード検索                                    │
├─────────────────────────────────────────────────┤
│ 構成要素:                                        │
│   [ポリマー             ] [×]  [+ 追加]         │
│   [樹脂                ] [×]                    │
│                                                  │
│ 実施例:                                          │
│   [                    ]       [+ 追加]         │
│                                                  │
│ タイトル:                                        │
│   [                    ]       [+ 追加]         │
│                                                  │
│ 請求項:                                          │
│   [アルコール           ] [×]  [+ 追加]         │
│                                                  │
│ 使用用途:                                        │
│   [耐熱性              ] [×]  [+ 追加]         │
│   [高温                ] [×]                    │
│                                                  │
│ マッチモード: ○ AND  ◉ OR                       │
│                                                  │
│ [検索実行]                                       │
└─────────────────────────────────────────────────┘
```

### 4.5 バリデーション

- **最低1つのキーワード入力**：送信時に全てのInputが空の場合はエラー
- **空文字列除外**：送信時に空のInputフィールドは`KeywordColumnMapping`から除外
- **検索実行中の制御**：検索ボタンを無効化、ローディングインジケーター表示

### 4.6 メリット

- ✅ キーワードが視覚的に分かりやすい（1つずつ独立して表示）
- ✅ カンマ区切りのパースエラーを防げる
- ✅ 各キーワードの削除・編集が容易
- ✅ UIが直感的で使いやすい
- ✅ 動的にInputを追加・削除できる柔軟性

---

*(以下、Section 5〜14は既存の内容を維持)*

[... 既存の内容 (2127行まで) ...]

---

### 15.8 ヒアリングAI廃止・直接入力方式への移行 (2025-10-23)

**背景**:

特許ワード検索機能では、従来ヒアリングAIがユーザーの自然言語メッセージからキーワードを抽出・確認する方式を採用していました。しかし、以下の問題点が指摘されていました:

- キーワード抽出・確認のヒアリング対話が手間
- AIの誤抽出により意図しないキーワードで検索される可能性
- 検索開始までに時間がかかる
- ユーザーが直接キーワードを指定したいという要望

**変更内容**:

#### 1. 要件定義書の更新

**ファイル**: `docs/requirements/patent/patent-word-search.md`

- **ワークフロー簡略化**: 12ステップ → 7ステップ
  - ヒアリング対話（ステップ4-8）を削除
  - UI直接入力 → 検索実行 → 結果表示
- **UI要件の詳細化**:
  - カラムごとのキーワード入力フィールド（構成要素、実施例、タイトル、請求項、使用用途）
  - マッチモード選択UI（AND/OR）
  - バリデーション要件（最低1つのキーワード入力）
- **データフロー簡略化**: ヒアリング対話を削除
- **AIエージェント記述の削除**: キーワード抽出・確認プロセスを削除

#### 2. 設計書の更新

**ファイル**: `docs/spec-driven-dev/patent/patent-word-search.md`

**主な変更箇所**:

- **Section 1 (概要)**: ヒアリング機能を削除、カラム別キーワード直接入力機能を追加
- **Section 3 (システムフロー)**: Phase 1, 2（ヒアリング関連）削除、Phase 3（検索実行）のみ
- **Section 4 (シーケンス図)**: ヒアリング部分を削除し、UI入力 → 検索実行の直接フローに変更
- **Section 5 (ユーザーストーリー図)**: ヒアリング関連ストーリーを削除
- **Section 6 (AI Agent設計)**: Hearing Agent、プロンプト戦略を削除
- **Section 7 (データモデル設計)**: `HEARING` ステータスを削除、デフォルトを `SEARCHING` に変更
- **Section 8 (API設計)**:
  - 統合API方式から直接入力フォーム方式に変更
  - `POST /api/patent-word-search/execute` を新規メインAPIとして定義
  - ヒアリング対話エンドポイント (`POST /patent-word-search/dialogue`) を削除
- **Section 10 (UI設計)**:
  - ヒアリング対話UIを削除
  - カラム別キーワード入力フォームUIの詳細設計を追加
  - バリデーション、マッチモード選択、検索ボタンの実装詳細
- **Section 11 (エラーハンドリング)**: AI Agent応答エラーを削除、入力バリデーションエラーを追加
- **Section 12 (実装タスク)**:
  - Phase 2: AI Agent Server実装を簡略化（ヒアリング関連タスク削除）
  - Phase 3: System Server実装を直接入力フォーム対応に変更（AgentDispatcher拡張削除）
  - Phase 4: Frontend実装を詳細化（カラム別入力フォーム実装追加）
- **Section 14 (まとめ)**: 設計ポイント、優先順位、成功基準を更新

#### 3. 新しいワークフロー

```
従来:
User入力 → AIキーワード抽出 → 確認 → 調整 → 承認 → 検索 (12ステップ)

新規:
UI入力 → バリデーション → 検索実行 → 結果表示 (7ステップ)
```

#### 4. 新しいUI設計

**カラム別入力フォーム**:

```
┌─────────────────────────────────────────────────┐
│ 特許ワード検索                                    │
├─────────────────────────────────────────────────┤
│ 構成要素:  [ポリマー, 樹脂          ]           │
│ 実施例:    [                        ]           │
│ タイトル:  [                        ]           │
│ 請求項:    [アルコール              ]           │
│ 使用用途:  [耐熱性, 高温            ]           │
│                                                  │
│ マッチモード: ○ AND  ◉ OR                       │
│                                                  │
│ [検索実行]                                       │
└─────────────────────────────────────────────────┘
```

#### 5. メリット

- ✅ ユーザーが意図したキーワードで確実に検索できる
- ✅ 検索までの時間が大幅短縮
- ✅ UIがシンプルで直感的
- ✅ AIによる誤抽出リスクが削減
- ✅ カラムごとのキーワード指定が明示的

#### 6. 影響範囲

**ドキュメント**:
- `docs/requirements/patent/patent-word-search.md` (全面更新)
- `docs/spec-driven-dev/patent/patent-word-search.md` (全面更新)

**Backend実装 (今後)**:
- AI Agent Server: ヒアリング処理削除、検索実行のみに簡略化
- System Server: 直接入力フォーム対応API実装、AgentDispatcher簡略化
- Database: `PatentSearchStatus` から `HEARING` 削除

**Frontend実装 (今後)**:
- カラム別入力フォームコンポーネント新規作成
- 入力バリデーション実装
- マッチモード選択UI実装
- 検索結果テーブル表示

#### 7. 移行戦略

今回の更新はドキュメントのみで、実装は今後のタスクとして残しました。

**実装の優先順位** (Section 14.2):
1. Phase 1: データベース設計・マイグレーション（最高優先度）
2. Phase 4: Frontend カラム別入力フォーム実装（最高優先度）
3. Phase 2: AI Agent Server 簡略化（高優先度）
4. Phase 3: System Server 直接入力フォーム対応（高優先度）
5. Phase 5-6: テスト・デプロイ（中優先度）

#### 8. 成功基準

- ✅ UI上でカラムごとにキーワードを直接入力できる
- ✅ マッチモード（AND/OR）を選択できる
- ✅ 最低1つのキーワード入力でバリデーションが通る
- ✅ BigQuery から適切に検索結果を取得できる
- ✅ 検索結果がテーブル形式で見やすく表示される
- ✅ エラーが適切にハンドリングされ、ユーザーに通知される
- ✅ 検索条件を変更して再検索できる
- ✅ ヒアリングAIなしで素早く検索を実行できる

**ドキュメント更新日**: 2025-10-23

---

### 15.9 1キーワード1Input方式への移行 (2025-10-23)

**背景**:

前回の更新（Section 15.8）で、ヒアリングAIを廃止し、UI上でカラムごとにキーワードを直接入力する方式に移行しました。しかし、「カンマ区切りで複数キーワード入力」という方式では、以下の問題点が残っていました:

- **パースエラー**: カンマ区切りのパース処理が複雑で、エラーの可能性
- **視認性**: 複数のキーワードが1つの入力欄に並ぶと見づらい
- **編集の手間**: 特定のキーワードを削除・編集する際に、カンマ位置を調整する必要がある
- **ユーザビリティ**: キーワードが増えると入力欄が長くなり、管理しづらい

そこで、さらに直感的でユーザーフレンドリーな**1キーワード1Input方式**への移行を決定しました。

**変更内容**:

#### 1. 要件定義書の更新

**ファイル**: `docs/requirements/patent/patent-word-search.md`

- **ワークフロー**（line 71-87）:
  - 「カンマ区切りで複数入力可能」を削除
  - 「1キーワード1Input」方式を追加
  - 「+」ボタンでInputフィールド追加、「×」ボタンで削除

- **カラム名マッピング廃止の理由明記**（line 36-43）:
  - UIでカラムを直接選択するため、日本語→英語の変換が不要
  - Frontend側で英語カラム名を直接指定してBackendに送信

- **UI要件 - 入力フィールド**（line 102-134）:
  - 各カラムに対して初期状態で1つのInputフィールドを表示
  - 「+」ボタンで新しいInputフィールドを動的に追加
  - 「×」ボタンで2個目以降のInputフィールドを削除
  - プレースホルダーを単一キーワード用に更新（「例: ポリマー」← カンマなし）

- **UX要件**（line 150-160）:
  - Input動的追加/削除機能の詳細説明
  - 空のInputフィールドは検索パラメータから除外

- **検索結果表示**（line 162-177）:
  - 検索条件の表示を詳細化
  - 例: 「構成要素: ポリマー, 樹脂 | 請求項: アルコール | マッチモード: OR」

#### 2. 設計書の更新

**ファイル**: `docs/spec-driven-dev/patent/patent-word-search.md`

- **Section 1.2: 主な機能**（line 10-18）:
  - 「1キーワード1Input方式」を追加
  - 「Input動的追加/削除」機能を追加

- **Section 3.2: 詳細シーケンス**（line 90-138）:
  - UIフロー記述を更新
  - カンマ区切りの例を削除し、「Input 1: ポリマー」「Input 2: 樹脂 (+ボタンで追加)」形式に変更

- **Section 4: UI設計（新規追加）**（line 142-340）:
  - **4.1 概要**: 1キーワード1Input方式の採用理由
  - **4.2 State管理**: `ColumnKeywords`型定義、各カラムのキーワードリスト管理
  - **4.3 Reactコンポーネント設計**:
    - メインコンポーネント（`PatentWordSearchForm`）
    - カラム入力グループコンポーネント（`ColumnInputGroup`）
    - Input追加/削除/変更ハンドラー
    - データ変換ロジック（`ColumnKeywords` → `KeywordColumnMapping[]`）
  - **4.4 UI例**: 実際のUIイメージ図
  - **4.5 バリデーション**: 最低1つのキーワード入力チェック、空文字列除外
  - **4.6 メリット**: 視認性、パースエラー防止、編集容易性、直感性、柔軟性

#### 3. 新しいUI設計（1キーワード1Input方式）

**Before（カンマ区切り）**:

```
構成要素:  [ポリマー, 樹脂          ]
```

**After（1キーワード1Input）**:

```
構成要素:
  [ポリマー             ] [×]  [+ 追加]
  [樹脂                ] [×]
```

#### 4. State管理設計

```typescript
interface ColumnKeywords {
  material_text: string[];  // 構成要素のキーワードリスト
  example_name: string[];   // 実施例のキーワードリスト
  title: string[];          // タイトルのキーワードリスト
  claim_text: string[];     // 請求項のキーワードリスト
  usage_text: string[];     // 使用用途のキーワードリスト
}

// 各カラムに対してキーワード配列を管理
// 送信時に ColumnKeywords → KeywordColumnMapping[] に変換
```

#### 5. メリット

- ✅ **視覚的に分かりやすい**: キーワードが1つずつ独立して表示される
- ✅ **パースエラーを防げる**: カンマ区切りのパース処理が不要
- ✅ **編集が容易**: 特定のキーワードを削除・編集する際に「×」ボタンで簡単に削除
- ✅ **直感的なUI**: ユーザーがキーワードを追加・削除する操作が明確
- ✅ **柔軟性**: Inputフィールドを動的に追加・削除できる

#### 6. 影響範囲

**ドキュメント（今回更新）**:
- `docs/requirements/patent/patent-word-search.md` (ワークフロー、UI要件、UX要件を更新)
- `docs/spec-driven-dev/patent/patent-word-search.md` (Section 1, 3を更新、Section 4を新規追加)

**Backend実装（変更不要）**:
- ✅ `KeywordColumnMapping`構造は既に定義・実装済み
- ✅ `search_keywords_with_column_mapping()`関数は変更不要
- ✅ バリデーションスキーマ（`message.ts`）は変更不要
- ✅ データモデル（`PatentWordSearchTask.ts`）は変更不要

**Frontend実装（今後のタスク）**:
- カラム別入力フォームコンポーネント実装
- State管理（`ColumnKeywords`）実装
- Input動的追加/削除機能実装
- データ変換ロジック（`ColumnKeywords` → `KeywordColumnMapping[]`）実装
- バリデーション実装（最低1つのキーワード入力チェック）

#### 7. 実装タスク

**Phase 4: Frontend実装（追加タスク）**:
1. ✅ カラム別入力フォームコンポーネント作成（`PatentWordSearchForm`）
2. ✅ カラム入力グループコンポーネント作成（`ColumnInputGroup`）
3. ✅ State管理実装（`useState<ColumnKeywords>`）
4. ✅ Input追加ハンドラー実装（`handleAddInput`）
5. ✅ Input削除ハンドラー実装（`handleRemoveInput`、最初の1つは削除不可）
6. ✅ Input変更ハンドラー実装（`handleInputChange`）
7. ✅ データ変換ロジック実装（`ColumnKeywords` → `KeywordColumnMapping[]`）
8. ✅ バリデーション実装（空文字列除外、最低1つのキーワードチェック）
9. ✅ UI/UXデザイン実装（「+」ボタン、「×」ボタンのスタイリング）

#### 8. 成功基準

- ✅ 各カラムに対して初期状態で1つのInputフィールドが表示される
- ✅ 「+」ボタンでInputフィールドを動的に追加できる
- ✅ 「×」ボタンで2個目以降のInputフィールドを削除できる（最初の1つは削除不可）
- ✅ 各Inputフィールドに個別にキーワードを入力できる
- ✅ 送信時に空のInputフィールドが除外される
- ✅ 最低1つのキーワード入力でバリデーションが通る
- ✅ データが正しく`KeywordColumnMapping[]`形式に変換される
- ✅ BigQuery から適切に検索結果を取得できる
- ✅ UIが直感的で、カンマ区切りよりも使いやすい

**ドキュメント更新日**: 2025-10-23

---

## 9. PostgreSQL対応（データソース切り替え）

### 9.1 概要

特許ワード検索AIエージェントは、**BigQuery** と **PostgreSQL（ローカルDB）** の両方のデータソースに対応しています。環境変数で簡単に切り替えることができます。

### 9.2 データソース切り替え設定

#### 環境変数

`.env`ファイルに以下の環境変数を設定します：

```bash
# データソース切り替え: "bigquery" または "db"
PATENT_WORD_SEARCH_DATA_SOURCE=bigquery

# PostgreSQL接続情報（データソースが "db" の場合のみ使用）
DB_HOST=localhost
DB_PORT=8755
DB_NAME=patent-word-search-db
DB_USER=postgres
DB_PASSWORD=your_postgres_password_here
DB_TABLE=patent_data
```

#### データソースの選択

- `PATENT_WORD_SEARCH_DATA_SOURCE=bigquery`: BigQueryを使用（デフォルト）
- `PATENT_WORD_SEARCH_DATA_SOURCE=db`: PostgreSQLを使用

### 9.3 PostgreSQL テーブル構成

PostgreSQL版では、BigQueryと同じカラム構成を前提としています：

**テーブル名**: `patent_data`（環境変数`DB_TABLE`で変更可能）

**カラム構成**:

- `material_text` (TEXT): 構成要素
- `example_name` (TEXT): 実施例
- `title` (TEXT): タイトル
- `claim_text` (TEXT): 請求項
- `usage_text` (TEXT): 使用用途
- `claim_date` (VARCHAR): 出願年（YYYY/MM/DD形式）
- `stage` (VARCHAR): 特許ステータス
- その他の特許情報カラム

### 9.4 実装詳細

#### スクリプトファイル

1. **BigQuery検索**: `ai-agent-server/scripts/big_query_search.py`
   - `search_keywords_with_column_mapping()`: キーワード・カラムマッピング検索
   - フィルタリング機能（出願年、特許ステータス）対応

2. **PostgreSQL検索**: `ai-agent-server/scripts/db_query_search.py`
   - `search_keywords_with_column_mapping_from_db()`: PostgreSQL版キーワード・カラムマッピング検索
   - BigQueryと同等のフィルタリング機能を実装
   - psycopg2を使用してPostgreSQLに接続

#### サービス層

`ai-agent-server/services/patent_word_search_service.py`:

- `execute_direct_search()`: データソースに応じて検索関数を自動選択
- `execute_search_in_background()`: バックグラウンド検索もデータソース対応

**データソース切り替えロジック**:

```python
if PATENT_WORD_SEARCH_DATA_SOURCE == "db":
    # PostgreSQL検索実行
    results = await asyncio.to_thread(
        search_keywords_with_column_mapping_from_db,
        keyword_column_mappings=keyword_column_mappings,
        keyword_match_mode=keyword_match_mode,
        claim_date_from=claim_date_from,
        claim_date_to=claim_date_to,
        stage=stage,
    )
else:
    # BigQuery検索実行（デフォルト）
    results = await asyncio.to_thread(
        search_keywords_with_column_mapping,
        project_id=PROJECT_ID,
        dataset_id=DATASET,
        table_id=TABLE,
        keyword_column_mappings=keyword_column_mappings,
        keyword_match_mode=keyword_match_mode,
        claim_date_from=claim_date_from,
        claim_date_to=claim_date_to,
        stage=stage,
    )
```

### 9.5 主な違い

#### BigQuery版

- Google Cloud BigQueryを使用
- `SAFE.PARSE_DATE()`、`PARSE_DATE()`関数を使用して日付フォーマットを変換
- GCPプロジェクトID、データセット、テーブルIDを指定

#### PostgreSQL版

- ローカルPostgreSQLデータベースを使用
- `TO_DATE()`関数を使用して日付フォーマットを変換
- psycopg2ライブラリでデータベース接続
- 接続情報は環境変数から読み込み

### 9.6 機能対応表

| 機能 | BigQuery | PostgreSQL |
|------|----------|------------|
| キーワード検索 | ✅ | ✅ |
| カラム別キーワード指定 | ✅ | ✅ |
| AND/OR検索モード | ✅ | ✅ |
| 出願年フィルタリング | ✅ | ✅ |
| 特許ステータスフィルタリング | ✅ | ✅ |
| 正規表現検索 | ✅ | ✅ |
| 進捗通知（SSE） | ✅ | ✅ |

### 9.7 使用例

#### 開発環境（PostgreSQL）

```bash
# .envファイル
PATENT_WORD_SEARCH_DATA_SOURCE=db
DB_HOST=localhost
DB_PORT=8755
DB_NAME=patent-word-search-db
DB_USER=postgres
DB_PASSWORD=your_password
DB_TABLE=patent_data
```

#### 本番環境（BigQuery）

```bash
# .envファイル
PATENT_WORD_SEARCH_DATA_SOURCE=bigquery
BIGQUERY_PROJECT_ID=main-design-387806
BIGQUERY_DATASET=usage_analysis
BIGQUERY_TABLE=bi_data_ver3
GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
```

### 9.8 注意事項

1. **データ整合性**: PostgreSQL版を使用する場合は、BigQueryと同じスキーマ・データが投入されている必要があります
2. **パフォーマンス**: 大規模データセットの場合、BigQueryの方が高速な可能性があります
3. **インデックス**: PostgreSQL版では、検索パフォーマンス向上のため、全文検索インデックスの作成を推奨します
4. **環境変数の設定**: データソース切り替え時は、対応する環境変数を正しく設定してください

---

**ドキュメント更新日**: 2025-11-10（PostgreSQL対応追加）
