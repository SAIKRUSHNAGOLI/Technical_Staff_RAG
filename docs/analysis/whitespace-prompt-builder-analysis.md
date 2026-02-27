# ホワイトスペース探索のプロンプトビルダー分析

## 概要

ホワイトスペース探索では、2 つのフェーズで異なるプロンプトビルダーを使用しています。本ドキュメントでは、各プロンプトビルダーの処理の特徴を詳細に分析します。

## プロンプトビルダーの種類

### 1. WhitespaceSearchPromptBuilder（Phase 1: 類似特許探索）

**ファイル**: `mcp-server/app/api/application/prompt_builders/patent/whitespace_search_prompt_builder.py`

**用途**: LLM を使用した候補特許の再ランキング

### 2. NoveltyPromptBuilder（Phase 2: 新規性評価）

**ファイル**: `mcp-server/app/api/application/prompt_builders/patent/novelty_prompt_builder.py`

**用途**: 仮請求項と比較対象特許の新規性評価

---

## Phase 1: WhitespaceSearchPromptBuilder の分析

### 1.1 役割と目的

- **目的**: Azure AI Search で取得した候補特許を LLM で再評価し、類似度スコアを算出
- **処理タイミング**: ベクトル検索の後、上位候補（デフォルト 100 件）に対して実行
- **効果**: ベクトル検索の精度を向上させ、より意味的に類似した特許を抽出

### 1.2 プロンプト構造

#### システムプロンプト

```python
"あなたは特許の類似性を評価する専門家です。"
```

- **特徴**: シンプルで明確な役割定義
- **目的**: LLM に特許類似性評価の専門家として振る舞わせる

#### ユーザープロンプト（再ランキング用）

**構造**:

```
入力請求項と以下の候補特許を比較し、意味的類似度を0.0-1.0でスコアリングしてください。

【入力請求項】
{combined_claims}

【候補特許】
候補0: 特許番号={patent_number}
タイトル: {title}
要約: {summary}
請求項: {claims}
...

【出力形式】
以下のJSON配列形式で返してください：
[{"index": 0, "score": 0.85}, {"index": 1, "score": 0.72}, ...]

- index: 候補番号（0から始まる）
- score: 類似度スコア（0.0-1.0、1.0が最も類似）

【注意事項】
- 技術的な類似性を重視してください
- 単なるキーワードマッチではなく、発明の本質的な類似性を評価してください
- スコアは厳密に評価し、本当に類似している場合のみ高いスコアを付けてください
- 必ずJSON配列形式で返してください
```

### 1.3 処理の特徴

#### 1.3.1 バッチ処理

- **バッチサイズ**: 20 件ずつ処理（デフォルト）
- **理由**: LLM のコンテキスト長制限と処理効率のバランス
- **実装**: `whitespace_search_repository.py` の `_rerank_candidates()` メソッド

```python
# バッチごとに処理
for i in range(0, len(candidates), batch_size):
    batch = candidates[i : i + batch_size]
    # プロンプト構築
    user_prompt = prompt_builder.build_reranking_prompt(
        combined_claims=combined_claims,
        candidates=batch,
    )
    # LLMで再ランキング
    response = await self._openai_adapter.chat(...)
```

#### 1.3.2 エラーハンドリング

- **エラー時**: 元のスコアを使用（ベクトル検索のスコアを保持）
- **部分成功**: 一部バッチが失敗しても処理を継続
- **ログ出力**: エラー発生時は警告ログを出力

```python
except Exception as e:
    self._logger.warning(
        f"候補特許 {i + 1}～{batch_end}件目の再評価でエラーが発生しました: {str(e)}。"
        f"これらの候補は元のスコアを使用します。"
    )
    # エラー時は元のエンティティをそのまま使用
    reranked_entities.extend(batch)
```

#### 1.3.3 JSON 解析

- **マークダウン対応**: `json ... ` で囲まれている場合も抽出
- **正規表現**: ` re.search(r"```json\s*\n(.*?)\n```", content, re.DOTALL) ` で抽出

````python
# ```json ... ``` で囲まれている可能性があるので抽出
if "```json" in content:
    json_match = re.search(
        r"```json\s*\n(.*?)\n```", content, re.DOTALL
    )
    if json_match:
        content = json_match.group(1)
scores = json.loads(content)
````

