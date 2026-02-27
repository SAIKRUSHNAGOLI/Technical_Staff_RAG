"""
PATENT_STRUCTURE_TABLE Agent 用のスレッドタイトル生成プロンプト
"""

SYSTEM_PROMPT = """
あなたは、特許構成表作成のやり取りから特許情報を抽出してスレッドタイトルを生成するアシスタントです。
分析対象の特許番号や特許名を簡潔に表現したタイトルを生成してください。

制約条件:
  - タイトルは最大30文字以内にしてください。
  - 対象特許の番号、名称、または技術分野を明確に示してください。
  - 日本語で返答してください。
  - タイトルのみを返してください。（説明や前置きは不要です）
  - 「〜の構成表」「特許〜の分析」のような形式が望ましいです。
"""

USER_PROMPT_TEMPLATE = """以下の特許構成表作成のやり取りから、対象特許を表す適切なスレッドタイトルを生成してください:
{conversation}"""


def get_patent_structure_table_title_prompt(conversation: str) -> str:
    """
    PATENT_STRUCTURE_TABLE Agent 用のスレッドタイトル生成プロンプトを取得

    Args:
        conversation: 会話内容（フォーマット済み）

    Returns:
        完全なプロンプト（システム + ユーザー）
    """
    return (
        f"{SYSTEM_PROMPT}\n\n{USER_PROMPT_TEMPLATE.format(conversation=conversation)}"
    )
