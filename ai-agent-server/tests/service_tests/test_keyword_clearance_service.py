"""
Unit tests for Keyword Clearance Service
"""

from unittest.mock import AsyncMock, Mock, patch

import httpx
import pytest

from services.keyword_clearance_service import (
    _task_store,
    call_mcp_keyword_clearance,
    create_task,
    execute_keyword_clearance_analysis,
    execute_keyword_clearance_stream,
    get_task,
    update_task_result,
    update_task_status,
)


@pytest.fixture(autouse=True)
def reset_task_store():
    """各テスト前にタスクストアをリセット"""
    _task_store.clear()
    yield
    _task_store.clear()


@pytest.fixture
def sample_keyword_clearance_data():
    """サンプルキーワードクリアランスデータ"""
    return {
        "task_id": "keyword_clearance_test_123",
        "thread_id": "test_thread_456",
        "user_id": "test_user_789",
        "invention_claims": "発明製品の説明テキスト",
        "keywords": [
            {
                "title": "記載名1",
                "category": "MOLECULAR_STRUCTURE",
                "keyword": {
                    "base": "ベースキーワード",
                    "top_concept": ["上位概念1"],
                    "bottom_concept": ["下位概念1"],
                    "synonym": ["同義語1"],
                },
                "importance": 0.8,
            }
        ],
        "target_patent_numbers": ["JP2021-123456", "JP2020-987654"],
    }


@pytest.fixture
def sample_mcp_response():
    """サンプルMCP Serverレスポンス"""
    return {
        "summary_table": [
            {
                "patent_number": "JP2021-123456",
                "patent_code": "JP2021123456A",
                "patent_title": "テスト特許1",
                "overall_judgment": "○",
                "judgment_reason": "一致可能性あり",
                "matched_keywords": ["ベースキーワード"],
                "matched_locations": ["請求項1"],
                "google_patents_url": "https://patents.google.com/patent/JP2021123456",
                "importance_score": 0.8,
            }
        ],
        "claim_evaluations": [],
        "total_patents": 2,
        "match_count": 1,
        "uncertain_count": 0,
        "mismatch_count": 1,
    }


class TestCreateTask:
    """Test create_task function"""

    def test_creates_task_with_correct_data(self, sample_keyword_clearance_data):
        """正しいデータでタスクを作成できることを確認"""
        task = create_task(
            task_id=sample_keyword_clearance_data["task_id"],
            thread_id=sample_keyword_clearance_data["thread_id"],
            user_id=sample_keyword_clearance_data["user_id"],
            invention_claims=sample_keyword_clearance_data["invention_claims"],
            keywords=sample_keyword_clearance_data["keywords"],
            target_patent_numbers=sample_keyword_clearance_data["target_patent_numbers"],
        )

        assert task["task_id"] == sample_keyword_clearance_data["task_id"]
        assert task["thread_id"] == sample_keyword_clearance_data["thread_id"]
        assert task["user_id"] == sample_keyword_clearance_data["user_id"]
        assert task["status"] == "PROCESSING"
        assert task["keywords"] == sample_keyword_clearance_data["keywords"]
        assert (
            task["target_patent_numbers"]
            == sample_keyword_clearance_data["target_patent_numbers"]
        )

    def test_task_stored_in_task_store(self, sample_keyword_clearance_data):
        """タスクがタスクストアに保存されることを確認"""
        task = create_task(
            task_id=sample_keyword_clearance_data["task_id"],
            thread_id=sample_keyword_clearance_data["thread_id"],
            user_id=sample_keyword_clearance_data["user_id"],
            invention_claims=sample_keyword_clearance_data["invention_claims"],
            keywords=sample_keyword_clearance_data["keywords"],
            target_patent_numbers=sample_keyword_clearance_data["target_patent_numbers"],
        )

        stored_task = _task_store.get(sample_keyword_clearance_data["task_id"])
        assert stored_task is not None
        assert stored_task["task_id"] == task["task_id"]


class TestGetTask:
    """Test get_task function"""

    def test_returns_existing_task(self, sample_keyword_clearance_data):
        """存在するタスクを取得できることを確認"""
        create_task(
            task_id=sample_keyword_clearance_data["task_id"],
            thread_id=sample_keyword_clearance_data["thread_id"],
            user_id=sample_keyword_clearance_data["user_id"],
            invention_claims=sample_keyword_clearance_data["invention_claims"],
            keywords=sample_keyword_clearance_data["keywords"],
            target_patent_numbers=sample_keyword_clearance_data["target_patent_numbers"],
        )

        retrieved_task = get_task(sample_keyword_clearance_data["task_id"])
        assert retrieved_task is not None
        assert retrieved_task["task_id"] == sample_keyword_clearance_data["task_id"]

    def test_returns_none_for_nonexistent_task(self):
        """存在しないタスクに対してNoneを返すことを確認"""
        result = get_task("nonexistent_task_id")
        assert result is None


