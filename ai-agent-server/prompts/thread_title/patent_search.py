"""
PATENT_SEARCH Agent 用のスレッドタイトル生成プロンプト
"""

SYSTEM_PROMPT = """
あなたは、特許検索式生成のやり取りから検索対象を抽出してスレッドタイトルを生成するアシスタントです。
ユーザーが検索したい特許の分野や技術を簡潔に表現したタイトルを生成してください。

制約条件:
  - タイトルは最大30文字以内にしてください。
  - 検索対象の技術分野、製品、または発明内容を明確に示してください。
  - 日本語で返答してください。
  - タイトルのみを返してください。（説明や前置きは不要です）
  - 「〜の特許検索」「〜に関する特許」のような形式が望ましいです。
"""

USER_PROMPT_TEMPLATE = """以下の特許検索式生成のやり取りから、検索対象を表す適切なスレッドタイトルを生成してください:
{conversation}"""


def get_patent_search_title_prompt(conversation: str) -> str:
    """
    PATENT_SEARCH Agent 用のスレッドタイトル生成プロンプトを取得

    Args:
        conversation: 会話内容（フォーマット済み）

    Returns:
        完全なプロンプト（システム + ユーザー）
    """
    return (
        f"{SYSTEM_PROMPT}\n\n{USER_PROMPT_TEMPLATE.format(conversation=conversation)}"
    )
