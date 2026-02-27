"""
Patent Word Search API Routes

System ServerからのPatent Word Search関連のAI Agent処理を受け付けるAPIエンドポイント
"""

import logging

from dotenv import load_dotenv
from fastapi import APIRouter, BackgroundTasks, HTTPException

# Schemas
from scheme.req.patent_word_search_request import (
    PatentWordSearchDialogueRequest,
    PatentWordSearchDirectSearchRequest,
    PatentWordSearchExecuteRequest,
)
from scheme.res.patent_word_search_response import (
    PatentWordSearchDialogueResponse,
    PatentWordSearchDirectSearchResponse,
    PatentWordSearchExecuteResponse,
    PatentWordSearchTaskResponse,
)

# Services
from services import patent_word_search_service

# 環境変数を読み込み
load_dotenv()

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/patent-word-search", tags=["patent-word-search"])


@router.post("/execute", response_model=PatentWordSearchExecuteResponse)
async def execute_patent_word_search(
    request: PatentWordSearchExecuteRequest, background_tasks: BackgroundTasks
):
    """
    特許ワード検索実行エンドポイント

    初回実行時に呼ばれ、ヒアリングAgentを起動する
    """
    try:
        logger.info(
            f"特許ワード検索実行開始: task_id={request.task_id}, "
            f"thread_id={request.thread_id}"
        )

        # タスクを作成
        patent_word_search_service.create_task(
            task_id=request.task_id,
            thread_id=request.thread_id,
            user_id=request.user_id,
            user_message=request.user_message,
        )

        # バックグラウンドで初回ヒアリングを実行
        background_tasks.add_task(
            patent_word_search_service.execute_initial_hearing,
            task_id=request.task_id,
            user_message=request.user_message,
        )

        logger.info(f"特許ワード検索タスク作成完了: task_id={request.task_id}")

        return PatentWordSearchExecuteResponse(
            status="started",
            message="特許ワード検索を開始しました",
            task_id=request.task_id,
            thread_id=request.thread_id,
        )

    except Exception as e:
        logger.error(f"特許ワード検索実行エラー: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500, detail=f"特許ワード検索実行に失敗しました: {str(e)}"
        ) from e


@router.post("/dialogue", response_model=PatentWordSearchDialogueResponse)
async def patent_word_search_dialogue(request: PatentWordSearchDialogueRequest):
    """
    特許ワード検索ヒアリング対話エンドポイント

    ユーザーとの対話を継続し、キーワードを確認・調整する
    """
    try:
        logger.info(
            f"特許ワード検索対話開始: task_id={request.task_id}, "
            f"message={request.user_message[:50]}..."
        )

        # ヒアリング対話を実行
        result = await patent_word_search_service.hearing_agent_dialogue(
            task_id=request.task_id,
            thread_id=request.thread_id,
            user_id=request.user_id,
            user_message=request.user_message,
        )

        logger.info(
            f"特許ワード検索対話完了: task_id={request.task_id}, "
            f"status={result['status']}"
        )

        return PatentWordSearchDialogueResponse(
            status=result["status"],
            agent_message=result["agent_message"],
            is_hearing_complete=result["is_hearing_complete"],
            next_action=result["next_action"],
        )

    except ValueError as e:
        logger.error(f"特許ワード検索対話エラー（タスク不存在）: {str(e)}")
        raise HTTPException(
            status_code=404, detail=f"タスクが見つかりません: {str(e)}"
        ) from e
    except Exception as e:
        logger.error(f"特許ワード検索対話エラー: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500, detail=f"特許ワード検索対話に失敗しました: {str(e)}"
        ) from e


@router.post("/search", response_model=PatentWordSearchDirectSearchResponse)
async def patent_word_search_direct(request: PatentWordSearchDirectSearchRequest):
    """
    特許ワード検索直接検索エンドポイント（ヒアリングなし）

    UI上で入力されたキーワードで直接検索を実行する
    """
    try:
        logger.info(
            f"特許ワード検索直接検索開始: task_id={request.task_id}, "
            f"thread_id={request.thread_id}, "
            f"mappings={len(request.keyword_column_mappings)}, "
            f"mode={request.keyword_match_mode}"
        )

        # キーワード・カラムマッピングを辞書形式に変換
        mappings = [
            {"keyword": m.keyword, "target_columns": m.target_columns}
            for m in request.keyword_column_mappings
        ]

        # 直接検索を実行（Ver.2: フィルタリング条件を追加）
        result = await patent_word_search_service.execute_direct_search(
            task_id=request.task_id,
            thread_id=request.thread_id,
            user_id=request.user_id,
            keyword_column_mappings=mappings,
            keyword_match_mode=request.keyword_match_mode,
            claim_date_from=request.claim_date_from,
            claim_date_to=request.claim_date_to,
            stage=request.stage,
        )

        logger.info(
            f"特許ワード検索直接検索完了: task_id={request.task_id}, "
            f"status={result['status']}, result_count={result.get('result_count', 0)}"
        )

        return PatentWordSearchDirectSearchResponse(
            status=result["status"],
            message=result["message"],
            task_id=result["task_id"],
            thread_id=result["thread_id"],
            result_count=result.get("result_count"),
            results=result.get("results"),
            error=result.get("error"),
        )

    except Exception as e:
        logger.error(f"特許ワード検索直接検索エラー: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500, detail=f"特許ワード検索直接検索に失敗しました: {str(e)}"
        ) from e


@router.get("/tasks/{task_id}", response_model=PatentWordSearchTaskResponse)
async def get_patent_word_search_task(task_id: str):
    """
    特許ワード検索タスク取得エンドポイント

    タスクの状態と検索結果を取得する
    """
    try:
        logger.info(f"特許ワード検索タスク取得: task_id={task_id}")

        # タスクを取得
        task = patent_word_search_service.get_task(task_id)

        if not task:
            raise HTTPException(
                status_code=404, detail=f"タスクが見つかりません: {task_id}"
            )

        return PatentWordSearchTaskResponse(
            task_id=task["task_id"],
            thread_id=task["thread_id"],
            user_id=task["user_id"],
            status=task["status"],
            keywords=task["keywords"],
            keyword_match_mode=task["keyword_match_mode"],
            target_columns=task["target_columns"],
            result_count=task["result_count"],
            results=task["results"],
            error=task["error"],
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"特許ワード検索タスク取得エラー: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500, detail=f"特許ワード検索タスク取得に失敗しました: {str(e)}"
        ) from e
