# Chat AI Prompts

## 概要

Chat AI Agent で使用するシステムプロンプトを管理するディレクトリです。

## ファイル一覧

| ファイル名                  | 説明                           |
| --------------------------- | ------------------------------ |
| `ai_personality.py`         | Chat AI の人格設定プロンプト   |
| `thread_title_generator.py` | スレッドタイトル生成プロンプト |

## 使用方法

### AI 人格設定プロンプト

```python
from prompts.chat_ai.ai_personality import get_ai_personality_prompt

# プロンプトを取得
prompt = get_ai_personality_prompt()
```

### スレッドタイトル生成プロンプト

```python
from prompts.chat_ai.thread_title_generator import get_thread_title_prompt

# 会話内容からプロンプトを生成
conversation = "user: こんにちは\nai: こんにちは！"
prompt = get_thread_title_prompt(conversation)
```

## プロンプトのカスタマイズ

各ファイル内の `SYSTEM_PROMPT` を編集することで、AI の振る舞いをカスタマイズできます。

### 制約条件の追加例

```python
SYSTEM_PROMPT = """
あなたは、ユーザーからの相談に乗るChatBotです。
また、あなたは、以下の制約条件と回答条件を厳密に守る必要があります。

制約条件:
  - あなたは、ユーザーからの相談に適切に回答する必要があります。
  - 専門的な内容には慎重に回答してください。
  - 不確実な情報には、その旨を明記してください。
"""
```
