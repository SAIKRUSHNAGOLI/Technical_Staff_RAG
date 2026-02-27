"""
Patent Clearance Service

特許クリアランス（対比表チェック）のビジネスロジックを提供するサービス層（関数型）
Ver.2: 並列Batch処理対応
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
BATCH_SIZE = 20  # MCP Serverの制約: 最大20件まで
MAX_CONCURRENT_BATCHES = 3  # 並列実行するバッチ数（Azure OpenAI APIレート制限対策）

# タスク状態管理（メモリストア）
_task_store: Dict[str, Dict[str, Any]] = {}


def create_task(
    task_id: str,
    thread_id: str,
    user_id: str,
    invention_claims: str,
    target_patent_numbers: list[str],
) -> Dict[str, Any]:
    """
    特許クリアランスタスクを作成

    Args:
        task_id: タスクID
        thread_id: スレッドID
        user_id: ユーザーID
        invention_claims: 発明製品の説明テキスト
        target_patent_numbers: クリアランス対象特許番号リスト

    Returns:
        作成されたタスク情報
    """
    task = {
        "task_id": task_id,
        "thread_id": thread_id,
        "user_id": user_id,
        "invention_claims": invention_claims,
        "target_patent_numbers": target_patent_numbers,
        "status": "PROCESSING",
        "analysis_results": None,  # 新スキーマ対応: JSON データ
        "csv_content": None,  # 後方互換性のため維持（オプション）
        "total_patents": None,
        "high_risk_count": None,
        "error_message": None,
        "error_details": None,
        "processing_time_ms": None,
        "start_time": time.time(),
    }

    _task_store[task_id] = task
    logger.info(f"Task created: {task_id}, target_patents={len(target_patent_numbers)}")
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
                processing_time_ms = int((time.time() - start_time) * 1000)
                _task_store[task_id]["processing_time_ms"] = processing_time_ms

        logger.info(f"Task status updated: {task_id} -> {status}")


def update_task_result(
    task_id: str,
    analysis_results: Dict[str, Any],
    total_patents: int,
    high_risk_count: int,
    csv_content: Optional[str] = None,
) -> None:
    """
    タスクの結果を更新

    Args:
        task_id: タスクID
        analysis_results: 分析結果のJSONデータ ({"items": [...]})
        total_patents: 分析した特許の総数
        high_risk_count: 高一致性特許の数
        csv_content: Base64エンコードされたCSVファイル（オプション、後方互換性のため）
    """
    if task_id in _task_store:
        _task_store[task_id]["analysis_results"] = analysis_results
        _task_store[task_id]["csv_content"] = csv_content
        _task_store[task_id]["total_patents"] = total_patents
        _task_store[task_id]["high_risk_count"] = high_risk_count
        logger.info(
            f"Task result updated: {task_id}, "
            f"total_patents={total_patents}, high_risk_count={high_risk_count}"
        )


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
                f"{SYSTEM_SERVER_URL}/patent-clearance/{thread_id}/progress",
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


async def _search_similar_patents_for_clearance(
    invention_claims: str, top: int = 100
) -> list[str]:
    """
    ベクトル検索で類似特許を取得する（特許クリアランス用）

    Args:
        invention_claims: 発明製品の説明テキスト
        top: 取得する類似特許の最大件数（デフォルト: 100件）

    Returns:
        特許番号のリスト
    """
    try:
        # MCP Serverのwhitespace-searchエンドポイントを使用してベクトル検索を実行
        # invention_claimsを1つの要素のリストとして渡す
        url = f"{MCP_SERVER_URL}/api/v1/mcp/patent/whitespace-search"
        payload = {
            "provisional_claims": [invention_claims],
            "top": top,
            "enable_reranking": False,  # クリアランスでは再ランキングは不要
            "reranking_count": 100,  # バリデーション要件（ge=1）を満たすため、デフォルト値を指定（enable_reranking=Falseなので実際には使用されない）
        }

        logger.info(f"ベクトル検索実行中: top={top}件")

        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()

            result = response.json()
            # WhitespaceSearchResponseの構造: {"patents": [...], "total_count": ...}
            patents = result.get("patents", [])

            # 特許番号のリストを抽出
            patent_numbers = [
                patent.get("patent_number")
                for patent in patents
                if patent.get("patent_number")
            ]

            logger.info(
                f"ベクトル検索完了: {len(patent_numbers)}件の類似特許を取得 "
                f"(total_count={result.get('total_count', 0)})"
            )
            return patent_numbers

    except httpx.HTTPStatusError as e:
        logger.error(
            f"MCP Server HTTP error: {e.response.status_code} - {e.response.text}"
        )
        raise Exception(
            f"ベクトル検索に失敗しました: {e.response.status_code} - {e.response.text}"
        ) from e
    except httpx.RequestError as e:
        logger.error(f"MCP Server connection error: {e}")
        raise Exception(f"ベクトル検索の接続に失敗しました: {e}") from e
    except Exception as e:
        logger.error(f"ベクトル検索エラー: {e}", exc_info=True)
        raise


async def call_mcp_clearance(
    invention_claims: str, target_patent_numbers: list[str], temperature: float = 0.1
) -> Dict[str, Any]:
    """
    MCP Serverのclearance REST APIを呼び出す

    Args:
        invention_claims: 発明製品の説明テキスト
        target_patent_numbers: クリアランス対象特許番号リスト
        temperature: 温度パラメータ（0.0-2.0）

    Returns:
        対比表データ（CSV、統計情報）

    Raises:
        httpx.HTTPError: MCP Server呼び出しエラー
        Exception: その他のエラー
    """
    logger.info(
        f"Calling MCP Server clearance API: "
        f"target_patents={len(target_patent_numbers)}"
    )

    # REST API リクエスト形式
    payload = {
        "invention_claims": invention_claims,
        "target_patent_numbers": target_patent_numbers,
        "temperature": temperature,
    }

    try:
        # タイムアウトを30分に設定（MCP Server側の複雑な並列処理を考慮）
        async with httpx.AsyncClient(timeout=1800.0) as client:
            response = await client.post(
                f"{MCP_SERVER_URL}/api/v1/mcp/patent/clearance",
                json=payload,
                headers={"Content-Type": "application/json"},
            )

            response.raise_for_status()

            result = response.json()

            logger.info(
                f"MCP Server clearance response received: {len(str(result))} bytes"
            )

            # REST API は直接結果を返す
            return result

    except httpx.TimeoutException as e:
        logger.error(f"MCP Server timeout: {str(e)}")
        raise Exception(
            "処理がタイムアウトしました。対象特許数を減らしてお試しください（推奨: 20件以下）"
        ) from e
    except httpx.HTTPStatusError as e:
        # HTTPステータスエラー(4xx, 5xx)の処理
        status_code = e.response.status_code
        logger.error(f"MCP Server HTTP status error: {status_code} - {str(e)}")

        # 404 Not Found (データ未検出)の場合
        if status_code == 404:
            try:
                error_detail = e.response.json()
                error_message = error_detail.get("message", "")

                # エラーメッセージから見つからない特許番号を抽出
                logger.error(f"Patent data not found: {error_message}")

                # ユーザーに分かりやすいエラーメッセージを生成
                raise Exception(
                    f"指定された特許番号のデータが見つかりませんでした。\n"
                    f"詳細: {error_message}\n\n"
                    f"【確認事項】\n"
                    f"1. Azure AI Searchインデックスにデータが投入されているか確認してください\n"
                    f"2. 特許番号のフォーマットが正しいか確認してください（例: JP200856939）\n"
                    f"3. 状態確認スクリプトを実行してください:\n"
                    f"   docker compose exec app python scripts/debug/check_azure_ai_search_status.py --patent-numbers [特許番号]"
                )
            except Exception as json_error:
                logger.warning(
                    f"Failed to parse 404 error response: {json_error}"
                )
                raise Exception(
                    "指定された特許番号のデータが見つかりませんでした。\n"
                    "Azure AI Searchインデックスにデータが投入されているか確認してください。"
                ) from json_error

        # 422 Unprocessable Entity (バリデーションエラー)の場合、詳細を抽出
        if status_code == 422:
            try:
                error_detail = e.response.json()
                error_messages = []

                # MCP Server のエラーレスポンス形式: {"error_code": "ValidationError", "errors": [...]}
                if "errors" in error_detail and isinstance(
                    error_detail["errors"], list
                ):
                    for error in error_detail["errors"]:
                        field = error.get("field", "不明なフィールド")
                        message = error.get("message", "")
                        error_messages.append(f"{field}: {message}")

                if error_messages:
                    detailed_message = "入力値が不正です。\n" + "\n".join(
                        error_messages
                    )
                else:
                    detailed_message = f"入力値が不正です。詳細: {error_detail.get('message', '不明なエラー')}"

                logger.error(f"Validation error details: {detailed_message}")

                # 20件制限エラーの場合、ユーザーに分かりやすいメッセージを表示
                if "max_length" in detailed_message.lower() or "20 items" in detailed_message.lower() or "at most 20" in detailed_message.lower():
                    raise Exception(
                        "特許番号が20件を超えています。\n"
                        "1回のリクエストでは最大20件までしか処理できません。\n"
                        "20件ずつに分割してリクエストしてください。\n\n"
                        f"詳細: {detailed_message}"
                    )

                raise Exception(detailed_message)
            except Exception as json_error:
                logger.warning(
                    f"Failed to parse validation error response: {json_error}"
                )
                # json_errorが既にExceptionの場合はそのまま再送出
                if isinstance(json_error, Exception) and str(json_error).startswith("特許番号が20件を超えています"):
                    raise json_error
                raise Exception(
                    "入力値が不正です。入力内容を確認してください。"
                ) from json_error

        # その他のHTTPエラー
        raise Exception(
            f"MCP Serverへの接続に失敗しました(ステータスコード: {status_code})。時間をおいて再度お試しください。"
        ) from e
    except httpx.HTTPError as e:
        # その他のHTTPエラー(接続エラーなど)
        logger.error(f"MCP Server HTTP error: {str(e)}")
        raise Exception(
            "MCP Serverへの接続に失敗しました。時間をおいて再度お試しください。"
        ) from e
    except Exception as e:
        logger.error(f"MCP Server call error: {str(e)}", exc_info=True)
        raise


async def execute_clearance_analysis(
    task_id: str, invention_claims: str, target_patent_numbers: list[str]
) -> Dict[str, Any]:
    """
    特許クリアランス分析を実行する（Ver.1: 単一バッチ処理）

    Args:
        task_id: タスクID
        invention_claims: 発明製品の説明テキスト
        target_patent_numbers: クリアランス対象特許番号リスト

    Returns:
        分析結果
    """
    task = get_task(task_id)
    if not task:
        raise ValueError(f"Task not found: {task_id}")

    try:
        # MCP Serverを呼び出し
        result = await call_mcp_clearance(invention_claims, target_patent_numbers)

        # 結果を検証
        if not result:
            raise Exception("MCP Serverから空の結果が返されました")

        # 新スキーマ対応: items を取得
        if "items" not in result:
            raise Exception(
                "MCP Serverのレスポンス形式が不正です（items が含まれていません）"
            )

        items = result.get("items", [])
        if not isinstance(items, list):
            raise Exception("items が配列形式ではありません")

        total_patents = result.get("total_patents", 0)
        high_risk_count = result.get("high_risk_count", 0)

        # analysis_results を作成
        analysis_results = {"items": items}

        # オプション: JSON → CSV 変換（現時点では実装せず、将来的に追加可能）
        csv_content = None

        # タスクを更新
        update_task_result(
            task_id=task_id,
            analysis_results=analysis_results,
            total_patents=total_patents,
            high_risk_count=high_risk_count,
            csv_content=csv_content,
        )
        update_task_status(task_id, "COMPLETED")

        logger.info(
            f"Patent clearance analysis completed: {task_id}, "
            f"total_patents={total_patents}, high_risk_count={high_risk_count}, "
            f"items_count={len(items)}"
        )

        # デバッグログ: analysis_results の内容を確認
        logger.info(
            f"Returning analysis_results with {len(items)} items for task {task_id}"
        )

        return {
            "status": "completed",
            "task_id": task_id,
            "analysis_results": analysis_results,
            "total_patents": total_patents,
            "high_risk_count": high_risk_count,
            "csv_content": csv_content,
        }

    except Exception as e:
        error_message = str(e)
        logger.error(
            f"Error executing clearance analysis: {task_id}, error={error_message}",
            exc_info=True,
        )

        update_task_status(task_id, "ERROR", error_message)

        return {
            "status": "error",
            "task_id": task_id,
            "error_message": error_message,
        }


async def process_clearance_batch(
    batch_index: int,
    batch_count: int,
    batch_patent_numbers: list[str],
    invention_claims: str,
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
        invention_claims: 発明製品の説明テキスト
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
            f"Processing batch {batch_index + 1}/{batch_count} "
            f"({len(batch_patent_numbers)} patents)"
        )

        # MCP Server呼び出し（バッチ単位）
        try:
            batch_result = await call_mcp_clearance(
                invention_claims=invention_claims,
                target_patent_numbers=batch_patent_numbers,
                temperature=0.1,
            )

            logger.info(
                f"Batch {batch_index + 1} completed: "
                f"items={len(batch_result.get('items', []))}, "
                f"high_risk={batch_result.get('high_risk_count', 0)}"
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
                        "phase": "PROCESSING",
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
                "high_risk_count": batch_result.get("high_risk_count", 0),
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
                        "phase": "PROCESSING",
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
                "high_risk_count": 0,
            }


async def execute_clearance_batch_analysis(
    task_id: str,
    thread_id: str,
    invention_claims: str,
    target_patent_numbers: list[str],
    use_target_patents: bool = True,
) -> Dict[str, Any]:
    """
    特許クリアランス分析を実行する（Ver.2: 並列バッチ処理対応）

    Args:
        task_id: タスクID
        thread_id: スレッドID
        invention_claims: 発明製品の説明テキスト
        target_patent_numbers: クリアランス対象特許番号リスト
        use_target_patents: CSV指定ON/OFF（True: CSV使用、False: ベクトル検索）

    Returns:
        分析結果
    """
    task = get_task(task_id)
    if not task:
        raise ValueError(f"Task not found: {task_id}")

    try:
        # タスク更新（処理開始）
        task["status"] = "PROCESSING"

        # use_target_patentsがFalseの場合（ベクトル検索モード）、特許番号を取得
        actual_target_patent_numbers = target_patent_numbers
        if not use_target_patents:
            logger.info("ベクトル検索モード: 類似特許を検索します")
            # ベクトル検索を実行して特許番号を取得
            actual_target_patent_numbers = await _search_similar_patents_for_clearance(
                invention_claims
            )
            logger.info(
                f"ベクトル検索完了: {len(actual_target_patent_numbers)}件の類似特許を取得"
            )

        total_patents = len(actual_target_patent_numbers)

        if not actual_target_patent_numbers:
            raise Exception("No patent numbers provided")

        logger.info(f"Total patents to analyze: {total_patents}")

        # バッチ処理の準備
        batch_size = BATCH_SIZE
        batch_count = (total_patents + batch_size - 1) // batch_size

        # 初期進捗通知
        await notify_progress_to_system_server(
            thread_id,
            {
                "task_id": task_id,
                "phase": "PROCESSING",
                "message": f"クリアランス分析を開始します（対象: {total_patents}件、バッチ: {batch_count}回）",
                "progress_percentage": 0,
                "batch_info": {
                    "total_patents": total_patents,
                    "batch_size": batch_size,
                    "batch_count": batch_count,
                    "current_batch": 0,
                    "processed_patents": 0,
                },
            },
        )

        # バッチ処理の並列実行
        # セマフォで同時実行数を制御（Azure OpenAI APIレート制限対策）
        semaphore = asyncio.Semaphore(MAX_CONCURRENT_BATCHES)

        # 完了バッチカウンター（並列実行時の進捗追跡用）
        completed_batches_count = {"value": 0}  # 辞書でラップしてnonlocal回避
        progress_lock = asyncio.Lock()  # スレッドセーフな更新用ロック

        # バッチタスクリストを作成
        batch_tasks = []
        for batch_index in range(batch_count):
            start_idx = batch_index * batch_size
            end_idx = min((batch_index + 1) * batch_size, total_patents)
            batch_patent_numbers = actual_target_patent_numbers[start_idx:end_idx]

            # バッチタスクを作成（実行はまだしない）
            task_coro = process_clearance_batch(
                batch_index=batch_index,
                batch_count=batch_count,
                batch_patent_numbers=batch_patent_numbers,
                invention_claims=invention_claims,
                thread_id=thread_id,
                task_id=task_id,
                total_patents=total_patents,
                batch_size=batch_size,
                semaphore=semaphore,
                completed_batches_count=completed_batches_count,
                progress_lock=progress_lock,
            )
            batch_tasks.append(task_coro)

        logger.info(
            f"Starting parallel execution of {batch_count} batches "
            f"(max concurrent: {MAX_CONCURRENT_BATCHES})"
        )

        # 全バッチを並列実行（エラーも例外として返却）
        batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)

        # 結果をマージ
        all_items = []
        total_high_risk = 0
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
                total_high_risk += result.get("high_risk_count", 0)
            else:
                failed_batches.append(
                    f"Batch {result.get('batch_index', '?') + 1}: {result.get('error', 'Unknown error')}"
                )

        # 失敗したバッチがある場合は警告ログ
        if failed_batches:
            logger.warning(
                f"Clearance analysis completed with {len(failed_batches)} failed batch(es): "
                f"{', '.join(failed_batches)}"
            )

        # 一致可能性でソート（降順: スコアが高い順）
        all_items.sort(
            key=lambda x: x.get("infringement_score", 0), reverse=True
        )

        # 最終結果をまとめる
        analysis_results = {"items": all_items}
        total_analyzed = len(all_items)

        # タスク更新（完了）
        update_task_result(
            task_id=task_id,
            analysis_results=analysis_results,
            total_patents=total_analyzed,
            high_risk_count=total_high_risk,
            csv_content=None,
        )
        update_task_status(task_id, "COMPLETED")

        # 完了進捗通知
        await notify_progress_to_system_server(
            thread_id,
            {
                "task_id": task_id,
                "phase": "COMPLETED",
                "message": f"クリアランス分析が完了しました。（分析: {total_analyzed}件）",
                "progress_percentage": 100,
            },
        )

        logger.info(
            f"Patent clearance batch analysis completed: {task_id}, "
            f"total_analyzed={total_analyzed}, high_risk_count={total_high_risk}"
        )

        return {
            "status": "completed",
            "task_id": task_id,
            "analysis_results": analysis_results,
            "total_patents": total_analyzed,
            "high_risk_count": total_high_risk,
            "csv_content": None,
        }

    except Exception as e:
        error_message = str(e)
        logger.error(
            f"Error executing clearance batch analysis: {task_id}, error={error_message}",
            exc_info=True,
        )

        update_task_status(task_id, "ERROR", error_message)

        # エラー進捗通知
        await notify_progress_to_system_server(
            thread_id,
            {
                "task_id": task_id,
                "phase": "ERROR",
                "message": f"クリアランス分析中にエラーが発生しました: {str(e)}",
                "progress_percentage": 0,
                "error": str(e),
            },
        )

        return {
            "status": "error",
            "task_id": task_id,
            "error_message": error_message,
        }


async def execute_clearance_stream(
    task_id: str,
    thread_id: str,
    user_id: str,
    invention_claims: str,
    target_patent_numbers: list[str],
    use_target_patents: bool = True,
    temperature: float = 0.1,
):
    """
    特許クリアランス分析を実行（SSE ストリーミング版）
    バッチ処理の進行状況をリアルタイムで SSE イベントとして yield します。

    Args:
        task_id: タスクID
        thread_id: スレッドID
        user_id: ユーザーID
        invention_claims: 発明製品の説明
        target_patent_numbers: 対象特許番号リスト
        use_target_patents: 特許番号を指定するか（True）、ベクトル検索（False）
        temperature: AI生成温度

    Yields:
        SSE イベント（辞書形式）
    """
    try:
        # タスク作成
        create_task(task_id, thread_id, user_id, invention_claims, target_patent_numbers)

        # 接続確立イベント
        yield {
            "type": "connected",
            "message": "特許クリアランス分析を開始します",
            "task_id": task_id,
            "thread_id": thread_id,
        }

        # use_target_patentsがFalseの場合（ベクトル検索モード）、特許番号を取得
        actual_target_patent_numbers = target_patent_numbers
        if not use_target_patents:
            logger.info("ベクトル検索モード: 類似特許を検索します")
            # ベクトル検索を実行して特許番号を取得
            actual_target_patent_numbers = await _search_similar_patents_for_clearance(
                invention_claims
            )
            logger.info(
                f"ベクトル検索完了: {len(actual_target_patent_numbers)}件の類似特許を取得"
            )

        total_patents = len(actual_target_patent_numbers)
        if not actual_target_patent_numbers:
            raise Exception("No patent numbers provided")

        logger.info(f"Patent Clearance Stream: Total patents to analyze: {total_patents}")

        # バッチ処理の準備
        batch_size = BATCH_SIZE
        batch_count = (total_patents + batch_size - 1) // batch_size

        # バッチ処理開始イベント
        batch_start_event = {
            "type": "batch_start",
            "message": f"クリアランス分析を開始します（対象: {total_patents}件、バッチ: {batch_count}回）",
            "task_id": task_id,
            "thread_id": thread_id,
            "batch_info": {
                "total_patents": total_patents,
                "batch_size": batch_size,
                "batch_count": batch_count,
            },
            "progress_percentage": 0,
        }
        yield batch_start_event

        # System Serverに進捗を通知
        await notify_progress_to_system_server(
            thread_id,
            {
                "task_id": task_id,
                "phase": "PROCESSING",
                "message": batch_start_event["message"],
                "progress_percentage": 0,
                "batch_info": batch_start_event["batch_info"],
            },
        )

        # バッチ処理の並列実行（セマフォで同時実行数を制御）
        semaphore = asyncio.Semaphore(MAX_CONCURRENT_BATCHES)
        completed_batches_count = {"value": 0}
        progress_lock = asyncio.Lock()

        # 結果の集約用
        all_items = []
        total_high_risk = 0
        failed_batches = []

        # バッチタスクリストを作成
        batch_tasks = []
        for batch_index in range(batch_count):
            start_idx = batch_index * batch_size
            end_idx = min((batch_index + 1) * batch_size, total_patents)
            batch_patent_numbers = actual_target_patent_numbers[start_idx:end_idx]

            # バッチタスクを作成
            task_coro = process_clearance_batch_stream(
                batch_index=batch_index,
                batch_count=batch_count,
                batch_patent_numbers=batch_patent_numbers,
                invention_claims=invention_claims,
                thread_id=thread_id,
                task_id=task_id,
                total_patents=total_patents,
                batch_size=batch_size,
                semaphore=semaphore,
                completed_batches_count=completed_batches_count,
                progress_lock=progress_lock,
                temperature=temperature,
            )
            batch_tasks.append(task_coro)

        logger.info(
            f"Patent Clearance Stream: Starting parallel execution of {batch_count} batches "
            f"(max concurrent: {MAX_CONCURRENT_BATCHES})"
        )

        # 全バッチを並列実行
        batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)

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
                total_high_risk += result.get("high_risk_count", 0)
            else:
                failed_batches.append(
                    f"Batch {result.get('batch_index', '?') + 1}: {result.get('error', 'Unknown error')}"
                )

            # バッチ進捗イベント
            # process_clearance_batch_stream内で既に進捗通知が行われているため、
            # ここではyieldのみ（重複通知を避ける）
            # ただし、System ServerのhandleClearanceProgressEventでも処理されるため、
            # 進捗情報を含める
            # 注意: current_batchはprogress_percentageから逆算（不正確な可能性がある）
            progress_pct = result.get("progress_percentage", 0)
            estimated_current_batch = int(
                (progress_pct / 100) * batch_count
            ) if batch_count > 0 else 0

            batch_progress_event = {
                "type": "batch_progress",
                "message": f"バッチ {result.get('batch_index', 0) + 1}/{batch_count} 完了",
                "task_id": task_id,
                "thread_id": thread_id,
                "progress_percentage": progress_pct,
                "processed_patents": result.get("processed_patents", 0),
                "total_patents": total_patents,
                "batch_info": {
                    "total_patents": total_patents,
                    "batch_size": batch_size,
                    "batch_count": batch_count,
                    "current_batch": estimated_current_batch,
                    "processed_patents": result.get("processed_patents", 0),
                },
            }
            yield batch_progress_event

        # 分析結果の整理
        total_analyzed = len(all_items)
        analysis_results = {
            "items": all_items,
            "summary": {
                "total_patents": total_analyzed,
                "high_risk_count": total_high_risk,
                "failed_batches": len(failed_batches),
            },
        }

        # タスクステータス更新
        update_task_status(task_id, "COMPLETED")

        # 完了イベント
        complete_event = {
            "type": "complete",
            "message": f"クリアランス分析が完了しました（分析: {total_analyzed}件）",
            "task_id": task_id,
            "thread_id": thread_id,
            "result": {
                "status": "completed",
                "analysis_results": analysis_results,
                "total_patents": total_analyzed,
                "high_risk_count": total_high_risk,
            },
        }
        yield complete_event

        # System Serverに完了進捗を通知
        await notify_progress_to_system_server(
            thread_id,
            {
                "task_id": task_id,
                "phase": "COMPLETED",
                "message": complete_event["message"],
                "progress_percentage": 100,
            },
        )

        logger.info(
            f"Patent clearance stream completed: {task_id}, "
            f"total_analyzed={total_analyzed}, high_risk_count={total_high_risk}"
        )

    except Exception as e:
        error_message = str(e)
        logger.error(
            f"Error executing clearance stream: {task_id}, error={error_message}",
            exc_info=True,
        )

        update_task_status(task_id, "ERROR", error_message)

        # エラーイベント
        error_event = {
            "type": "error",
            "message": f"クリアランス分析中にエラーが発生しました: {error_message}",
            "task_id": task_id,
            "thread_id": thread_id,
            "error": error_message,
        }
        yield error_event

        # System Serverにエラー進捗を通知
        await notify_progress_to_system_server(
            thread_id,
            {
                "task_id": task_id,
                "phase": "ERROR",
                "message": error_event["message"],
                "progress_percentage": 0,
                "error": error_message,
            },
        )


async def process_clearance_batch_stream(
    batch_index: int,
    batch_count: int,
    batch_patent_numbers: list[str],
    invention_claims: str,
    thread_id: str,
    task_id: str,
    total_patents: int,
    batch_size: int,
    semaphore: asyncio.Semaphore,
    completed_batches_count: Dict[str, int],
    progress_lock: asyncio.Lock,
    temperature: float = 0.1,
) -> Dict[str, Any]:
    """
    バッチ処理を実行（並列実行用ヘルパー関数、SSEストリーミング対応）

    Args:
        batch_index: バッチインデックス（0始まり）
        batch_count: 総バッチ数
        batch_patent_numbers: 対象特許番号リスト
        invention_claims: 発明製品の説明
        thread_id: スレッドID
        task_id: タスクID
        total_patents: 総特許数
        batch_size: バッチサイズ
        semaphore: 並列実行数制御用セマフォ
        completed_batches_count: 完了バッチカウンター（辞書形式）
        progress_lock: 進捗更新用ロック
        temperature: AI生成温度

    Returns:
        バッチ処理結果
    """
    async with semaphore:  # 並列実行数を制御
        logger.info(
            f"Clearance Stream: Processing batch {batch_index + 1}/{batch_count} "
            f"({len(batch_patent_numbers)} patents)"
        )

        # MCP Server呼び出し（バッチ単位）
        try:
            batch_result = await call_mcp_clearance(
                invention_claims=invention_claims,
                target_patent_numbers=batch_patent_numbers,
                temperature=temperature,
            )

            logger.info(
                f"Batch {batch_index + 1} completed: "
                f"items={len(batch_result.get('items', []))}, "
                f"high_risk={batch_result.get('high_risk_count', 0)}"
            )

            # バッチ完了後、ロックを使ってカウンターを更新し進捗通知
            async with progress_lock:
                completed_batches_count["value"] += 1
                current_completed = completed_batches_count["value"]
                processed_patents = min(current_completed * batch_size, total_patents)
                progress_percentage = int((current_completed / batch_count) * 100)

                # 進捗通知（System Serverに送信）
                await notify_progress_to_system_server(
                    thread_id,
                    {
                        "task_id": task_id,
                        "phase": "PROCESSING",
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
                "high_risk_count": batch_result.get("high_risk_count", 0),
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

                # エラー進捗通知（System Serverに送信）
                await notify_progress_to_system_server(
                    thread_id,
                    {
                        "task_id": task_id,
                        "phase": "PROCESSING",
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
                "high_risk_count": 0,
                "progress_percentage": progress_percentage,
                "processed_patents": processed_patents,
            }
