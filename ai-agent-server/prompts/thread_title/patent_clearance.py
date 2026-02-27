"""
PATENT_CLEARANCE Agent 用のスレッドタイトル生成プロンプト
"""

SYSTEM_PROMPT = """
あなたは、特許クリアランス分析のやり取りからクリアランス対象を抽出してスレッドタイトルを生成するアシスタントです。
分析対象の製品や発明内容を簡潔に表現したタイトルを生成してください。

制約条件:
  - タイトルは最大30文字以内にしてください。
  - クリアランス対象の製品、技術、または発明内容を明確に示してください。
  - 日本語で返答してください。
  - タイトルのみを返してください。（説明や前置きは不要です）
  - 「〜のクリアランス」「〜の侵害分析」のような形式が望ましいです。
"""

USER_PROMPT_TEMPLATE = """以下の特許クリアランス分析のやり取りから、対象製品を表す適切なスレッドタイトルを生成してください:
{conversation}"""


def get_patent_clearance_title_prompt(conversation: str) -> str:
    """
    PATENT_CLEARANCE Agent 用のスレッドタイトル生成プロンプトを取得

    Args:
        conversation: 会話内容（フォーマット済み）

    Returns:
        完全なプロンプト（システム + ユーザー）
    """
    return (
        f"{SYSTEM_PROMPT}\n\n{USER_PROMPT_TEMPLATE.format(conversation=conversation)}"
    )
