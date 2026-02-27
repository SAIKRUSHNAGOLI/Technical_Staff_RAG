"""
Patent Search API Routes

System ServerからのPatent Search関連のAI Agent処理を受け付けるAPIエンドポイント
"""

import logging

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException

# Schemas
from scheme.req import PatentSearchRequest
from scheme.res import PatentSearchResponse

# Services
from services import patent_search

# 環境変数を読み込み
load_dotenv()

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/patent-search", tags=["patent-search"])


@router.post("/generate", response_model=PatentSearchResponse)
async def generate_search_query(request: PatentSearchRequest):
    """
    特許検索式生成エンドポイント

    発明内容から特許検索式を生成する
    """
    try:
        logger.info(
            f"特許検索式生成開始: task_id={request.task_id}, "
            f"search_type={request.search_type}"
        )

        # Service層を通じて検索式を生成
        search_query = await patent_search.generate_search_query(
            invention_description=request.invention_description,
            search_type=request.search_type,
        )

        logger.info(f"特許検索式生成完了: task_id={request.task_id}")

        return PatentSearchResponse(
            status="success",
            message="特許検索式を生成しました",
            search_query=search_query,
            search_type=request.search_type,
            task_id=request.task_id,
            thread_id=request.thread_id,
        )

    except ValueError as e:
        logger.error(f"特許検索式生成エラー（不正な検索タイプ）: {str(e)}")
        raise HTTPException(
            status_code=400, detail=f"不正な検索タイプです: {str(e)}"
        ) from e
    except RuntimeError as e:
        logger.error(f"特許検索式生成エラー（環境変数不足）: {str(e)}")
        raise HTTPException(
            status_code=500, detail=f"サーバー設定エラー: {str(e)}"
        ) from e
    except Exception as e:
        logger.error(f"特許検索式生成エラー: {str(e)}")
        raise HTTPException(
            status_code=500, detail=f"特許検索式生成に失敗しました: {str(e)}"
        ) from e
