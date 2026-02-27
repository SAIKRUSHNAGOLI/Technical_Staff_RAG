"""
Patent Clearance API Routes

特許クリアランス（対比表チェック）のAPIエンドポイント
"""

import json
import logging

from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from fastapi.responses import StreamingResponse

from scheme.req.patent_clearance_request import PatentClearanceRequest
from scheme.res.patent_clearance_response import (
    PatentClearanceResponse,
    PatentClearanceTaskResponse,
)
from services.patent_clearance_service import (
    create_task,
    execute_clearance_batch_analysis,
    execute_clearance_stream,
    get_task,
)

# ログ設定
logger = logging.getLogger(__name__)

# ルーター作成
router = APIRouter(prefix="/patent-clearance", tags=["Patent Clearance"])


@router.post(
    "/execute",
    response_model=PatentClearanceResponse,
    status_code=status.HTTP_200_OK,
    summary="特許クリアランス実行",
    description="発明製品の説明と対象特許を比較し、一致可能性を分析して対比表CSVを生成します",
)
async def execute_patent_clearance(
    request: PatentClearanceRequest,
    background_tasks: BackgroundTasks,
):
    """
    特許クリアランス実行API

    Args:
        request: リクエストデータ
        background_tasks: バックグラウンドタスク

    Returns:
        分析結果（対比表CSV、統計情報）
    """
    logger.info(
        f"Patent clearance execute request: task_id={request.task_id}, "
        f"target_patents={len(request.target_patent_numbers)}"
    )

    try:
        # タスク作成
        create_task(
            task_id=request.task_id,
            thread_id=request.thread_id,
            user_id=request.user_id,
            invention_claims=request.invention_claims,
            target_patent_numbers=request.target_patent_numbers or [],
        )

        logger.info(
            f"Task created: {request.task_id}, "
            f"target_patents={len(request.target_patent_numbers)}"
        )

        # 特許クリアランス分析を実行（Ver.2: 並列バッチ処理）
        result = await execute_clearance_batch_analysis(
            task_id=request.task_id,
            thread_id=request.thread_id,
            invention_claims=request.invention_claims,
            target_patent_numbers=request.target_patent_numbers or [],
            use_target_patents=request.use_target_patents,
        )

        if result["status"] == "completed":
            total_patents = result["total_patents"]
            high_risk_count = result["high_risk_count"]

            # デバッグログ: result の内容を確認
            analysis_results = result.get("analysis_results")
            if analysis_results:
                items_count = len(analysis_results.get("items", []))
                logger.info(
                    f"Analysis results contains {items_count} items for task {request.task_id}"
                )
            else:
                logger.warning(
                    f"Analysis results is None or missing for task {request.task_id}"
                )

            message = (
                f"特許クリアランス分析が完了しました。"
                f"{total_patents}件中{high_risk_count}件の高一致性特許が見つかりました。"
            )

            return PatentClearanceResponse(
                status="completed",
                message=message,
                task_id=request.task_id,
                thread_id=request.thread_id,
                analysis_results=result.get("analysis_results"),  # JSON データを追加
                csv_content=result.get("csv_content"),
                total_patents=total_patents,
                high_risk_count=high_risk_count,
                error_message=None,
            )
        else:
            return PatentClearanceResponse(
                status="error",
                message="特許クリアランス分析に失敗しました",
                task_id=request.task_id,
                thread_id=request.thread_id,
                csv_content=None,
                total_patents=None,
                high_risk_count=None,
                error_message=result.get("error_message", "Unknown error"),
            )

    except Exception as e:
        logger.error(f"Error in execute_patent_clearance: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"特許クリアランス分析中にエラーが発生しました: {str(e)}",
        ) from e


@router.get(
    "/tasks/{task_id}",
    response_model=PatentClearanceTaskResponse,
    status_code=status.HTTP_200_OK,
    summary="タスク状態取得",
    description="特許クリアランスタスクの状態を取得します",
)
async def get_patent_clearance_task(task_id: str):
    """
    タスク状態取得API

    Args:
        task_id: タスクID

    Returns:
        タスク情報
    """
    logger.info(f"Get patent clearance task: task_id={task_id}")

    task = get_task(task_id)

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task not found: {task_id}",
        )

    return PatentClearanceTaskResponse(
        task_id=task["task_id"],
        status=task["status"],
        invention_claims=task["invention_claims"],
        target_patent_numbers=task["target_patent_numbers"],
        csv_content=task.get("csv_content"),
        total_patents=task.get("total_patents"),
        high_risk_count=task.get("high_risk_count"),
        error_message=task.get("error_message"),
        processing_time_ms=task.get("processing_time_ms"),
    )


@router.post(
    "/execute-stream",
    status_code=status.HTTP_200_OK,
    summary="特許クリアランス実行（SSEストリーミング）",
    description="発明製品の説明と対象特許を比較し、一致可能性を分析します。進行状況をSSEでリアルタイム配信します",
)
async def execute_patent_clearance_stream(request: PatentClearanceRequest):
    """
    特許クリアランス実行API（SSEストリーミング版）

    Args:
        request: リクエストデータ

    Returns:
        SSE形式のストリーミングレスポンス
    """
    logger.info(
        f"Patent clearance stream request: task_id={request.task_id}, "
        f"target_patents={len(request.target_patent_numbers)}"
    )

    try:
        # async generator を SSE 形式に変換
        async def event_generator():
            try:
                async for event in execute_clearance_stream(
                    task_id=request.task_id,
                    thread_id=request.thread_id,
                    user_id=request.user_id,
                    invention_claims=request.invention_claims,
                    target_patent_numbers=request.target_patent_numbers or [],
                    use_target_patents=request.use_target_patents,
                    temperature=request.temperature,
                ):
                    # SSE 形式: data: {json}\n\n
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            except Exception as e:
                logger.error(f"Patent clearance stream execution error: {e}")
                error_event = {
                    "type": "error",
                    "message": f"クリアランス分析中にエラーが発生しました: {str(e)}",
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
        logger.error(f"Patent clearance stream setup error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Patent clearance stream setup failed: {str(e)}",
        ) from e
