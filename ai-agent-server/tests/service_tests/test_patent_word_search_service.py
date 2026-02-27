"""
Unit tests for Patent Word Search Service
"""

from unittest.mock import AsyncMock, Mock, patch

import pytest

from services.patent_word_search_service import (
    _task_store,
    call_mcp_patent_word_search,
    execute_direct_search,
    get_task,
    notify_progress_to_system_server,
    send_ai_message_to_system_server,
    update_task_status,
)


@pytest.fixture(autouse=True)
def reset_task_store():
    """各テスト前にタスクストアをリセット"""
    _task_store.clear()
    yield
    _task_store.clear()


class TestGetTask:
    """Test get_task function"""

    def test_returns_existing_task(self, sample_task_data):
        """存在するタスクを取得できることを確認"""
        # タスクを直接タスクストアに追加
        task = {
            "task_id": sample_task_data["task_id"],
            "thread_id": sample_task_data["thread_id"],
            "user_id": sample_task_data["user_id"],
            "status": "SEARCHING",
        }
        _task_store[sample_task_data["task_id"]] = task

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
        # タスクを直接タスクストアに追加
        task = {
            "task_id": sample_task_data["task_id"],
            "thread_id": sample_task_data["thread_id"],
            "user_id": sample_task_data["user_id"],
            "status": "SEARCHING",
        }
        _task_store[sample_task_data["task_id"]] = task

        update_task_status(sample_task_data["task_id"], "COMPLETED")

        task = get_task(sample_task_data["task_id"])
        assert task["status"] == "COMPLETED"

    def test_does_not_raise_for_nonexistent_task(self):
        """存在しないタスクに対してエラーを発生させないことを確認"""
        try:
            update_task_status("nonexistent_task_id", "COMPLETED")
        except Exception:
            pytest.fail("update_task_status raised an exception for nonexistent task")


class TestNotifyProgressToSystemServer:
    """Test notify_progress_to_system_server function"""

    @pytest.mark.asyncio
    async def test_sends_post_request_with_correct_data(self):
        """正しいデータでPOSTリクエストを送信することを確認"""
        system_server_url = "http://localhost:3755"
        thread_id = "test_thread_123"
        progress = {
            "task_id": "test_task_123",
            "phase": "searching",
            "message": "検索中...",
            "progress_percentage": 50,
        }

        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.text = AsyncMock(return_value="OK")

        with patch("aiohttp.ClientSession.post") as mock_post:
            mock_post.return_value.__aenter__.return_value = mock_response

            await notify_progress_to_system_server(
                thread_id, progress
            )

            # POSTが呼ばれたことを確認
            mock_post.assert_called_once()
            call_args = mock_post.call_args

            # URLが正しいことを確認
            assert (
                call_args[0][0]
                == f"{system_server_url}/patent-word-search/{thread_id}/progress"
            )

            # データが正しいことを確認
            assert call_args[1]["json"] == progress

    @pytest.mark.asyncio
    async def test_handles_error_response_gracefully(self):
        """エラーレスポンスを適切に処理することを確認"""
        system_server_url = "http://localhost:3755"
        thread_id = "test_thread_123"
        progress = {"task_id": "test_task_123"}

        mock_response = AsyncMock()
        mock_response.status = 500
        mock_response.text = AsyncMock(return_value="Internal Server Error")

        with patch("aiohttp.ClientSession.post") as mock_post:
            mock_post.return_value.__aenter__.return_value = mock_response

            # エラーでも例外を発生させないことを確認
            try:
                await notify_progress_to_system_server(
                    thread_id, progress
                )
            except Exception:
                pytest.fail("notify_progress_to_system_server raised an exception")


class TestSendAIMessageToSystemServer:
    """Test send_ai_message_to_system_server function"""

    @pytest.mark.asyncio
    async def test_sends_message_with_correct_format(self):
        """正しいフォーマットでメッセージを送信することを確認"""
        system_server_url = "http://localhost:3755"
        thread_id = "test_thread_123"
        user_id = "test_user_456"
        task_id = "test_task_789"
        ai_message = "テストメッセージ"

        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.text = AsyncMock(return_value="OK")

        with patch("aiohttp.ClientSession.post") as mock_post:
            mock_post.return_value.__aenter__.return_value = mock_response

            await send_ai_message_to_system_server(
                thread_id, user_id, task_id, ai_message
            )

            mock_post.assert_called_once()
            call_args = mock_post.call_args

            # URLが正しいことを確認
            assert (
                call_args[0][0]
                == f"{system_server_url}/patent-word-search/{thread_id}/messages"
            )

            # データが正しいことを確認
            expected_data = {
                "userId": user_id,
                "content": ai_message,
                "sender": "AI",
                "agentType": "PATENT_WORD_SEARCH",
                "relatedTaskId": task_id,
            }
            assert call_args[1]["json"] == expected_data


