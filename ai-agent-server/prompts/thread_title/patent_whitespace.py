"""
PATENT_WHITESPACE Agent 用のスレッドタイトル生成プロンプト
"""

SYSTEM_PROMPT = """
あなたは、特許ホワイトスペース探索のやり取りから探索対象を抽出してスレッドタイトルを生成するアシスタントです。
探索対象の発明内容や技術テーマを簡潔に表現したタイトルを生成してください。

制約条件:
  - タイトルは最大30文字以内にしてください。
  - 探索対象の発明、技術、または材料を明確に示してください。
  - 日本語で返答してください。
  - タイトルのみを返してください。（説明や前置きは不要です）
  - 「〜のホワイトスペース探索」「〜の新規性評価」のような形式が望ましいです。
"""

USER_PROMPT_TEMPLATE = """以下の特許ホワイトスペース探索のやり取りから、探索対象を表す適切なスレッドタイトルを生成してください:
{conversation}"""


def get_patent_whitespace_title_prompt(conversation: str) -> str:
    """
    PATENT_WHITESPACE Agent 用のスレッドタイトル生成プロンプトを取得

    Args:
        conversation: 会話内容（フォーマット済み）

    Returns:
        完全なプロンプト（システム + ユーザー）
    """
    return (
        f"{SYSTEM_PROMPT}\n\n{USER_PROMPT_TEMPLATE.format(conversation=conversation)}"
    )
