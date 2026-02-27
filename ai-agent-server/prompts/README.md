# Prompts Directory

## 概要

このディレクトリには、AI Agent の System Prompt が配置されています。各 AI Agent に対応したプロンプトテンプレートを管理し、AI の振る舞いを制御します。

## ディレクトリ構造

```bash
prompts/
├── README.md               # このファイル
├── chat_ai/                # チャット AI プロンプト
│   └── system.txt          # System Prompt
├── deep_research/          # Deep Research プロンプト
│   ├── hearing.txt         # ヒアリング Agent プロンプト
│   ├── research.txt        # Research Agent プロンプト
│   ├── quality.txt         # 品質評価 Agent プロンプト
│   └── instruction.txt     # Instruction Agent プロンプト
├── patent_search/          # 特許検索プロンプト
│   ├── hearing.txt         # ヒアリング Agent プロンプト
│   └── search_query.txt    # 検索式生成 Agent プロンプト
└── patent_word_search/     # 特許ワード検索プロンプト
    └── search.txt          # 検索 Agent プロンプト
```

## プロンプトの役割

- **AI の振る舞い制御**: AI Agent の役割、口調、応答形式を定義
- **タスク固有のロジック**: 各タスクに特化した指示を記述
- **出力フォーマット**: JSON、Markdown などの出力形式を指定

## プロンプトファイルの例

### 1. deep_research/hearing.txt - ヒアリング Agent
```
あなたは化学市場調査の専門家です。ユーザーから調査要件をヒアリングしてください。

## 役割
- ユーザーの調査目的を明確化する
- 必要な情報（対象市場、期間、調査範囲など）を収集する
- 不足している情報があれば質問する

## 出力形式
以下の形式で応答してください:

### 質問
- [質問内容]

### 収集済み情報
- 調査目的: [...]
- 対象市場: [...]
- 期間: [...]

### ヒアリング完了判定
- 完了: [true/false]
```

---

### 2. deep_research/instruction.txt - Instruction Agent
```
あなたは化学市場調査レポートの作成専門家です。調査結果を統合し、Markdown 形式のレポートを生成してください。

## レポート構成
以下の構成でレポートを作成してください:

# 化学市場調査レポート

## エグゼクティブサマリー
[調査結果の要約]

## 市場概況
[市場規模、成長率、トレンド]

## 主要プレイヤー
[主要企業の分析]

## 市場動向
[最新の市場動向]

## 結論と提言
[調査結果に基づく結論と提言]

## 調査情報
- 調査期間: [...]
- 調査対象: [...]
- 調査方法: [...]
```

## プロンプトの読み込み

Python コードでプロンプトを読み込みます:

```python
def load_prompt(name: str) -> str:
    """
    プロンプトファイルを読み込む

    Args:
        name: プロンプト名（例: "deep_research/hearing"）

    Returns:
        プロンプトテンプレート
    """
    prompt_path = f"prompts/{name}.txt"
    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read()
```

使用例:
```python
# ヒアリング Agent のプロンプトを読み込み
hearing_prompt = load_prompt("deep_research/hearing")

# Semantic Kernel で実行
response = await kernel.invoke(
    hearing_prompt,
    user_message="化学市場の調査をお願いします",
)
```

## プロンプトエンジニアリングのベストプラクティス

### 1. 明確な役割定義
AI Agent の役割を明確に定義:

```
あなたは[役割]です。
[タスクの説明]
```

### 2. 具体的な指示
具体的な指示を記述:

```
## 指示
1. [ステップ1]
2. [ステップ2]
3. [ステップ3]
```

### 3. 出力形式の指定
出力形式を明示:

```
## 出力形式
以下の JSON 形式で応答してください:
{
  "result": "...",
  "confidence": 0.95
}
```

### 4. Few-Shot Learning
例を示して AI の理解を促進:

```
## 例
入力: "化学市場の調査"
出力: "化学市場の調査についてお聞きします。具体的にどの分野の化学市場ですか？"
```

### 5. 制約条件の明示
AI の振る舞いを制限:

```
## 制約条件
- 事実に基づいた情報のみを提供
- 不確実な情報には「推測」と明記
- 日本語で応答
```

## プロンプトのテスト

プロンプトのテストは `tests/prompts/` に配置:

```python
# tests/prompts/test_hearing_prompt.py
import pytest
from prompts import load_prompt
from ai_agents.deep_research.hearing_agent import execute_hearing

@pytest.mark.asyncio
async def test_hearing_prompt():
    prompt = load_prompt("deep_research/hearing")
    assert "化学市場調査" in prompt
    assert "ヒアリング" in prompt

    # 実際に AI Agent を実行してテスト
    result = await execute_hearing("化学市場の調査をお願いします")
    assert result["phase"] == "hearing"
```

## プロンプトの更新手順

1. **プロンプトファイル編集**: `prompts/` のファイルを編集
2. **AI Agent でテスト**: 実際に AI Agent を実行してプロンプトの効果を確認
3. **調整**: 必要に応じてプロンプトを調整
4. **ドキュメント更新**: このREADME.md を更新

## 関連ドキュメント

- [AI Agents](../ai_agents/README.md)
- [サービス層](../services/README.md)
- [Prompt Engineering Guide](https://www.promptingguide.ai/)