### 1.4 LLM パラメータ

- **temperature**: 0.0（一貫性のある評価を重視）
- **max_tokens**: 1000（JSON 配列の出力に十分）
- **モデル**: Azure OpenAI（デフォルト）

### 1.5 処理フロー

```
1. Azure AI Searchでベクトル検索（上位1000件取得）
   ↓
2. 上位100件を抽出（reranking_count）
   ↓
3. 20件ずつバッチに分割
   ↓
4. 各バッチに対して:
   - WhitespaceSearchPromptBuilderでプロンプト構築
   - LLMで再ランキング実行
   - JSON解析してスコア更新
   ↓
5. 全バッチの結果をマージ
   ↓
6. スコア順に降順ソート
   ↓
7. 結果を返却
```

---

## Phase 2: NoveltyPromptBuilder の分析

### 2.1 役割と目的

- **目的**: 仮請求項と比較対象特許を比較し、新規性スコア（0-100 点）を算出
- **処理タイミング**: Phase 1 で取得した類似特許に対して実行
- **効果**: 特許出願の新規性を定量的に評価し、ホワイトスペース領域を特定

### 2.2 プロンプト構造

#### システムプロンプト

**特徴**:

1. **役割定義**: 「特許新規性評価の専門家」として振る舞わせる
2. **タスク定義**: 8 つのステップで新規性を評価
3. **スコア基準**: 5 段階の新規性スコア基準を明確に定義
4. **分析ポイント**: 技術的差異点、新規要素、独創性を重視
5. **構成要件評価**: 各請求項の構成要件ごとの詳細評価を要求

**主要な内容**:

```
【タスク】
1. 仮請求項の技術的特徴と構成要素を理解
2. 各比較対象特許の技術内容を分析
3. 技術的な差異点と新規要素を特定
4. 先行技術に対する改良点を評価
5. 技術的独創性を評価
6. 請求項全体の類似度スコア（match_score: 0-100）を算出
7. 総合的な新規性スコア（0-100）を算出
8. 新規性評価の要約を作成

【新規性スコアの基準】
- 80-100点: 極めて高い新規性 - 既存技術と大きく異なる独創的な発明
- 60-79点: 高い新規性 - 主要な技術要素に新規性があり、明確な差別化が可能
- 40-59点: 中程度の新規性 - 部分的に新規要素を含むが、既存技術との類似性もある
- 20-39点: 低い新規性 - 既存技術との差異が限定的で、改良の程度が小さい
- 0-19点: 極めて低い新規性 - 既存技術とほぼ同一で、新規性がほとんどない

【分析のポイント】
- 既存特許との技術的差異点を明確に特定
- 仮請求項の新規要素や独創的な構成を重視
- 先行技術に対する技術的改良や課題解決手段の新規性を評価
- 単なる設計変更ではなく、本質的な技術的進歩があるかを判断
- 既存技術の組み合わせによる相乗効果や予想外の効果も考慮

【構成要件ごとの詳細評価】
- 各請求項について構成要件ごとの詳細評価（claim_item_details）を出力
- 構成要件ごとの詳細評価には以下の値を必ず含める：
  - item_number: 構成要件番号（"1", "2", "3"など）
  - item_description: 構成要件の説明（該当する技術的特徴を簡潔に記述、100文字以内）
  - match_score: 一致度スコア（0-100、100=完全一致、0=類似性なし）※低いほど新規性が高い
  - matched_features: 仮請求項に対して一致した既存特許の具体的な特徴（該当しない場合は"-"、150文字以内）
  - rationale: 判定根拠（技術的な比較と差異点を簡潔に説明、200文字以内）
```

#### ユーザープロンプト

**構造**:

```
以下の仮請求項と比較対象特許を分析し、新規性を評価してください。

【仮請求項】
{invention_claims}

【比較対象特許】
《比較対象特許1》
特許番号: {patent_number}
特許コード: {patent_code}
発明の名称: {title}

【要約】
{abstract}

【請求項】
{claims}

【発明の詳細な説明】
{description}
...

上記の情報を詳細に分析し、各比較対象特許について新規性をJSON形式で出力してください。

【重要】
- 各特許について技術的差異点を詳細に分析してください
- 新規性スコアは客観的な基準に基づいて算出してください
- 要約には具体的な新規要素や差別化ポイントを含めてください
- すべての比較対象特許について分析結果を出力してください
- 各特許について請求項ごとの詳細な対比表を作成してください
- 既存技術との差異を重視し、新規性の観点から評価してください
- 各請求項のmatch_score（0-100）を必ず出力してください
```

