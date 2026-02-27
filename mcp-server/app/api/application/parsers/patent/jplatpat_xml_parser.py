import logging
import re
import xml.etree.ElementTree as ET
from typing import Any

from app.decorators.access_control import private

__all__ = [
    "JplatpatXmlParser",
]

# XMLネームスペース定義
NAMESPACES = {
    "pat": "http://www.wipo.int/standards/XMLSchema/ST96/Patent",
    "jppat": "http://www.jpo.go.jp/standards/XMLSchema/ST96/JPPatent",
    "jpcom": "http://www.jpo.go.jp/standards/XMLSchema/ST96/JPCommon",
    "com": "http://www.wipo.int/standards/XMLSchema/ST96/Common",
}

# 公報種別プレフィックスマッピング
PUBLICATION_TYPE_PREFIX = {
    "公開特許公報": "特開",  # Kind Code: A
    "特許公報": "特許",  # Kind Code: B1, B2
    "再公表特許": "再表",  # Kind Code: A1
    "公表特許公報": "公表",  # Kind Code: A
    "国際公開": "WO",  # PCT出願
}

logger = logging.getLogger(__name__)


class JplatpatXmlParser:
    """
    J-PlatPat XML文書解析器

    J-PlatPat ST96形式のXMLファイルから特許情報を抽出します。
    """

    def __init__(self) -> None:
        """
        コンストラクタ
        """
        self._namespaces = NAMESPACES

    def parse(self, xml_content: str) -> dict[str, Any]:
        """
        XMLコンテンツから特許情報を抽出する

        Args:
            xml_content: XML文字列

        Returns:
            抽出された特許情報（patent_number, title, summary, claims, image_references）

        Raises:
            ValueError: 必須フィールドが見つからない場合
            ET.ParseError: XMLのパースに失敗した場合
        """

        try:
            root = ET.fromstring(xml_content)
        except ET.ParseError as e:
            raise ET.ParseError(f"XMLのパースに失敗しました: {e}") from e

        # 特許番号の抽出（patent_numberとpatent_codeの両方）
        patent_numbers = self._extract_patent_numbers(root)
        if not patent_numbers["patent_code"]:
            raise ValueError("特許番号が見つかりませんでした")

        patent_number = patent_numbers["patent_number"]
        patent_code = patent_numbers["patent_code"]
        kind_code = patent_numbers["kind_code"]

        # タイトルの抽出
        title = self._extract_title(root)
        if not title:
            raise ValueError("タイトルが見つかりませんでした")

        # 要約の抽出
        summary = self._extract_summary(root)

        # 請求項の抽出（全文）
        claims = self._extract_claims(root)
        if not claims:
            raise ValueError("請求項が見つかりませんでした")

        # 個別請求項の抽出（構造化データ）
        claims_list = self._extract_claims_list(root)

        # 画像参照の抽出
        image_references = self._extract_image_references(root)

        # 日付情報の抽出
        application_date = self._extract_application_date(root)
        publication_date = self._extract_publication_date(root)
        registration_date = self._extract_registration_date(root)

        # 出願人・発明者の抽出
        applicant = self._extract_applicant(root)
        inventor = self._extract_inventor(root)

        return {
            "patent_number": patent_number,
            "patent_code": patent_code,
            "kind_code": kind_code,
            "title": title,
            "summary": summary,
            "claims": claims,  # 全文（AI Search用）
            "claims_list": claims_list,  # 個別請求項（DB保存用）
            "image_references": image_references,
            "application_date": application_date,
            "publication_date": publication_date,
            "registration_date": registration_date,
            "applicant": applicant,
            "inventor": inventor,
        }

    @private
    def _extract_patent_numbers(self, root: ET.Element) -> dict[str, str | None]:
        """
        特許番号を抽出する（人間可読形式と正規化形式の両方）

        Args:
            root: XMLルート要素

        Returns:
            特許番号情報（patent_number, patent_code, kind_code）
        """
        # pat:PublicationNumber を探す
        pub_number_elem = root.find(
            ".//jppat:PatentPublicationIdentification/pat:PublicationNumber",
            self._namespaces,
        )
        if pub_number_elem is None or not pub_number_elem.text:
            return {"patent_number": "", "patent_code": "", "kind_code": None}

        number = pub_number_elem.text.strip()

        # Kind Codeを取得
        kind_code = self._extract_kind_code(root)

        # 特許コードを生成する
        # （Google Patents標準形式: JP + 番号 + Kind Code）
        if kind_code:
            patent_code = f"JP{number}{kind_code}"
        else:
            # Kind Codeがない場合はフォールバック（通常は発生しない）
            patent_code = f"JP{number}"
            logger.warning(f"Kind Codeが取得できません: {number}")

        # PlainLanguageDesignationTextから公報種別を取得
        plain_text_elem = root.find(
            ".//pat:PlainLanguageDesignationText",
            self._namespaces,
        )

        patent_number = patent_code  # デフォルトはpatent_codeと同じ
        if plain_text_elem is not None and plain_text_elem.text:
            plain_text = plain_text_elem.text.strip()
            # 括弧を除いた公報種別を抽出
            publication_type = re.sub(r"\([A-Z0-9]+\)", "", plain_text).strip()

            # 公報種別プレフィックスを取得
            prefix = PUBLICATION_TYPE_PREFIX.get(publication_type)

            if prefix:
                # Kind Codeに基づいて番号形式を決定
                if kind_code and kind_code.startswith("A"):
                    # 公開系（A, A1など）: {prefix}{year}-{number}
                    # PublicationNumberは既に年を含む（例: 2005132889）
                    # 年部分（最初の4桁）と番号部分を分離
                    if len(number) >= 5:
                        year = number[:4]
                        pub_number = number[4:]
                        patent_number = f"{prefix}{year}-{pub_number}"
                    else:
                        # 番号が短すぎる場合はフォールバック
                        logger.warning(
                            f"PublicationNumberが短すぎます: {number}, patent_code: {patent_code}"
                        )
                        patent_number = patent_code
                elif kind_code and kind_code.startswith("B"):
                    # 登録系（B1, B2など）: {prefix}{number}号
                    patent_number = f"{prefix}{number}号"
                else:
                    # Kind Codeが不明な場合はフォールバック
                    logger.warning(
                        f"未知のKind Code: {kind_code}, patent_code: {patent_code}"
                    )
                    patent_number = patent_code
            else:
                # 未知の公報種別の場合はフォールバック
                logger.warning(
                    f"未知の公報種別: {publication_type}, patent_code: {patent_code}"
                )
                patent_number = patent_code

        return {
            "patent_number": patent_number,
            "patent_code": patent_code,
            "kind_code": kind_code,
        }

    @private
    def _extract_kind_code(self, root: ET.Element) -> str | None:
        """
        公報種別コードを抽出する

        Args:
            root: XMLルート要素

        Returns:
            公報種別（例: "B2"）
        """

        # pat:PlainLanguageDesignationText から公報種別を抽出
        # 例: "特許公報(B2)" → "B2"
        plain_text_elem = root.find(
            ".//pat:PlainLanguageDesignationText",
            self._namespaces,
        )
        if plain_text_elem is not None and plain_text_elem.text:
            text = plain_text_elem.text.strip()
            # "特許公報(B2)" のようなパターンから括弧内を抽出
            match = re.search(r"\(([A-Z0-9]+)\)", text)
            if match:
                return match.group(1)

        return None

    @private
    def _extract_title(self, root: ET.Element) -> str:
        """
        発明の名称を抽出する

        Args:
            root: XMLルート要素

        Returns:
            発明の名称
        """

        title_elem = root.find(".//pat:InventionTitle", self._namespaces)
        if title_elem is not None and title_elem.text:
            return title_elem.text.strip()

        return ""

    @private
    def _extract_summary(self, root: ET.Element) -> str:
        """
        特許の要約を抽出する（技術分野 + 背景技術）

        Args:
            root: XMLルート要素

        Returns:
            特許の要約
        """

        summary_parts = []
        # 技術分野の抽出
        technical_field = root.find(
            ".//jppat:Description/pat:TechnicalField",
            self._namespaces,
        )
        if technical_field is not None:
            # P要素内のテキストを抽出
            for p_elem in technical_field.findall("com:P", self._namespaces):
                text = self._extract_text_recursive(p_elem)
                if text:
                    summary_parts.append(text)

        # 背景技術の抽出
        background_art = root.find(
            ".//jppat:Description/pat:BackgroundArt",
            self._namespaces,
        )
        if background_art is not None:
            # P要素内のテキストを抽出
            for p_elem in background_art.findall("com:P", self._namespaces):
                text = self._extract_text_recursive(p_elem)
                if text:
                    summary_parts.append(text)

        return "\n\n".join(summary_parts)

    @private
    def _extract_claims(self, root: ET.Element) -> str:
        """
        請求項を抽出する

        Args:
            root: XMLルート要素

        Returns:
            請求項（全請求項を結合したテキスト）
        """

        # 全ての請求項を抽出する
        claims_parts = []
        claims = root.findall(".//pat:Claims/pat:Claim", self._namespaces)
        for claim in claims:
            claim_number_elem = claim.find("pat:ClaimNumber", self._namespaces)
            claim_text_elem = claim.find("pat:ClaimText", self._namespaces)
            if claim_number_elem is not None and claim_text_elem is not None:
                claim_number = (
                    claim_number_elem.text.strip() if claim_number_elem.text else ""
                )
                claim_text = self._extract_text_recursive(claim_text_elem)
                if claim_number and claim_text:
                    claims_parts.append(f"【請求項{claim_number}】\n{claim_text}")

        return "\n\n".join(claims_parts)

    @private
    def _extract_claims_list(self, root: ET.Element) -> list[dict[str, Any]]:
        """
        個別の請求項を抽出する（構造化データ）

        Args:
            root: XMLルート要素

        Returns:
            請求項リスト [{"claim_number": "1", "claim_text": "...", "claim_type": "independent"}, ...]
        """

        claims_list = []
        claims = root.findall(".//pat:Claims/pat:Claim", self._namespaces)
        for claim in claims:
            claim_number_elem = claim.find("pat:ClaimNumber", self._namespaces)
            claim_text_elem = claim.find("pat:ClaimText", self._namespaces)
            if claim_number_elem is not None and claim_text_elem is not None:
                claim_number = (
                    claim_number_elem.text.strip() if claim_number_elem.text else ""
                )
                claim_text = self._extract_text_recursive(claim_text_elem)
                if claim_number and claim_text:
                    # 請求項種別の判定と従属請求項番号の抽出
                    claim_type = "independent"
                    dependent_claim_numbers = []
                    # 「請求項X」や「請求項X又は請求項Y」などのパターンを探す
                    # 例: "請求項1に記載の", "請求項1又は2に記載の", "請求項1～3のいずれか1項に記載の"
                    if re.search(r"請求項[０-９0-9]", claim_text):
                        claim_type = "dependent"
                        # 従属請求項番号を抽出（全角・半角数字に対応）
                        # パターン1: 請求項1, 請求項２など
                        matches = re.findall(r"請求項([０-９0-9]+)", claim_text)
                        for match in matches:
                            # 全角数字を半角に変換
                            num_str = match.translate(
                                str.maketrans("０１２３４５６７８９", "0123456789")
                            )
                            if num_str.isdigit():
                                dependent_claim_numbers.append(int(num_str))

                        # 重複を削除してソート
                        dependent_claim_numbers = sorted(set(dependent_claim_numbers))

                    claims_list.append(
                        {
                            "claim_number": claim_number,
                            "claim_text": claim_text,
                            "claim_type": claim_type,
                            "dependent_claim_numbers": dependent_claim_numbers,
                        }
                    )

        return claims_list

    @private
    def _extract_text_recursive(self, element: ET.Element) -> str:
        """
        要素とその子要素からテキストを再帰的に抽出する

        Args:
            element: XML要素

        Returns:
            抽出されたテキスト
        """

        parts = []
        # 要素のテキスト
        if element.text:
            parts.append(element.text.strip())

        # 子要素を再帰的に処理
        for child in element:
            # 下付き文字（Sub）、上付き文字（Sup）、改行（Br）、アンダーライン（U）などの処理
            if child.tag.endswith("Sub"):
                if child.text:
                    parts.append(child.text.strip())

            elif child.tag.endswith("Sup"):
                if child.text:
                    parts.append(child.text.strip())

            elif child.tag.endswith("Br"):
                parts.append("\n")

            elif child.tag.endswith("U"):
                # アンダーライン要素のテキストを抽出
                text = self._extract_text_recursive(child)
                if text:
                    parts.append(text)

            else:
                # その他の子要素を再帰的に処理
                text = self._extract_text_recursive(child)
                if text:
                    parts.append(text)

            # 要素の後のテキスト（tail）
            if child.tail:
                parts.append(child.tail.strip())

        return "".join(parts)

    @private
    def _extract_image_references(self, root: ET.Element) -> list[dict[str, str]]:
        """
        画像参照を抽出する

        Args:
            root: XMLルート要素

        Returns:
            画像参照のリスト [{"filename": "0007748603000001.tif", "category": "Drawing", ...}, ...]
        """

        image_refs = []
        # com:TableImage 要素を全て検索
        table_images = root.findall(".//com:TableImage", self._namespaces)
        for img in table_images:
            # ファイル名を取得
            filename_elem = img.find("com:FileName", self._namespaces)
            if filename_elem is None or not filename_elem.text:
                continue

            # カテゴリを取得（属性）
            category_attr_name = f"{{{self._namespaces['com']}}}imageContentCategory"
            category = img.get(category_attr_name, "Unknown")

            # テーブル番号を取得（属性）
            table_number_attr_name = f"{{{self._namespaces['com']}}}tableNumber"
            table_number = img.get(table_number_attr_name, "")

            # フォーマットを取得
            format_elem = img.find("com:ImageFormatCategory", self._namespaces)
            image_format = (
                format_elem.text.strip()
                if format_elem is not None and format_elem.text
                else "TIFF"
            )

            # 参照タグを生成（table_numberから）
            # 例: table_number="1" → "化1", table_number="2" → "化2"
            reference_tag = ""
            if table_number:
                # カテゴリに応じてタグを生成
                if category == "Drawing":
                    reference_tag = f"図{table_number}"
                elif category == "ChemicalFormula":
                    reference_tag = f"化{table_number}"
                else:
                    reference_tag = f"表{table_number}"

            image_refs.append(
                {
                    "filename": filename_elem.text.strip(),
                    "category": category,
                    "table_number": table_number,
                    "format": image_format,
                    "reference_tag": reference_tag,
                }
            )

        return image_refs

    @private
    def _extract_application_date(self, root: ET.Element) -> str | None:
        """
        出願日を抽出する

        Args:
            root: XMLルート要素

        Returns:
            出願日（YYYY-MM-DD形式）
        """

        filing_date_elem = root.find(
            ".//jppat:ApplicationIdentification/pat:FilingDate",
            self._namespaces,
        )
        if filing_date_elem is not None and filing_date_elem.text:
            return filing_date_elem.text.strip()

        return None

    @private
    def _extract_publication_date(self, root: ET.Element) -> str | None:
        """
        公開日を抽出する

        Args:
            root: XMLルート要素

        Returns:
            公開日（YYYY-MM-DD形式）
        """

        pub_date_elem = root.find(
            ".//jppat:PatentPublicationIdentification/com:PublicationDate",
            self._namespaces,
        )
        if pub_date_elem is not None and pub_date_elem.text:
            return pub_date_elem.text.strip()

        return None

    @private
    def _extract_registration_date(self, root: ET.Element) -> str | None:
        """
        登録日を抽出する

        Args:
            root: XMLルート要素

        Returns:
            登録日（YYYY-MM-DD形式）
        """

        reg_date_elem = root.find(".//com:RegistrationDate", self._namespaces)
        if reg_date_elem is not None and reg_date_elem.text:
            return reg_date_elem.text.strip()

        return None

    @private
    def _extract_applicant(self, root: ET.Element) -> str | None:
        """
        出願人を抽出する（複数の場合はカンマ区切り）

        Args:
            root: XMLルート要素

        Returns:
            出願人名
        """

        applicants = []
        applicant_elems = root.findall(".//jppat:Applicant", self._namespaces)
        for applicant in applicant_elems:
            name_elem = applicant.find(
                ".//jpcom:Contact/com:Name/com:EntityName",
                self._namespaces,
            )
            if name_elem is not None and name_elem.text:
                applicants.append(name_elem.text.strip())

        return ", ".join(applicants) if applicants else None

    @private
    def _extract_inventor(self, root: ET.Element) -> str | None:
        """
        発明者を抽出する（複数の場合はカンマ区切り）

        Args:
            root: XMLルート要素

        Returns:
            発明者名
        """

        inventors = []
        inventor_elems = root.findall(".//jppat:Inventor", self._namespaces)
        for inventor in inventor_elems:
            name_elem = inventor.find(
                ".//jpcom:Contact/com:Name/com:EntityName",
                self._namespaces,
            )
            if name_elem is not None and name_elem.text:
                inventors.append(name_elem.text.strip())

        return ", ".join(inventors) if inventors else None
