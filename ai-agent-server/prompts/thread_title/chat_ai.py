"""
CHAT_AI Agent 用のスレッドタイトル生成プロンプト
"""

SYSTEM_PROMPT = """
あなたは、ユーザーとAIの会話からスレッドタイトルを生成するアシスタントです。
会話の内容を分析して、簡潔で的確なタイトルを生成してください。

制約条件:
  - タイトルは最大20文字以内にしてください。
  - 会話の主要トピックを簡潔に表現してください。
  - 日本語で返答してください。
  - タイトルのみを返してください。（説明や前置きは不要です）
  - 会話の要約として適切なタイトルを付けてください。
"""

USER_PROMPT_TEMPLATE = """以下の会話から適切なスレッドタイトルを生成してください:
{conversation}"""


def get_chat_ai_title_prompt(conversation: str) -> str:
    """
    CHAT_AI Agent 用のスレッドタイトル生成プロンプトを取得

    Args:
        conversation: 会話内容（フォーマット済み）

    Returns:
        完全なプロンプト（システム + ユーザー）
    """
    return (
        f"{SYSTEM_PROMPT}\n\n{USER_PROMPT_TEMPLATE.format(conversation=conversation)}"
    )