class TestCallMcpPatentWordSearch:
    """Test call_mcp_patent_word_search function"""

    @pytest.mark.asyncio
    async def test_calls_mcp_server_with_correct_payload(self):
        """正しいペイロードでMCP Serverを呼び出すことを確認"""
        keyword_column_mappings = [
            {"keyword": "ポリマー", "target_columns": ["material_text"]},
            {"keyword": "樹脂", "target_columns": ["claim_text"]},
        ]
        keyword_match_mode = "AND"

        mock_response_data = {
            "results": [{"patent_number": "12345", "title": "Test Patent"}],
            "total_count": 1,
            "status": "success",
        }

        with patch("aiohttp.ClientSession.post") as mock_post:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(return_value=mock_response_data)
            mock_response.raise_for_status = Mock()  # 同期メソッド
            mock_post.return_value.__aenter__.return_value = mock_response

            result = await call_mcp_patent_word_search(
                keyword_column_mappings=keyword_column_mappings,
                keyword_match_mode=keyword_match_mode,
            )

            # MCP Serverが呼ばれたことを確認
            mock_post.assert_called_once()
            call_args = mock_post.call_args

            # ペイロードが正しいことを確認
            assert call_args[1]["json"]["keyword_column_mappings"] == keyword_column_mappings
            assert call_args[1]["json"]["keyword_match_mode"] == keyword_match_mode

            # レスポンスが正しいことを確認
            assert result == mock_response_data
            assert result["total_count"] == 1

    @pytest.mark.asyncio
    async def test_handles_mcp_server_error(self):
        """MCP Serverのエラーを適切に処理することを確認"""
        keyword_column_mappings = [
            {"keyword": "ポリマー", "target_columns": ["material_text"]},
        ]

        with patch("aiohttp.ClientSession.post") as mock_post:
            mock_post.side_effect = Exception("Connection error")

            with pytest.raises(Exception):
                await call_mcp_patent_word_search(
                    keyword_column_mappings=keyword_column_mappings,
                    keyword_match_mode="OR",
                )


class TestExecuteDirectSearch:
    """Test execute_direct_search function"""

    @pytest.mark.asyncio
    async def test_executes_direct_search_successfully(self, sample_task_data):
        """直接検索が正常に実行されることを確認"""
        keyword_column_mappings = [
            {"keyword": "ポリマー", "target_columns": ["material_text"]},
            {"keyword": "樹脂", "target_columns": ["claim_text"]},
        ]
        keyword_match_mode = "AND"

        mock_mcp_result = {
            "results": [
                {"patent_number": "12345", "title": "Test Patent 1"},
                {"patent_number": "67890", "title": "Test Patent 2"},
            ],
            "total_count": 2,
            "status": "success",
        }

        with patch(
            "services.patent_word_search_service.call_mcp_patent_word_search"
        ) as mock_mcp_call:
            mock_mcp_call.return_value = mock_mcp_result

            with patch(
                "services.patent_word_search_service.notify_progress_to_system_server"
            ) as mock_notify:
                mock_notify.return_value = AsyncMock()

                with patch(
                    "services.patent_word_search_service.send_ai_message_to_system_server"
                ) as mock_send:
                    mock_send.return_value = AsyncMock()

                    result = await execute_direct_search(
                        task_id=sample_task_data["task_id"],
                        thread_id=sample_task_data["thread_id"],
                        user_id=sample_task_data["user_id"],
                        keyword_column_mappings=keyword_column_mappings,
                        keyword_match_mode=keyword_match_mode,
                    )

                    # 検索が成功したことを確認
                    assert result["status"] == "completed"
                    assert result["result_count"] == 2
                    assert result["results"] == mock_mcp_result["results"]
                    assert result["error"] is None

                    # タスクが作成されたことを確認
                    task = get_task(sample_task_data["task_id"])
                    assert task is not None
                    assert task["status"] == "COMPLETED"
                    assert task["result_count"] == 2

                    # 進捗が通知されたことを確認（開始と完了の2回）
                    assert mock_notify.call_count == 2

                    # AIメッセージが送信されたことを確認
                    mock_send.assert_called_once()

    @pytest.mark.asyncio
    async def test_handles_search_error(self, sample_task_data):
        """検索エラーを適切に処理することを確認"""
        keyword_column_mappings = [
            {"keyword": "ポリマー", "target_columns": ["material_text"]},
        ]
        keyword_match_mode = "OR"

        with patch(
            "services.patent_word_search_service.call_mcp_patent_word_search"
        ) as mock_mcp_call:
            mock_mcp_call.side_effect = Exception("MCP Server error")

            with patch(
                "services.patent_word_search_service.notify_progress_to_system_server"
            ) as mock_notify:
                mock_notify.return_value = AsyncMock()

                result = await execute_direct_search(
                    task_id=sample_task_data["task_id"],
                    thread_id=sample_task_data["thread_id"],
                    user_id=sample_task_data["user_id"],
                    keyword_column_mappings=keyword_column_mappings,
                    keyword_match_mode=keyword_match_mode,
                )

                # エラーステータスが返されることを確認
                assert result["status"] == "error"
                assert result["result_count"] == 0
                assert result["results"] is None
                assert result["error"] is not None

                # タスクのステータスがERRORになったことを確認
                task = get_task(sample_task_data["task_id"])
                assert task is not None
                assert task["status"] == "ERROR"
                assert task["error"] is not None
