"""
Patent Word Search Service

特許ワード検索のビジネスロジックを提供するサービス層（関数型）
MCP Server を呼び出して検索を実行
"""

import logging
import os
from typing import Any, Dict, List, Optional

import aiohttp
from dotenv import load_dotenv

from scripts.big_query_search import (
    COLUMN_NAME_MAPPING,
    COLUMN_NAME_REVERSE_MAPPING,
    DEFAULT_TARGET_COLUMNS,
)

# 環境変数を読み込み
load_dotenv()

# ログ設定
logger = logging.getLogger(__name__)

# System Server URL（コールバック用）
SYSTEM_SERVER_URL = os.getenv("SYSTEM_SERVER_URL", "http://localhost:3755")

# MCP Server URL
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8030")

# タスク状態管理
_task_store: Dict[str, Dict[str, Any]] = {}


def get_task(task_id: str) -> Optional[Dict[str, Any]]:
    """
    タスクを取得

    Args:
        task_id: タスクID

    Returns:
        タスク情報（存在しない場合はNone）
    """
    return _task_store.get(task_id)


def update_task_status(task_id: str, status: str) -> None:
    """
    タスクのステータスを更新

    Args:
        task_id: タスクID
        status: 新しいステータス
    """
    if task_id in _task_store:
        _task_store[task_id]["status"] = status
        logger.info(f"Task status updated: {task_id} -> {status}")


async def notify_progress_to_system_server(
    thread_id: str, progress: Dict[str, Any]
) -> None:
    """
    System Serverに進捗を通知（SSE経由）

    Args:
        thread_id: スレッドID
        progress: 進捗情報
    """
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{SYSTEM_SERVER_URL}/patent-word-search/{thread_id}/progress",
                json=progress,
                headers={"Content-Type": "application/json"},
            ) as response:
                if response.status == 200:
                    logger.info(f"Progress notified to System Server: {thread_id}")
                else:
                    logger.error(
                        f"Failed to notify progress: {response.status} - {await response.text()}"
                    )
    except Exception as e:
        logger.error(f"Error notifying progress to System Server: {str(e)}")


async def send_ai_message_to_system_server(
    thread_id: str, user_id: str, task_id: str, ai_message: str
) -> None:
    """
    System ServerにAIメッセージを送信

    Args:
        thread_id: スレッドID
        user_id: ユーザーID
        task_id: タスクID
        ai_message: AIメッセージ
    """
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{SYSTEM_SERVER_URL}/patent-word-search/{thread_id}/messages",
                json={
                    "userId": user_id,
                    "content": ai_message,
                    "sender": "AI",
                    "agentType": "PATENT_WORD_SEARCH",
                    "relatedTaskId": task_id,
                },
                headers={"Content-Type": "application/json"},
            ) as response:
                if response.status in [200, 201]:
                    logger.info(f"AI message sent to System Server: {thread_id}")
                else:
                    logger.error(
                        f"Failed to send AI message: {response.status} - {await response.text()}"
                    )
    except Exception as e:
        logger.error(f"Error sending AI message to System Server: {str(e)}")


async def call_mcp_patent_word_search(
    keyword_column_mappings: List[Dict[str, Any]],
    keyword_match_mode: str = "OR",
    claim_date_from: Optional[str] = None,
    claim_date_to: Optional[str] = None,
    stage: Optional[str] = None,
) -> Dict[str, Any]:
    """
    MCP Serverの特許ワード検索APIを呼び出す

    Args:
        keyword_column_mappings: キーワード・カラムマッピングリスト
        keyword_match_mode: キーワードマッチモード（AND または OR）
        claim_date_from: 出願年From（YYYY-MM-DD形式）
        claim_date_to: 出願年To（YYYY-MM-DD形式）
        stage: 特許ステータス

    Returns:
        検索結果データ {results: List[Dict], total_count: int, status: str}

    Raises:
        Exception: MCP Server呼び出しエラー
    """
    logger.info(
        f"Calling MCP Server patent-word-search API "
        f"({len(keyword_column_mappings)} mappings, match_mode={keyword_match_mode})"
    )

    payload = {
        "keyword_column_mappings": keyword_column_mappings,
        "keyword_match_mode": keyword_match_mode,
    }

    # オプショナルパラメータを追加
    if claim_date_from:
        payload["claim_date_from"] = claim_date_from
    if claim_date_to:
        payload["claim_date_to"] = claim_date_to
    if stage:
        payload["stage"] = stage

    try:
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=120.0)
        ) as session:
            async with session.post(
                f"{MCP_SERVER_URL}/api/v1/mcp/patent-word-search/search",
                json=payload,
                headers={"Content-Type": "application/json"},
            ) as response:
                response.raise_for_status()
                result = await response.json()
                logger.info(
                    f"MCP Server response received: {result.get('total_count', 0)} results"
                )
                return result

    except aiohttp.ClientError as e:
        logger.error(f"MCP Server HTTP error: {str(e)}")
        raise Exception(
            "MCP Serverへの接続に失敗しました。時間をおいて再度お試しください。"
        ) from e
    except Exception as e:
        logger.error(f"MCP Server call error: {str(e)}", exc_info=True)
        raise


