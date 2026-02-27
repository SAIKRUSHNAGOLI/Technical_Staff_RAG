"""
PATENT_WORD_SEARCH Agent 用のスレッドタイトル生成プロンプト
"""

SYSTEM_PROMPT = """
あなたは、特許ワード検索のやり取りから検索キーワードを抽出してスレッドタイトルを生成するアシスタントです。
ユーザーが検索したいキーワードや対象を簡潔に表現したタイトルを生成してください。

制約条件:
  - タイトルは最大30文字以内にしてください。
  - 検索キーワードの要約や検索対象を明確に示してください。
  - 日本語で返答してください。
  - タイトルのみを返してください。（説明や前置きは不要です）
  - 「〜のキーワード検索」「〜を含む特許」のような形式が望ましいです。
"""

USER_PROMPT_TEMPLATE = """以下の特許ワード検索のやり取りから、検索内容を表す適切なスレッドタイトルを生成してください:
{conversation}"""


def get_patent_word_search_title_prompt(conversation: str) -> str:
    """
    PATENT_WORD_SEARCH Agent 用のスレッドタイトル生成プロンプトを取得

    Args:
        conversation: 会話内容（フォーマット済み）

    Returns:
        完全なプロンプト（システム + ユーザー）
    """
    return (
        f"{SYSTEM_PROMPT}\n\n{USER_PROMPT_TEMPLATE.format(conversation=conversation)}"
    )
