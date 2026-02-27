import xml.etree.ElementTree as ET

import pytest

from app.api.application.parsers.patent import JplatpatXmlParser


class TestJplatpatXmlParser:
    """
    テストクラス（J-PlatPat XMLパーサー）

    テスト内容:
    - XMLから特許情報を正しく抽出できること
    - 必須フィールドが欠損している場合にエラーが発生すること
    - XMLのパースに失敗した場合にエラーが発生すること
    """

    @pytest.fixture
    def parser(self) -> JplatpatXmlParser:
        """
        パーサーのインスタンスを返す
        """
        return JplatpatXmlParser()

    @pytest.fixture
    def sample_xml(self) -> str:
        """
        サンプルXMLを返す（実際のXML構造に準拠）
        """
        return """<?xml version="1.0" encoding="UTF-8"?>
<jppat:RegisteredPatentPublication xmlns:jpcom="http://www.jpo.go.jp/standards/XMLSchema/ST96/JPCommon"
                                   xmlns:jppat="http://www.jpo.go.jp/standards/XMLSchema/ST96/JPPatent"
                                   xmlns:com="http://www.wipo.int/standards/XMLSchema/ST96/Common"
                                   xmlns:pat="http://www.wipo.int/standards/XMLSchema/ST96/Patent">
   <com:IPOfficeCode>JP</com:IPOfficeCode>
   <jppat:RegisteredPatentPublicationBibliographicData com:languageCode="ja">
      <jppat:PatentPublicationIdentification>
         <com:IPOfficeCode>JP</com:IPOfficeCode>
         <pat:PublicationNumber>7748603</pat:PublicationNumber>
         <com:PublicationDate>2025-10-03</com:PublicationDate>
      </jppat:PatentPublicationIdentification>
      <pat:PlainLanguageDesignationText>特許公報(B2)</pat:PlainLanguageDesignationText>
      <com:RegistrationDate>2024-05-20</com:RegistrationDate>
      <jppat:ApplicationIdentification>
         <com:ApplicationNumber>
            <com:ApplicationNumberText>2019123456</com:ApplicationNumberText>
         </com:ApplicationNumber>
         <pat:FilingDate>2019-07-01</pat:FilingDate>
      </jppat:ApplicationIdentification>
      <pat:InventionTitle>暗色又は黒色層複合材の赤外線反射を増加させるためのフレーク状エフェクト顔料の使用</pat:InventionTitle>
      <jppat:RegisteredPatentPublicationPartyBag>
         <jppat:ApplicantsRegisteredPractitionersBag>
            <jppat:ApplicantRegisteredPractitionerBag>
               <jppat:Applicant>
                  <jpcom:Contact>
                     <com:Name>
                        <com:EntityName>株式会社テスト</com:EntityName>
                     </com:Name>
                  </jpcom:Contact>
               </jppat:Applicant>
            </jppat:ApplicantRegisteredPractitionerBag>
         </jppat:ApplicantsRegisteredPractitionersBag>
         <jppat:InventorBag>
            <jppat:Inventor>
               <jpcom:Contact>
                  <com:Name>
                     <com:EntityName>山田 太郎</com:EntityName>
                  </com:Name>
               </jpcom:Contact>
            </jppat:Inventor>
         </jppat:InventorBag>
      </jppat:RegisteredPatentPublicationPartyBag>
   </jppat:RegisteredPatentPublicationBibliographicData>
   <jppat:Description>
      <pat:TechnicalField>
         <com:P com:pNumber="0001">
本発明は、基材及び基材上のコーティングで構成される暗色又は黒色層複合材の赤外線反射を増加させるためのフレーク状エフェクト顔料の使用に関する。
</com:P>
      </pat:TechnicalField>
      <pat:BackgroundArt>
         <com:P com:pNumber="0002">
いわゆるＬｉＤＡＲシステムは、道路交通における光学的距離及び速度測定についてだけでなく、他の応用分野についても、近年頻繁に使用されている。
</com:P>
      </pat:BackgroundArt>
   </jppat:Description>
   <pat:Claims>
      <pat:Claim>
         <pat:ClaimNumber>1</pat:ClaimNumber>
         <pat:ClaimText>
基材及び前記基材上のコーティングで構成される暗色又は黒色層複合材の赤外線反射を増加させるためのフレーク状エフェクト顔料の使用。
</pat:ClaimText>
      </pat:Claim>
      <pat:Claim>
         <pat:ClaimNumber>2</pat:ClaimNumber>
         <pat:ClaimText>
互いに異なる少なくとも２つのフレーク状エフェクト顔料が、前記コーティング中に存在することを特徴とする、請求項１に記載の使用。
</pat:ClaimText>
      </pat:Claim>
   </pat:Claims>
</jppat:RegisteredPatentPublication>
"""

    def test_parse_success(
        self,
        parser: JplatpatXmlParser,
        sample_xml: str,
    ) -> None:
        """
        正常系-XMLパース成功

        Verifies that:
            - XMLから特許情報を正しく抽出できること
            - 全ての必須フィールドとオプションフィールドが抽出されること
        """
        # Act
        result = parser.parse(sample_xml)

        # Assert - 必須フィールド
        assert "patent_number" in result
        assert "patent_code" in result
        assert "title" in result
        assert "summary" in result
        assert "claims" in result

        # 登録特許（B2）の場合、patent_numberは「特許○○号」形式
        # patent_codeはGoogle Patents標準形式（JP + 番号 + Kind Code）
        assert result["patent_number"] == "特許7748603号"
        assert result["patent_code"] == "JP7748603B2"
        assert "暗色又は黒色層複合材の赤外線反射を増加させる" in result["title"]
        assert "本発明は" in result["summary"]
        assert "ＬｉＤＡＲシステム" in result["summary"]
        assert "【請求項1】" in result["claims"]
        assert "【請求項2】" in result["claims"]

        # Assert - 追加フィールド
        assert "kind_code" in result
        assert result["kind_code"] == "B2"

        assert "claims_list" in result
        assert len(result["claims_list"]) == 2

        assert "application_date" in result
        assert result["application_date"] == "2019-07-01"

        assert "publication_date" in result
        assert result["publication_date"] == "2025-10-03"

        assert "registration_date" in result
        assert result["registration_date"] == "2024-05-20"

        assert "applicant" in result
        assert result["applicant"] == "株式会社テスト"

        assert "inventor" in result
        assert result["inventor"] == "山田 太郎"

        assert "image_references" in result
        assert isinstance(result["image_references"], list)

    def test_extract_patent_number(
        self,
        parser: JplatpatXmlParser,
        sample_xml: str,
    ) -> None:
        """
        特許番号抽出のテスト

        Verifies that:
            - patent_numberが人間可読形式（特許○○号）であること
            - patent_codeが正規化形式（JP○○）であること
        """
        # Act
        result = parser.parse(sample_xml)

        # Assert
        assert result["patent_number"] == "特許7748603号"
        assert result["patent_code"] == "JP7748603B2"

    def test_extract_title(
        self,
        parser: JplatpatXmlParser,
        sample_xml: str,
    ) -> None:
        """
        タイトル抽出のテスト

        Verifies that:
            - タイトル（発明の名称）が正しく抽出されること
        """
        # Act
        result = parser.parse(sample_xml)

        # Assert
        assert len(result["title"]) > 0
        assert (
            "暗色又は黒色層複合材の赤外線反射を増加させるためのフレーク状エフェクト顔料の使用"
            == result["title"]
        )

    def test_extract_summary(
        self,
        parser: JplatpatXmlParser,
        sample_xml: str,
    ) -> None:
        """
        要約抽出のテスト

        Verifies that:
            - 技術分野と背景技術が結合されて抽出されること
        """
        # Act
        result = parser.parse(sample_xml)

        # Assert
        assert len(result["summary"]) > 0
        # 技術分野が含まれている
        assert "本発明は" in result["summary"]
        # 背景技術が含まれている
        assert "ＬｉＤＡＲシステム" in result["summary"]
        # 改行で結合されている
        assert "\n\n" in result["summary"]

    def test_extract_claims(
        self,
        parser: JplatpatXmlParser,
        sample_xml: str,
    ) -> None:
        """
        請求項抽出のテスト

        Verifies that:
            - 全ての請求項が抽出されること
            - 請求項番号が含まれること
        """
        # Act
        result = parser.parse(sample_xml)

        # Assert
        assert len(result["claims"]) > 0
        assert "【請求項1】" in result["claims"]
        assert "【請求項2】" in result["claims"]
        assert "基材及び前記基材上のコーティング" in result["claims"]

    def test_parse_missing_patent_number(
        self,
        parser: JplatpatXmlParser,
    ) -> None:
        """
        異常系-特許番号欠損

        Verifies that:
            - 特許番号が欠損している場合にエラーが発生すること
        """
        # Arrange
        xml_without_patent_number = """<?xml version="1.0" encoding="UTF-8"?>
<jppat:RegisteredPatentPublication xmlns:jpcom="http://www.jpo.go.jp/standards/XMLSchema/ST96/JPCommon"
                                   xmlns:jppat="http://www.jpo.go.jp/standards/XMLSchema/ST96/JPPatent"
                                   xmlns:com="http://www.wipo.int/standards/XMLSchema/ST96/Common"
                                   xmlns:pat="http://www.wipo.int/standards/XMLSchema/ST96/Patent">
   <com:IPOfficeCode>JP</com:IPOfficeCode>
   <jppat:RegisteredPatentPublicationBibliographicData com:languageCode="ja">
      <jppat:PatentPublicationIdentification>
         <com:IPOfficeCode>JP</com:IPOfficeCode>
      </jppat:PatentPublicationIdentification>
      <pat:InventionTitle>テストタイトル</pat:InventionTitle>
   </jppat:RegisteredPatentPublicationBibliographicData>
   <pat:Claims>
      <pat:Claim>
         <pat:ClaimNumber>1</pat:ClaimNumber>
         <pat:ClaimText>テスト請求項</pat:ClaimText>
      </pat:Claim>
   </pat:Claims>
</jppat:RegisteredPatentPublication>
"""

        # Act & Assert
        with pytest.raises(ValueError) as exc_info:
            parser.parse(xml_without_patent_number)

        assert "特許番号が見つかりませんでした" in str(exc_info.value)

    def test_parse_missing_title(
        self,
        parser: JplatpatXmlParser,
    ) -> None:
        """
        異常系-タイトル欠損

        Verifies that:
            - タイトルが欠損している場合にエラーが発生すること
        """
        # Arrange
        xml_without_title = """<?xml version="1.0" encoding="UTF-8"?>
<jppat:RegisteredPatentPublication xmlns:jpcom="http://www.jpo.go.jp/standards/XMLSchema/ST96/JPCommon"
                                   xmlns:jppat="http://www.jpo.go.jp/standards/XMLSchema/ST96/JPPatent"
                                   xmlns:com="http://www.wipo.int/standards/XMLSchema/ST96/Common"
                                   xmlns:pat="http://www.wipo.int/standards/XMLSchema/ST96/Patent">
   <com:IPOfficeCode>JP</com:IPOfficeCode>
   <jppat:RegisteredPatentPublicationBibliographicData com:languageCode="ja">
      <jppat:PatentPublicationIdentification>
         <com:IPOfficeCode>JP</com:IPOfficeCode>
         <pat:PublicationNumber>1234567</pat:PublicationNumber>
      </jppat:PatentPublicationIdentification>
   </jppat:RegisteredPatentPublicationBibliographicData>
   <pat:Claims>
      <pat:Claim>
         <pat:ClaimNumber>1</pat:ClaimNumber>
         <pat:ClaimText>テスト請求項</pat:ClaimText>
      </pat:Claim>
   </pat:Claims>
</jppat:RegisteredPatentPublication>
"""

        # Act & Assert
        with pytest.raises(ValueError) as exc_info:
            parser.parse(xml_without_title)

        assert "タイトルが見つかりませんでした" in str(exc_info.value)

    def test_parse_missing_claims(
        self,
        parser: JplatpatXmlParser,
    ) -> None:
        """
        異常系-請求項欠損

        Verifies that:
            - 請求項が欠損している場合にエラーが発生すること
        """
        # Arrange
        xml_without_claims = """<?xml version="1.0" encoding="UTF-8"?>
<jppat:RegisteredPatentPublication xmlns:jpcom="http://www.jpo.go.jp/standards/XMLSchema/ST96/JPCommon"
                                   xmlns:jppat="http://www.jpo.go.jp/standards/XMLSchema/ST96/JPPatent"
                                   xmlns:com="http://www.wipo.int/standards/XMLSchema/ST96/Common"
                                   xmlns:pat="http://www.wipo.int/standards/XMLSchema/ST96/Patent">
   <com:IPOfficeCode>JP</com:IPOfficeCode>
   <jppat:RegisteredPatentPublicationBibliographicData com:languageCode="ja">
      <jppat:PatentPublicationIdentification>
         <com:IPOfficeCode>JP</com:IPOfficeCode>
         <pat:PublicationNumber>1234567</pat:PublicationNumber>
      </jppat:PatentPublicationIdentification>
      <pat:InventionTitle>テストタイトル</pat:InventionTitle>
   </jppat:RegisteredPatentPublicationBibliographicData>
</jppat:RegisteredPatentPublication>
"""

        # Act & Assert
        with pytest.raises(ValueError) as exc_info:
            parser.parse(xml_without_claims)

        assert "請求項が見つかりませんでした" in str(exc_info.value)

    def test_parse_invalid_xml(
        self,
        parser: JplatpatXmlParser,
    ) -> None:
        """
        異常系-不正なXML

        Verifies that:
            - 不正なXMLをパースした場合にエラーが発生すること
        """
        # Arrange
        invalid_xml = "This is not a valid XML"

        # Act & Assert
        with pytest.raises(ET.ParseError):
            parser.parse(invalid_xml)

    def test_extract_kind_code(
        self,
        parser: JplatpatXmlParser,
        sample_xml: str,
    ) -> None:
        """
        公報種別抽出のテスト

        Verifies that:
            - 公報種別（KindCode）が正しく抽出されること
        """
        # Act
        result = parser.parse(sample_xml)

        # Assert
        assert "kind_code" in result
        assert result["kind_code"] == "B2"

    def test_extract_kind_code_missing(
        self,
        parser: JplatpatXmlParser,
    ) -> None:
        """
        正常系-公報種別が存在しない場合

        Verifies that:
            - 公報種別が存在しない場合でもエラーにならないこと
            - kind_codeがNoneであること
        """
        # Arrange
        xml_without_kind_code = """<?xml version="1.0" encoding="UTF-8"?>
<jppat:RegisteredPatentPublication xmlns:jpcom="http://www.jpo.go.jp/standards/XMLSchema/ST96/JPCommon"
                                   xmlns:jppat="http://www.jpo.go.jp/standards/XMLSchema/ST96/JPPatent"
                                   xmlns:com="http://www.wipo.int/standards/XMLSchema/ST96/Common"
                                   xmlns:pat="http://www.wipo.int/standards/XMLSchema/ST96/Patent">
   <com:IPOfficeCode>JP</com:IPOfficeCode>
   <jppat:RegisteredPatentPublicationBibliographicData com:languageCode="ja">
      <jppat:PatentPublicationIdentification>
         <com:IPOfficeCode>JP</com:IPOfficeCode>
         <pat:PublicationNumber>7748603</pat:PublicationNumber>
      </jppat:PatentPublicationIdentification>
      <pat:InventionTitle>テストタイトル</pat:InventionTitle>
   </jppat:RegisteredPatentPublicationBibliographicData>
   <pat:Claims>
      <pat:Claim>
         <pat:ClaimNumber>1</pat:ClaimNumber>
         <pat:ClaimText>テスト請求項</pat:ClaimText>
      </pat:Claim>
   </pat:Claims>
</jppat:RegisteredPatentPublication>
"""

        # Act
        result = parser.parse(xml_without_kind_code)

        # Assert
        assert "kind_code" in result
        assert result["kind_code"] is None

    def test_extract_claims_list(
        self,
        parser: JplatpatXmlParser,
        sample_xml: str,
    ) -> None:
        """
        個別請求項リスト抽出のテスト

        Verifies that:
            - 個別請求項が構造化データとして抽出されること
            - 独立請求項と従属請求項が正しく判定されること
            - 従属請求項番号が正しく抽出されること
        """
        # Act
        result = parser.parse(sample_xml)

        # Assert
        assert "claims_list" in result
        claims_list = result["claims_list"]
        assert len(claims_list) == 2

        # 請求項1（独立請求項）
        claim1 = claims_list[0]
        assert claim1["claim_number"] == "1"
        assert "基材及び前記基材上のコーティング" in claim1["claim_text"]
        assert claim1["claim_type"] == "independent"
        assert claim1["dependent_claim_numbers"] == []

        # 請求項2（従属請求項）
        claim2 = claims_list[1]
        assert claim2["claim_number"] == "2"
        assert "請求項１に記載の使用" in claim2["claim_text"]
        assert claim2["claim_type"] == "dependent"
        assert claim2["dependent_claim_numbers"] == [1]

    def test_extract_dates(
        self,
        parser: JplatpatXmlParser,
        sample_xml: str,
    ) -> None:
        """
        日付情報抽出のテスト

        Verifies that:
            - 出願日、公開日、登録日が正しく抽出されること
        """
        # Act
        result = parser.parse(sample_xml)

        # Assert
        assert "application_date" in result
        assert result["application_date"] == "2019-07-01"

        assert "publication_date" in result
        assert result["publication_date"] == "2025-10-03"

        assert "registration_date" in result
        assert result["registration_date"] == "2024-05-20"

    def test_extract_dates_missing(
        self,
        parser: JplatpatXmlParser,
    ) -> None:
        """
        正常系-日付情報が存在しない場合

        Verifies that:
            - 日付情報が存在しない場合でもエラーにならないこと
            - 各日付フィールドがNoneであること
        """
        # Arrange
        xml_without_dates = """<?xml version="1.0" encoding="UTF-8"?>
<jppat:RegisteredPatentPublication xmlns:jpcom="http://www.jpo.go.jp/standards/XMLSchema/ST96/JPCommon"
                                   xmlns:jppat="http://www.jpo.go.jp/standards/XMLSchema/ST96/JPPatent"
                                   xmlns:com="http://www.wipo.int/standards/XMLSchema/ST96/Common"
                                   xmlns:pat="http://www.wipo.int/standards/XMLSchema/ST96/Patent">
   <com:IPOfficeCode>JP</com:IPOfficeCode>
   <jppat:RegisteredPatentPublicationBibliographicData com:languageCode="ja">
      <jppat:PatentPublicationIdentification>
         <com:IPOfficeCode>JP</com:IPOfficeCode>
         <pat:PublicationNumber>7748603</pat:PublicationNumber>
      </jppat:PatentPublicationIdentification>
      <pat:InventionTitle>テストタイトル</pat:InventionTitle>
   </jppat:RegisteredPatentPublicationBibliographicData>
   <pat:Claims>
      <pat:Claim>
         <pat:ClaimNumber>1</pat:ClaimNumber>
         <pat:ClaimText>テスト請求項</pat:ClaimText>
      </pat:Claim>
   </pat:Claims>
</jppat:RegisteredPatentPublication>
"""

        # Act
        result = parser.parse(xml_without_dates)

        # Assert
        assert result["application_date"] is None
        assert result["publication_date"] is None
        assert result["registration_date"] is None

    def test_extract_applicant_and_inventor(
        self,
        parser: JplatpatXmlParser,
        sample_xml: str,
    ) -> None:
        """
        出願人・発明者抽出のテスト

        Verifies that:
            - 出願人名が正しく抽出されること
            - 発明者名が正しく抽出されること
        """
        # Act
        result = parser.parse(sample_xml)

        # Assert
        assert "applicant" in result
        assert result["applicant"] == "株式会社テスト"

        assert "inventor" in result
        assert result["inventor"] == "山田 太郎"

    def test_extract_applicant_and_inventor_missing(
        self, parser: JplatpatXmlParser
    ) -> None:
        """
        正常系-出願人・発明者が存在しない場合

        Verifies that:
            - 出願人・発明者が存在しない場合でもエラーにならないこと
            - 各フィールドがNoneであること
        """
        # Arrange
        xml_without_parties = """<?xml version="1.0" encoding="UTF-8"?>
<jppat:RegisteredPatentPublication xmlns:jpcom="http://www.jpo.go.jp/standards/XMLSchema/ST96/JPCommon"
                                   xmlns:jppat="http://www.jpo.go.jp/standards/XMLSchema/ST96/JPPatent"
                                   xmlns:com="http://www.wipo.int/standards/XMLSchema/ST96/Common"
                                   xmlns:pat="http://www.wipo.int/standards/XMLSchema/ST96/Patent">
   <com:IPOfficeCode>JP</com:IPOfficeCode>
   <jppat:RegisteredPatentPublicationBibliographicData com:languageCode="ja">
      <jppat:PatentPublicationIdentification>
         <com:IPOfficeCode>JP</com:IPOfficeCode>
         <pat:PublicationNumber>7748603</pat:PublicationNumber>
      </jppat:PatentPublicationIdentification>
      <pat:InventionTitle>テストタイトル</pat:InventionTitle>
   </jppat:RegisteredPatentPublicationBibliographicData>
   <pat:Claims>
      <pat:Claim>
         <pat:ClaimNumber>1</pat:ClaimNumber>
         <pat:ClaimText>テスト請求項</pat:ClaimText>
      </pat:Claim>
   </pat:Claims>
</jppat:RegisteredPatentPublication>
"""

        # Act
        result = parser.parse(xml_without_parties)

        # Assert
        assert result["applicant"] is None
        assert result["inventor"] is None

    def test_extract_image_references_empty(
        self, parser: JplatpatXmlParser, sample_xml: str
    ) -> None:
        """
        画像参照抽出のテスト（画像なし）

        Verifies that:
            - 画像参照が存在しない場合、空のリストが返されること
        """
        # Act
        result = parser.parse(sample_xml)

        # Assert
        assert "image_references" in result
        assert isinstance(result["image_references"], list)
        assert len(result["image_references"]) == 0

    def test_parse_empty_summary(self, parser: JplatpatXmlParser) -> None:
        """
        正常系-要約が空

        Verifies that:
            - 要約が空の場合でも処理が継続されること
        """
        # Arrange
        xml_without_summary = """<?xml version="1.0" encoding="UTF-8"?>
<jppat:RegisteredPatentPublication xmlns:jpcom="http://www.jpo.go.jp/standards/XMLSchema/ST96/JPCommon"
                                   xmlns:jppat="http://www.jpo.go.jp/standards/XMLSchema/ST96/JPPatent"
                                   xmlns:com="http://www.wipo.int/standards/XMLSchema/ST96/Common"
                                   xmlns:pat="http://www.wipo.int/standards/XMLSchema/ST96/Patent">
   <com:IPOfficeCode>JP</com:IPOfficeCode>
   <jppat:RegisteredPatentPublicationBibliographicData com:languageCode="ja">
      <jppat:PatentPublicationIdentification>
         <com:IPOfficeCode>JP</com:IPOfficeCode>
         <pat:PublicationNumber>1234567</pat:PublicationNumber>
      </jppat:PatentPublicationIdentification>
      <pat:InventionTitle>テストタイトル</pat:InventionTitle>
   </jppat:RegisteredPatentPublicationBibliographicData>
   <pat:Claims>
      <pat:Claim>
         <pat:ClaimNumber>1</pat:ClaimNumber>
         <pat:ClaimText>テスト請求項</pat:ClaimText>
      </pat:Claim>
   </pat:Claims>
</jppat:RegisteredPatentPublication>
"""

        # Act
        result = parser.parse(xml_without_summary)

        # Assert
        assert result["summary"] == ""
        # Kind Codeがない場合はフォールバック（Kind Codeなし）
        assert result["patent_number"] == "JP1234567"
        assert result["patent_code"] == "JP1234567"  # Kind Codeがない場合
        assert result["title"] == "テストタイトル"
        assert "【請求項1】" in result["claims"]

    def test_parse_publication_patent(
        self,
        parser: JplatpatXmlParser,
    ) -> None:
        """
        正常系-公開特許（A系）のパース

        Verifies that:
            - 公開特許の場合、patent_numberが「特開YYYY-NNNNNN」形式になること
        """
        # Arrange
        xml_publication = """<?xml version="1.0" encoding="UTF-8"?>
<jppat:RegisteredPatentPublication xmlns:jpcom="http://www.jpo.go.jp/standards/XMLSchema/ST96/JPCommon"
                                   xmlns:jppat="http://www.jpo.go.jp/standards/XMLSchema/ST96/JPPatent"
                                   xmlns:com="http://www.wipo.int/standards/XMLSchema/ST96/Common"
                                   xmlns:pat="http://www.wipo.int/standards/XMLSchema/ST96/Patent">
   <com:IPOfficeCode>JP</com:IPOfficeCode>
   <jppat:RegisteredPatentPublicationBibliographicData com:languageCode="ja">
      <jppat:PatentPublicationIdentification>
         <com:IPOfficeCode>JP</com:IPOfficeCode>
         <pat:PublicationNumber>2005132889</pat:PublicationNumber>
         <com:PublicationDate>2005-05-26</com:PublicationDate>
      </jppat:PatentPublicationIdentification>
      <pat:PlainLanguageDesignationText>公開特許公報(A)</pat:PlainLanguageDesignationText>
      <pat:InventionTitle>テスト発明</pat:InventionTitle>
   </jppat:RegisteredPatentPublicationBibliographicData>
   <pat:Claims>
      <pat:Claim>
         <pat:ClaimNumber>1</pat:ClaimNumber>
         <pat:ClaimText>テスト請求項</pat:ClaimText>
      </pat:Claim>
   </pat:Claims>
</jppat:RegisteredPatentPublication>
"""

        # Act
        result = parser.parse(xml_publication)

        # Assert
        assert result["patent_number"] == "特開2005-132889"
        assert result["patent_code"] == "JP2005132889A"
        assert result["kind_code"] == "A"