async def execute_direct_search(
    task_id: str,
    thread_id: str,
    user_id: str,
    keyword_column_mappings: List[Dict[str, Any]],
    keyword_match_mode: str,
    # Ver.2で追加: フィルタリング条件
    claim_date_from: Optional[str] = None,
    claim_date_to: Optional[str] = None,
    stage: Optional[str] = None,
) -> Dict[str, Any]:
    """
    直接検索実行（ヒアリングなし）

    Args:
        task_id: タスクID
        thread_id: スレッドID
        user_id: ユーザーID
        keyword_column_mappings: キーワード・カラムマッピング
        keyword_match_mode: マッチモード ("AND" or "OR")
        claim_date_from: 出願年From (YYYY-MM-DD形式, optional)
        claim_date_to: 出願年To (YYYY-MM-DD形式, optional)
        stage: 特許ステータス（無効/審査中/審査請求前/有効, optional）

    Returns:
        検索結果
    """
    try:
        # タスクを作成
        task = {
            "task_id": task_id,
            "thread_id": thread_id,
            "user_id": user_id,
            "status": "SEARCHING",
            "keyword_column_mappings": keyword_column_mappings,
            "keyword_match_mode": keyword_match_mode,
            "keywords": [m["keyword"] for m in keyword_column_mappings],
            "target_columns": [],
            "results": None,
            "result_count": 0,
            "error": None,
        }

        _task_store[task_id] = task
        logger.info(f"Direct search task created: {task_id}")

        # 進捗通知（検索開始）
        await notify_progress_to_system_server(
            thread_id,
            {
                "task_id": task_id,
                "phase": "searching",
                "message": "BigQuery検索を実行中...",
                "progress_percentage": 50,
            },
        )

        # MCP Serverを呼び出して検索実行
        logger.info(
            f"Executing search via MCP Server: "
            f"{len(keyword_column_mappings)} mappings, mode={keyword_match_mode}"
        )
        mcp_result = await call_mcp_patent_word_search(
            keyword_column_mappings=keyword_column_mappings,
            keyword_match_mode=keyword_match_mode,
            claim_date_from=claim_date_from,
            claim_date_to=claim_date_to,
            stage=stage,
        )

        # MCP Serverからの結果を取得
        results = mcp_result.get("results", [])

        # 結果を保存
        task["results"] = results
        task["result_count"] = len(results)
        update_task_status(task_id, "COMPLETED")

        logger.info(f"Direct search completed: {task_id}, result_count={len(results)}")

        # 結果を通知
        await notify_progress_to_system_server(
            thread_id,
            {
                "task_id": task_id,
                "phase": "completed",
                "message": f"検索が完了しました。{len(results)}件の結果が見つかりました。",
                "progress_percentage": 100,
                "result": {
                    "result_count": len(results),
                    "results": results,
                    "search_parameters": {
                        "keyword_column_mappings": keyword_column_mappings,
                        "keyword_match_mode": keyword_match_mode,
                    },
                },
            },
        )

        # AIメッセージを送信（Frontend表示用）
        # カラムとキーワードの対応を表示
        keyword_details = []
        for mapping in keyword_column_mappings:
            keyword = mapping["keyword"]
            target_columns = mapping.get("target_columns")
            if target_columns and len(target_columns) > 0:
                # カラム名を日本語に変換
                column_names_jp = [
                    COLUMN_NAME_REVERSE_MAPPING.get(col, col) for col in target_columns
                ]
                keyword_details.append(f"  - {keyword} ({', '.join(column_names_jp)})")
            else:
                keyword_details.append(f"  - {keyword} (全カラム)")

        # フィルター条件の表示（Ver.2で追加）
        filter_conditions = []
        if claim_date_from or claim_date_to:
            if claim_date_from and claim_date_to:
                filter_conditions.append(
                    f"  - 出願年: {claim_date_from} 〜 {claim_date_to}"
                )
            elif claim_date_from:
                filter_conditions.append(f"  - 出願年: {claim_date_from} 〜")
            elif claim_date_to:
                filter_conditions.append(f"  - 出願年: 〜 {claim_date_to}")

        if stage:
            filter_conditions.append(f"  - ステータス: {stage}")

        # メッセージを構築
        result_message = f"""検索が完了しました。

【検索結果】
- 検索結果件数: {len(results)}件
- キーワード・検索対象:
{chr(10).join(keyword_details)}
- マッチモード: {keyword_match_mode}"""

        # フィルター条件が存在する場合は追加
        if filter_conditions:
            result_message += f"""
- フィルター条件:
{chr(10).join(filter_conditions)}"""

        result_message += """

検索結果は下記に表示されます。"""

        await send_ai_message_to_system_server(
            thread_id, user_id, task_id, result_message
        )

        return {
            "status": "completed",
            "message": f"検索が完了しました。{len(results)}件の結果が見つかりました。",
            "task_id": task_id,
            "thread_id": thread_id,
            "result_count": len(results),
            "results": results,
            "error": None,
        }

    except Exception as e:
        logger.error(f"Error executing direct search: {str(e)}", exc_info=True)

        # エラー通知
        task = get_task(task_id)
        if task:
            task["error"] = str(e)
            update_task_status(task_id, "ERROR")

            await notify_progress_to_system_server(
                thread_id,
                {
                    "task_id": task_id,
                    "phase": "error",
                    "message": f"検索中にエラーが発生しました: {str(e)}",
                    "progress_percentage": 0,
                    "error": str(e),
                },
            )

        return {
            "status": "error",
            "message": f"検索中にエラーが発生しました: {str(e)}",
            "task_id": task_id,
            "thread_id": thread_id,
            "result_count": 0,
            "results": None,
            "error": str(e),
        }
