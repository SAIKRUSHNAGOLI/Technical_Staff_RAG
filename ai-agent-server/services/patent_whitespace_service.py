"""
Patent Whitespace Service

特許ホワイトスペース探索のビジネスロジックを提供するサービス層（関数型）
Phase 1: 類似特許探索、Phase 2: 新規性評価の2段階ワークフロー
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, Optional

import aiohttp
import httpx
from dotenv import load_dotenv

# 環境変数を読み込み
load_dotenv()

# ログ設定
logger = logging.getLogger(__name__)

# MCP Server設定
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8030")

# System Server設定（進捗通知用）
SYSTEM_SERVER_URL = os.getenv("SYSTEM_SERVER_URL", "http://localhost:3755")

# バッチ処理設定
# GPT-5-mini対応: コンテキスト長400K、TPM 500Kに対応して設定を最適化
BATCH_SIZE = 20  # GPT-5-mini対応: 10件 → 20件に増加（コンテキスト長400Kにより可能）
MAX_CONCURRENT_BATCHES = 5  # GPT-5-mini対応: 3 → 5に増加（TPM 500Kにより可能）

# タスク状態管理（メモリストア）
_task_store: Dict[str, Dict[str, Any]] = {}


async def _send_keepalive_events(
    queue: asyncio.Queue,
    interval: int,
    task_id: str,
    thread_id: str,
    batch_index: int,
    batch_count: int,
) -> None:
    """
    定期的にkeepaliveイベントをキューに送信する（バックグラウンドタスク）

    Args:
        queue: イベントを格納するキュー
        interval: keepaliveイベント送信間隔（秒）
        task_id: タスクID
        thread_id: スレッドID
        batch_index: バッチインデックス
        batch_count: バッチ総数
    """
    try:
        while True:
            await asyncio.sleep(interval)

            # keepaliveイベントを生成
            keepalive_event = {
                "type": "keepalive",
                "message": f"バッチ {batch_index + 1}/{batch_count} を処理中... (進捗通知)",
                "task_id": task_id,
                "thread_id": thread_id,
                "timestamp": time.time(),
            }

            # キューに追加
            await queue.put(keepalive_event)

            logger.debug(
                f"Keepalive event sent: batch {batch_index + 1}/{batch_count}"
            )

    except asyncio.CancelledError:
        # タスクがキャンセルされた場合は正常終了
        logger.debug(f"Keepalive task cancelled: batch {batch_index + 1}/{batch_count}")
        raise


async def _send_keepalive_events_global(
    queue: asyncio.Queue,
    interval: int,
    task_id: str,
    thread_id: str,
    batch_count: int,
) -> None:
    """
    グローバルなkeepaliveイベントをキューに送信する（並列実行時のバックグラウンドタスク）

    Args:
        queue: イベントを格納するキュー
        interval: keepaliveイベント送信間隔（秒）
        task_id: タスクID
        thread_id: スレッドID
        batch_count: バッチ総数
    """
    try:
        while True:
            await asyncio.sleep(interval)

            # keepaliveイベントを生成
            keepalive_event = {
                "type": "keepalive",
                "message": f"新規性評価を処理中... (進捗通知)",
                "task_id": task_id,
                "thread_id": thread_id,
                "timestamp": time.time(),
            }

            # キューに追加
            await queue.put(keepalive_event)

            logger.debug(f"Global keepalive event sent")

    except asyncio.CancelledError:
        # タスクがキャンセルされた場合は正常終了
        logger.debug("Global keepalive task cancelled")
        raise


def create_task(
    task_id: str,
    thread_id: str,
    user_id: str,
    provisional_claims: list[str],
) -> Dict[str, Any]:
    """
    特許ホワイトスペース探索タスクを作成

    Args:
        task_id: タスクID
        thread_id: スレッドID
        user_id: ユーザーID
        provisional_claims: 仮請求項リスト

    Returns:
        作成されたタスク情報
    """
    task = {
        "task_id": task_id,
        "thread_id": thread_id,
        "user_id": user_id,
        "provisional_claims": provisional_claims,
        "status": "PHASE1_SEARCHING",
        "similar_patents": None,
        "novelty_analysis": None,
        "total_patents": None,
        "high_novelty_count": None,
        "low_novelty_count": None,
        "error_message": None,
        "error_details": None,
        "processing_time_ms": None,
        "start_time": time.time(),
    }

    _task_store[task_id] = task
    logger.info(f"Task created: {task_id}, provisional_claims={len(provisional_claims)}")
    return task


def get_task(task_id: str) -> Optional[Dict[str, Any]]:
    """
    タスクを取得

    Args:
        task_id: タスクID

    Returns:
        タスク情報（存在しない場合はNone）
    """
    return _task_store.get(task_id)


def update_task_status(task_id: str, status: str, error_message: str = None) -> None:
    """
    タスクのステータスを更新

    Args:
        task_id: タスクID
        status: 新しいステータス
        error_message: エラーメッセージ（オプション）
    """
    if task_id in _task_store:
        _task_store[task_id]["status"] = status
        if error_message:
            _task_store[task_id]["error_message"] = error_message

        # 処理時間を計算
        if status in ["COMPLETED", "ERROR"]:
            start_time = _task_store[task_id].get("start_time")
            if start_time:
                _task_store[task_id]["processing_time_ms"] = int(
                    (time.time() - start_time) * 1000
                )


async def call_mcp_whitespace_search(
    provisional_claims: list[str],
    top: int = 1000,
    enable_reranking: bool = True,
    reranking_count: int = 100,
) -> Dict[str, Any]:
    """
    MCP ServerのWhitespace Search APIを呼び出す（Phase 1: 類似特許探索）

    Args:
        provisional_claims: 仮請求項リスト
        top: 取得する類似特許の最大件数
        enable_reranking: 再ランキング有効化
        reranking_count: 再ランキング件数

    Returns:
        MCP Serverからのレスポンス
    """
    url = f"{MCP_SERVER_URL}/api/v1/mcp/patent/whitespace-search"
    payload = {
        "provisional_claims": provisional_claims,
        "top": top,
        "enable_reranking": enable_reranking,
        "reranking_count": reranking_count,
    }

    logger.info(f"Calling MCP Whitespace Search: {url}")
    logger.debug(f"Payload: {payload}")

    try:
        # タイムアウト設定: 10分（類似特許探索の長時間処理に対応）
        async with httpx.AsyncClient(timeout=600.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()

            result = response.json()
            logger.info(
                f"MCP Whitespace Search completed: found {result.get('total_count', 0)} patents"
            )
            return result

    except httpx.HTTPStatusError as e:
        logger.error(f"MCP Server HTTP error: {e.response.status_code} - {e.response.text}")
        raise Exception(
            f"MCP Server error: {e.response.status_code} - {e.response.text}"
        )
    except httpx.RequestError as e:
        logger.error(f"MCP Server connection error: {e}")
        raise Exception(f"MCP Server connection error: {e}")
    except Exception as e:
        logger.error(f"MCP Whitespace Search error: {e}")
        raise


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
                f"{SYSTEM_SERVER_URL}/patent-whitespace/{thread_id}/progress",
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


async def call_mcp_whitespace_clearance(
    provisional_claims: list[str],
    target_patent_numbers: list[str],
    temperature: float = 0.1,
) -> Dict[str, Any]:
    """
    MCP ServerのWhitespace Clearance APIを呼び出す（Phase 2: 新規性評価）

    Args:
        provisional_claims: 仮請求項リスト
        target_patent_numbers: 対象特許番号リスト
        temperature: 温度パラメータ

    Returns:
        MCP Serverからのレスポンス
    """
    url = f"{MCP_SERVER_URL}/api/v1/mcp/patent/whitespace-clearance"
    payload = {
        "provisional_claims": provisional_claims,
        "target_patent_numbers": target_patent_numbers,
        "temperature": temperature,
    }

    logger.info(f"Calling MCP Whitespace Clearance: {url}")
    logger.debug(f"Payload: {payload}")

    try:
        # タイムアウトを30分に延長（バッチ処理対応）
        async with httpx.AsyncClient(timeout=1800.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()

            result = response.json()
            logger.info(
                f"MCP Whitespace Clearance completed: analyzed {result.get('total_patents', 0)} patents"
            )
            return result

    except httpx.HTTPStatusError as e:
        logger.error(f"MCP Server HTTP error: {e.response.status_code} - {e.response.text}")
        raise Exception(
            f"MCP Server error: {e.response.status_code} - {e.response.text}"
        )
    except httpx.RequestError as e:
        logger.error(f"MCP Server connection error: {e}")
        raise Exception(f"MCP Server connection error: {e}")
    except Exception as e:
        logger.error(f"MCP Whitespace Clearance error: {e}")
        raise


async def process_batch_stream(
    batch_index: int,
    batch_count: int,
    batch_patent_numbers: list[str],
    provisional_claims: list[str],
    thread_id: str,
    task_id: str,
    total_patents: int,
    batch_size: int,
    semaphore: asyncio.Semaphore,
    completed_batches_count: Dict[str, int],
    progress_lock: asyncio.Lock,
    keepalive_queue: asyncio.Queue,
) -> Dict[str, Any]:
    """
    バッチ処理を実行（並列実行用ヘルパー関数、SSEストリーミング対応）

    Args:
        batch_index: バッチインデックス（0始まり）
        batch_count: 総バッチ数
        batch_patent_numbers: 対象特許番号リスト
        provisional_claims: 仮請求項リスト
        thread_id: スレッドID
        task_id: タスクID
        total_patents: 総特許数
        batch_size: バッチサイズ
        semaphore: 並列実行数制御用セマフォ
        completed_batches_count: 完了バッチカウンター（辞書形式）
        progress_lock: 進捗更新用ロック
        keepalive_queue: keepaliveイベントを格納するキュー

    Returns:
        バッチ処理結果
    """
    async with semaphore:  # 並列実行数を制御
        logger.info(
            f"Phase 2 Stream: Processing batch {batch_index + 1}/{batch_count} "
            f"({len(batch_patent_numbers)} patents)"
        )

        # MCP Server呼び出し（バッチ単位）
        try:
            batch_result = await call_mcp_whitespace_clearance(
                provisional_claims=provisional_claims,
                target_patent_numbers=batch_patent_numbers,
                temperature=0.1,
            )

            logger.info(
                f"Batch {batch_index + 1} completed: "
                f"items={len(batch_result.get('items', []))}, "
                f"high_novelty={batch_result.get('high_novelty_count', 0)}, "
                f"low_novelty={batch_result.get('low_novelty_count', 0)}"
            )

            # バッチ完了後、ロックを使ってカウンターを更新
            async with progress_lock:
                completed_batches_count["value"] += 1
                current_completed = completed_batches_count["value"]
                processed_patents = min(current_completed * batch_size, total_patents)
                progress_percentage = int((current_completed / batch_count) * 100)

            return {
                "batch_index": batch_index,
                "success": True,
                "items": batch_result.get("items", []),
                "high_novelty_count": batch_result.get("high_novelty_count", 0),
                "low_novelty_count": batch_result.get("low_novelty_count", 0),
                "progress_percentage": progress_percentage,
                "processed_patents": processed_patents,
            }

        except Exception as e:
            logger.error(f"Batch {batch_index + 1} failed: {str(e)}")

            # エラー時もカウンターを更新（失敗してもバッチは完了扱い）
            async with progress_lock:
                completed_batches_count["value"] += 1
                current_completed = completed_batches_count["value"]
                processed_patents = min(current_completed * batch_size, total_patents)
                progress_percentage = int((current_completed / batch_count) * 100)

            # エラー情報を返す
            return {
                "batch_index": batch_index,
                "success": False,
                "error": str(e),
                "items": [],
                "high_novelty_count": 0,
                "low_novelty_count": 0,
                "progress_percentage": progress_percentage,
                "processed_patents": processed_patents,
            }


async def process_batch(
    batch_index: int,
    batch_count: int,
    batch_patent_numbers: list[str],
    provisional_claims: list[str],
    thread_id: str,
    task_id: str,
    total_patents: int,
    batch_size: int,
    semaphore: asyncio.Semaphore,
    completed_batches_count: Dict[str, int],
    progress_lock: asyncio.Lock,
) -> Dict[str, Any]:
    """
    バッチ処理を実行（並列実行用ヘルパー関数）

    Args:
        batch_index: バッチインデックス（0始まり）
        batch_count: 総バッチ数
        batch_patent_numbers: 対象特許番号リスト
        provisional_claims: 仮請求項リスト
        thread_id: スレッドID
        task_id: タスクID
        total_patents: 総特許数
        batch_size: バッチサイズ
        semaphore: 並列実行数制御用セマフォ
        completed_batches_count: 完了バッチカウンター（辞書形式）
        progress_lock: 進捗更新用ロック

    Returns:
        バッチ処理結果
    """
    async with semaphore:  # 並列実行数を制御
        logger.info(
            f"Phase 2: Processing batch {batch_index + 1}/{batch_count} "
            f"({len(batch_patent_numbers)} patents)"
        )

        # MCP Server呼び出し（バッチ単位）
        try:
            batch_result = await call_mcp_whitespace_clearance(
                provisional_claims=provisional_claims,
                target_patent_numbers=batch_patent_numbers,
                temperature=0.1,
            )

            logger.info(
                f"Batch {batch_index + 1} completed: "
                f"items={len(batch_result.get('items', []))}, "
                f"high_novelty={batch_result.get('high_novelty_count', 0)}, "
                f"low_novelty={batch_result.get('low_novelty_count', 0)}"
            )

            # バッチ完了後、ロックを使ってカウンターを更新し進捗通知
            async with progress_lock:
                completed_batches_count["value"] += 1
                current_completed = completed_batches_count["value"]
                processed_patents = min(current_completed * batch_size, total_patents)
                progress_percentage = int((current_completed / batch_count) * 100)

                # 進捗通知（完了バッチ数に基づく正確な進捗）
                await notify_progress_to_system_server(
                    thread_id,
                    {
                        "task_id": task_id,
                        "phase": "PHASE2_PROCESSING",
                        "message": f"バッチ処理進行中... ({current_completed}/{batch_count}完了)",
                        "progress_percentage": progress_percentage,
                        "batch_info": {
                            "total_patents": total_patents,
                            "batch_size": batch_size,
                            "batch_count": batch_count,
                            "current_batch": current_completed,
                            "processed_patents": processed_patents,
                        },
                    },
                )

            return {
                "batch_index": batch_index,
                "success": True,
                "items": batch_result.get("items", []),
                "high_novelty_count": batch_result.get("high_novelty_count", 0),
                "low_novelty_count": batch_result.get("low_novelty_count", 0),
            }

        except Exception as e:
            logger.error(f"Batch {batch_index + 1} failed: {str(e)}")

            # エラー時もカウンターを更新（失敗してもバッチは完了扱い）
            async with progress_lock:
                completed_batches_count["value"] += 1
                current_completed = completed_batches_count["value"]
                processed_patents = min(current_completed * batch_size, total_patents)
                progress_percentage = int((current_completed / batch_count) * 100)

                # エラー通知
                await notify_progress_to_system_server(
                    thread_id,
                    {
                        "task_id": task_id,
                        "phase": "PHASE2_PROCESSING",
                        "message": f"バッチ {batch_index + 1} でエラーが発生しました: {str(e)}。処理を継続します。",
                        "progress_percentage": progress_percentage,
                        "batch_info": {
                            "total_patents": total_patents,
                            "batch_size": batch_size,
                            "batch_count": batch_count,
                            "current_batch": current_completed,
                            "processed_patents": processed_patents,
                            "error": str(e),
                        },
                    },
                )

            # エラー情報を返す
            return {
                "batch_index": batch_index,
                "success": False,
                "error": str(e),
                "items": [],
                "high_novelty_count": 0,
                "low_novelty_count": 0,
            }


async def execute_whitespace_search(
    task_id: str,
    thread_id: str,
    user_id: str,
    provisional_claims: list[str],
) -> Dict[str, Any]:
    """
    Phase 1: 類似特許探索を実行

    Args:
        task_id: タスクID
        thread_id: スレッドID
        user_id: ユーザーID
        provisional_claims: 仮請求項リスト

    Returns:
        Phase 1の実行結果
    """
    try:
        # タスク作成
        task = create_task(task_id, thread_id, user_id, provisional_claims)

        # MCP Server呼び出し（Phase 1: 類似特許探索）
        search_result = await call_mcp_whitespace_search(
            provisional_claims=provisional_claims,
            top=1000,
            enable_reranking=True,
            reranking_count=100,
        )

        # タスク更新（Phase 1完了）
        task["status"] = "PHASE1_COMPLETED"
        task["similar_patents"] = search_result
        task["total_patents"] = search_result.get("total_count", 0)

        logger.info(f"Phase 1 completed: task_id={task_id}")

        return {
            "status": "phase1_completed",
            "message": f"類似特許{task['total_patents']}件を発見しました。新規性評価を実行しますか？",
            "task_id": task_id,
            "thread_id": thread_id,
            "similar_patents": search_result,
            "total_count": task["total_patents"],
        }

    except Exception as e:
        logger.error(f"Phase 1 execution error: {e}")
        update_task_status(task_id, "ERROR", str(e))
        raise


async def execute_whitespace_clearance(
    task_id: str,
    provisional_claims: list[str],
    similar_patents: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Phase 2: 新規性評価を実行（バッチ処理対応）

    Args:
        task_id: タスクID
        provisional_claims: 仮請求項リスト
        similar_patents: Phase 1の結果（類似特許リスト）

    Returns:
        Phase 2の実行結果
    """
    try:
        # タスク取得
        task = get_task(task_id)
        if not task:
            raise Exception(f"Task not found: {task_id}")

        # タスク更新（Phase 2開始）
        task["status"] = "PHASE2_PROCESSING"

        # Phase 1の結果から特許番号リストを抽出
        patents = similar_patents.get("patents", [])
        target_patent_numbers = [p["patent_number"] for p in patents]
        total_patents = len(target_patent_numbers)

        if not target_patent_numbers:
            raise Exception("No patents found in Phase 1 results")

        logger.info(f"Phase 2: Total patents to analyze: {total_patents}")

        # バッチ処理の準備（GPT-5-mini対応: バッチサイズ20件）
        batch_size = BATCH_SIZE
        batch_count = (total_patents + batch_size - 1) // batch_size

        # 初期進捗通知
        await notify_progress_to_system_server(
            task["thread_id"],
            {
                "task_id": task_id,
                "phase": "PHASE2_PROCESSING",
                "message": f"新規性評価を開始します（対象: {total_patents}件、バッチ: {batch_count}回）",
                "progress_percentage": 0,
                "batch_info": {
                    "total_patents": total_patents,
                    "batch_size": batch_size,
                    "batch_count": batch_count,
                    "current_batch": 0,
                },
            },
        )

        # バッチ処理の並列実行
        # セマフォで同時実行数を制御（GPT-5-mini対応: TPM 500Kにより5並列が可能）
        semaphore = asyncio.Semaphore(MAX_CONCURRENT_BATCHES)

        # 完了バッチカウンター（並列実行時の進捗追跡用）
        completed_batches_count = {"value": 0}  # 辞書でラップしてnonlocal回避
        progress_lock = asyncio.Lock()  # スレッドセーフな更新用ロック

        # バッチタスクリストを作成
        batch_tasks = []
        for batch_index in range(batch_count):
            start_idx = batch_index * batch_size
            end_idx = min((batch_index + 1) * batch_size, total_patents)
            batch_patent_numbers = target_patent_numbers[start_idx:end_idx]

            # バッチタスクを作成（実行はまだしない）
            task_coro = process_batch(
                batch_index=batch_index,
                batch_count=batch_count,
                batch_patent_numbers=batch_patent_numbers,
                provisional_claims=provisional_claims,
                thread_id=task["thread_id"],
                task_id=task_id,
                total_patents=total_patents,
                batch_size=batch_size,
                semaphore=semaphore,
                completed_batches_count=completed_batches_count,
                progress_lock=progress_lock,
            )
            batch_tasks.append(task_coro)

        logger.info(
            f"Phase 2: Starting parallel execution of {batch_count} batches "
            f"(max concurrent: {MAX_CONCURRENT_BATCHES}, GPT-5-mini対応)"
        )

        # 全バッチを並列実行（エラーも例外として返却）
        batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)

        # 結果をマージ
        all_items = []
        total_high_novelty = 0
        total_low_novelty = 0
        failed_batches = []

        for result in batch_results:
            # 例外が発生した場合
            if isinstance(result, Exception):
                logger.error(f"Batch execution failed with exception: {result}")
                failed_batches.append(str(result))
                continue

            # 成功した場合のみ結果をマージ
            if result.get("success"):
                all_items.extend(result.get("items", []))
                total_high_novelty += result.get("high_novelty_count", 0)
                total_low_novelty += result.get("low_novelty_count", 0)
            else:
                failed_batches.append(
                    f"Batch {result.get('batch_index', '?') + 1}: {result.get('error', 'Unknown error')}"
                )

        # 失敗したバッチがある場合は警告ログ
        if failed_batches:
            logger.warning(
                f"Phase 2 completed with {len(failed_batches)} failed batch(es): "
                f"{', '.join(failed_batches)}"
            )

        # 新規性スコアでソート（降順: スコアが高い順）
        all_items.sort(key=lambda x: x.get("novelty_score", 0), reverse=True)

        # 最終結果をまとめる
        clearance_result = {
            "items": all_items,
            "total_patents": len(all_items),
            "high_novelty_count": total_high_novelty,
            "low_novelty_count": total_low_novelty,
        }

        # タスク更新（Phase 2完了）
        task["status"] = "COMPLETED"
        task["novelty_analysis"] = clearance_result
        task["total_patents"] = len(all_items)
        task["high_novelty_count"] = total_high_novelty
        task["low_novelty_count"] = total_low_novelty

        # 処理時間を計算
        start_time = task.get("start_time")
        if start_time:
            task["processing_time_ms"] = int((time.time() - start_time) * 1000)

        # 完了進捗通知
        await notify_progress_to_system_server(
            task["thread_id"],
            {
                "task_id": task_id,
                "phase": "COMPLETED",
                "message": f"新規性評価が完了しました。（分析: {len(all_items)}件）",
                "progress_percentage": 100,
                "result": clearance_result,
            },
        )

        logger.info(f"Phase 2 completed: task_id={task_id}, total_analyzed={len(all_items)}")

        return {
            "status": "completed",
            "message": "新規性評価が完了しました。",
            "task_id": task_id,
            "thread_id": task["thread_id"],
            "novelty_analysis": clearance_result,
            "total_patents": len(all_items),
            "high_novelty_count": total_high_novelty,
            "low_novelty_count": total_low_novelty,
        }

    except Exception as e:
        logger.error(f"Phase 2 execution error: {e}")
        update_task_status(task_id, "ERROR", str(e))

        # エラー進捗通知
        task = get_task(task_id)
        if task:
            await notify_progress_to_system_server(
                task["thread_id"],
                {
                    "task_id": task_id,
                    "phase": "ERROR",
                    "message": f"新規性評価中にエラーが発生しました: {str(e)}",
                    "progress_percentage": 0,
                    "error": str(e),
                },
            )

        raise


