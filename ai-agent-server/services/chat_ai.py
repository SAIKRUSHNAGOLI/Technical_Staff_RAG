"""
Chat AI Service

Chat AI のビジネスロジックを提供するサービス層
MCP Server を呼び出してAI処理を実行
"""

import logging
import os
from typing import Dict, List, Optional

import httpx
from dotenv import load_dotenv

from app_types import AIAgentType

# 環境変数を読み込み
load_dotenv()

# ログ設定
logger = logging.getLogger(__name__)

# MCP Server設定
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8030")


async def call_mcp_chat_ai_generate(message: str) -> Dict[str, str]:
    """
    MCP Serverのchat_ai_generate REST APIを呼び出す

    Args:
        message: ユーザーメッセージ

    Returns:
        AI応答データ {"response": str, "status": str}

    Raises:
        httpx.HTTPError: MCP Server呼び出しエラー
        Exception: その他のエラー
    """
    logger.info(f"Calling MCP Server chat-ai/generate API (message length: {len(message)})")

    payload = {"message": message}

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{MCP_SERVER_URL}/api/v1/mcp/chat-ai/generate",
                json=payload,
                headers={"Content-Type": "application/json"},
            )

            response.raise_for_status()

            result = response.json()

            logger.info(f"MCP Server response received: {len(str(result))} bytes")

            return result

    except httpx.TimeoutException as e:
        logger.error(f"MCP Server timeout: {str(e)}")
        raise Exception(
            "処理がタイムアウトしました。時間をおいて再度お試しください。"
        ) from e
    except httpx.HTTPError as e:
        logger.error(f"MCP Server HTTP error: {str(e)}")
        raise Exception(
            "MCP Serverへの接続に失敗しました。時間をおいて再度お試しください。"
        ) from e
    except Exception as e:
        logger.error(f"MCP Server call error: {str(e)}", exc_info=True)
        raise


async def generate_ai_response(content: str) -> str:
    """
    ユーザーメッセージに対するAI応答を生成する

    Args:
        content: ユーザーメッセージの内容

    Returns:
        AI応答テキスト
    """
    try:
        # MCP Serverを呼び出し
        result = await call_mcp_chat_ai_generate(message=content)

        # レスポンスからテキストを抽出
        ai_answer = result.get("response", "")

        if not ai_answer:
            logger.warning("MCP Server returned empty response")
            return "申し訳ありません、応答を生成できませんでした。"

        logger.info(f"AI response generated successfully (length: {len(ai_answer)})")
        return ai_answer

    except Exception as error:
        logger.error(f"AI応答の生成に失敗しました: {str(error)}")
        return "申し訳ありません、応答を生成できません"


async def call_mcp_chat_ai_generate_title(
    messages: List[Dict[str, str]], agent_type: str
) -> Dict[str, str]:
    """
    MCP Serverのchat_ai_generate_title REST APIを呼び出す

    Args:
        messages: 会話履歴
        agent_type: AI Agent タイプ

    Returns:
        タイトルデータ {"title": str, "status": str}

    Raises:
        httpx.HTTPError: MCP Server呼び出しエラー
        Exception: その他のエラー
    """
    logger.info(
        f"Calling MCP Server chat-ai/generate-title API (agent_type={agent_type}, messages={len(messages)})"
    )

    payload = {"messages": messages, "agent_type": agent_type}

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{MCP_SERVER_URL}/api/v1/mcp/chat-ai/generate-title",
                json=payload,
                headers={"Content-Type": "application/json"},
            )

            response.raise_for_status()

            result = response.json()

            logger.info(f"MCP Server title response received")

            return result

    except httpx.TimeoutException as e:
        logger.error(f"MCP Server timeout: {str(e)}")
        raise Exception(
            "処理がタイムアウトしました。時間をおいて再度お試しください。"
        ) from e
    except httpx.HTTPError as e:
        logger.error(f"MCP Server HTTP error: {str(e)}")
        raise Exception(
            "MCP Serverへの接続に失敗しました。時間をおいて再度お試しください。"
        ) from e
    except Exception as e:
        logger.error(f"MCP Server call error: {str(e)}", exc_info=True)
        raise


async def generate_thread_title(
    messages: List[Dict[str, str]], agent_type: Optional[AIAgentType] = None
) -> str:
    """
    ユーザーとAIのやり取りからスレッド名を自動生成する

    Args:
        messages: 会話メッセージの配列 [{"sender": "user/ai", "content": "..."}]
        agent_type: AI Agent の種類（省略時は CHAT_AI）

    Returns:
        生成されたスレッド名
    """
    try:
        # デフォルトは CHAT_AI
        if agent_type is None:
            agent_type = AIAgentType.CHAT_AI

        # AIAgentType を文字列に変換
        agent_type_str = agent_type.value

        # MCP Serverを呼び出し
        result = await call_mcp_chat_ai_generate_title(
            messages=messages, agent_type=agent_type_str
        )

        # レスポンスからタイトルを抽出
        title = result.get("title", "")

        # 余分な空白や改行を削除
        title = title.strip()

        # 空文字列の場合はフォールバック
        if not title:
            logger.warning(
                f"Thread title generation returned empty string "
                f"(agent_type={agent_type_str}). Using fallback title."
            )
            title = "新しい会話"

        logger.info(
            f"Thread title generated successfully (agent_type={agent_type_str}): {title}"
        )
        return title

    except Exception as error:
        logger.error(f"スレッドタイトル生成に失敗しました: {str(error)}")
        return "新しい会話"