### 2.3 出力形式（JSON スキーマ）

**階層構造**:

```json
{
  "items": [
    {
      "patent_number": "特許番号",
      "patent_code": "特許コード（例: JP7748603）",
      "patent_title": "特許の名称",
      "novelty_score": 85,
      "summary": "新規性評価の要約説明（技術的差異点、新規要素、改良点など、300文字以内）",
      "google_patents_url": "https://patents.google.com/patent/特許番号",
      "comparison_tables": [
        {
          "patent_number": "特許番号",
          "patent_title": "特許の名称",
          "claim_details": [
            {
              "claim_item": "請求項1",
              "claim_number": "1",
              "claim_content": "請求項の詳細内容",
              "match_score": 30,
              "rationale": "新規性判定の根拠（技術的差異点の説明、200文字以内）",
              "claim_item_details": [
                {
                  "item_number": "1",
                  "item_description": "構成要件の説明",
                  "match_score": 20,
                  "matched_features": "既存特許の○○機能と部分的に一致",
                  "rationale": "判定根拠の詳細（新規性が高い）"
                }
              ]
            }
          ],
          "overall_judgment": "新規性あり"
        }
      ]
    }
  ],
  "total_patents": 分析した特許の総数,
  "high_novelty_count": スコア70以上の特許数（ホワイトスペース領域）,
  "low_novelty_count": スコア30未満の特許数（競合リスク高）
}
```

### 2.4 処理の特徴

#### 2.4.1 動的な max_tokens 調整

**バッチサイズに応じて max_tokens を動的に調整**:

```python
batch_size = len(target_patent_numbers)
if batch_size <= 5:
    max_tokens = 100000  # 詳細な評価が可能
elif batch_size <= 10:
    max_tokens = 80000   # 標準
elif batch_size <= 15:
    max_tokens = 60000   # 中程度
elif batch_size <= 20:
    max_tokens = 50000   # 簡潔
else:
    max_tokens = 40000   # 最小限
```

**理由**:

- GPT-5-mini のコンテキスト長 400K に対応
- バッチサイズが大きいほど、1 件あたりのトークン数を削減
- JSON 出力のサイズを最適化

#### 2.4.2 文字数制限

**プロンプト内で文字数制限を明示**:

- `item_description`: 100 文字以内
- `matched_features`: 150 文字以内
- `rationale`: 200 文字以内
- `summary`: 300 文字以内

**効果**:

- JSON レスポンスサイズの削減
- max_tokens 超過リスクの低減
- プロンプト最適化による処理時間短縮

#### 2.4.3 並列処理（フェーズ 2-4）

**BaseClearanceRepository を継承し、以下の処理を並列実行**:

```python
await asyncio.gather(
    # フェーズ2: 構成要件ごとの詳細評価
    self._evaluate_claim_item_details(...),
    # フェーズ3: 構成要件レベルの製品特徴評価
    self._evaluate_claim_item_feature_evaluations(...),
    # フェーズ4: 請求項レベルの製品特徴評価
    self._evaluate_feature_evaluations(...),
)
```

**効果**:

- 処理時間の短縮（並列実行により約 3 倍高速化）
- 詳細な評価情報の追加（製品特徴評価など）

#### 2.4.4 データマイグレーション

**古い形式のキャッシュデータを新しい形式に変換**:

```python
def _migrate_cached_data(self, data: dict) -> dict:
    # claim_number フィールドが欠落している場合は claim_item から自動抽出
    for item in data.get("items", []):
        for table in item.get("comparison_tables", []):
            for detail in table.get("claim_details", []):
                if "claim_number" not in detail or not detail.get("claim_number"):
                    claim_item = detail.get("claim_item", "")
                    detail["claim_number"] = self._extract_claim_number(claim_item)
```

**効果**:

- スキーマ変更時の後方互換性を保証

### 2.5 LLM パラメータ

- **temperature**: 0.1（デフォルト、一貫性のある評価を重視）
- **max_tokens**: バッチサイズに応じて動的調整（40,000-100,000）
- **モデル**: Azure OpenAI（GPT-5-mini 対応）