class TestUpdateTaskStatus:
    """Test update_task_status function"""

    def test_updates_status_for_existing_task(self, sample_keyword_clearance_data):
        """存在するタスクのステータスを更新できることを確認"""
        create_task(
            task_id=sample_keyword_clearance_data["task_id"],
            thread_id=sample_keyword_clearance_data["thread_id"],
            user_id=sample_keyword_clearance_data["user_id"],
            invention_claims=sample_keyword_clearance_data["invention_claims"],
            keywords=sample_keyword_clearance_data["keywords"],
            target_patent_numbers=sample_keyword_clearance_data["target_patent_numbers"],
        )

        update_task_status(sample_keyword_clearance_data["task_id"], "COMPLETED")

        task = get_task(sample_keyword_clearance_data["task_id"])
        assert task["status"] == "COMPLETED"

    def test_updates_status_with_error_message(self, sample_keyword_clearance_data):
        """エラーメッセージ付きでステータスを更新できることを確認"""
        create_task(
            task_id=sample_keyword_clearance_data["task_id"],
            thread_id=sample_keyword_clearance_data["thread_id"],
            user_id=sample_keyword_clearance_data["user_id"],
            invention_claims=sample_keyword_clearance_data["invention_claims"],
            keywords=sample_keyword_clearance_data["keywords"],
            target_patent_numbers=sample_keyword_clearance_data["target_patent_numbers"],
        )

        error_message = "テストエラー"
        update_task_status(
            sample_keyword_clearance_data["task_id"], "ERROR", error_message
        )

        task = get_task(sample_keyword_clearance_data["task_id"])
        assert task["status"] == "ERROR"
        assert task["error_message"] == error_message


class TestUpdateTaskResult:
    """Test update_task_result function"""

    def test_updates_result_for_existing_task(self, sample_keyword_clearance_data):
        """存在するタスクの結果を更新できることを確認"""
        create_task(
            task_id=sample_keyword_clearance_data["task_id"],
            thread_id=sample_keyword_clearance_data["thread_id"],
            user_id=sample_keyword_clearance_data["user_id"],
            invention_claims=sample_keyword_clearance_data["invention_claims"],
            keywords=sample_keyword_clearance_data["keywords"],
            target_patent_numbers=sample_keyword_clearance_data["target_patent_numbers"],
        )

        summary_table = [{"patent_number": "JP2021-123456", "overall_judgment": "○"}]
        claim_evaluations = []
        update_task_result(
            sample_keyword_clearance_data["task_id"],
            summary_table,
            claim_evaluations,
            total_patents=2,
            match_count=1,
            uncertain_count=0,
            mismatch_count=1,
        )

        task = get_task(sample_keyword_clearance_data["task_id"])
        assert task["summary_table"] == summary_table
        assert task["claim_evaluations"] == claim_evaluations
        assert task["total_patents"] == 2
        assert task["match_count"] == 1
        assert task["uncertain_count"] == 0
        assert task["mismatch_count"] == 1


class TestCallMcpKeywordClearance:
    """Test call_mcp_keyword_clearance function"""

    @pytest.mark.asyncio
    async def test_calls_mcp_server_with_correct_payload(
        self, sample_keyword_clearance_data, sample_mcp_response
    ):
        """正しいペイロードでMCP Serverを呼び出すことを確認"""
        mock_response = Mock()
        mock_response.json = Mock(return_value=sample_mcp_response)
        mock_response.raise_for_status = Mock()

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client_class.return_value = mock_client

            result = await call_mcp_keyword_clearance(
                invention_claims=sample_keyword_clearance_data["invention_claims"],
                keywords=sample_keyword_clearance_data["keywords"],
                target_patent_numbers=sample_keyword_clearance_data["target_patent_numbers"],
                temperature=0.1,
            )

            assert result["summary_table"] == sample_mcp_response["summary_table"]
            assert result["total_patents"] == sample_mcp_response["total_patents"]
            assert result["match_count"] == sample_mcp_response["match_count"]

            # MCP Serverが正しいURLとペイロードで呼び出されたことを確認
            mock_client.post.assert_called_once()
            call_args = mock_client.post.call_args
            assert "/api/v1/mcp/patent/keyword-clearance" in call_args[0][0]
            assert call_args[1]["json"]["invention_claims"] == sample_keyword_clearance_data[
                "invention_claims"
            ]
            assert call_args[1]["json"]["keywords"] == sample_keyword_clearance_data["keywords"]

    @pytest.mark.asyncio
    async def test_raises_exception_on_http_error(
        self, sample_keyword_clearance_data
    ):
        """HTTPエラー時に例外を投げることを確認"""
        mock_response = Mock()
        mock_response.raise_for_status = Mock(side_effect=httpx.HTTPStatusError(
            "HTTP Error",
            request=Mock(),
            response=Mock(status_code=500)
        ))

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client_class.return_value = mock_client

            with pytest.raises(Exception):
                await call_mcp_keyword_clearance(
                    invention_claims=sample_keyword_clearance_data["invention_claims"],
                    keywords=sample_keyword_clearance_data["keywords"],
                    target_patent_numbers=sample_keyword_clearance_data[
                        "target_patent_numbers"
                    ],
                    temperature=0.1,
                )


