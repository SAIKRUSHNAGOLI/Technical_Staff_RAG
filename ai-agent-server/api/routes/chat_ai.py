"""
Chat AI API Routes

System ServerからのChat AI関連のAI Agent処理を受け付けるAPIエンドポイント
"""

import logging

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException

# Schemas
from scheme.req import ChatRequest, ThreadTitleRequest
from scheme.res import ChatResponse, ThreadTitleResponse

# Services
from services import chat_ai

# 環境変数を読み込み
load_dotenv()

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat-ai", tags=["chat-ai"])


@router.post("/generate", response_model=ChatResponse)
async def generate_ai_response(request: ChatRequest):
    """
    Chat AI 応答生成エンドポイント

    ユーザーメッセージに対するAI応答を生成する
    """
    try:
        logger.info(f"Chat AI 応答生成開始: message={request.message[:50]}...")

        # Service層を通じてAI応答を生成
        ai_response = await chat_ai.generate_ai_response(content=request.message)

        logger.info("Chat AI 応答生成完了")

        return ChatResponse(response=ai_response, status="success")

    except RuntimeError as e:
        logger.error(f"Chat AI 応答生成エラー（環境変数不足）: {str(e)}")
        raise HTTPException(
            status_code=500, detail=f"サーバー設定エラー: {str(e)}"
        ) from e
    except Exception as e:
        logger.error(f"Chat AI 応答生成エラー: {str(e)}")
        raise HTTPException(
            status_code=500, detail=f"AI応答の生成に失敗しました: {str(e)}"
        ) from e


@router.post("/generate-title", response_model=ThreadTitleResponse)
async def generate_thread_title(request: ThreadTitleRequest):
    """
    スレッドタイトル生成エンドポイント

    会話履歴からスレッドタイトルを自動生成する
    AI Agent の種類に応じて最適なタイトルを生成
    """
    try:
        logger.info(
            f"スレッドタイトル生成開始: messages_count={len(request.messages)}, agent_type={request.agent_type.value if request.agent_type else 'CHAT_AI'}"
        )

        # Service層を通じてタイトルを生成
        title = await chat_ai.generate_thread_title(
            messages=request.messages, agent_type=request.agent_type
        )

        logger.info(f"スレッドタイトル生成完了: {title}")

        return ThreadTitleResponse(title=title, status="success")

    except RuntimeError as e:
        logger.error(f"スレッドタイトル生成エラー（環境変数不足）: {str(e)}")
        raise HTTPException(
            status_code=500, detail=f"サーバー設定エラー: {str(e)}"
        ) from e
    except Exception as e:
        logger.error(f"スレッドタイトル生成エラー: {str(e)}")
        raise HTTPException(
            status_code=500, detail=f"スレッドタイトルの生成に失敗しました: {str(e)}"
        ) from e
