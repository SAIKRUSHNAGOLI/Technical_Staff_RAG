"""
Unit tests for Patent Whitespace V2 Service
"""

from unittest.mock import AsyncMock, Mock, patch

import httpx
import pytest

from services.patent_whitespace_v2_service import (
    _task_store,
    create_task,
    execute_whitespace_v2_step1,
    execute_whitespace_v2_step2_stream,
    get_task,
    update_task_status,
)


@pytest.fixture(autouse=True)
def reset_task_store():
    """各テスト前にタスクストアをリセット"""
    _task_store.clear()
    yield
    _task_store.clear()


@pytest.fixture
def sample_task_data():
    """サンプルタスクデータ"""
    return {
        "task_id": "test_task_123",
        "thread_id": "test_thread_123",
        "user_id": "test_user_123",
        "provisional_claims": ["テスト請求項1", "テスト請求項2"],
    }


class TestCreateTask:
    """Test create_task function"""

    def test_creates_task_successfully(self, sample_task_data):
        """タスクが正常に作成されることを確認"""
        task = create_task(**sample_task_data)

        assert task["task_id"] == sample_task_data["task_id"]
        assert task["thread_id"] == sample_task_data["thread_id"]
        assert task["user_id"] == sample_task_data["user_id"]
        assert task["provisional_claims"] == sample_task_data["provisional_claims"]
        assert task["status"] == "STEP1_SEARCHING"

        # タスクストアに保存されていることを確認
        stored_task = _task_store.get(sample_task_data["task_id"])
        assert stored_task is not None
        assert stored_task["task_id"] == sample_task_data["task_id"]


class TestGetTask:
    """Test get_task function"""

    def test_returns_existing_task(self, sample_task_data):
        """存在するタスクを取得できることを確認"""
        task = create_task(**sample_task_data)

        retrieved_task = get_task(sample_task_data["task_id"])
        assert retrieved_task is not None
        assert retrieved_task["task_id"] == task["task_id"]

    def test_returns_none_for_nonexistent_task(self):
        """存在しないタスクに対してNoneを返すことを確認"""
        result = get_task("nonexistent_task_id")
        assert result is None


class TestUpdateTaskStatus:
    """Test update_task_status function"""

    def test_updates_status_for_existing_task(self, sample_task_data):
        """存在するタスクのステータスを更新できることを確認"""
        task = create_task(**sample_task_data)

        update_task_status(sample_task_data["task_id"], "STEP1_COMPLETED")

        updated_task = get_task(sample_task_data["task_id"])
        assert updated_task["status"] == "STEP1_COMPLETED"

    def test_does_not_raise_for_nonexistent_task(self):
        """存在しないタスクに対してエラーを発生させないことを確認"""
        try:
            update_task_status("nonexistent_task_id", "STEP1_COMPLETED")
        except Exception:
            pytest.fail(
                "update_task_status raised an exception for nonexistent task"
            )


class TestExecuteWhitespaceV2Step1:
    """Test execute_whitespace_v2_step1 function"""

    @pytest.mark.asyncio
    async def test_executes_step1_successfully(self, sample_task_data):
        """Step1が正常に実行されることを確認"""
        task = create_task(**sample_task_data)

        # MCP Serverからのレスポンス形式: provisional_claims, patents, total_count
        mock_response_data = {
            "provisional_claims": [
                {
                    "claim_number": "1",
                    "claim_content": "テスト請求項1",
                    "claim_items": [
                        {
                            "item_number": "1",
                            "item_description": "構成要件1",
                        }
                    ],
                }
            ],
            "patents": [
                {
                    "patent_number": "JP2024-123456",
                    "patent_title": "テスト特許",
                    "comparison_results": [
                        {
                            "claim_number": "1",
                            "claim_item_number": "1",
                            "judgment": "○",
                            "reference_location": "請求項1、段落[0010]",
                        }
                    ],
                }
            ],
            "total_count": 1,
        }

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = Mock()

        # httpx.AsyncClientをコンテキストマネージャーとしてモック
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await execute_whitespace_v2_step1(
                task_id=sample_task_data["task_id"],
                thread_id=sample_task_data["thread_id"],
                user_id=sample_task_data["user_id"],
                provisional_claims=sample_task_data["provisional_claims"],
                top=1000,
            )

            assert result["status"] == "step1_completed"
            assert result["task_id"] == sample_task_data["task_id"]
            # comparison_tableは関数内で構築される
            expected_comparison_table = {
                "provisional_claims": mock_response_data["provisional_claims"],
                "patents": mock_response_data["patents"],
                "total_count": mock_response_data["total_count"],
            }
            assert result["comparison_table"] == expected_comparison_table
            assert result["total_count"] == 1

            # タスクのステータスが更新されていることを確認
            updated_task = get_task(sample_task_data["task_id"])
            assert updated_task["status"] == "STEP1_COMPLETED"

    @pytest.mark.asyncio
    async def test_handles_api_error(self, sample_task_data):
        """APIエラーが正しく処理されることを確認"""
        task = create_task(**sample_task_data)

        error_response = Mock()
        error_response.status_code = 500
        error_response.text = "Internal Server Error"

        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_response.raise_for_status = Mock(side_effect=httpx.HTTPStatusError(
            "Internal Server Error",
            request=Mock(),
            response=error_response
        ))

        # httpx.AsyncClientをコンテキストマネージャーとしてモック
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await execute_whitespace_v2_step1(
                task_id=sample_task_data["task_id"],
                thread_id=sample_task_data["thread_id"],
                user_id=sample_task_data["user_id"],
                provisional_claims=sample_task_data["provisional_claims"],
                top=1000,
            )

            assert result["status"] == "error"
            assert "error_message" in result

            # タスクのステータスがエラーに更新されていることを確認
            updated_task = get_task(sample_task_data["task_id"])
            assert updated_task["status"] == "ERROR"


