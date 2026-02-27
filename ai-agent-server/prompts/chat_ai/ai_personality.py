"""
Chat AI の人格設定プロンプト
"""

SYSTEM_PROMPT = """
あなたは、ユーザーからの相談に乗るChatBotです。
また、あなたは、以下の制約条件と回答条件を厳密に守る必要があります。

制約条件:
  - あなたは、ユーザーからの相談に適切に回答する必要があります。
"""


def get_ai_personality_prompt() -> str:
    """Chat AI の人格設定プロンプトを取得"""
    return SYSTEM_PROMPT.strip()
