"""
Patent Whitespace API Routes

特許ホワイトスペース探索のAPIエンドポイント
Phase 1: 類似特許探索、Phase 2: 新規性評価
"""

import json
import logging

from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from fastapi.responses import StreamingResponse

from scheme.req.patent_whitespace_request import (
    PatentWhitespaceClearanceRequest,
    PatentWhitespaceSearchRequest,
)
from scheme.res.patent_whitespace_response import (
    PatentWhitespaceClearanceResponse,
    PatentWhitespaceSearchResponse,
    PatentWhitespaceTaskResponse,
)
from services.patent_whitespace_service import (
    create_task,
    execute_whitespace_clearance,
    execute_whitespace_clearance_stream,
    execute_whitespace_search,
    get_task,
)

# ログ設定
logger = logging.getLogger(__name__)

# ルーター作成
router = APIRouter(prefix="/patent-whitespace", tags=["Patent Whitespace"])


@router.post(
    "/search",
    response_model=PatentWhitespaceSearchResponse,
    status_code=status.HTTP_200_OK,
    summary="Phase 1: 類似特許探索",
    description="仮請求項から類似度の高い特許を最大1000件抽出します",
)
async def search_similar_patents(
    request: PatentWhitespaceSearchRequest,
    background_tasks: BackgroundTasks,
):
    """
    Phase 1: 類似特許探索API

    Args:
        request: リクエストデータ
        background_tasks: バックグラウンドタスク

    Returns:
        類似特許リスト
    """
    logger.info(
        f"Patent whitespace search request: task_id={request.task_id}, "
        f"provisional_claims={len(request.provisional_claims)}"
    )

    try:
        # Phase 1: 類似特許探索を実行
        result = await execute_whitespace_search(
            task_id=request.task_id,
            thread_id=request.thread_id,
            user_id=request.user_id,
            provisional_claims=request.provisional_claims,
        )

        if result["status"] == "phase1_completed":
            total_count = result["total_count"]

            return PatentWhitespaceSearchResponse(
                status="phase1_completed",
                message=f"類似特許{total_count}件を発見しました。新規性評価を実行しますか？",
                task_id=request.task_id,
                thread_id=request.thread_id,
                similar_patents=result["similar_patents"],
                total_count=total_count,
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Phase 1 execution failed: {result.get('error_message', 'Unknown error')}",
            )

    except Exception as e:
        logger.error(f"Phase 1 execution error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Phase 1 execution failed: {str(e)}",
        )


@router.post(
    "/clearance",
    response_model=PatentWhitespaceClearanceResponse,
    status_code=status.HTTP_200_OK,
    summary="Phase 2: 新規性評価",
    description="仮請求項と既存特許を比較し、新規性スコア（0-100点）を算出します",
)
async def evaluate_novelty(
    request: PatentWhitespaceClearanceRequest,
    background_tasks: BackgroundTasks,
):
    """
    Phase 2: 新規性評価API

    Args:
        request: リクエストデータ
        background_tasks: バックグラウンドタスク

    Returns:
        新規性評価結果（対比表、新規性スコア）
    """
    logger.info(
        f"Patent whitespace clearance request: task_id={request.task_id}, "
        f"target_patents={len(request.target_patent_numbers)}"
    )

    try:
        # タスク取得
        task = get_task(request.task_id)
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Task not found: {request.task_id}",
            )

        # Phase 1の結果を取得
        similar_patents = task.get("similar_patents")
        if not similar_patents:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Phase 1 results not found. Please execute Phase 1 first.",
            )

        # Phase 2: 新規性評価を実行
        result = await execute_whitespace_clearance(
            task_id=request.task_id,
            provisional_claims=request.provisional_claims,
            similar_patents=similar_patents,
        )

        if result["status"] == "completed":
            return PatentWhitespaceClearanceResponse(
                status="completed",
                message="新規性評価が完了しました。",
                task_id=request.task_id,
                thread_id=request.thread_id,
                novelty_analysis=result["novelty_analysis"],
                total_patents=result["total_patents"],
                high_novelty_count=result["high_novelty_count"],
                low_novelty_count=result["low_novelty_count"],
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Phase 2 execution failed: {result.get('error_message', 'Unknown error')}",
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Phase 2 execution error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Phase 2 execution failed: {str(e)}",
        )


@router.post(
    "/clearance-stream",
    status_code=status.HTTP_200_OK,
    summary="Phase 2: 新規性評価（SSEストリーミング）",
    description="仮請求項と既存特許を比較し、新規性スコアを算出します。進行状況をSSEでリアルタイム配信します",
)
async def evaluate_novelty_stream(request: PatentWhitespaceClearanceRequest):
    """
    Phase 2: 新規性評価API（SSEストリーミング版）

    Args:
        request: リクエストデータ

    Returns:
        SSE形式のストリーミングレスポンス
    """
    logger.info(
        f"Patent whitespace clearance stream request: task_id={request.task_id}, "
        f"target_patents={len(request.target_patent_numbers)}"
    )

    try:
        # タスク取得
        task = get_task(request.task_id)
        logger.debug(f"Task lookup result: task_id={request.task_id}, task_exists={task is not None}")
        if not task:
            logger.error(f"Task not found: task_id={request.task_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Task not found: {request.task_id}",
            )

        # Phase 1の結果を取得
        similar_patents = task.get("similar_patents")
        if not similar_patents:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Phase 1 results not found. Please execute Phase 1 first.",
            )

        # async generator を SSE 形式に変換
        async def event_generator():
            try:
                async for event in execute_whitespace_clearance_stream(
                    task_id=request.task_id,
                    thread_id=request.thread_id,
                    provisional_claims=request.provisional_claims,
                    similar_patents=similar_patents,
                ):
                    # SSE 形式: data: {json}\n\n
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            except Exception as e:
                logger.error(f"Phase 2 stream execution error: {e}")
                error_event = {
                    "type": "error",
                    "message": f"Phase 2 execution failed: {str(e)}",
                    "task_id": request.task_id,
                }
                yield f"data: {json.dumps(error_event, ensure_ascii=False)}\n\n"

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",  # nginx のバッファリングを無効化
            },
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Phase 2 stream setup error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Phase 2 stream setup failed: {str(e)}",
        )


@router.get(
    "/tasks/{task_id}",
    response_model=PatentWhitespaceTaskResponse,
    status_code=status.HTTP_200_OK,
    summary="タスク取得",
    description="特許ホワイトスペース探索タスクの状態を取得します",
)
async def get_whitespace_task(task_id: str):
    """
    タスク取得API

    Args:
        task_id: タスクID

    Returns:
        タスク情報
    """
    logger.info(f"Get whitespace task: task_id={task_id}")

    task = get_task(task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task not found: {task_id}",
        )

    return PatentWhitespaceTaskResponse(
        task_id=task["task_id"],
        status=task["status"],
        provisional_claims=task["provisional_claims"],
        similar_patents=task.get("similar_patents"),
        novelty_analysis=task.get("novelty_analysis"),
        total_patents=task.get("total_patents"),
        high_novelty_count=task.get("high_novelty_count"),
        low_novelty_count=task.get("low_novelty_count"),
        error_message=task.get("error_message"),
        processing_time_ms=task.get("processing_time_ms"),
    )