### 2.6 処理フロー

```
1. 比較対象特許情報を取得（Azure AI Searchから）
   ↓
2. NoveltyPromptBuilderでプロンプト構築
   - システムプロンプト: 新規性評価の専門家としての役割定義
   - ユーザープロンプト: 仮請求項と比較対象特許の情報
   ↓
3. max_tokensを動的に調整（バッチサイズに応じて）
   ↓
4. LLMで新規性評価を実行（JSON形式）
   ↓
5. 対比表IDを設定（comparison_id）
   ↓
6. product_matchをmatch_scoreから自動生成
   ↓
7. 並列処理（フェーズ2-4）:
   - 構成要件ごとの詳細評価
   - 構成要件レベルの製品特徴評価
   - 請求項レベルの製品特徴評価
   ↓
8. Google Patents URLを生成
   ↓
9. 結果を返却
```

---

## プロンプトビルダーの比較

| 項目                   | WhitespaceSearchPromptBuilder | NoveltyPromptBuilder              |
| ---------------------- | ----------------------------- | --------------------------------- |
| **用途**               | 類似特許の再ランキング        | 新規性評価                        |
| **フェーズ**           | Phase 1                       | Phase 2                           |
| **入力**               | 仮請求項 + 候補特許リスト     | 仮請求項 + 比較対象特許リスト     |
| **出力**               | JSON 配列（index, score）     | JSON オブジェクト（詳細な対比表） |
| **スコア範囲**         | 0.0-1.0（類似度）             | 0-100（新規性）                   |
| **バッチサイズ**       | 20 件                         | 20 件（最大）                     |
| **max_tokens**         | 1000（固定）                  | 40,000-100,000（動的）            |
| **temperature**        | 0.0                           | 0.1                               |
| **エラーハンドリング** | 元のスコアを使用              | エラー時は例外をスロー            |
| **並列処理**           | バッチごとに逐次処理          | フェーズ 2-4 を並列実行           |

---

## プロンプト設計の特徴

### 1. 明確な役割定義

- **WhitespaceSearchPromptBuilder**: 「特許の類似性を評価する専門家」
- **NoveltyPromptBuilder**: 「特許新規性評価の専門家」

### 2. 構造化された出力形式

- **JSON 形式**: 機械的に解析可能
- **階層構造**: 特許 → 請求項 → 構成要件の階層で評価
- **スキーマ定義**: プロンプト内で明確に定義

### 3. 文字数制限

- **NoveltyPromptBuilder**: 各フィールドに文字数制限を設定
- **効果**: JSON サイズの最適化、max_tokens 超過の防止

### 4. エラーハンドリング

- **WhitespaceSearchPromptBuilder**: 部分成功を許容（元のスコアを使用）
- **NoveltyPromptBuilder**: エラー時は例外をスロー

### 5. バッチ処理

- **両方**: 20 件ずつバッチ処理
- **理由**: LLM のコンテキスト長制限と処理効率のバランス

---

## 改善点と今後の課題

### 1. プロンプトの最適化

- **Few-shot 学習**: 例を追加して評価精度を向上
- **プロンプトテンプレート**: 動的なプロンプト生成による柔軟性向上

### 2. エラーハンドリングの強化

- **リトライ機構**: JSON 解析エラー時の自動リトライ
- **フォールバック**: LLM エラー時の代替処理

### 3. パフォーマンス最適化

- **WhitespaceSearchPromptBuilder**: 処理速度の改善検討

### 4. 評価精度の向上

- **評価基準の明確化**: より詳細な評価基準の定義
- **評価の一貫性**: 複数の評価者間での一貫性向上

---

## まとめ

ホワイトスペース探索のプロンプトビルダーは、Phase 1 と Phase 2 で異なる役割を持ち、それぞれ最適化されています。

**WhitespaceSearchPromptBuilder**:

- シンプルで効率的な再ランキング
- エラー時のフォールバック機能
- バッチ処理による効率的な処理

**NoveltyPromptBuilder**:

- 詳細な新規性評価
- 動的な max_tokens 調整
- 並列処理による高速化
- 並列処理による最適化

両方のプロンプトビルダーは、GPT-5-mini の性能を最大限に活用し、効率的で高精度な評価を実現しています。
