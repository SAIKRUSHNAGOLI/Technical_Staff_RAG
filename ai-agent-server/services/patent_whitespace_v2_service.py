"""
Patent Whitespace V2 Service

特許ホワイトスペース探索 Ver.2 のビジネスロジックを提供するサービス層（関数型）
Step1: 概要リスト生成、Step2: 詳細リスト生成の2段階ワークフロー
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
BATCH_SIZE = 20  # Step2のバッチサイズ
MAX_CONCURRENT_BATCHES = 3  # 並列実行数（1,000件処理対応）

# タスク状態管理（メモリストア）
_task_store: Dict[str, Dict[str, Any]] = {}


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
                "message": f"詳細リストを処理中... (進捗通知)",
                "task_id": task_id,
                "thread_id": thread_id,
                "timestamp": time.time(),
            }

            # キューに追加
            await queue.put(keepalive_event)

            logger.debug("Global keepalive event sent")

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
    特許ホワイトスペース探索 Ver.2 タスクを作成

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
        "status": "STEP1_SEARCHING",
        "comparison_table": None,
        "detailed_comparison_table": None,
        "total_patents": None,
        "match_count": None,
        "uncertain_count": None,
        "mismatch_count": None,
        "error_message": None,
        "error_details": None,
        "processing_time_ms": None,
        "start_time": time.time(),
    }

    _task_store[task_id] = task
    logger.info(
        f"Task created: {task_id}, provisional_claims={len(provisional_claims)}"
    )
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
        if status in ["STEP2_COMPLETED", "ERROR"]:
            start_time = _task_store[task_id].get("start_time")
            if start_time:
                _task_store[task_id]["processing_time_ms"] = int(
                    (time.time() - start_time) * 1000
                )


async def call_mcp_whitespace_search_v2_phase1(
    provisional_claims: list[str],
    top: int = 1000,
) -> Dict[str, Any]:
    """
    MCP ServerのWhitespace Search V2 Phase1 APIを呼び出す（Step1: 概要リスト生成）

    Args:
        provisional_claims: 仮請求項リスト
        top: 取得する類似特許の最大件数

    Returns:
        MCP Serverからのレスポンス
    """
    url = f"{MCP_SERVER_URL}/api/v1/mcp/patent/whitespace-search-v2-phase1"
    payload = {
        "provisional_claims": provisional_claims,
        "top": top,
    }

    logger.info(f"Calling MCP Whitespace Search V2 Phase1: {url}")
    logger.debug(f"Payload: {payload}")

    try:
        # タイムアウト設定: 10分
        async with httpx.AsyncClient(timeout=600.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()

            result = response.json()
            logger.info(
                f"MCP Whitespace Search V2 Phase1 completed: found {result.get('total_count', 0)} patents"
            )
            return result

    except httpx.HTTPStatusError as e:
        logger.error(
            f"MCP Server HTTP error: {e.response.status_code} - {e.response.text}"
        )
        raise Exception(
            f"MCP Server error: {e.response.status_code} - {e.response.text}"
        )
    except httpx.RequestError as e:
        logger.error(
            f"MCP Server connection error: {e}, URL: {url}, "
            f"MCP_SERVER_URL env: {os.getenv('MCP_SERVER_URL', 'not set')}"
        )
        raise Exception(
            f"MCP Server connection error: {e}. "
            f"Please check if MCP Server is running and accessible at {url}. "
            f"MCP_SERVER_URL environment variable: {os.getenv('MCP_SERVER_URL', 'not set')}"
        )
    except Exception as e:
        logger.error(f"MCP Whitespace Search V2 Phase1 error: {e}")
        raise


async def call_mcp_whitespace_search_v2_phase2(
    provisional_claims: list[str],
    target_patent_numbers: list[str],
    step1_comparison_table: Dict[str, Any],
    temperature: float = 0.1,
) -> Dict[str, Any]:
    """
    MCP ServerのWhitespace Search V2 Phase2 APIを呼び出す（Step2: 詳細リスト生成）

    Args:
        provisional_claims: 仮請求項リスト
        target_patent_numbers: 対象特許番号リスト
        step1_comparison_table: Step1の比較表結果
        temperature: 温度パラメータ

    Returns:
        MCP Serverからのレスポンス
    """
    url = f"{MCP_SERVER_URL}/api/v1/mcp/patent/whitespace-search-v2-phase2"
    payload = {
        "provisional_claims": provisional_claims,
        "target_patent_numbers": target_patent_numbers,
        "step1_comparison_table": step1_comparison_table,
        "temperature": temperature,
    }

    logger.info(f"Calling MCP Whitespace Search V2 Phase2: {url}")
    logger.debug(f"Payload keys: {list(payload.keys())}")

    try:
        # タイムアウトを2時間に延長（1,000件のバッチ処理対応）
        async with httpx.AsyncClient(timeout=7200.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()

            result = response.json()
            logger.info(
                f"MCP Whitespace Search V2 Phase2 completed: analyzed {result.get('total_count', 0)} patents"
            )
            return result

    except httpx.HTTPStatusError as e:
        logger.error(
            f"MCP Server HTTP error: {e.response.status_code} - {e.response.text}"
        )
        raise Exception(
            f"MCP Server error: {e.response.status_code} - {e.response.text}"
        )
    except httpx.RequestError as e:
        logger.error(
            f"MCP Server connection error: {e}, URL: {url}, "
            f"MCP_SERVER_URL env: {os.getenv('MCP_SERVER_URL', 'not set')}"
        )
        raise Exception(
            f"MCP Server connection error: {e}. "
            f"Please check if MCP Server is running and accessible at {url}. "
            f"MCP_SERVER_URL environment variable: {os.getenv('MCP_SERVER_URL', 'not set')}"
        )
    except Exception as e:
        logger.error(f"MCP Whitespace Search V2 Phase2 error: {e}")
        raise


async def execute_whitespace_v2_step1(
    task_id: str,
    thread_id: str,
    user_id: str,
    provisional_claims: list[str],
    top: int = 1000,
) -> Dict[str, Any]:
    """
    Step1: 概要リスト生成を実行

    Args:
        task_id: タスクID
        thread_id: スレッドID
        user_id: ユーザーID
        provisional_claims: 仮請求項リスト
        top: 取得する類似特許の最大件数

    Returns:
        実行結果
    """
    try:
        # タスク作成
        create_task(task_id, thread_id, user_id, provisional_claims)
        update_task_status(task_id, "STEP1_SEARCHING")

        # MCP Serverを呼び出し
        result = await call_mcp_whitespace_search_v2_phase1(
            provisional_claims=provisional_claims,
            top=top,
        )

        # MCP Serverからのレスポンスをcomparison_table形式に変換
        # MCP Serverのレスポンス形式: {provisional_claims, patents, total_count}
        # comparison_table形式: {provisional_claims, patents, total_count}
        comparison_table = {
            "provisional_claims": result.get("provisional_claims", []),
            "patents": result.get("patents", []),
            "total_count": result.get("total_count", 0),
        }
        total_count = result.get("total_count", 0)

        # タスクを更新
        _task_store[task_id]["comparison_table"] = comparison_table
        _task_store[task_id]["total_count"] = total_count
        update_task_status(task_id, "STEP1_COMPLETED")

        return {
            "status": "step1_completed",
            "task_id": task_id,
            "comparison_table": comparison_table,
            "total_count": total_count,
        }

    except Exception as e:
        logger.error(f"Step1 execution error: {e}")
        update_task_status(task_id, "ERROR", str(e))
        return {
            "status": "error",
            "error_message": str(e),
        }


async def execute_whitespace_v2_step2_stream(
    task_id: str,
    thread_id: str,
    provisional_claims: list[str],
    target_patent_numbers: list[str],
    step1_comparison_table: Dict[str, Any],
    temperature: float = 0.1,
):
    """
    Step2: 詳細リスト生成を実行（SSEストリーミング対応）

    Args:
        task_id: タスクID
        thread_id: スレッドID
        provisional_claims: 仮請求項リスト
        target_patent_numbers: 対象特許番号リスト
        step1_comparison_table: Step1の比較表結果
        temperature: 温度パラメータ

    Yields:
        SSEイベント
    """
    try:
        # タスクを更新
        update_task_status(task_id, "STEP2_PROCESSING")

        # バッチ処理
        total_patents = len(target_patent_numbers)
        batch_count = (total_patents + BATCH_SIZE - 1) // BATCH_SIZE

        # 進捗通知用のキューとロック
        progress_queue = asyncio.Queue()
        completed_batches_count = {"count": 0}
        progress_lock = asyncio.Lock()

        # keepaliveタスクを開始
        keepalive_task = asyncio.create_task(
            _send_keepalive_events_global(
                queue=progress_queue,
                interval=180,  # 3分ごと
                task_id=task_id,
                thread_id=thread_id,
                batch_count=batch_count,
            )
        )

        # セマフォで並列実行数を制御
        semaphore = asyncio.Semaphore(MAX_CONCURRENT_BATCHES)

        # バッチごとに処理
        all_patents = []
        for batch_index in range(batch_count):
            start_idx = batch_index * BATCH_SIZE
            end_idx = min(start_idx + BATCH_SIZE, total_patents)
            batch_patent_numbers = target_patent_numbers[start_idx:end_idx]

            # セマフォを取得
            async with semaphore:
                try:
                    # Step1の比較表から該当バッチのデータを抽出
                    step1_patents = step1_comparison_table.get("patents", [])
                    batch_step1_patents = [
                        p
                        for p in step1_patents
                        if p.get("patent_number") in batch_patent_numbers
                    ]
                    batch_step1_comparison_table = {
                        "provisional_claims": step1_comparison_table.get(
                            "provisional_claims", []
                        ),
                        "patents": batch_step1_patents,
                        "total_count": len(batch_step1_patents),
                    }

                    # MCP Serverを呼び出し
                    result = await call_mcp_whitespace_search_v2_phase2(
                        provisional_claims=provisional_claims,
                        target_patent_numbers=batch_patent_numbers,
                        step1_comparison_table=batch_step1_comparison_table,
                        temperature=temperature,
                    )

                    # 結果をマージ
                    batch_patents = result.get("patents", [])
                    all_patents.extend(batch_patents)

                    # 進捗を更新
                    async with progress_lock:
                        completed_batches_count["count"] += 1
                        completed = completed_batches_count["count"]
                        progress = int((completed / batch_count) * 100)

                    # 進捗イベントを送信
                    progress_event = {
                        "type": "progress",
                        "message": f"バッチ {completed}/{batch_count} を処理完了",
                        "task_id": task_id,
                        "thread_id": thread_id,
                        "progress": progress,
                        "batch_info": {
                            "total_patents": total_patents,
                            "batch_size": BATCH_SIZE,
                            "batch_count": batch_count,
                            "current_batch": completed,
                            "processed_patents": completed * BATCH_SIZE,
                        },
                        "timestamp": time.time(),
                    }
                    await progress_queue.put(progress_event)

                except Exception as e:
                    logger.error(f"Batch {batch_index + 1} error: {e}")
                    # エラー時も進捗を更新
                    async with progress_lock:
                        completed_batches_count["count"] += 1

                    error_event = {
                        "type": "error",
                        "message": f"バッチ {batch_index + 1} でエラーが発生しました: {str(e)}",
                        "task_id": task_id,
                        "thread_id": thread_id,
                        "batch_index": batch_index,
                        "timestamp": time.time(),
                    }
                    await progress_queue.put(error_event)

        # keepaliveタスクをキャンセル
        keepalive_task.cancel()
        try:
            await keepalive_task
        except asyncio.CancelledError:
            pass

        # 最終結果を構築
        detailed_comparison_table = {
            "provisional_claims": step1_comparison_table.get("provisional_claims", []),
            "patents": all_patents,
            "total_count": len(all_patents),
            "match_count": sum(
                1
                for p in all_patents
                for r in p.get("comparison_results", [])
                if r.get("judgment") == "○"
            ),
            "uncertain_count": sum(
                1
                for p in all_patents
                for r in p.get("comparison_results", [])
                if r.get("judgment") == "△"
            ),
            "mismatch_count": sum(
                1
                for p in all_patents
                for r in p.get("comparison_results", [])
                if r.get("judgment") == "×"
            ),
        }

        # タスクを更新
        _task_store[task_id]["detailed_comparison_table"] = detailed_comparison_table
        _task_store[task_id]["total_patents"] = len(all_patents)
        _task_store[task_id]["match_count"] = detailed_comparison_table["match_count"]
        _task_store[task_id]["uncertain_count"] = detailed_comparison_table[
            "uncertain_count"
        ]
        _task_store[task_id]["mismatch_count"] = detailed_comparison_table[
            "mismatch_count"
        ]
        update_task_status(task_id, "STEP2_COMPLETED")

        # 完了イベントを送信
        completion_event = {
            "type": "completed",
            "message": "詳細リスト生成が完了しました。",
            "task_id": task_id,
            "thread_id": thread_id,
            "detailed_comparison_table": detailed_comparison_table,
            "total_patents": len(all_patents),
            "match_count": detailed_comparison_table["match_count"],
            "uncertain_count": detailed_comparison_table["uncertain_count"],
            "mismatch_count": detailed_comparison_table["mismatch_count"],
            "timestamp": time.time(),
        }
        await progress_queue.put(completion_event)

        # キューに残っているイベントをすべて送信
        while not progress_queue.empty():
            event = await progress_queue.get()
            yield event

    except Exception as e:
        logger.error(f"Step2 stream execution error: {e}")
        update_task_status(task_id, "ERROR", str(e))
        error_event = {
            "type": "error",
            "message": f"Step2 execution failed: {str(e)}",
            "task_id": task_id,
            "thread_id": thread_id,
            "timestamp": time.time(),
        }
        yield error_event
