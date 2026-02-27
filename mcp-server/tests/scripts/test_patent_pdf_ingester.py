"""
PatentPdfIngester のテスト
"""

from unittest.mock import MagicMock

import pytest

from scripts.data.ingestion.patent_pdf_ingester import PatentPdfIngester


class TestPatentPdfIngester:
    """PatentPdfIngester のテスト"""

    @pytest.fixture
    def mock_container_client(self):
        """Mock Container Client"""
        mock = MagicMock()
        return mock

    @pytest.fixture
    def mock_search_client(self):
        """Mock Search Client"""
        mock = MagicMock()
        return mock

    @pytest.fixture
    def mock_openai_adapter(self):
        """Mock OpenAI Adapter"""
        mock = MagicMock()
        return mock

    @pytest.fixture
    def mock_patent_number_extractor(self):
        """Mock Patent Number Extractor"""
        mock = MagicMock()
        return mock

    @pytest.fixture
    def ingester(
        self,
        mock_container_client,
        mock_search_client,
        mock_openai_adapter,
        mock_patent_number_extractor,
    ):
        """PatentPdfIngester instance"""
        return PatentPdfIngester(
            container_client=mock_container_client,
            search_client=mock_search_client,
            openai_adapter=mock_openai_adapter,
            patent_number_extractor=mock_patent_number_extractor,
            prefix="v2/pdfs/",
            batch_size=1000,
            skip_existing=False,
            max_files=None,
            force_reimport=False,
            max_concurrent=5,
            start_index=None,
            end_index=None,
        )

    def test_init_success(self, ingester):
        """
        正常系: 初期化が正常に完了する

        Args:
            ingester: PatentPdfIngester instance

        Returns:
            None
        """
        assert ingester._prefix == "v2/pdfs/"
        assert ingester._batch_size == 1000
        assert ingester._skip_existing is False
        assert ingester._max_files is None
        assert ingester._force_reimport is False
        assert ingester._max_concurrent == 5
        assert ingester._start_index is None
        assert ingester._end_index is None

        # 統計の確認
        assert ingester._stats["total_files"] == 0
        assert ingester._stats["processed_files"] == 0
        assert ingester._stats["skipped_files"] == 0
        assert ingester._stats["failed_files"] == 0
        assert ingester._stats["ingested_documents"] == 0

        # エラーログの確認
        assert len(ingester._error_log) == 0

    def test_init_with_custom_parameters(
        self,
        mock_container_client,
        mock_search_client,
        mock_openai_adapter,
        mock_patent_number_extractor,
    ):
        """
        正常系: カスタムパラメータでの初期化

        Returns:
            None
        """
        ingester = PatentPdfIngester(
            container_client=mock_container_client,
            search_client=mock_search_client,
            openai_adapter=mock_openai_adapter,
            patent_number_extractor=mock_patent_number_extractor,
            prefix="v3/pdfs/clearance/",
            batch_size=500,
            skip_existing=True,
            max_files=100,
            force_reimport=True,
            max_concurrent=10,
            start_index=1,
            end_index=50,
        )

        assert ingester._prefix == "v3/pdfs/clearance/"
        assert ingester._batch_size == 500
        assert ingester._skip_existing is True
        assert ingester._max_files == 100
        assert ingester._force_reimport is True
        assert ingester._max_concurrent == 10
        assert ingester._start_index == 1
        assert ingester._end_index == 50

    def test_extract_title_from_text(self, ingester):
        """
        正常系: テキストからタイトルを抽出

        Args:
            ingester: PatentPdfIngester instance

        Returns:
            None
        """
        text = "\n\n発明の名称\n\n樹脂組成物\n\n背景技術..."
        title = ingester._extract_title_from_text(text)

        # タイトルが正常に抽出される
        assert len(title) > 0
        assert title != "タイトル不明"

    def test_extract_title_from_text_empty(self, ingester):
        """
        異常系: 空のテキストからタイトル抽出

        Args:
            ingester: PatentPdfIngester instance

        Returns:
            None
        """
        text = ""
        title = ingester._extract_title_from_text(text)

        # デフォルト値が返される
        assert title == "タイトル未抽出"

    def test_extract_summary_from_text(self, ingester):
        """
        正常系: テキストから要約を抽出

        Args:
            ingester: PatentPdfIngester instance

        Returns:
            None
        """
        text = "背景技術...\n【課題】本発明は...\n効果..."
        summary = ingester._extract_summary_from_text(text)

        # 要約が抽出される
        assert "課題" in summary

    def test_extract_summary_from_text_no_section(self, ingester):
        """
        正常系: 要約セクションが存在しない場合のデフォルト処理

        Args:
            ingester: PatentPdfIngester instance

        Returns:
            None
        """
        text = "本発明は樹脂組成物に関する" * 20
        summary = ingester._extract_summary_from_text(text)

        # 先頭500文字が返される
        assert len(summary) <= 500

    def test_extract_claims_from_text(self, ingester):
        """
        正常系: テキストから請求項を抽出

        Args:
            ingester: PatentPdfIngester instance

        Returns:
            None
        """
        text = "背景技術...\n【請求項1】樹脂組成物...\n【発明の詳細な説明】実施例..."
        claims = ingester._extract_claims_from_text(text)

        # 請求項セクションが抽出される
        assert "請求項" in claims
        assert "実施例" not in claims

    def test_extract_claims_from_text_no_section(self, ingester):
        """
        正常系: 請求項セクションが存在しない場合

        Args:
            ingester: PatentPdfIngester instance

        Returns:
            None
        """
        text = "背景技術のみの文書"
        claims = ingester._extract_claims_from_text(text)

        # 空文字が返される
        assert claims == ""

    @pytest.mark.asyncio
    async def test_check_patent_exists_in_index_exists(
        self, ingester, mock_search_client
    ):
        """
        正常系: インデックスに特許が存在する場合

        Args:
            ingester: PatentPdfIngester instance
            mock_search_client: Mock Search Client

        Returns:
            None
        """
        # Mock: search_clientが1件の結果を返す
        mock_result = MagicMock()
        mock_search_client.search.return_value = [mock_result]

        exists = await ingester._check_patent_exists_in_index("JP2024123456A")

        assert exists is True

    @pytest.mark.asyncio
    async def test_check_patent_exists_in_index_not_exists(
        self, ingester, mock_search_client
    ):
        """
        正常系: インデックスに特許が存在しない場合

        Args:
            ingester: PatentPdfIngester instance
            mock_search_client: Mock Search Client

        Returns:
            None
        """
        # Mock: search_clientが0件の結果を返す
        mock_search_client.search.return_value = []

        exists = await ingester._check_patent_exists_in_index("JP2024123456A")

        assert exists is False

    @pytest.mark.asyncio
    async def test_should_process_file_force_reimport(self, ingester):
        """
        正常系: 強制再インポートの場合は常に処理

        Args:
            ingester: PatentPdfIngester instance

        Returns:
            None
        """
        ingester._force_reimport = True

        should_process, reason = await ingester._should_process_file("JP2024123456A")

        assert should_process is True
        assert reason == "force_reimport"

    @pytest.mark.asyncio
    async def test_should_process_file_already_exists(
        self, ingester, mock_search_client
    ):
        """
        正常系: インデックスに既に存在する場合はスキップ

        Args:
            ingester: PatentPdfIngester instance
            mock_search_client: Mock Search Client

        Returns:
            None
        """
        ingester._force_reimport = False

        # Mock: search_clientが1件の結果を返す（既存）
        mock_result = MagicMock()
        mock_search_client.search.return_value = [mock_result]

        should_process, reason = await ingester._should_process_file("JP2024123456A")

        assert should_process is False
        assert reason == "already_exists"

    @pytest.mark.asyncio
    async def test_should_process_file_new_file(self, ingester, mock_search_client):
        """
        正常系: 新規ファイルの場合は処理

        Args:
            ingester: PatentPdfIngester instance
            mock_search_client: Mock Search Client

        Returns:
            None
        """
        ingester._force_reimport = False

        # Mock: search_clientが0件の結果を返す（新規）
        mock_search_client.search.return_value = []

        should_process, reason = await ingester._should_process_file("JP2024123456A")

        assert should_process is True
        assert reason == "new_file"

    @pytest.mark.asyncio
    async def test_download_pdf(self, ingester, mock_container_client):
        """
        正常系: PDFファイルのダウンロード

        Args:
            ingester: PatentPdfIngester instance
            mock_container_client: Mock Container Client

        Returns:
            None
        """
        # Mock: Blob Clientがバイナリデータを返す
        mock_blob_client = MagicMock()
        mock_download_stream = MagicMock()
        mock_download_stream.readall.return_value = b"PDF binary data"
        mock_blob_client.download_blob.return_value = mock_download_stream

        mock_container_client.get_blob_client.return_value = mock_blob_client

        pdf_binary = await ingester._download_pdf("v2/pdfs/JP2024123456A.pdf")

        assert pdf_binary == b"PDF binary data"
        mock_container_client.get_blob_client.assert_called_once_with(
            "v2/pdfs/JP2024123456A.pdf"
        )

    @pytest.mark.asyncio
    async def test_create_document(self, ingester):
        """
        正常系: Azure AI Search用ドキュメントの作成

        Args:
            ingester: PatentPdfIngester instance

        Returns:
            None
        """
        patent_data = {
            "patent_number": "特許7748603号",
            "patent_code": "JP7748603B2",
            "title": "樹脂組成物",
            "summary": "本発明は樹脂組成物に関する",
            "claims": "【請求項1】樹脂組成物...",
            "applicant": None,
            "inventor": None,
            "application_date": None,
            "publication_date": None,
            "registration_date": None,
            "kind_code": "B2",
        }
        vector = [0.1] * 1536  # 1536次元ベクトル

        document = await ingester._create_document(patent_data, vector)

        assert document["id"] == "jp7748603b2"
        assert document["patent_number"] == "特許7748603号"
        assert document["patent_code"] == "JP7748603B2"
        assert document["title"] == "樹脂組成物"
        assert document["summary"] == "本発明は樹脂組成物に関する"
        assert document["claims"] == "【請求項1】樹脂組成物..."
        assert document["kind_code"] == "B2"
        assert document["content_vector"] == vector
        assert document["claims_detail"] == []
        assert document["claim_images"] == []

    def test_print_summary_no_errors(self, ingester, caplog):
        """
        正常系: エラーなしの場合のサマリー出力

        Args:
            ingester: PatentPdfIngester instance
            caplog: pytest capture log fixture

        Returns:
            None
        """
        ingester._stats = {
            "total_files": 100,
            "processed_files": 95,
            "skipped_files": 3,
            "failed_files": 2,
            "ingested_documents": 95,
        }

        with caplog.at_level("INFO"):
            ingester._print_summary(elapsed_time=125.43)

        # ログ確認
        assert "処理完了" in caplog.text
        assert "対象ファイル数: 100件" in caplog.text
        assert "処理成功: 95件" in caplog.text
        assert "スキップ: 3件" in caplog.text
        assert "失敗: 2件" in caplog.text
        assert "投入完了: 95件" in caplog.text

    def test_print_summary_with_errors(self, ingester, caplog):
        """
        正常系: エラーありの場合のサマリー出力

        Args:
            ingester: PatentPdfIngester instance
            caplog: pytest capture log fixture

        Returns:
            None
        """
        ingester._stats = {
            "total_files": 10,
            "processed_files": 8,
            "skipped_files": 0,
            "failed_files": 2,
            "ingested_documents": 8,
        }
        ingester._error_log = [
            {"file": "v2/pdfs/file1.pdf", "error": "Error 1"},
            {"file": "v2/pdfs/file2.pdf", "error": "Error 2"},
        ]

        with caplog.at_level("ERROR"):
            ingester._print_summary(elapsed_time=10.5)

        # エラーログ確認
        assert "エラーログ (2件)" in caplog.text
        assert "v2/pdfs/file1.pdf" in caplog.text
        assert "Error 1" in caplog.text
