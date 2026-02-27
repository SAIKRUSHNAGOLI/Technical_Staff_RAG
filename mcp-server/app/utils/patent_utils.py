import re
import unicodedata
import uuid

import tiktoken

__all__ = [
    "normalize_patent_number",
    "normalize_reference_tag",
    "generate_tag_patterns",
    "generate_uuid",
    "truncate_text",
    "truncate_by_tokens",
    "calculate_product_match",
]


def normalize_patent_number(patent_number: str | None) -> str | None:
    """
    特許番号を標準形式に正規化する（Kind Codeは含まない）

    スペース、スラッシュ、カンマを削除し、
    Kind Code（末尾のアルファベット1-2文字）を削除します。
    ハイフンは日本の特許番号の正式な形式として保持します。

    例:
        "PCT WO 2012/011356 A1" -> "WO2012011356"
        "特願 2021-123456" -> "特願2021-123456"（ハイフン保持）
        "JP 2021-123456 A" -> "JP2021-123456"（ハイフン保持）
        "US 10,123,456 B2" -> "US10123456"
        "WO2012011356A1" -> "WO2012011356"

    Args:
        patent_number: 元の特許番号

    Returns:
        正規化された特許番号（Kind Codeなし、ハイフン保持）
    """

    if not patent_number:
        return patent_number

    # スペース、スラッシュ、カンマを削除（ハイフンは保持）
    normalized = patent_number.replace(" ", "").replace("/", "").replace(",", "")

    # "PCT"プレフィックスを削除
    if normalized.startswith("PCT"):
        normalized = normalized[3:]

    # Kind Code（末尾のアルファベット1-2文字）を削除
    # WO2012011356A1 -> WO2012011356
    # JP2015189925A -> JP2015189925
    # US10123456B2 -> US10123456
    normalized = re.sub(r"[A-Z]\d?$", "", normalized)

    return normalized


def normalize_reference_tag(tag: str) -> str:
    """
    参照タグを正規化する

    Args:
        tag: 参照タグ（例: 【化１】, [図2]）

    Returns:
        正規化された参照タグ（例: 化1）
    """

    # 全角数字を半角に変換
    normalized = unicodedata.normalize("NFKC", tag)
    # 括弧を削除（【】, [], (), （））
    normalized = re.sub(r"[【】\[\]()（）]", "", normalized)
    # ローマ数字を算用数字に変換（簡易実装）
    roman_map = {
        "Ⅰ": "1",
        "Ⅱ": "2",
        "Ⅲ": "3",
        "Ⅳ": "4",
        "Ⅴ": "5",
    }
    for roman, arabic in roman_map.items():
        normalized = normalized.replace(roman, arabic)

    return normalized


def generate_tag_patterns(normalized_tag: str) -> list[str]:
    """
    正規化されたタグから、検索用の複数パターンを生成

    Args:
        normalized_tag: 正規化されたタグ（例: 化1）

    Returns:
        検索パターンのリスト
    """

    patterns = []
    patterns.append(normalized_tag)  # 元のタグ
    # タグのタイプと番号を抽出
    match = re.match(r"([化図表式構造]+)(\d+|[ＩＶ]+)", normalized_tag)
    if match:
        tag_type = match.group(1)
        tag_number = match.group(2)
        # 各種括弧バリエーション
        patterns.append(f"【{tag_type}{tag_number}】")
        patterns.append(f"[{tag_type}{tag_number}]")
        patterns.append(f"（{tag_type}{tag_number}）")
        patterns.append(f"({tag_type}{tag_number})")

        # 全角数字バージョン
        try:
            num = int(tag_number)
            full_width_num = str(num).translate(
                str.maketrans("0123456789", "０１２３４５６７８９")
            )
            patterns.append(f"【{tag_type}{full_width_num}】")
            patterns.append(f"[{tag_type}{full_width_num}]")
        except ValueError:
            pass

    return patterns


