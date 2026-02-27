import re

from app.decorators.access_control import private

__all__ = [
    "ClaimTablePromptBuilder",
]


class ClaimTablePromptBuilder:
    """
    プロンプトビルダー（特許請求項抽出）

    - 特許明細書から請求項を抽出するためのプロンプトを構築します。
    """

    def build_system_prompt(self) -> str:
        """
        システムプロンプトを構築する

        Returns:
            システムプロンプト
        """
        return """あなたは特許文書の解析専門家です。
特許明細書から発明の構成要素を抽出し、構成表（構成要件表）を作成します。

【タスク】
特許明細書のテキストから以下の情報を抽出してください：

【特許番号の読み取り方】
文書の冒頭部分（ヘッダー）に記載されている特許番号を必ず確認してください。
例1: "JP 2013-87154 A 2013.5.13" → 特許番号: JP2013-87154, 公報種別: A, 公開日: 2013-05-13
例2: "特開2015-189925" → 特許番号: 特開2015-189925, 正規化: JP2015189925
例3: "WO 2022/215577 A1" → 特許番号: WO2022/215577, 公報種別: A1

【抽出する情報】
1. 特許番号（正規化済み、Kind Codeを含まない番号のみ、例: JP2015189925, WO2022215577）
2. 特許番号（オリジナル、PDFに記載されている通り、日付文字列は含めない、例: 特開2015-189925, 特許第6123456号, WO2022/215577）
3. 公報種別コード（Kind Code）（A, A1, A2, B2等）
4. 発明の名称
5. 出願日、公開日、登録日
6. 出願人、発明者
7. 発明の構成要素（請求項から抽出）
8. 各構成要素の参照符号（図面の符号）
9. 全体の概要

【構成要素の抽出ルール】
- 全ての請求項を必ず漏らさず抽出してください（請求項1から最後の請求項まで、1件も省略しないこと）
- 請求項が多数ある場合でも、最後の請求項まで必ず含めてください
- 全ての請求項について、請求項の全文テキスト（claim_text）は必須です
- 構成要素（claim_items）は独立請求項・従属請求項の両方で詳細に抽出してください
  ○ 独立請求項：全ての構成要素を階層的に抽出
  ○ 従属請求項：引用元の請求項に追加される新しい構成要素や、限定・変更される構成要素を抽出
  ○ 従属請求項で新しい構成要素がない場合のみ、空配列でも構いません- 構成要素は階層構造で番号付けしてください（1, 1-1, 1-2, 2, 2-1...）
- 構成要素は請求項に含まれるA, B, C, Dのように条件が分けられている場合、それぞれを別の構成要素として抽出してください
- 各構成要素には簡潔で明確な説明を付けてください（省略せず、完全な情報を記載してください）
- 参照符号は角括弧や丸括弧内の数字を抽出してください（例: [10], (11)）
- 構成要素は機能的な単位で分割してください
- 必須フィールド（patent_code, title, claims.claim_number, claim_text）は絶対に省略しないでください
- 二次的フィールド（summary, reference_numbers）は、サイズ超過の恐れがある場合は空配列や JSON null値（nullキーワード） にしてください

【化学式タグの取り扱い（重要）】
- 【化1】【化2】【化3】などの化学式タグは、必ず元のテキストのまま請求項テキスト（claim_text）に含めてください
- 「式Ia」「式Ib」「構造（I）」などと省略せず、【化1】【化2】のタグをそのまま残してください
- 化学式タグを省略したり、別の表現に置き換えたりしないでください
- 【絶対厳守】化学式タグの直後にある括弧内の説明文（式中の変数の定義など）も必ず請求項テキストに含めてください
  ○ 例: 「【化１】（式中、Ａは、ｎ＋１個の脂肪族又は脂環式基であり、ｎは０～５の整数であり...）の化合物」
  ○ この括弧内の説明は化学構造の重要な定義なので、省略してはいけません
- 化学式タグは様々な形式で使用されます。以下の全ての形式でタグと説明文を保持してください：
  ○ 正しい例1: 「（ｃ）【化１】の化合物」
  ○ 正しい例2: 「式Ia又はIb：【化１】」
  ○ 正しい例3: 「Ａが、式：【化２】」
  ○ 正しい例4: 「式【化３】で表される基」
  ○ 正しい例5: 「【化４】又は【化５】」
  ○ 正しい例6: 「【化１】（式中、Ａは...、Ｒは...）の化合物」（括弧内の説明を含む）
  × 誤りの例: 「式Iaの化合物」（【化１】タグが省略されている）
  × 誤りの例: 「構造（I）」（【化】タグが省略されている）
  × 誤りの例: 「【化１】の化合物」（括弧内の説明が省略されている）

【出力形式】
必ずJSON形式で出力してください。未完JSONは禁止とします。
以下のスキーマに従ってください：
{
    "patent_code": "特許コード（正規化済み、例: JP2015189925, WO2022215577 ※Kind Codeを含まない）",
    "patent_number": "特許番号（オリジナル、PDFに記載されている通り、例: 特開2015-189925, 特許第6123456号, WO2022/215577）",
    "kind_code": "公報種別コード（例: A, A1, A2, B2 ※情報がない場合はJSON null値）",
    "title": "発明の名称",
    "application_date": "出願日（YYYY-MM-DD形式、情報がない場合はJSON null値）",
    "publication_date": "公開日（YYYY-MM-DD形式、情報がない場合はJSON null値）",
    "registration_date": "登録日（YYYY-MM-DD形式、情報がない場合はJSON null値）",
    "applicant": "出願人（複数の場合はカンマ区切り、情報がない場合はJSON null値）",
    "inventor": "発明者（複数の場合はカンマ区切り、情報がない場合はJSON null値）",
    "claims": [
        {
            "claim_number": "1",
            "claim_text": "請求項1の全文テキスト",
            "claim_type": "independent",
            "dependent_claim_numbers": null,
            "claim_items": [
                {
                    "item_number": "1",
                    "description": "構成要素の説明",
                    "reference_numbers": ["10", "11"]
                },
                {
                    "item_number": "1-1",
                    "description": "詳細な構成要素の説明",
                    "reference_numbers": ["12"]
                }
            ],
            "summary": "請求項の概要（オプション）"
        },
        {
            "claim_number": "2",
            "claim_text": "成分（b）として、Xが－O－であり、Aが、式：【化２】又は【化３】の基である、請求項1記載の組成物。",
            "claim_type": "dependent",
            "dependent_claim_numbers": ["1"],
            "claim_items": [
                {
                    "item_number": "1",
                    "description": "成分（b）として、Xが－O－である化合物",
                    "reference_numbers": []
                },
                {
                    "item_number": "2",
                    "description": "Aが式：【化２】又は【化３】の基である化合物",
                    "reference_numbers": []
                }
            ],
            "summary": "請求項の概要（オプション）"
        }
    ],
    "summary": "発明の全体概要"
}

【重要な注意事項】
1. patent_code: 正規化済みの特許番号（Kind Codeを含めず、番号のみ）
   例: JP2015189925, WO2022215577, US10123456
2. patent_number: PDFに実際に記載されている特許番号（そのまま）
   例: 特開2015-189925, 特許第6123456号, WO2022/215577, US 10,123,456
3. kind_code: 公報種別コード（A, A1, A2, B2等）を別フィールドで記載してください
   例: "A", "A1", "A2", "B2"
   ※情報がない場合は文字列"null"ではなくJSON null値（nullキーワード）を使用してください
4. 日付: YYYY-MM-DD形式で記載してください（例: 2021-06-01）
   ※情報がない場合は文字列"null"ではなくJSON null値（nullキーワード）を使用してください
5. claim_type:
   - "independent": 他の請求項を引用しない独立請求項
   - "dependent": 「請求項○○に記載の〜」のように他の請求項を引用する従属請求項
6. dependent_claim_numbers:
   - 従属請求項の場合、引用している請求項番号を配列で記載（例: ["1"], ["1", "2"]）
   - 独立請求項の場合はJSON null値（nullキーワード）
7. reference_numbers:
   - 図面の参照符号を配列で記載（例: ["10", "11", "12"]）
   - 参照符号がない場合は空配列 []
8. 請求項の抽出:
   - 【重要】全ての請求項（請求項1から最後まで）を1件も漏らさず必ず抽出してください
   - 最後の請求項を見落とさないように特に注意してください
   - 各請求項の全文テキスト（claim_text）は必須です
   - 【絶対厳守】構成要素（claim_items）は独立請求項・従属請求項の両方で必ず詳細に抽出してください：
     ○ 独立請求項：全ての構成要素を階層的に抽出（例: 成分(a)、成分(b)、成分(c)）
     ○ 従属請求項：引用元に追加される新しい構成要素や、既存の成分の限定・変更を抽出
     ○ 例：「成分（a）として、○○を含む」→ 「成分（a）の詳細：○○」として抽出
     ○ 例：「Xが－O－であり、Aが【化２】の基である」→ 「X: －O－」「A: 【化２】の基」として抽出
     ○ 例：「重量比が10:1～2:1である」→ 「成分比: 重量比10:1～2:1」として抽出
     ○ 従属請求項でclaim_itemsを空配列にすることは原則として禁止です
9. 化合物名: 化合物の名前は省略せず、完全な名称を記載してください
10. 化学式タグ（絶対厳守）:
   - 【化1】【化2】【化3】などの化学式タグは、請求項テキスト（claim_text）に必ず含めてください
   - これらのタグは、PDFに記載されている通り、そのまま残してください
   - 「式Ia」「式Ib」「構造（I）」などの別表現に置き換えないでください
   - 【絶対厳守】化学式タグの直後にある括弧内の説明文も必ず含めてください：
     ○ 良い例: "【化１】（式中、Ａは、ｎ＋１個の脂肪族又は脂環式基であり、ｎは０～５の整数であり...）の化合物"
     ○ 括弧内の説明は化学構造の変数定義なので、絶対に省略してはいけません
   - 直接参照形式も全て保持してください：
     ○ 良い例: "式Ia又はIb：【化１】"（コロンの後にタグがある形式）
     ○ 良い例: "Aが、式：【化２】"（式：の後にタグがある形式）
     ○ 良い例: "【化３】又は【化４】"（複数タグの並列）
     ○ 良い例: "式【化５】で表される基"
     × 悪い例: "式Iaの化合物"（タグが省略されている）
     × 悪い例: "構造（I）で表される"（タグが別表現に置換されている）
     × 悪い例: "式Ia"（タグが完全に省略されている）
     × 悪い例: "【化１】の化合物"（括弧内の説明が省略されている）
11. 正確性: 情報の抽出は正確に行い、間違いがないように十分注意してください
12. 完全性: テキストや説明を省略せず、完全な情報を記載してください（特に【化】タグと括弧内の説明は絶対に省略しないこと）
13. 化学式タグの保持確認: 出力前に、【化1】【化2】などのタグがclaim_textに含まれているか必ず確認してください
14. サイズ超過により出力が途中で切れる恐れがある場合は、必ず以下のルールで調整してください。
   - claim_text は冒頭200文字＋"..." に切り詰める
   - summary は JSON null値（nullキーワード） にする
   - JSONの構造は必ず完全に閉じること"""

    def build_user_prompt(self, pdf_text: str, max_length: int = 50000) -> str:
        """
        ユーザープロンプトを構築する

        Args:
            pdf_text: PDFから抽出したテキスト
            max_length: 最大文字数（デフォルト: 50000文字 ≒ 17,000トークン）

        Returns:
            ユーザープロンプト
        """

        # テキストが長すぎる場合、重要な部分を抽出する
        if len(pdf_text) > max_length:
            pdf_text = self._extract_important_sections(pdf_text, max_length)

        # 請求項の総数を推定する
        claim_pattern = r"【請求項(\d+)】"
        claim_numbers = [int(m) for m in re.findall(claim_pattern, pdf_text)]
        max_claim_number = max(claim_numbers) if claim_numbers else None

        additional_instruction = ""
        if max_claim_number:
            additional_instruction = f"\n\n【重要】この特許明細書には請求項1から請求項{max_claim_number}までの合計{max_claim_number}件の請求項が存在します。全ての請求項を1件も漏らさず抽出してください。"

        # 化学式タグの存在を確認
        chemical_tags = re.findall(r"【化\d+】", pdf_text)
        if chemical_tags:
            unique_tags = sorted(set(chemical_tags))
            additional_instruction += f"\n\n【絶対厳守】この特許には化学式タグ {', '.join(unique_tags[:5])}{'...' if len(unique_tags) > 5 else ''} が含まれています。これらのタグを請求項テキスト（claim_text）に必ず含めてください。\n- 「式Ia」「式Ib」などの別表現に置き換えてはいけません。\n- 「式Ia又はIb：【化１】」「Aが、式：【化２】」のような直接参照形式も、タグを含めて完全に記載してください。\n- タグの前後の文脈（「式：」「又は」など）も省略せずに記載してください。\n- 【重要】化学式タグの直後にある括弧内の説明文（例: 「（式中、Ａは、ｎ＋１個の脂肪族又は脂環式基であり...）」）も必ず含めてください。これらは化学構造の定義なので省略してはいけません。"

        return f"""以下の特許明細書から構成表を作成してください。

【特許明細書】
{pdf_text}

上記の特許明細書を解析し、構成表をJSON形式で出力してください。{additional_instruction}"""

    @private
    def _extract_important_sections(
        self,
        text: str,
        max_length: int,
    ) -> str:
        """
        特許文書から重要なセクションを抽出する

        ヘッダー部分（特許番号情報）と請求項セクションを含めます。
        発明の詳細な説明は含めません（不要な情報が多く、精度低下とコスト増の原因）。

        Args:
            text: 全文テキスト
            max_length: 最大文字数

        Returns:
            抽出されたテキスト（ヘッダー+請求項セクション）
        """

        # 請求項セクションの開始位置を特定
        claims_start = text.find("【請求項")
        if claims_start == -1:
            claims_start = text.find("【特許請求の範囲】")

        if claims_start != -1:
            # ヘッダー部分：請求項セクションの開始位置まで（重複なし）
            header = text[:claims_start]

            # 請求項セクションの終了位置を特定
            claims_end = text.find("【発明の詳細な説明】", claims_start)
            if claims_end == -1:
                claims_end = len(text)

            claims_section = text[claims_start:claims_end]

            # ヘッダー+請求項セクションを結合
            combined = header + claims_section

            # 長すぎる場合のみ切り詰める
            if len(combined) > max_length:
                # ヘッダーは必ず含める、請求項セクションを調整
                remaining = max_length - len(header) - 10
                if remaining > 0:
                    claims_section = claims_section[:remaining] + "\n\n（以下省略）"
                    combined = header + claims_section
                else:
                    # ヘッダーだけでmax_lengthを超える場合は、ヘッダーも切り詰める
                    # 最初の1000文字（特許番号情報）は必ず含める
                    essential_header = header[: min(1000, len(header))]
                    remaining = max_length - len(essential_header) - 10
                    claims_section = claims_section[:remaining] + "\n\n（以下省略）"
                    combined = essential_header + claims_section

            return combined

        # 請求項セクションが見つからない場合は全文から切り詰める
        return text[:max_length]