class TestExecuteKeywordClearanceAnalysis:
    """Test execute_keyword_clearance_analysis function"""

    @pytest.mark.asyncio
    async def test_executes_analysis_successfully(
        self, sample_keyword_clearance_data, sample_mcp_response
    ):
        """分析を正常に実行できることを確認"""
        # タスクを作成
        create_task(
            task_id=sample_keyword_clearance_data["task_id"],
            thread_id=sample_keyword_clearance_data["thread_id"],
            user_id=sample_keyword_clearance_data["user_id"],
            invention_claims=sample_keyword_clearance_data["invention_claims"],
            keywords=sample_keyword_clearance_data["keywords"],
            target_patent_numbers=sample_keyword_clearance_data["target_patent_numbers"],
        )

        # MCP Serverのモック
        mock_response = Mock()
        mock_response.json = Mock(return_value=sample_mcp_response)
        mock_response.raise_for_status = Mock()

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client_class.return_value = mock_client

            result = await execute_keyword_clearance_analysis(
                task_id=sample_keyword_clearance_data["task_id"],
                invention_claims=sample_keyword_clearance_data["invention_claims"],
                keywords=sample_keyword_clearance_data["keywords"],
                target_patent_numbers=sample_keyword_clearance_data[
                    "target_patent_numbers"
                ],
            )

            assert result["status"] == "completed"
            assert result["task_id"] == sample_keyword_clearance_data["task_id"]
            assert result["summary_table"] == sample_mcp_response["summary_table"]

            # タスクの結果が更新されたことを確認
            task = get_task(sample_keyword_clearance_data["task_id"])
            assert task["status"] == "COMPLETED"
            assert task["summary_table"] == sample_mcp_response["summary_table"]

    @pytest.mark.asyncio
    async def test_handles_mcp_server_error(
        self, sample_keyword_clearance_data
    ):
        """MCP Serverエラーを適切に処理することを確認"""
        # タスクを作成
        create_task(
            task_id=sample_keyword_clearance_data["task_id"],
            thread_id=sample_keyword_clearance_data["thread_id"],
            user_id=sample_keyword_clearance_data["user_id"],
            invention_claims=sample_keyword_clearance_data["invention_claims"],
            keywords=sample_keyword_clearance_data["keywords"],
            target_patent_numbers=sample_keyword_clearance_data["target_patent_numbers"],
        )

        # MCP Serverのモック（エラー）
        mock_response = Mock()
        mock_response.raise_for_status = Mock(side_effect=httpx.HTTPStatusError(
            "MCP Server Error",
            request=Mock(),
            response=Mock(status_code=500)
        ))

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client_class.return_value = mock_client

            result = await execute_keyword_clearance_analysis(
                task_id=sample_keyword_clearance_data["task_id"],
                invention_claims=sample_keyword_clearance_data["invention_claims"],
                keywords=sample_keyword_clearance_data["keywords"],
                target_patent_numbers=sample_keyword_clearance_data[
                    "target_patent_numbers"
                ],
            )

            # エラーレスポンスが返されることを確認
            assert result["status"] == "error"
            assert result["task_id"] == sample_keyword_clearance_data["task_id"]
            assert "error_message" in result

            # タスクのステータスがERRORに更新されたことを確認
            task = get_task(sample_keyword_clearance_data["task_id"])
            assert task["status"] == "ERROR"


