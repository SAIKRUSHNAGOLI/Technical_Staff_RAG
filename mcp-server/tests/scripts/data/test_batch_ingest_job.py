"""
テストケース（BatchIngestJob）

特許データバッチ投入ジョブのテストを実施します。
"""

from datetime import datetime
from unittest.mock import AsyncMock

import pytest

from scripts.data.ingestion import BatchIngestJob


class TestBatchIngestJob:
    @pytest.fixture
    def mock_ingester(self, mocker):
        mock = mocker.MagicMock()
        mock.run = AsyncMock()
        return mock

    @pytest.fixture
    def mock_create_ingester(self, mocker, mock_ingester):
        # batch_ingest_job モジュール内の create_ingester をモック
        mock = mocker.patch(
            "scripts.data.ingestion.batch_ingest_job.create_ingester",
            return_value=mock_ingester,
        )
        return mock

    def test_init_with_default_params(self):
        """
        正常系: デフォルトパラメータでの初期化

        - デフォルトパラメータで正しく初期化できる
        """

        job = BatchIngestJob(
            prefix="v2/xmls/",
            container="test-container",
        )

        assert job._prefix == "v2/xmls/"
        assert job._container == "test-container"
        assert job._batch_size == 1000
        assert job._skip_existing is True
        assert job._max_files is None
        assert job._force_reimport is False

    def test_init_with_custom_params(self):
        """
        正常系: カスタムパラメータでの初期化

        - カスタムパラメータで正しく初期化できる
        """

        job = BatchIngestJob(
            prefix="test/",
            container="my-container",
            batch_size=500,
            skip_existing=False,
            max_files=10,
            force_reimport=True,
        )

        assert job._prefix == "test/"
        assert job._container == "my-container"
        assert job._batch_size == 500
        assert job._skip_existing is False
        assert job._max_files == 10
        assert job._force_reimport is True

    @pytest.mark.asyncio
    async def test_run_success(
        self,
        mock_create_ingester,
        mock_ingester,
    ):
        """
        正常系: ジョブの正常実行

        - ジョブが正常に実行される
        - Trueが返される
        - 結果サマリーが正しく設定される
        """

        job = BatchIngestJob(
            prefix="v2/xmls/",
            container="test-container",
        )

        result = await job.run()

        # 正常終了を確認
        assert result is True

        # create_ingesterが正しいパラメータで呼ばれたことを確認
        mock_create_ingester.assert_called_once_with(
            container_name="test-container",
            prefix="v2/xmls/",
            batch_size=1000,
            skip_existing=True,
            max_files=None,
            force_reimport=False,
            max_concurrent=5,
            start_index=None,
            end_index=None,
        )

        # ingester.run()が呼ばれたことを確認
        mock_ingester.run.assert_called_once()

        # 結果サマリーを確認
        summary = job.get_summary()
        assert summary["job_name"] == "patent_batch_ingest"
        assert summary["status"] == "success"
        assert summary["result"]["prefix"] == "v2/xmls/"
        assert summary["result"]["success"] is True
        assert "duration_seconds" in summary["result"]
        assert "timestamp" in summary["result"]

    @pytest.mark.asyncio
    async def test_run_with_custom_params(
        self,
        mock_create_ingester,
        mock_ingester,
    ):
        """
        正常系: カスタムパラメータでのジョブ実行

        - カスタムパラメータでジョブが正常に実行される
        """

        job = BatchIngestJob(
            prefix="test/",
            container="my-container",
            batch_size=500,
            skip_existing=False,
            max_files=10,
            force_reimport=True,
        )

        result = await job.run()

        # 正常終了を確認
        assert result is True

        mock_ingester.run.assert_called_once()

        # create_ingesterが正しいパラメータで呼ばれたことを確認
        mock_create_ingester.assert_called_once_with(
            container_name="my-container",
            prefix="test/",
            batch_size=500,
            skip_existing=False,
            max_files=10,
            force_reimport=True,
            max_concurrent=5,
            start_index=None,
            end_index=None,
        )

    @pytest.mark.asyncio
    async def test_run_failure(
        self,
        mock_create_ingester,
        mock_ingester,
    ):
        """
        異常系: ジョブ実行時のエラー

        - ingester.run()でエラーが発生した場合
        - Falseが返される
        - エラー情報が結果サマリーに含まれる
        """

        # ingester.run()でエラーを発生させる
        mock_ingester.run.side_effect = RuntimeError("Test error")

        job = BatchIngestJob(
            prefix="v2/xmls/",
            container="test-container",
        )

        result = await job.run()

        # 異常終了を確認
        assert result is False

        # create_ingesterが呼ばれたことを確認
        mock_create_ingester.assert_called_once()

        # 結果サマリーを確認
        summary = job.get_summary()
        assert summary["job_name"] == "patent_batch_ingest"
        assert summary["status"] == "failed"
        assert summary["result"]["prefix"] == "v2/xmls/"
        assert summary["result"]["success"] is False
        assert summary["result"]["error"] == "Test error"
        assert summary["result"]["error_type"] == "RuntimeError"
        assert "duration_seconds" in summary["result"]
        assert "timestamp" in summary["result"]

    @pytest.mark.asyncio
    async def test_run_with_exception_handling(
        self,
        mock_create_ingester,
        mock_ingester,
    ):
        """
        異常系: 様々な例外の処理

        - 異なる種類の例外が適切に処理される
        """

        # ValueError を発生させる
        mock_ingester.run.side_effect = ValueError("Invalid value")

        job = BatchIngestJob(
            prefix="v2/xmls/",
            container="test-container",
        )

        result = await job.run()

        assert result is False

        # create_ingesterが呼ばれたことを確認
        mock_create_ingester.assert_called_once()

        summary = job.get_summary()
        assert summary["result"]["error"] == "Invalid value"
        assert summary["result"]["error_type"] == "ValueError"

    def test_get_summary_before_run(self):
        """
        正常系: run()実行前のサマリー取得

        - run()実行前でもget_summary()が呼び出せる
        - 空の結果が返される
        """

        job = BatchIngestJob(
            prefix="v2/xmls/",
            container="test-container",
        )

        summary = job.get_summary()

        assert summary["job_name"] == "patent_batch_ingest"
        assert summary["status"] == "failed"  # successキーがないのでfailed
        assert "timestamp" in summary
        assert summary["result"] == {}

    @pytest.mark.asyncio
    async def test_duration_calculation(
        self,
        mock_create_ingester,
        mock_ingester,
    ):
        """
        正常系: 処理時間の計算

        - 処理時間が正しく計算される
        """

        async def slow_run():
            """遅延をシミュレート"""
            import asyncio

            await asyncio.sleep(0.1)  # 100ms遅延

        mock_ingester.run = slow_run

        job = BatchIngestJob(
            prefix="v2/xmls/",
            container="test-container",
        )

        start = datetime.now()
        await job.run()
        end = datetime.now()

        # create_ingesterが呼ばれたことを確認
        mock_create_ingester.assert_called_once()

        duration = (end - start).total_seconds()
        summary = job.get_summary()

        # 実際の経過時間と記録された時間が近いことを確認
        assert abs(summary["result"]["duration_seconds"] - duration) < 0.01

    @pytest.mark.asyncio
    async def test_multiple_runs(
        self,
        mock_create_ingester,
        mock_ingester,
    ):
        """
        正常系: 複数回のrun()呼び出し

        - 同じジョブインスタンスで複数回run()を呼び出せる
        - 結果は最後の実行結果で上書きされる
        """

        job = BatchIngestJob(
            prefix="v2/xmls/",
            container="test-container",
        )

        # 1回目: 成功
        result1 = await job.run()
        assert result1 is True
        summary1 = job.get_summary()
        assert summary1["status"] == "success"

        # 2回目: 失敗
        mock_ingester.run.side_effect = RuntimeError("Second run error")
        result2 = await job.run()
        assert result2 is False
        summary2 = job.get_summary()
        assert summary2["status"] == "failed"
        assert summary2["result"]["error"] == "Second run error"

        # タイムスタンプが更新されていることを確認
        assert summary1["result"]["timestamp"] != summary2["result"]["timestamp"]

        # create_ingesterが2回呼ばれたことを確認
        assert mock_create_ingester.call_count == 2
