"""
Patent Structure Table API Routes

特許の構成表作成のAPIエンドポイント
"""

import logging

from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from scheme.req.patent_structure_table_request import (
    PatentStructureTableExtractRequest,
)
from scheme.res.patent_structure_table_response import (
    PatentStructureTableExtractResponse,
    PatentStructureTableTaskResponse,
)
from services.patent_structure_table_service import (
    create_task,
    extract_patent_structure,
    get_task,
)

# ログ設定
logger = logging.getLogger(__name__)

# ルーター作成
router = APIRouter(prefix="/patent-structure-table", tags=["Patent Structure Table"])


@router.post(
    "/extract",
    response_model=PatentStructureTableExtractResponse,
    status_code=status.HTTP_200_OK,
    summary="特許構成表抽出",
    description="PDFファイルから特許請求項を抽出して構造化データとして返します",
)
async def extract_patent_structure_table(
    request: PatentStructureTableExtractRequest,
    background_tasks: BackgroundTasks,
):
    """
    特許構成表抽出API

    Args:
        request: リクエストデータ
        background_tasks: バックグラウンドタスク

    Returns:
        抽出結果
    """
    logger.info(
        f"Patent structure table extract request: task_id={request.task_id}, "
        f"filename={request.filename}"
    )

    try:
        # ファイルサイズを計算（Base64デコード後のサイズ）
        file_size_bytes = len(request.pdf_content) * 3 // 4

        # タスク作成
        create_task(
            task_id=request.task_id,
            thread_id=request.thread_id,
            user_id=request.user_id,
            filename=request.filename,
            file_size_bytes=file_size_bytes,
        )

        logger.info(
            f"Task created: {request.task_id}, file_size={file_size_bytes} bytes"
        )

        # 特許構成表を抽出（同期処理）
        result = await extract_patent_structure(
            task_id=request.task_id,
            pdf_content=request.pdf_content,
            filename=request.filename,
        )

        if result["status"] == "completed":
            return PatentStructureTableExtractResponse(
                status="completed",
                message="特許請求項の抽出が完了しました",
                task_id=request.task_id,
                thread_id=request.thread_id,
                structured_data={
                    "patentNumber": result["patent_number"],
                    "title": result["title"],
                    "claims": result["claims"],
                    "summary": result["summary"],
                },
                error_message=None,
            )
        else:
            return PatentStructureTableExtractResponse(
                status="error",
                message="特許請求項の抽出に失敗しました",
                task_id=request.task_id,
                thread_id=request.thread_id,
                structured_data=None,
                error_message=result.get("error_message", "Unknown error"),
            )

    except Exception as e:
        logger.error(
            f"Error in extract_patent_structure_table: {str(e)}", exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"特許構成表の抽出中にエラーが発生しました: {str(e)}",
        ) from e


@router.get(
    "/tasks/{task_id}",
    response_model=PatentStructureTableTaskResponse,
    status_code=status.HTTP_200_OK,
    summary="タスク状態取得",
    description="特許構成表作成タスクの状態を取得します",
)
async def get_patent_structure_table_task(task_id: str):
    """
    タスク状態取得API

    Args:
        task_id: タスクID

    Returns:
        タスク情報
    """
    logger.info(f"Get patent structure table task: task_id={task_id}")

    task = get_task(task_id)

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task not found: {task_id}",
        )

    return PatentStructureTableTaskResponse(
        task_id=task["task_id"],
        status=task["status"],
        filename=task["filename"],
        file_size_bytes=task["file_size_bytes"],
        patent_number=task.get("patent_number"),
        title=task.get("title"),
        claims=task.get("claims"),
        summary=task.get("summary"),
        error_message=task.get("error_message"),
        processing_time_ms=task.get("processing_time_ms"),
    )
