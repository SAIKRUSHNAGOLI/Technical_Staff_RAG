"""
Unit tests for Chat AI Service

MCP Server 統合後のテスト
"""

from unittest.mock import AsyncMock, patch

import pytest

from app_types import AIAgentType
from services.chat_ai import generate_ai_response, generate_thread_title


class TestGenerateAIResponse:
    """Test generate_ai_response function (MCP Server integration)"""

    @pytest.mark.asyncio
    @patch("services.chat_ai.call_mcp_chat_ai_generate")
    async def test_generate_response_success(self, mock_mcp_call):
        """正常系: AI応答が正しく生成されることを確認"""
        # モックの設定
        mock_mcp_call.return_value = {
            "response": "バイオマスプラスチックは、植物由来の原料から作られる生分解性プラスチックです。",
            "status": "success",
        }

        # テスト実行
        response = await generate_ai_response("バイオマスプラスチックについて教えてください")

        # 検証
        assert response == "バイオマスプラスチックは、植物由来の原料から作られる生分解性プラスチックです。"
        mock_mcp_call.assert_called_once_with(
            message="バイオマスプラスチックについて教えてください"
        )

    @pytest.mark.asyncio
    @patch("services.chat_ai.call_mcp_chat_ai_generate")
    async def test_generate_response_handles_empty_response(self, mock_mcp_call):
        """空のレスポンスが返された場合、適切なフォールバックメッセージを返すことを確認"""
        # モックの設定（空のレスポンス）
        mock_mcp_call.return_value = {"response": "", "status": "success"}

        # テスト実行
        response = await generate_ai_response("質問")

        # 検証（フォールバックメッセージが返される）
        assert response == "申し訳ありません、応答を生成できませんでした。"
        mock_mcp_call.assert_called_once()

    @pytest.mark.asyncio
    @patch("services.chat_ai.call_mcp_chat_ai_generate")
    async def test_generate_response_handles_error_gracefully(self, mock_mcp_call):
        """エラー時に適切なフォールバックメッセージを返すことを確認"""
        # モックの設定（エラーを発生させる）
        mock_mcp_call.side_effect = Exception("MCP Server エラー")

        # テスト実行
        response = await generate_ai_response("質問")

        # 検証（フォールバックメッセージが返される）
        assert response == "申し訳ありません、応答を生成できません"
        mock_mcp_call.assert_called_once()


class TestGenerateThreadTitle:
    """Test generate_thread_title function with different agent types (MCP Server integration)"""

    @pytest.fixture
    def sample_messages(self):
        """サンプルメッセージ"""
        return [
            {"sender": "user", "content": "バイオマスプラスチックの市場動向を調査してください"},
            {
                "sender": "ai",
                "content": "承知いたしました。バイオマスプラスチック市場の調査を開始します。",
            },
        ]

    @pytest.mark.asyncio
    @patch("services.chat_ai.call_mcp_chat_ai_generate_title")
    async def test_generate_title_with_chat_ai_agent(
        self, mock_mcp_call, sample_messages
    ):
        """CHAT_AI Agent でタイトル生成が正しく動作することを確認"""
        # モックの設定
        mock_mcp_call.return_value = {
            "title": "バイオマスプラスチック市場調査",
            "status": "success",
        }

        # テスト実行
        title = await generate_thread_title(sample_messages, AIAgentType.CHAT_AI)

        # 検証
        assert title == "バイオマスプラスチック市場調査"
        mock_mcp_call.assert_called_once_with(
            messages=sample_messages, agent_type="CHAT_AI"
        )

    @pytest.mark.asyncio
    @patch("services.chat_ai.call_mcp_chat_ai_generate_title")
    async def test_generate_title_with_patent_search_agent(
        self, mock_mcp_call, sample_messages
    ):
        """PATENT_SEARCH Agent でタイトル生成が正しく動作することを確認"""
        # モックの設定
        mock_mcp_call.return_value = {
            "title": "バイオマスプラスチックの特許検索",
            "status": "success",
        }

        # テスト実行
        title = await generate_thread_title(
            sample_messages, AIAgentType.PATENT_SEARCH
        )

        # 検証
        assert title == "バイオマスプラスチックの特許検索"
        mock_mcp_call.assert_called_once_with(
            messages=sample_messages, agent_type="PATENT_SEARCH"
        )

    @pytest.mark.asyncio
    @patch("services.chat_ai.call_mcp_chat_ai_generate_title")
    async def test_generate_title_defaults_to_chat_ai(
        self, mock_mcp_call, sample_messages
    ):
        """agent_type を省略した場合、CHAT_AI がデフォルトになることを確認"""
        # モックの設定
        mock_mcp_call.return_value = {"title": "デフォルトタイトル", "status": "success"}

        # テスト実行（agent_type を省略）
        title = await generate_thread_title(sample_messages)

        # 検証
        assert title == "デフォルトタイトル"
        mock_mcp_call.assert_called_once_with(
            messages=sample_messages, agent_type="CHAT_AI"
        )

    @pytest.mark.asyncio
    @patch("services.chat_ai.call_mcp_chat_ai_generate_title")
    async def test_generate_title_handles_error_gracefully(
        self, mock_mcp_call, sample_messages
    ):
        """エラー時に適切なフォールバックタイトルを返すことを確認"""
        # モックの設定（エラーを発生させる）
        mock_mcp_call.side_effect = Exception("MCP Server エラー")

        # テスト実行
        title = await generate_thread_title(sample_messages, AIAgentType.CHAT_AI)

        # 検証（フォールバックタイトルが返される）
        assert title == "新しい会話"
        mock_mcp_call.assert_called_once()

    @pytest.mark.asyncio
    @patch("services.chat_ai.call_mcp_chat_ai_generate_title")
    async def test_generate_title_trims_whitespace(
        self, mock_mcp_call, sample_messages
    ):
        """タイトルの前後の空白が削除されることを確認"""
        # モックの設定（前後に空白を含む）
        mock_mcp_call.return_value = {"title": "  タイトル  \n", "status": "success"}

        # テスト実行
        title = await generate_thread_title(sample_messages, AIAgentType.CHAT_AI)

        # 検証（空白が削除されている）
        assert title == "タイトル"
        mock_mcp_call.assert_called_once()

    @pytest.mark.asyncio
    @patch("services.chat_ai.call_mcp_chat_ai_generate_title")
    async def test_generate_title_handles_empty_string_gracefully(
        self, mock_mcp_call, sample_messages
    ):
        """空文字列が返された場合、フォールバックタイトルを返すことを確認"""
        # モックの設定（空文字列を返す）
        mock_mcp_call.return_value = {"title": "", "status": "success"}

        # テスト実行
        title = await generate_thread_title(sample_messages, AIAgentType.CHAT_AI)

        # 検証（フォールバックタイトルが返される）
        assert title == "新しい会話"
        mock_mcp_call.assert_called_once()
