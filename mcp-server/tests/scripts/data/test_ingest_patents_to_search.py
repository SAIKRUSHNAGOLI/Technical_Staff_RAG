from unittest.mock import AsyncMock

import pytest

from scripts.data.ingestion import PatentSearchIngester, dependencies


class TestPatentSearchIngester:
    @pytest.fixture
    def mock_container_client(self, mocker):
        mock = mocker.MagicMock()
        mock.list_blobs.return_value = []
        return mock

    @pytest.fixture
    def mock_search_client(self, mocker):
        mock = mocker.MagicMock()
        mock.get_document.return_value = None
        mock.upload_documents.return_value = []
        return mock

    @pytest.fixture
    def mock_openai_adapter(self, mocker):
        mock = mocker.MagicMock()
        mock.generate_embeddings = AsyncMock(return_value=[[0.1] * 1536])
        return mock

    @pytest.fixture
    def mock_xml_parser(self, mocker):
        return mocker.MagicMock()

    @pytest.fixture
    def ingester(
        self,
        mock_container_client,
        mock_search_client,
        mock_openai_adapter,
        mock_xml_parser,
    ):
        return PatentSearchIngester(
            container_client=mock_container_client,
            search_client=mock_search_client,
            openai_adapter=mock_openai_adapter,
            xml_parser=mock_xml_parser,
            prefix="test/",
            batch_size=10,
            skip_existing=False,
            max_files=None,
            force_reimport=False,
        )

    def test_init_success(
        self,
        ingester,
        mock_container_client,
    ) -> None:
        """
        正常系: init_success

        - 初期化が正常に完了する

        Args:
            ingester: PatentSearchIngester
            mock_container_client: Mock
        """
        assert ingester._container_client == mock_container_client
        assert ingester._prefix == "test/"
        assert ingester._batch_size == 10
        assert ingester._skip_existing is False

    def test_init_with_custom_parameters(
        self,
        mock_container_client,
        mock_search_client,
        mock_openai_adapter,
        mock_xml_parser,
    ) -> None:
        """
        正常系: init_with_custom_parameters

        - カスタムパラメータで初期化できる

        Args:
            mock_container_client: Mock
            mock_search_client: Mock
            mock_openai_adapter: Mock
            mock_xml_parser: Mock
        """

        ingester = PatentSearchIngester(
            container_client=mock_container_client,
            search_client=mock_search_client,
            openai_adapter=mock_openai_adapter,
            xml_parser=mock_xml_parser,
            prefix="custom/",
            batch_size=500,
            skip_existing=True,
            max_files=100,
            force_reimport=True,
        )
        assert ingester._prefix == "custom/"
        assert ingester._batch_size == 500
        assert ingester._skip_existing is True
        assert ingester._max_files == 100
        assert ingester._force_reimport is True

    @pytest.mark.asyncio
    async def test_run_success(
        self,
        ingester,
        mock_container_client,
        mock_xml_parser,
        mocker,
    ) -> None:
        """
        正常系: run

        - 正常に実行できる

        Args:
            ingester: 特許データ投入器
            mock_container_client: Mock
            mock_xml_parser: Mock
            mocker: Mocker
        """

        # モックのBlobを設定
        mock_blob = mocker.MagicMock()
        mock_blob.name = "test/JP2021-123456.xml"
        mock_container_client.list_blobs.return_value = [mock_blob]

        # XMLダウンロードをモック
        mock_container_client.download_blob.return_value.readall.return_value = (
            b"<xml>test</xml>"
        )

        # XMLパーサーのモック
        mock_xml_parser.parse.return_value = {
            "patent_number": "JP2021-123456",
            "title": "Test Patent",
            "summary": "Test Summary",
            "claims": "Test Claims",
            "applicant": "Test Applicant",
            "application_date": "2021-01-01",
            "publication_date": "2022-01-01",
        }

        await ingester.run()

        # list_blobsが呼ばれたことを確認
        mock_container_client.list_blobs.assert_called_once()

    @pytest.mark.asyncio
    async def test_run_no_xml_files(
        self,
        ingester,
        mock_container_client,
    ) -> None:
        """
        正常系: run

        - XMLファイルがない場合の処理

        Args:
            ingester: 特許データ投入器
            mock_container_client: Mock
        """

        mock_container_client.list_blobs.return_value = []
        await ingester.run()

        # list_blobsが呼ばれたことを確認
        mock_container_client.list_blobs.assert_called_once()

    def test_get_image_prefix_empty(
        self,
        mock_container_client,
        mock_search_client,
        mock_openai_adapter,
        mock_xml_parser,
    ) -> None:
        """
        正常系: get_image_prefix

        - プレフィックスが空の場合に"images"を返す

        Args:
            mock_container_client: Mock
            mock_search_client: Mock
            mock_openai_adapter: Mock
            mock_xml_parser: Mock
        """

        ingester = PatentSearchIngester(
            container_client=mock_container_client,
            search_client=mock_search_client,
            openai_adapter=mock_openai_adapter,
            xml_parser=mock_xml_parser,
            prefix="",
        )
        assert ingester._get_image_prefix() == "images"

    def test_get_image_prefix_xmls_only(
        self,
        mock_container_client,
        mock_search_client,
        mock_openai_adapter,
        mock_xml_parser,
    ) -> None:
        """
        正常系: get_image_prefix

        - プレフィックスが"xmls"のみの場合に"images"を返す

        Args:
            mock_container_client: Mock
            mock_search_client: Mock
            mock_openai_adapter: Mock
            mock_xml_parser: Mock
        """

        ingester = PatentSearchIngester(
            container_client=mock_container_client,
            search_client=mock_search_client,
            openai_adapter=mock_openai_adapter,
            xml_parser=mock_xml_parser,
            prefix="xmls",
        )
        assert ingester._get_image_prefix() == "images"

    def test_get_image_prefix_v1_xmls(
        self,
        mock_container_client,
        mock_search_client,
        mock_openai_adapter,
        mock_xml_parser,
    ) -> None:
        """
        正常系: get_image_prefix

        - プレフィックスが"v1/xmls"の場合に"v1/images"を返す

        Args:
            mock_container_client: Mock
            mock_search_client: Mock
            mock_openai_adapter: Mock
            mock_xml_parser: Mock
        """

        ingester = PatentSearchIngester(
            container_client=mock_container_client,
            search_client=mock_search_client,
            openai_adapter=mock_openai_adapter,
            xml_parser=mock_xml_parser,
            prefix="v1/xmls",
        )
        assert ingester._get_image_prefix() == "v1/images"

    def test_get_image_prefix_v2_xmls(
        self,
        mock_container_client,
        mock_search_client,
        mock_openai_adapter,
        mock_xml_parser,
    ) -> None:
        """
        正常系: get_image_prefix

        - プレフィックスが"v2/xmls"の場合に"v2/images"を返す

        Args:
            mock_container_client: Mock
            mock_search_client: Mock
            mock_openai_adapter: Mock
            mock_xml_parser: Mock
        """

        ingester = PatentSearchIngester(
            container_client=mock_container_client,
            search_client=mock_search_client,
            openai_adapter=mock_openai_adapter,
            xml_parser=mock_xml_parser,
            prefix="v2/xmls",
        )
        assert ingester._get_image_prefix() == "v2/images"

    def test_get_image_prefix_v2_xmls_with_trailing_slash(
        self,
        mock_container_client,
        mock_search_client,
        mock_openai_adapter,
        mock_xml_parser,
    ) -> None:
        """
        正常系: get_image_prefix

        - プレフィックスが"v2/xmls/"（末尾スラッシュあり）の場合に"v2/images"を返す

        Args:
            mock_container_client: Mock
            mock_search_client: Mock
            mock_openai_adapter: Mock
            mock_xml_parser: Mock
        """

        ingester = PatentSearchIngester(
            container_client=mock_container_client,
            search_client=mock_search_client,
            openai_adapter=mock_openai_adapter,
            xml_parser=mock_xml_parser,
            prefix="v2/xmls/",
        )
        assert ingester._get_image_prefix() == "v2/images"

    def test_get_image_prefix_already_images(
        self,
        mock_container_client,
        mock_search_client,
        mock_openai_adapter,
        mock_xml_parser,
    ) -> None:
        """
        正常系: get_image_prefix

        - プレフィックスが"v1/images"の場合にそのまま返す

        Args:
            mock_container_client: Mock
            mock_search_client: Mock
            mock_openai_adapter: Mock
            mock_xml_parser: Mock
        """

        ingester = PatentSearchIngester(
            container_client=mock_container_client,
            search_client=mock_search_client,
            openai_adapter=mock_openai_adapter,
            xml_parser=mock_xml_parser,
            prefix="v1/images",
        )
        assert ingester._get_image_prefix() == "v1/images"

    def test_get_image_prefix_no_xmls(
        self,
        mock_container_client,
        mock_search_client,
        mock_openai_adapter,
        mock_xml_parser,
    ) -> None:
        """
        正常系: get_image_prefix

        - プレフィックスに"xmls"が含まれていない場合に"images"を返す

        Args:
            mock_container_client: Mock
            mock_search_client: Mock
            mock_openai_adapter: Mock
            mock_xml_parser: Mock
        """

        ingester = PatentSearchIngester(
            container_client=mock_container_client,
            search_client=mock_search_client,
            openai_adapter=mock_openai_adapter,
            xml_parser=mock_xml_parser,
            prefix="data/patents",
        )
        assert ingester._get_image_prefix() == "images"


class TestDependencies:
    """
    テストケース

    - 依存関係のファクトリー関数のテスト
    """

    def test_provide_container_client_missing_connection_string(self, mocker) -> None:
        """
        正常系: 接続文字列が設定されていない場合にエラーを返すことを確認

        Args:
            mocker: Mocker

        Returns:
            None
        """

        mock_settings = mocker.patch.object(dependencies, "settings")
        mock_settings.AZURE_STORAGE_CONNECTION_STRING = None

        with pytest.raises(
            ValueError, match="AZURE_STORAGE_CONNECTION_STRING is not set"
        ):
            dependencies.provide_container_client("test-container")

    def test_provide_search_client_missing_endpoint(self, mocker) -> None:
        """
        正常系: 検索エンドポイントが設定されていない場合にエラーを返すことを確認

        Args:
            mocker: Mocker

        Returns:
            None
        """

        mock_settings = mocker.patch.object(dependencies, "settings")
        mock_settings.AZURE_SEARCH_ENDPOINT = None

        with pytest.raises(ValueError, match="AZURE_SEARCH_ENDPOINT is not set"):
            dependencies.provide_search_client()