def generate_uuid() -> str:
    """
    UUIDを生成する

    Returns:
        UUID文字列
    """
    return str(uuid.uuid4())


def calculate_product_match(match_score: int) -> str:
    """
    一致度スコアから開発製品との対比判定を自動生成する

    Args:
        match_score: 一致度スコア（0-100）

    Returns:
        開発製品との対比判定（○/△/✕）
            - 100: ○（完全一致）
            - 1-99: △（部分一致）
            - 0: ✕（不一致）
    """
    if match_score == 100:
        return "○"
    elif match_score > 0:
        return "△"
    else:
        return "✕"


def truncate_text(text: str, max_length: int) -> str:
    """
    テキストを指定された最大文字数に切り詰める

    Args:
        text: 元のテキスト
        max_length: 最大文字数

    Returns:
        切り詰められたテキスト（必要に応じて"..."を付与）
    """
    if len(text) <= max_length:
        return text

    return text[:max_length] + "..."


def truncate_by_tokens(
    patent_data: dict[str, str],
    max_tokens: int = 8000,
) -> tuple[str, dict[str, int]]:
    """
    特許データをトークン数制限内に切り詰める

    優先順位:
    1. タイトル（全文保持）
    2. 要約（全文保持）
    3. 請求項（残りトークン数で可能な限り含める）

    Args:
        patent_data: 特許データ（title, summary, claims）
        max_tokens: 最大トークン数（デフォルト: 8000）

    Returns:
        切り詰められたテキストと統計情報のタプル
        - 切り詰められたテキスト
        - 統計情報 (original_tokens, final_tokens, truncated)
    """

    # cl100k_base は text-embedding-ada-002 / text-embedding-3-* が使用するエンコーディング
    # 将来、異なるエンコーディングのモデルが追加された場合は、ここを修正する
    encoding = tiktoken.get_encoding("cl100k_base")

    title = patent_data.get("title", "")
    summary = patent_data.get("summary", "")
    claims = patent_data.get("claims", "")

    # タイトル + 要約のテキストとトークン数
    title_summary_text = f"{title}\n\n{summary}"
    title_summary_tokens = encoding.encode(title_summary_text)
    title_summary_token_count = len(title_summary_tokens)

    # 請求項のトークン数
    claims_tokens = encoding.encode(claims)
    claims_token_count = len(claims_tokens)

    # 元のトークン数
    original_token_count = (
        title_summary_token_count + (2 if claims else 0) + claims_token_count
    )  # +2 for "\n\n"

    # トークン数制限チェック
    if original_token_count <= max_tokens:
        # 切り詰め不要
        combined_text = (
            f"{title_summary_text}\n\n{claims}" if claims else title_summary_text
        )
        return combined_text, {
            "original_tokens": original_token_count,
            "final_tokens": original_token_count,
            "truncated": False,
        }

    # 残りトークン数を計算（タイトル + 要約 + 区切り文字分）
    remaining_tokens = max_tokens - title_summary_token_count - 2  # -2 for "\n\n"
    if remaining_tokens > 0:
        # 請求項を部分的に含められる
        truncated_claims_tokens = claims_tokens[:remaining_tokens]
        truncated_claims = encoding.decode(truncated_claims_tokens)
        combined_text = f"{title_summary_text}\n\n{truncated_claims}"
        final_token_count = title_summary_token_count + 2 + len(truncated_claims_tokens)
        return combined_text, {
            "original_tokens": original_token_count,
            "final_tokens": final_token_count,
            "truncated": True,
        }
    else:
        # タイトル + 要約だけで上限超過（稀なケース）
        # タイトル + 要約を切り詰める
        truncated_tokens = title_summary_tokens[:max_tokens]
        truncated_text = encoding.decode(truncated_tokens)
        return truncated_text, {
            "original_tokens": original_token_count,
            "final_tokens": len(truncated_tokens),
            "truncated": True,
        }
