"""
PatentPdfIngester のメタデータ統合テスト

メタデータCSVを使用したPDF投入処理の統合テストです。
"""

import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.utils import PatentMetadataLoader


class TestPatentPdfIngesterWithMetadata:
    """PatentPdfIngester のメタデータ統合テスト"""

    @pytest.fixture
    def sample_csv_content(self):
        """サンプルCSVコンテンツ"""
        return """文献番号,出願番号,出願日,公知日,発明の名称,出願人/権利者,FI,公開番号,公告番号,登録番号,審判番号,その他,ステージ,イベント詳細,文献URL
特開2025-036041,特願2024-048472,2024/03/25,2025/03/14,感光性樹脂積層体及びその適用,長春人造樹脂廠股▲分▼有限公司,G03F7/004,特開2025-036041,,特許7759425,,,特許 有効,登録公報の発行,https://www.j-platpat.inpit.go.jp/c1801/PU/JP-2025-036041/11/ja
特開2025-026431,特願2024-165848,2024/10/10,2025/02/21,樹脂組成物,住友化学株式会社,C08L67/00,特開2025-026431,,,,,出願 審査中,,https://www.j-platpat.inpit.go.jp/c1801/PU/JP-2025-026431/11/ja
"""

    @pytest.fixture
    def temp_csv_file(self, sample_csv_content):
        """一時CSVファイルを作成"""
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8-sig",
            suffix=".csv",
            delete=False,
        ) as f:
            f.write(sample_csv_content)
            temp_path = f.name

        yield temp_path

        # クリーンアップ
        Path(temp_path).unlink(missing_ok=True)

    def test_metadata_loader_integration(self, temp_csv_file):
        """PatentMetadataLoader の統合テスト"""
        loader = PatentMetadataLoader(temp_csv_file)

        # JP2025036041A で検索
        metadata = loader.get_metadata("JP2025036041A")

        assert metadata is not None
        assert metadata["文献番号"] == "特開2025-036041"
        assert metadata["出願人/権利者"] == "長春人造樹脂廠股▲分▼有限公司"
        assert metadata["発明の名称"] == "感光性樹脂積層体及びその適用"

        # 日付パース
        application_date = loader.parse_date(metadata.get("出願日", ""))
        publication_date = loader.parse_date(metadata.get("公知日", ""))

        assert application_date == "2024-03-25T00:00:00Z"
        assert publication_date == "2025-03-14T00:00:00Z"

    def test_metadata_matching_with_multiple_formats(self, temp_csv_file):
        """複数の特許番号フォーマットでのマッチングテスト"""
        loader = PatentMetadataLoader(temp_csv_file)

        # 同一特許を異なるフォーマットで検索
        metadata_a = loader.get_metadata("JP2025036041A")  # 公開番号
        metadata_b = loader.get_metadata("JP7759425B2")    # 登録番号

        # どちらも同じ特許のメタデータを取得できる
        assert metadata_a is not None
        assert metadata_b is not None
        assert metadata_a["出願人/権利者"] == metadata_b["出願人/権利者"]

    def test_metadata_not_found(self, temp_csv_file):
        """メタデータが見つからない場合のテスト"""
        loader = PatentMetadataLoader(temp_csv_file)

        # 存在しない特許番号で検索
        metadata = loader.get_metadata("JP9999999999A")

        assert metadata is None

    @pytest.mark.asyncio
    @patch("scripts.data.ingestion.patent_pdf_ingester.fitz.open")
    async def test_extract_patent_data_with_metadata(self, mock_fitz_open, temp_csv_file):
        """
        メタデータCSVを使用したPDFデータ抽出のテスト

        PatentPdfIngester の _extract_patent_data_from_pdf メソッドを
        モックを使ってテストします。
        """
        from app.api.infra.services import PatentNumberExtractor
        from scripts.data.ingestion.patent_pdf_ingester import PatentPdfIngester

        # PyMuPDFのモック設定
        mock_doc = MagicMock()
        mock_page = MagicMock()
        mock_page.get_text.return_value = "サンプル特許文書のテキスト"
        mock_doc.__iter__ = MagicMock(return_value=iter([mock_page]))
        mock_doc.close = MagicMock()
        mock_fitz_open.return_value = mock_doc

        # モッククライアント作成
        container_client = MagicMock()
        search_client = MagicMock()
        openai_adapter = MagicMock()
        patent_number_extractor = PatentNumberExtractor()

        # Ingester 作成（メタデータCSV付き）
        ingester = PatentPdfIngester(
            container_client=container_client,
            search_client=search_client,
            openai_adapter=openai_adapter,
            patent_number_extractor=patent_number_extractor,
            metadata_csv_path=temp_csv_file,
            prefix="test/",
        )

        # メタデータローダーが正しく初期化されているか確認
        assert ingester._metadata_loader is not None
        assert ingester._metadata_loader.total_records == 2

        # ダミーPDFバイナリ
        pdf_binary = b"%PDF-1.4\n%%EOF"

        # _extract_patent_data_from_pdf を呼び出し
        patent_data = await ingester._extract_patent_data_from_pdf(
            pdf_binary=pdf_binary,
            patent_code="JP2025036041A",
            patent_number="特開2025-036041",
        )

        # メタデータが補完されていることを確認
        assert patent_data["patent_code"] == "JP2025036041A"
        assert patent_data["patent_number"] == "特開2025-036041"
        assert patent_data["applicant"] == "長春人造樹脂廠股▲分▼有限公司"
        assert patent_data["application_date"] == "2024-03-25T00:00:00Z"
        assert patent_data["publication_date"] == "2025-03-14T00:00:00Z"
        assert patent_data["registration_date"] is None  # 今回は未実装

    @pytest.mark.asyncio
    @patch("scripts.data.ingestion.patent_pdf_ingester.fitz.open")
    async def test_extract_patent_data_without_metadata_match(self, mock_fitz_open, temp_csv_file):
        """
        メタデータCSVにマッチしない場合のテスト

        CSVにない特許番号の場合、メタデータフィールドは None になる。
        """
        from app.api.infra.services import PatentNumberExtractor
        from scripts.data.ingestion.patent_pdf_ingester import PatentPdfIngester

        # PyMuPDFのモック設定
        mock_doc = MagicMock()
        mock_page = MagicMock()
        mock_page.get_text.return_value = "サンプル特許文書のテキスト"
        mock_doc.__iter__ = MagicMock(return_value=iter([mock_page]))
        mock_doc.close = MagicMock()
        mock_fitz_open.return_value = mock_doc

        # モッククライアント作成
        container_client = MagicMock()
        search_client = MagicMock()
        openai_adapter = MagicMock()
        patent_number_extractor = PatentNumberExtractor()

        # Ingester 作成（メタデータCSV付き）
        ingester = PatentPdfIngester(
            container_client=container_client,
            search_client=search_client,
            openai_adapter=openai_adapter,
            patent_number_extractor=patent_number_extractor,
            metadata_csv_path=temp_csv_file,
            prefix="test/",
        )

        # ダミーPDFバイナリ
        pdf_binary = b"%PDF-1.4\n%%EOF"

        # CSVにない特許番号で呼び出し
        patent_data = await ingester._extract_patent_data_from_pdf(
            pdf_binary=pdf_binary,
            patent_code="JP9999999999A",
            patent_number="特開9999-999999",
        )

        # メタデータは None のまま
        assert patent_data["patent_code"] == "JP9999999999A"
        assert patent_data["applicant"] is None
        assert patent_data["application_date"] is None
        assert patent_data["publication_date"] is None

    @pytest.mark.asyncio
    @patch("scripts.data.ingestion.patent_pdf_ingester.fitz.open")
    async def test_extract_patent_data_without_csv(self, mock_fitz_open):
        """
        メタデータCSVなしの場合のテスト（従来通りの動作）
        """
        from app.api.infra.services import PatentNumberExtractor
        from scripts.data.ingestion.patent_pdf_ingester import PatentPdfIngester

        # PyMuPDFのモック設定
        mock_doc = MagicMock()
        mock_page = MagicMock()
        mock_page.get_text.return_value = "サンプル特許文書のテキスト"
        mock_doc.__iter__ = MagicMock(return_value=iter([mock_page]))
        mock_doc.close = MagicMock()
        mock_fitz_open.return_value = mock_doc

        # モッククライアント作成
        container_client = MagicMock()
        search_client = MagicMock()
        openai_adapter = MagicMock()
        patent_number_extractor = PatentNumberExtractor()

        # Ingester 作成（メタデータCSVなし）
        ingester = PatentPdfIngester(
            container_client=container_client,
            search_client=search_client,
            openai_adapter=openai_adapter,
            patent_number_extractor=patent_number_extractor,
            metadata_csv_path=None,  # CSVなし
            prefix="test/",
        )

        # メタデータローダーが初期化されていないことを確認
        assert ingester._metadata_loader is None

        # ダミーPDFバイナリ
        pdf_binary = b"%PDF-1.4\n%%EOF"

        # 呼び出し
        patent_data = await ingester._extract_patent_data_from_pdf(
            pdf_binary=pdf_binary,
            patent_code="JP2025036041A",
            patent_number="特開2025-036041",
        )

        # メタデータは全て None（従来通り）
        assert patent_data["patent_code"] == "JP2025036041A"
        assert patent_data["applicant"] is None
        assert patent_data["application_date"] is None
        assert patent_data["publication_date"] is None

    def test_invalid_csv_path(self):
        """
        無効なCSVパスの場合のテスト（ベストエフォート）
        """
        from app.api.infra.services import PatentNumberExtractor
        from scripts.data.ingestion.patent_pdf_ingester import PatentPdfIngester

        # モッククライアント作成
        container_client = MagicMock()
        search_client = MagicMock()
        openai_adapter = MagicMock()
        patent_number_extractor = PatentNumberExtractor()

        # 存在しないCSVパスを指定
        ingester = PatentPdfIngester(
            container_client=container_client,
            search_client=search_client,
            openai_adapter=openai_adapter,
            patent_number_extractor=patent_number_extractor,
            metadata_csv_path="/non/existent/path.csv",
            prefix="test/",
        )

        # メタデータローダーは初期化されない（エラーを握りつぶす）
        assert ingester._metadata_loader is None