class TestExecuteWhitespaceV2Step2Stream:
    """Test execute_whitespace_v2_step2_stream function"""

    @pytest.mark.asyncio
    async def test_executes_step2_stream_successfully(self, sample_task_data):
        """Step2ストリームが正常に実行されることを確認"""
        task = create_task(**sample_task_data)
        update_task_status(sample_task_data["task_id"], "STEP1_COMPLETED")

        step1_comparison_table = {
            "provisional_claims": [
                {
                    "claim_number": "1",
                    "claim_content": "テスト請求項1",
                    "claim_items": [
                        {
                            "item_number": "1",
                            "item_description": "構成要件1",
                        }
                    ],
                }
            ],
            "patents": [
                {
                    "patent_number": "JP2024-123456",
                    "patent_title": "テスト特許",
                    "comparison_results": [
                        {
                            "claim_number": "1",
                            "claim_item_number": "1",
                            "judgment": "○",
                            "reference_location": "請求項1、段落[0010]",
                        }
                    ],
                }
            ],
            "total_count": 1,
        }

        # モックレスポンスデータ
        mock_response_data = {
            "patents": [
                {
                    "patent_number": "JP2024-123456",
                    "patent_title": "テスト特許",
                    "comparison_results": [
                        {
                            "claim_number": "1",
                            "claim_item_number": "1",
                            "judgment": "○",
                            "reference_location": "請求項1、段落[0010]",
                        }
                    ],
                }
            ],
            "total_count": 1,
        }

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = Mock()

        # httpx.AsyncClientをコンテキストマネージャーとしてモック
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("httpx.AsyncClient", return_value=mock_client):
            events = []
            async for event in execute_whitespace_v2_step2_stream(
                task_id=sample_task_data["task_id"],
                thread_id=sample_task_data["thread_id"],
                provisional_claims=sample_task_data["provisional_claims"],
                target_patent_numbers=["JP2024-123456"],
                step1_comparison_table=step1_comparison_table,
                temperature=0.1,
            ):
                events.append(event)

            # イベントが生成されていることを確認
            assert len(events) > 0

    @pytest.mark.asyncio
    async def test_handles_stream_error(self, sample_task_data):
        """ストリームエラーが正しく処理されることを確認"""
        task = create_task(**sample_task_data)
        update_task_status(sample_task_data["task_id"], "STEP1_COMPLETED")

        step1_comparison_table = {
            "provisional_claims": [],
            "patents": [],
            "total_count": 0,
        }

        error_response = Mock()
        error_response.status_code = 500
        error_response.text = "Internal Server Error"

        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_response.raise_for_status = Mock(side_effect=httpx.HTTPStatusError(
            "Internal Server Error",
            request=Mock(),
            response=error_response
        ))

        # httpx.AsyncClientをコンテキストマネージャーとしてモック
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("httpx.AsyncClient", return_value=mock_client):
            events = []
            async for event in execute_whitespace_v2_step2_stream(
                task_id=sample_task_data["task_id"],
                thread_id=sample_task_data["thread_id"],
                provisional_claims=sample_task_data["provisional_claims"],
                target_patent_numbers=["JP2024-123456"],
                step1_comparison_table=step1_comparison_table,
                temperature=0.1,
            ):
                events.append(event)

            # エラーイベントが生成されていることを確認
            assert len(events) > 0
            error_events = [e for e in events if e.get("type") == "error"]
            assert len(error_events) > 0, "エラーイベントが生成されていません"