async def execute_whitespace_clearance_stream(
    task_id: str,
    thread_id: str,
    provisional_claims: list[str],
    similar_patents: Dict[str, Any],
):
    """
    Phase 2: 新規性評価を実行（SSE ストリーミング版）

    バッチ処理の進行状況をリアルタイムで SSE イベントとして yield します。

    Args:
        task_id: タスクID
        thread_id: スレッドID
        provisional_claims: 仮請求項リスト
        similar_patents: Phase 1の結果（類似特許リスト）

    Yields:
        SSE イベント（辞書形式）
    """
    try:
        # タスク取得
        task = get_task(task_id)
        if not task:
            raise Exception(f"Task not found: {task_id}")

        # タスク更新（Phase 2開始）
        task["status"] = "PHASE2_PROCESSING"

        # 接続確立イベント
        yield {
            "type": "connected",
            "message": "新規性評価を開始します",
            "task_id": task_id,
            "thread_id": thread_id,
        }

        # Phase 1の結果から特許番号リストを抽出
        patents = similar_patents.get("patents", [])
        target_patent_numbers = [p["patent_number"] for p in patents]
        total_patents = len(target_patent_numbers)

        if not target_patent_numbers:
            raise Exception("No patents found in Phase 1 results")

        logger.info(f"Phase 2 Stream: Total patents to analyze: {total_patents}")

        # バッチ処理の準備（GPT-5-mini対応: バッチサイズ20件）
        batch_size = BATCH_SIZE
        batch_count = (total_patents + batch_size - 1) // batch_size

        # バッチ処理開始イベント
        yield {
            "type": "batch_start",
            "message": f"新規性評価を開始します（対象: {total_patents}件、バッチ: {batch_count}回）",
            "task_id": task_id,
            "thread_id": thread_id,
            "batch_info": {
                "total_patents": total_patents,
                "batch_size": batch_size,
                "batch_count": batch_count,
            },
            "progress_percentage": 0,
        }

        # バッチ処理の並列実行（セマフォで同時実行数を制御）
        # GPT-5-mini対応: TPM 500Kにより5並列が可能
        semaphore = asyncio.Semaphore(MAX_CONCURRENT_BATCHES)
        completed_batches_count = {"value": 0}
        progress_lock = asyncio.Lock()

        # グローバルなkeepaliveタスクを1つだけ起動
        keepalive_interval = 180  # 3分ごとにkeepaliveを送信
        keepalive_queue = asyncio.Queue()
        keepalive_task = asyncio.create_task(
            _send_keepalive_events_global(
                queue=keepalive_queue,
                interval=keepalive_interval,
                task_id=task_id,
                thread_id=thread_id,
                batch_count=batch_count,
            )
        )

        # 結果の集約用
        all_items = []
        total_high_novelty = 0
        total_low_novelty = 0
        failed_batches = []

        # バッチタスクリストを作成
        batch_tasks = []
        for batch_index in range(batch_count):
            start_idx = batch_index * batch_size
            end_idx = min((batch_index + 1) * batch_size, total_patents)
            batch_patent_numbers = target_patent_numbers[start_idx:end_idx]

            # バッチタスクを作成（実行はまだしない）
            task_coro = process_batch_stream(
                batch_index=batch_index,
                batch_count=batch_count,
                batch_patent_numbers=batch_patent_numbers,
                provisional_claims=provisional_claims,
                thread_id=thread_id,
                task_id=task_id,
                total_patents=total_patents,
                batch_size=batch_size,
                semaphore=semaphore,
                completed_batches_count=completed_batches_count,
                progress_lock=progress_lock,
                keepalive_queue=keepalive_queue,
            )
            batch_tasks.append(task_coro)

        logger.info(
            f"Phase 2 Stream: Starting parallel execution of {batch_count} batches "
            f"(max concurrent: {MAX_CONCURRENT_BATCHES}, GPT-5-mini対応)"
        )

        # 全バッチを並列実行（エラーも例外として返却）
        batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)

        # keepaliveタスクを停止
        keepalive_task.cancel()
        try:
            await keepalive_task
        except asyncio.CancelledError:
            pass

        # keepaliveキューから全てのイベントをyield
        while not keepalive_queue.empty():
            keepalive_event = await keepalive_queue.get()
            yield keepalive_event

        # 結果をマージ
        for result in batch_results:
            # 例外が発生した場合
            if isinstance(result, Exception):
                logger.error(f"Batch execution failed with exception: {result}")
                failed_batches.append(str(result))
                continue

            # 成功した場合のみ結果をマージ
            if result.get("success"):
                all_items.extend(result.get("items", []))
                total_high_novelty += result.get("high_novelty_count", 0)
                total_low_novelty += result.get("low_novelty_count", 0)
            else:
                failed_batches.append(
                    f"Batch {result.get('batch_index', '?') + 1}: {result.get('error', 'Unknown error')}"
                )

        # バッチ完了イベントを順序通りにyield（完了したバッチから）
        # 注意: 並列実行のため、完了順序は前後する可能性があるが、batch_indexで順序を保証
        for batch_index in range(batch_count):
            # 該当するバッチの結果を探す
            batch_result = None
            for result in batch_results:
                if isinstance(result, Exception):
                    continue
                if result.get("batch_index") == batch_index:
                    batch_result = result
                    break

            if batch_result:
                if batch_result.get("success"):
                    # バッチ完了イベント
                    yield {
                        "type": "batch_complete",
                        "batch_index": batch_index,  # 順序を保証するため
                        "message": f"バッチ {batch_index + 1}/{batch_count} が完了しました",
                        "task_id": task_id,
                        "thread_id": thread_id,
                        "batch_info": {
                            "total_patents": total_patents,
                            "batch_size": batch_size,
                            "batch_count": batch_count,
                            "current_batch": batch_index + 1,
                            "processed_patents": batch_result.get("processed_patents", 0),
                        },
                        "batch_result": {
                            "items_count": len(batch_result.get("items", [])),
                            "high_novelty_count": batch_result.get("high_novelty_count", 0),
                            "low_novelty_count": batch_result.get("low_novelty_count", 0),
                        },
                        "progress_percentage": batch_result.get("progress_percentage", 0),
                    }
                else:
                    # バッチエラーイベント
                    yield {
                        "type": "batch_error",
                        "batch_index": batch_index,  # 順序を保証するため
                        "message": f"バッチ {batch_index + 1} でエラーが発生しました: {batch_result.get('error', 'Unknown error')}。処理を継続します。",
                        "task_id": task_id,
                        "thread_id": thread_id,
                        "batch_info": {
                            "total_patents": total_patents,
                            "batch_size": batch_size,
                            "batch_count": batch_count,
                            "current_batch": batch_index + 1,
                            "processed_patents": batch_result.get("processed_patents", 0),
                            "error": batch_result.get("error", "Unknown error"),
                        },
                        "progress_percentage": batch_result.get("progress_percentage", 0),
                    }

        # 失敗したバッチがある場合は警告ログ
        if failed_batches:
            logger.warning(
                f"Phase 2 Stream completed with {len(failed_batches)} failed batch(es): "
                f"{', '.join(failed_batches)}"
            )

        # 新規性スコアでソート（降順: スコアが高い順）
        all_items.sort(key=lambda x: x.get("novelty_score", 0), reverse=True)

        # 最終結果をまとめる
        clearance_result = {
            "items": all_items,
            "total_patents": len(all_items),
            "high_novelty_count": total_high_novelty,
            "low_novelty_count": total_low_novelty,
        }

        # タスク更新（Phase 2完了）
        task["status"] = "COMPLETED"
        task["novelty_analysis"] = clearance_result
        task["total_patents"] = len(all_items)
        task["high_novelty_count"] = total_high_novelty
        task["low_novelty_count"] = total_low_novelty

        # 処理時間を計算
        start_time = task.get("start_time")
        if start_time:
            task["processing_time_ms"] = int((time.time() - start_time) * 1000)

        logger.info(f"Phase 2 Stream completed: task_id={task_id}, total_analyzed={len(all_items)}")

        # 完了イベント
        yield {
            "type": "complete",
            "message": f"新規性評価が完了しました（分析: {len(all_items)}件）",
            "task_id": task_id,
            "thread_id": thread_id,
            "result": clearance_result,
            "progress_percentage": 100,
        }

    except Exception as e:
        logger.error(f"Phase 2 Stream execution error: {e}")
        update_task_status(task_id, "ERROR", str(e))

        # エラーイベント
        yield {
            "type": "error",
            "message": f"新規性評価中にエラーが発生しました: {str(e)}",
            "task_id": task_id,
            "thread_id": thread_id,
            "error": str(e),
            "progress_percentage": 0,
        }