class TestExecuteKeywordClearanceStream:
    """Test execute_keyword_clearance_stream function (SSE streaming with vector search mode)"""

    @pytest.mark.asyncio
    async def test_vector_search_mode_emits_correct_events(
        self, sample_keyword_clearance_data, sample_mcp_response
    ):
        """ベクトル検索モード（use_target_patents=False）で正しいSSEイベントを送信することを確認"""
        # MCP Serverのモック
        mock_response = Mock()
        mock_response.json = Mock(return_value=sample_mcp_response)
        mock_response.raise_for_status = Mock()

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client_class.return_value = mock_client

            events = []
            async for event in execute_keyword_clearance_stream(
                task_id=sample_keyword_clearance_data["task_id"],
                thread_id=sample_keyword_clearance_data["thread_id"],
                user_id=sample_keyword_clearance_data["user_id"],
                invention_claims=sample_keyword_clearance_data["invention_claims"],
                keywords=sample_keyword_clearance_data["keywords"],
                target_patent_numbers=[],  # 空リスト（ベクトル検索モード）
                use_target_patents=False,  # ベクトル検索モード
                temperature=0.1,
            ):
                events.append(event)

            # SSEイベントの検証
            assert len(events) >= 3  # connected, vector_search_start, complete

            # connected イベント
            assert events[0]["type"] == "connected"
            assert events[0]["task_id"] == sample_keyword_clearance_data["task_id"]

            # vector_search_start イベント
            assert events[1]["type"] == "vector_search_start"
            assert "類似特許" in events[1]["message"] or "ベクトル検索" in events[1]["message"]

            # complete イベント
            complete_event = events[-1]
            assert complete_event["type"] == "complete"
            assert "result" in complete_event
            assert complete_event["result"]["summary_table"] == sample_mcp_response["summary_table"]
            assert complete_event["result"]["total_patents"] == sample_mcp_response["total_patents"]
            assert complete_event["result"]["match_count"] == sample_mcp_response["match_count"]

            # MCP Serverが target_patent_numbers=None で呼び出されたことを確認
            mock_client.post.assert_called_once()
            call_args = mock_client.post.call_args
            assert call_args[1]["json"]["target_patent_numbers"] is None

            # タスクがCOMPLETEDステータスに更新されたことを確認
            task = get_task(sample_keyword_clearance_data["task_id"])
            assert task["status"] == "COMPLETED"
            assert task["summary_table"] == sample_mcp_response["summary_table"]

    @pytest.mark.asyncio
    async def test_batch_processing_mode_emits_correct_events(
        self, sample_keyword_clearance_data, sample_mcp_response
    ):
        """バッチ処理モード（use_target_patents=True）で正しいSSEイベントを送信することを確認"""
        # MCP Serverのモック
        mock_response = Mock()
        mock_response.json = Mock(return_value=sample_mcp_response)
        mock_response.raise_for_status = Mock()

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client_class.return_value = mock_client

            events = []
            async for event in execute_keyword_clearance_stream(
                task_id=sample_keyword_clearance_data["task_id"],
                thread_id=sample_keyword_clearance_data["thread_id"],
                user_id=sample_keyword_clearance_data["user_id"],
                invention_claims=sample_keyword_clearance_data["invention_claims"],
                keywords=sample_keyword_clearance_data["keywords"],
                target_patent_numbers=sample_keyword_clearance_data["target_patent_numbers"],
                use_target_patents=True,  # バッチ処理モード
                temperature=0.1,
            ):
                events.append(event)

            # SSEイベントの検証
            assert len(events) >= 3  # connected, batch_start, complete

            # connected イベント
            assert events[0]["type"] == "connected"

            # batch_start イベント（バッチ処理モードの場合のみ）
            batch_start_events = [e for e in events if e["type"] == "batch_start"]
            assert len(batch_start_events) >= 1
            assert "batch_info" in batch_start_events[0]

            # complete イベント
            complete_event = events[-1]
            assert complete_event["type"] == "complete"
            assert "result" in complete_event

            # MCP Serverが target_patent_numbers 付きで呼び出されたことを確認
            mock_client.post.assert_called()
            call_args = mock_client.post.call_args
            assert call_args[1]["json"]["target_patent_numbers"] is not None

    @pytest.mark.asyncio
    async def test_vector_search_mode_handles_error(
        self, sample_keyword_clearance_data
    ):
        """ベクトル検索モードでエラーが発生した場合のエラーイベント送信を確認"""
        # MCP Serverのモック（エラー）
        mock_response = Mock()
        mock_response.raise_for_status = Mock(side_effect=httpx.HTTPStatusError(
            "Vector Search Error",
            request=Mock(),
            response=Mock(status_code=500)
        ))

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client_class.return_value = mock_client

            events = []
            async for event in execute_keyword_clearance_stream(
                task_id=sample_keyword_clearance_data["task_id"],
                thread_id=sample_keyword_clearance_data["thread_id"],
                user_id=sample_keyword_clearance_data["user_id"],
                invention_claims=sample_keyword_clearance_data["invention_claims"],
                keywords=sample_keyword_clearance_data["keywords"],
                target_patent_numbers=[],
                use_target_patents=False,
                temperature=0.1,
            ):
                events.append(event)

            # エラーイベントが送信されることを確認
            error_events = [e for e in events if e["type"] == "error"]
            assert len(error_events) >= 1
            assert "message" in error_events[0]

            # タスクがERRORステータスに更新されたことを確認
            task = get_task(sample_keyword_clearance_data["task_id"])
            assert task["status"] == "ERROR"
