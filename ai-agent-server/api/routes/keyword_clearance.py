"""
Keyword Clearance API Routes

キーワード特許クリアランスのAPIエンドポイント
"""

import json
import logging

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse

from scheme.req.keyword_clearance_request import KeywordClearanceRequest
from scheme.res.keyword_clearance_response import (
    KeywordClearanceResponse,
    KeywordClearanceTaskResponse,
)
from services.keyword_clearance_service import (
    create_task,
    execute_keyword_clearance_analysis,
    execute_keyword_clearance_batch_analysis,
    execute_keyword_clearance_stream as keyword_clearance_stream_service,
    get_task,
)

# ログ設定
logger = logging.getLogger(__name__)

# ルーター作成
router = APIRouter(prefix="/keyword-clearance", tags=["Keyword Clearance"])


@router.post(
    "/execute",
    response_model=KeywordClearanceResponse,
    status_code=status.HTTP_200_OK,
    summary="キーワード特許クリアランス実行",
    description="キーワードを軸に発明製品と対象特許を比較し、一致可能性を分析します",
)
async def execute_keyword_clearance(request: KeywordClearanceRequest):
    """
    キーワード特許クリアランス実行API

    Args:
        request: リクエストデータ

    Returns:
        分析結果（対比表（サマリー表）、請求項・構成要件ごとの評価リスト、統計情報）
    """
    logger.info(
        f"Keyword clearance execute request: task_id={request.task_id}, "
        f"target_patents={len(request.target_patent_numbers)}, "
        f"keywords={len(request.keywords)}"
    )

    try:
        # タスク作成
        create_task(
            task_id=request.task_id,
            thread_id=request.thread_id,
            user_id=request.user_id,
            invention_claims=request.invention_claims,
            keywords=request.keywords,
            target_patent_numbers=request.target_patent_numbers or [],
        )

        logger.info(
            f"Task created: {request.task_id}, "
            f"target_patents={len(request.target_patent_numbers)}, "
            f"keywords={len(request.keywords)}"
        )

        # キーワード特許クリアランス分析を実行（並列バッチ処理）
        result = await execute_keyword_clearance_batch_analysis(
            task_id=request.task_id,
            invention_claims=request.invention_claims,
            keywords=request.keywords,
            target_patent_numbers=request.target_patent_numbers or [],
            use_target_patents=request.use_target_patents,
        )

        if result["status"] == "completed":
            total_patents = result["total_patents"]
            match_count = result["match_count"]
            uncertain_count = result["uncertain_count"]
            mismatch_count = result["mismatch_count"]

            message = (
                f"キーワード特許クリアランス分析が完了しました。"
                f"{total_patents}件中{match_count}件の一致可能性あり（○）、"
                f"{uncertain_count}件の不確実（△）、{mismatch_count}件の不一致（×）の特許が見つかりました。"
            )

            return KeywordClearanceResponse(
                status="completed",
                message=message,
                task_id=request.task_id,
                thread_id=request.thread_id,
                summary_table=result.get("summary_table"),
                claim_evaluations=result.get("claim_evaluations"),
                total_patents=total_patents,
                match_count=match_count,
                uncertain_count=uncertain_count,
                mismatch_count=mismatch_count,
                error_message=None,
            )
        else:
            return KeywordClearanceResponse(
                status="error",
                message="キーワード特許クリアランス分析に失敗しました",
                task_id=request.task_id,
                thread_id=request.thread_id,
                summary_table=None,
                claim_evaluations=None,
                total_patents=None,
                match_count=None,
                uncertain_count=None,
                mismatch_count=None,
                error_message=result.get("error_message", "Unknown error"),
            )

    except Exception as e:
        logger.error(f"Error in execute_keyword_clearance: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"キーワード特許クリアランス分析中にエラーが発生しました: {str(e)}",
        ) from e


@router.get(
    "/tasks/{task_id}",
    response_model=KeywordClearanceTaskResponse,
    status_code=status.HTTP_200_OK,
    summary="タスク状態取得",
    description="キーワード特許クリアランスタスクの状態を取得します",
)
async def get_keyword_clearance_task(task_id: str):
    """
    タスク状態取得API

    Args:
        task_id: タスクID

    Returns:
        タスク情報
    """
    logger.info(f"Get keyword clearance task: task_id={task_id}")

    task = get_task(task_id)

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task not found: {task_id}",
        )

    return KeywordClearanceTaskResponse(
        task_id=task["task_id"],
        status=task["status"],
        keywords=task["keywords"],
        target_patent_numbers=task["target_patent_numbers"],
        summary_table=task.get("summary_table"),
        claim_evaluations=task.get("claim_evaluations"),
        total_patents=task.get("total_patents"),
        match_count=task.get("match_count"),
        uncertain_count=task.get("uncertain_count"),
        mismatch_count=task.get("mismatch_count"),
        error_message=task.get("error_message"),
        processing_time_ms=task.get("processing_time_ms"),
    )


@router.post(
    "/execute-stream",
    status_code=status.HTTP_200_OK,
    summary="キーワード特許クリアランス実行（SSEストリーミング）",
    description="キーワードを軸に発明製品と対象特許を比較し、一致可能性を分析します。進行状況をSSEでリアルタイム配信します",
)
async def execute_keyword_clearance_stream(request: KeywordClearanceRequest):
    """
    キーワード特許クリアランス実行API（SSEストリーミング版）

    Args:
        request: リクエストデータ

    Returns:
        SSE形式のストリーミングレスポンス
    """
    logger.info(
        f"Keyword clearance stream request: task_id={request.task_id}, "
        f"target_patents={len(request.target_patent_numbers) if request.target_patent_numbers else 0}, "
        f"keywords={len(request.keywords)}, "
        f"use_target_patents={request.use_target_patents}"
    )

    try:
        # async generator を SSE 形式に変換
        async def event_generator():
            try:
                async for event in keyword_clearance_stream_service(
                    task_id=request.task_id,
                    thread_id=request.thread_id,
                    user_id=request.user_id,
                    invention_claims=request.invention_claims,
                    keywords=request.keywords,
                    target_patent_numbers=request.target_patent_numbers or [],
                    use_target_patents=request.use_target_patents,
                    temperature=request.temperature,
                ):
                    # SSE 形式: data: {json}\n\n
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            except Exception as e:
                logger.error(f"Keyword clearance stream execution error: {e}")
                error_event = {
                    "type": "error",
                    "message": f"キーワード特許クリアランス分析中にエラーが発生しました: {str(e)}",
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

    except Exception as e:
        logger.error(f"Keyword clearance stream endpoint error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"キーワード特許クリアランス分析の開始に失敗しました: {str(e)}",
        ) from e
