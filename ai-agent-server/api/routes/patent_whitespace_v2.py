"""
Patent Whitespace V2 API Routes

特許ホワイトスペース探索 Ver.2 のAPIエンドポイント
Step1: 概要リスト生成、Step2: 詳細リスト生成
"""

import json
import logging

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse

from scheme.req.patent_whitespace_v2_request import (
    PatentWhitespaceV2Step1Request,
    PatentWhitespaceV2Step2Request,
)
from scheme.res.patent_whitespace_v2_response import (
    PatentWhitespaceV2Step1Response,
    PatentWhitespaceV2Step2Response,
    PatentWhitespaceV2TaskResponse,
)
from services.patent_whitespace_v2_service import (
    create_task,
    execute_whitespace_v2_step1,
    execute_whitespace_v2_step2_stream,
    get_task,
)

# ログ設定
logger = logging.getLogger(__name__)

# ルーター作成
router = APIRouter(prefix="/patent-whitespace-v2", tags=["Patent Whitespace V2"])


@router.post(
    "/step1",
    response_model=PatentWhitespaceV2Step1Response,
    status_code=status.HTTP_200_OK,
    summary="Step1: 概要リスト生成",
    description="仮請求項を構成要件に分解し、類似特許に対して構成要件ごとの ○/△/× 判定と記載場所を抽出します",
)
async def generate_overview_list(request: PatentWhitespaceV2Step1Request):
    """
    Step1: 概要リスト生成API

    Args:
        request: リクエストデータ

    Returns:
        比較表データ
    """
    logger.info(
        f"Patent whitespace V2 step1 request: task_id={request.task_id}, "
        f"provisional_claims={len(request.provisional_claims)}"
    )

    try:
        # Step1: 概要リスト生成を実行
        result = await execute_whitespace_v2_step1(
            task_id=request.task_id,
            thread_id=request.thread_id,
            user_id=request.user_id,
            provisional_claims=request.provisional_claims,
            top=request.top,
        )

        if result["status"] == "step1_completed":
            total_count = result["total_count"]

            return PatentWhitespaceV2Step1Response(
                status="step1_completed",
                message=f"概要リストが生成されました（{total_count}件）。詳細リストを生成しますか？",
                task_id=request.task_id,
                thread_id=request.thread_id,
                comparison_table=result["comparison_table"],
                total_count=total_count,
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Step1 execution failed: {result.get('error_message', 'Unknown error')}",
            )

    except Exception as e:
        logger.error(f"Step1 execution error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Step1 execution failed: {str(e)}",
        )


@router.post(
    "/step2",
    status_code=status.HTTP_200_OK,
    summary="Step2: 詳細リスト生成（SSEストリーミング）",
    description="Step1の結果を活用して、スコア(%)と根拠を追加します。進行状況をSSEでリアルタイム配信します",
)
async def generate_detailed_list_stream(request: PatentWhitespaceV2Step2Request):
    """
    Step2: 詳細リスト生成API（SSEストリーミング版）

    Args:
        request: リクエストデータ

    Returns:
        SSE形式のストリーミングレスポンス
    """
    logger.info(
        f"Patent whitespace V2 step2 stream request: task_id={request.task_id}, "
        f"target_patents={len(request.target_patent_numbers)}"
    )

    try:
        # タスク取得
        task = get_task(request.task_id)
        logger.debug(
            f"Task lookup result: task_id={request.task_id}, task_exists={task is not None}"
        )
        if not task:
            logger.error(f"Task not found: task_id={request.task_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Task not found: {request.task_id}",
            )

        # Step1の結果を取得
        step1_comparison_table = request.step1_comparison_table
        if not step1_comparison_table:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Step1 results not found. Please execute Step1 first.",
            )

        # async generator を SSE 形式に変換
        async def event_generator():
            try:
                async for event in execute_whitespace_v2_step2_stream(
                    task_id=request.task_id,
                    thread_id=request.thread_id,
                    provisional_claims=request.provisional_claims,
                    target_patent_numbers=request.target_patent_numbers,
                    step1_comparison_table=step1_comparison_table,
                    temperature=request.temperature,
                ):
                    # SSE 形式: data: {json}\n\n
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            except Exception as e:
                logger.error(f"Step2 stream execution error: {e}")
                error_event = {
                    "type": "error",
                    "message": f"Step2 execution failed: {str(e)}",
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
        logger.error(f"Step2 stream setup error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Step2 stream setup failed: {str(e)}",
        )


@router.get(
    "/tasks/{task_id}",
    response_model=PatentWhitespaceV2TaskResponse,
    status_code=status.HTTP_200_OK,
    summary="タスク取得",
    description="特許ホワイトスペース探索 Ver.2 タスクの状態を取得します",
)
async def get_whitespace_v2_task(task_id: str):
    """
    タスク取得API

    Args:
        task_id: タスクID

    Returns:
        タスク情報
    """
    logger.info(f"Get whitespace V2 task: task_id={task_id}")

    task = get_task(task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task not found: {task_id}",
        )

    return PatentWhitespaceV2TaskResponse(
        task_id=task["task_id"],
        status=task["status"],
        provisional_claims=task["provisional_claims"],
        comparison_table=task.get("comparison_table"),
        detailed_comparison_table=task.get("detailed_comparison_table"),
        total_patents=task.get("total_patents"),
        match_count=task.get("match_count"),
        uncertain_count=task.get("uncertain_count"),
        mismatch_count=task.get("mismatch_count"),
        error_message=task.get("error_message"),
        processing_time_ms=task.get("processing_time_ms"),
    )
