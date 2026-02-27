"""
Keyword Clearance Service

キーワード特許クリアランスのビジネスロジックを提供するサービス層（関数型）
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, Optional

import httpx
from dotenv import load_dotenv

# 環境変数を読み込み
load_dotenv()

# ログ設定
logger = logging.getLogger(__name__)

# MCP Server設定
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8030")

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
    keywords: list[dict],
    target_patent_numbers: list[str],
) -> Dict[str, Any]:
    """
    キーワード特許クリアランスタスクを作成

    Args:
        task_id: タスクID
        thread_id: スレッドID
        user_id: ユーザーID
        keywords: キーワード情報のリスト
        target_patent_numbers: クリアランス対象特許番号リスト

    Returns:
        作成されたタスク情報
    """
    task = {
        "task_id": task_id,
        "thread_id": thread_id,
        "user_id": user_id,
        "invention_claims": invention_claims,
        "keywords": keywords,
        "target_patent_numbers": target_patent_numbers,
        "status": "PROCESSING",
        "summary_table": None,
        "claim_evaluations": None,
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
        f"Task created: {task_id}, target_patents={len(target_patent_numbers)}, keywords={len(keywords)}"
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
        if status in ["COMPLETED", "ERROR"]:
            start_time = _task_store[task_id].get("start_time")
            if start_time:
                processing_time_ms = int((time.time() - start_time) * 1000)
                _task_store[task_id]["processing_time_ms"] = processing_time_ms

        logger.info(f"Task status updated: {task_id} -> {status}")


def update_task_result(
    task_id: str,
    summary_table: list[dict],
    claim_evaluations: list[dict],
    total_patents: int,
    match_count: int,
    uncertain_count: int,
    mismatch_count: int,
) -> None:
    """
    タスクの結果を更新

    Args:
        task_id: タスクID
        summary_table: 対比表（サマリー表）データ
        claim_evaluations: 請求項・構成要件ごとの評価リスト
        total_patents: 分析した特許の総数
        match_count: 一致可能性あり（○）の特許数
        uncertain_count: 不確実（△）の特許数
        mismatch_count: 不一致（×）の特許数
    """
    if task_id in _task_store:
        _task_store[task_id]["summary_table"] = summary_table
        _task_store[task_id]["claim_evaluations"] = claim_evaluations
        _task_store[task_id]["total_patents"] = total_patents
        _task_store[task_id]["match_count"] = match_count
        _task_store[task_id]["uncertain_count"] = uncertain_count
        _task_store[task_id]["mismatch_count"] = mismatch_count
        logger.info(
            f"Task result updated: {task_id}, "
            f"total_patents={total_patents}, match_count={match_count}, "
            f"uncertain_count={uncertain_count}, mismatch_count={mismatch_count}"
        )


async def call_mcp_keyword_clearance(
    invention_claims: str,
    keywords: list[dict],
    target_patent_numbers: Optional[list[str]] = None,
    temperature: float = 0.1,
) -> Dict[str, Any]:
    """
    MCP Serverのkeyword-clearance REST APIを呼び出す

    Args:
        keywords: キーワード情報のリスト
        target_patent_numbers: クリアランス対象特許番号リスト（Noneの場合はベクトル検索を実行）
        temperature: 温度パラメータ（0.0-2.0）

    Returns:
        対比表（サマリー表）、請求項・構成要件ごとの評価リスト、統計情報

    Raises:
        httpx.HTTPError: MCP Server呼び出しエラー
        Exception: その他のエラー
    """
    search_mode = "ベクトル検索" if target_patent_numbers is None else "CSV指定"
    patent_count = 0 if target_patent_numbers is None else len(target_patent_numbers)

    logger.info(
        f"Calling MCP Server keyword-clearance API: "
        f"target_patents={patent_count}, keywords={len(keywords)}, mode={search_mode}"
    )

    # REST API リクエスト形式
    payload = {
        "invention_claims": invention_claims,
        "keywords": keywords,
        "target_patent_numbers": target_patent_numbers,
        "temperature": temperature,
    }

    try:
        # タイムアウトを5分に設定（対象特許が多い場合を考慮）
        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                f"{MCP_SERVER_URL}/api/v1/mcp/patent/keyword-clearance",
                json=payload,
                headers={"Content-Type": "application/json"},
            )

            response.raise_for_status()

            result = response.json()

            logger.info(
                f"MCP Server keyword-clearance response received: {len(str(result))} bytes"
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

                logger.error(f"Patent data not found: {error_message}")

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
                logger.warning(f"Failed to parse 404 error response: {json_error}")
                raise Exception(
                    "指定された特許番号のデータが見つかりませんでした。\n"
                    "Azure AI Searchインデックスにデータが投入されているか確認してください。"
                ) from json_error

        # 422 Unprocessable Entity (バリデーションエラー)の場合
        if status_code == 422:
            try:
                error_detail = e.response.json()
                error_messages = []

                if "errors" in error_detail and isinstance(error_detail["errors"], list):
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

                # 20件制限エラーの場合
                if (
                    "max_length" in detailed_message.lower()
                    or "20 items" in detailed_message.lower()
                    or "at most 20" in detailed_message.lower()
                ):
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
                if isinstance(json_error, Exception) and str(json_error).startswith(
                    "特許番号が20件を超えています"
                ):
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


async def execute_keyword_clearance_analysis(
    task_id: str,
    invention_claims: str,
    keywords: list[dict],
    target_patent_numbers: list[str],
) -> Dict[str, Any]:
    """
    キーワード特許クリアランス分析を実行する

    Args:
        task_id: タスクID
        invention_claims: 発明製品の説明テキスト
        keywords: キーワード情報のリスト
        target_patent_numbers: クリアランス対象特許番号リスト

    Returns:
        分析結果
    """
    task = get_task(task_id)
    if not task:
        raise ValueError(f"Task not found: {task_id}")

    try:
        # MCP Serverを呼び出し
        result = await call_mcp_keyword_clearance(
            invention_claims, keywords, target_patent_numbers, temperature=0.1
        )

        # 結果を検証
        if not result:
            raise Exception("MCP Serverから空の結果が返されました")

        summary_table = result.get("summary_table", [])
        claim_evaluations = result.get("claim_evaluations", [])
        total_patents = result.get("total_patents", 0)
        match_count = result.get("match_count", 0)
        uncertain_count = result.get("uncertain_count", 0)
        mismatch_count = result.get("mismatch_count", 0)

        # タスクを更新
        update_task_result(
            task_id=task_id,
            summary_table=summary_table,
            claim_evaluations=claim_evaluations,
            total_patents=total_patents,
            match_count=match_count,
            uncertain_count=uncertain_count,
            mismatch_count=mismatch_count,
        )
        update_task_status(task_id, "COMPLETED")

        logger.info(
            f"Keyword clearance analysis completed: {task_id}, "
            f"total_patents={total_patents}, match_count={match_count}, "
            f"uncertain_count={uncertain_count}, mismatch_count={mismatch_count}"
        )

        return {
            "status": "completed",
            "task_id": task_id,
            "summary_table": summary_table,
            "claim_evaluations": claim_evaluations,
            "total_patents": total_patents,
            "match_count": match_count,
            "uncertain_count": uncertain_count,
            "mismatch_count": mismatch_count,
        }

    except Exception as e:
        error_message = str(e)
        logger.error(
            f"Error executing keyword clearance analysis: {task_id}, error={error_message}",
            exc_info=True,
        )

        update_task_status(task_id, "ERROR", error_message)

        return {
            "status": "error",
            "task_id": task_id,
            "error_message": error_message,
        }


async def process_keyword_clearance_batch(
    batch_index: int,
    batch_count: int,
    batch_patent_numbers: list[str],
    invention_claims: str,
    keywords: list[dict],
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
        keywords: キーワード情報のリスト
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
            batch_result = await call_mcp_keyword_clearance(
                invention_claims=invention_claims,
                keywords=keywords,
                target_patent_numbers=batch_patent_numbers,
                temperature=0.1,
            )

            logger.info(
                f"Batch {batch_index + 1} completed: "
                f"summary_table_items={len(batch_result.get('summary_table', []))}, "
                f"claim_evaluations={len(batch_result.get('claim_evaluations', []))}, "
                f"match={batch_result.get('match_count', 0)}, "
                f"uncertain={batch_result.get('uncertain_count', 0)}, "
                f"mismatch={batch_result.get('mismatch_count', 0)}"
            )

            # バッチ完了後、ロックを使ってカウンターを更新
            async with progress_lock:
                completed_batches_count["value"] += 1

            return {
                "batch_index": batch_index,
                "success": True,
                "summary_table": batch_result.get("summary_table", []),
                "claim_evaluations": batch_result.get("claim_evaluations", []),
                "total_patents": batch_result.get("total_patents", 0),
                "match_count": batch_result.get("match_count", 0),
                "uncertain_count": batch_result.get("uncertain_count", 0),
                "mismatch_count": batch_result.get("mismatch_count", 0),
            }

        except Exception as e:
            logger.error(f"Batch {batch_index + 1} failed: {str(e)}")

            # エラー時もカウンターを更新（失敗してもバッチは完了扱い）
            async with progress_lock:
                completed_batches_count["value"] += 1

            # エラー情報を返す
            return {
                "batch_index": batch_index,
                "success": False,
                "error": str(e),
                "summary_table": [],
                "claim_evaluations": [],
                "total_patents": 0,
                "match_count": 0,
                "uncertain_count": 0,
                "mismatch_count": 0,
            }


async def process_keyword_clearance_batch_stream(
    batch_index: int,
    batch_count: int,
    batch_patent_numbers: list[str],
    invention_claims: str,
    keywords: list[dict],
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
    バッチ処理を実行（SSE ストリーミング用）

    Args:
        batch_index: バッチインデックス（0始まり）
        batch_count: 総バッチ数
        batch_patent_numbers: 対象特許番号リスト
        invention_claims: 発明製品の説明テキスト
        keywords: キーワード情報のリスト
        thread_id: スレッドID
        task_id: タスクID
        total_patents: 総特許数
        batch_size: バッチサイズ
        semaphore: 並列実行数制御用セマフォ
        completed_batches_count: 完了バッチカウンター（辞書形式）
        progress_lock: 進捗更新用ロック
        temperature: AI生成温度

    Returns:
        バッチ処理結果（進捗情報を含む）
    """
    async with semaphore:  # 並列実行数を制御
        logger.info(
            f"Processing keyword clearance batch {batch_index + 1}/{batch_count} "
            f"({len(batch_patent_numbers)} patents)"
        )

        try:
            # MCP Server呼び出し（バッチ単位）
            batch_result = await call_mcp_keyword_clearance(
                invention_claims=invention_claims,
                keywords=keywords,
                target_patent_numbers=batch_patent_numbers,
                temperature=temperature,
            )

            logger.info(
                f"Keyword Clearance Batch {batch_index + 1} completed: "
                f"summary_table_items={len(batch_result.get('summary_table', []))}, "
                f"claim_evaluations={len(batch_result.get('claim_evaluations', []))}, "
                f"match={batch_result.get('match_count', 0)}, "
                f"uncertain={batch_result.get('uncertain_count', 0)}, "
                f"mismatch={batch_result.get('mismatch_count', 0)}"
            )

            # バッチ完了後、ロックを使ってカウンターと進捗率を更新
            async with progress_lock:
                completed_batches_count["value"] += 1
                current_completed = completed_batches_count["value"]
                progress_percentage = int((current_completed / batch_count) * 100)
                processed_patents = min(current_completed * batch_size, total_patents)

            return {
                "batch_index": batch_index,
                "success": True,
                "summary_table": batch_result.get("summary_table", []),
                "claim_evaluations": batch_result.get("claim_evaluations", []),
                "total_patents": batch_result.get("total_patents", 0),
                "match_count": batch_result.get("match_count", 0),
                "uncertain_count": batch_result.get("uncertain_count", 0),
                "mismatch_count": batch_result.get("mismatch_count", 0),
                # 進捗情報
                "progress_percentage": progress_percentage,
                "processed_patents": processed_patents,
            }

        except Exception as e:
            logger.error(f"Keyword Clearance Batch {batch_index + 1} failed: {str(e)}")

            # エラー時もカウンターを更新（失敗してもバッチは完了扱い）
            async with progress_lock:
                completed_batches_count["value"] += 1
                current_completed = completed_batches_count["value"]
                progress_percentage = int((current_completed / batch_count) * 100)
                processed_patents = min(current_completed * batch_size, total_patents)

            return {
                "batch_index": batch_index,
                "success": False,
                "error": str(e),
                "summary_table": [],
                "claim_evaluations": [],
                "total_patents": 0,
                "match_count": 0,
                "uncertain_count": 0,
                "mismatch_count": 0,
                # 進捗情報
                "progress_percentage": progress_percentage,
                "processed_patents": processed_patents,
            }


async def execute_keyword_clearance_stream(
    task_id: str,
    thread_id: str,
    user_id: str,
    invention_claims: str,
    keywords: list[dict],
    target_patent_numbers: list[str],
    use_target_patents: bool = True,
    temperature: float = 0.1,
):
    """
    キーワード特許クリアランス分析を実行（SSE ストリーミング版）
    バッチ処理の進行状況をリアルタイムで SSE イベントとして yield します。

    Args:
        task_id: タスクID
        thread_id: スレッドID
        user_id: ユーザーID
        invention_claims: 発明製品の説明テキスト
        keywords: キーワード情報のリスト
        target_patent_numbers: 対象特許番号リスト
        use_target_patents: CSV指定ON/OFF（True: CSV使用、False: ベクトル検索）
        temperature: AI生成温度

    Yields:
        SSE イベント（辞書形式）
    """
    try:
        # タスク作成
        create_task(task_id, thread_id, user_id, invention_claims, keywords, target_patent_numbers)

        # 接続確立イベント
        yield {
            "type": "connected",
            "message": "キーワード特許クリアランス分析を開始します",
            "task_id": task_id,
            "thread_id": thread_id,
        }

        # use_target_patentsがFalseの場合（ベクトル検索モード）、MCP Serverでベクトル検索と分析を一括実行
        if not use_target_patents:
            logger.info("ベクトル検索モード: MCP Serverでベクトル検索と分析を一括実行します")

            # ベクトル検索開始イベント
            yield {
                "type": "vector_search_start",
                "message": "類似特許のベクトル検索を開始します",
                "task_id": task_id,
                "thread_id": thread_id,
            }

            try:
                # target_patent_numbers=Noneで呼び出すと、MCP Server側でベクトル検索→分析を実行
                result = await call_mcp_keyword_clearance(
                    invention_claims=invention_claims,
                    keywords=keywords,
                    target_patent_numbers=None,  # Noneを渡すとベクトル検索モードになる
                    temperature=temperature,
                )

                # 結果を取得
                summary_table = result.get("summary_table", [])
                claim_evaluations = result.get("claim_evaluations", [])
                total_patents = result.get("total_patents", 0)
                match_count = result.get("match_count", 0)
                uncertain_count = result.get("uncertain_count", 0)
                mismatch_count = result.get("mismatch_count", 0)

                logger.info(
                    f"ベクトル検索と分析完了: total_patents={total_patents}, "
                    f"match_count={match_count}, uncertain_count={uncertain_count}, mismatch_count={mismatch_count}"
                )

                # タスク結果を更新
                update_task_result(
                    task_id=task_id,
                    summary_table=summary_table,
                    claim_evaluations=claim_evaluations,
                    total_patents=total_patents,
                    match_count=match_count,
                    uncertain_count=uncertain_count,
                    mismatch_count=mismatch_count,
                )

                # タスクステータスを更新
                update_task_status(task_id, "COMPLETED")

                # 完了イベント
                yield {
                    "type": "complete",
                    "message": f"分析が完了しました（対象: {total_patents}件）",
                    "task_id": task_id,
                    "thread_id": thread_id,
                    "result": {
                        "summary_table": summary_table,
                        "claim_evaluations": claim_evaluations,
                        "total_patents": total_patents,
                        "match_count": match_count,
                        "uncertain_count": uncertain_count,
                        "mismatch_count": mismatch_count,
                    },
                }

                logger.info(f"Keyword clearance stream completed (vector search mode): {task_id}")
                return

            except Exception as e:
                error_message = f"ベクトル検索と分析に失敗しました: {str(e)}"
                logger.error(error_message, exc_info=True)
                update_task_status(task_id, "ERROR", error_message)

                yield {
                    "type": "error",
                    "message": error_message,
                    "task_id": task_id,
                    "thread_id": thread_id,
                }
                return

        # CSV指定モード: バッチ処理を実行
        total_patents = len(target_patent_numbers)
        if not target_patent_numbers:
            raise Exception("No patent numbers provided")

        logger.info(
            f"Keyword Clearance Stream: Total patents to analyze: {total_patents}, keywords: {len(keywords)}"
        )

        # バッチ処理の準備
        batch_size = BATCH_SIZE
        batch_count = (total_patents + batch_size - 1) // batch_size

        # バッチ処理開始イベント
        batch_start_event = {
            "type": "batch_start",
            "message": f"分析を開始します（対象: {total_patents}件、バッチ: {batch_count}回）",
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

        # バッチ処理の並列実行（セマフォで同時実行数を制御）
        semaphore = asyncio.Semaphore(MAX_CONCURRENT_BATCHES)
        completed_batches_count = {"value": 0}
        progress_lock = asyncio.Lock()

        # 結果の集約用
        all_summary_table = []
        all_claim_evaluations = []
        total_match_count = 0
        total_uncertain_count = 0
        total_mismatch_count = 0
        failed_batches = []

        # バッチタスクリストを作成
        batch_tasks = []
        for batch_index in range(batch_count):
            start_idx = batch_index * batch_size
            end_idx = min((batch_index + 1) * batch_size, total_patents)
            batch_patent_numbers = target_patent_numbers[start_idx:end_idx]

            # バッチタスクを作成
            task_coro = process_keyword_clearance_batch_stream(
                batch_index=batch_index,
                batch_count=batch_count,
                batch_patent_numbers=batch_patent_numbers,
                invention_claims=invention_claims,
                keywords=keywords,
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
            f"Keyword Clearance Stream: Starting parallel execution of {batch_count} batches "
            f"(max concurrent: {MAX_CONCURRENT_BATCHES})"
        )

        # 全バッチを並列実行
        batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)

        # 結果をマージ
        for result in batch_results:
            # 例外が発生した場合
            if isinstance(result, Exception):
                logger.error(f"Keyword Clearance Batch execution failed with exception: {result}")
                failed_batches.append(str(result))
                continue

            # 成功した場合のみ結果をマージ
            if result.get("success"):
                all_summary_table.extend(result.get("summary_table", []))
                all_claim_evaluations.extend(result.get("claim_evaluations", []))
                total_match_count += result.get("match_count", 0)
                total_uncertain_count += result.get("uncertain_count", 0)
                total_mismatch_count += result.get("mismatch_count", 0)
            else:
                failed_batches.append(
                    f"Batch {result.get('batch_index', '?') + 1}: {result.get('error', 'Unknown error')}"
                )

            # バッチ進捗イベント
            batch_progress_event = {
                "type": "batch_progress",
                "message": f"バッチ {result.get('batch_index', 0) + 1}/{batch_count} 完了",
                "task_id": task_id,
                "thread_id": thread_id,
                "batch_index": result.get("batch_index", 0),
                "completed_count": completed_batches_count["value"],
                "total_count": batch_count,
                "progress_percentage": result.get("progress_percentage", 0),
                "processed_patents": result.get("processed_patents", 0),
            }
            yield batch_progress_event

        # 失敗したバッチがある場合は警告ログ
        if failed_batches:
            logger.warning(
                f"Keyword clearance stream completed with {len(failed_batches)} failed batch(es): "
                f"{', '.join(failed_batches)}"
            )

        # 最終結果をまとめる
        total_analyzed = len(all_summary_table)

        # タスクステータス更新
        update_task_result(
            task_id=task_id,
            summary_table=all_summary_table,
            claim_evaluations=all_claim_evaluations,
            total_patents=total_analyzed,
            match_count=total_match_count,
            uncertain_count=total_uncertain_count,
            mismatch_count=total_mismatch_count,
        )
        update_task_status(task_id, "COMPLETED")

        # 完了イベント
        complete_event = {
            "type": "complete",
            "message": f"分析が完了しました（分析: {total_analyzed}件）",
            "task_id": task_id,
            "thread_id": thread_id,
            "result": {
                "status": "completed",
                "summary_table": all_summary_table,
                "claim_evaluations": all_claim_evaluations,
                "total_patents": total_analyzed,
                "match_count": total_match_count,
                "uncertain_count": total_uncertain_count,
                "mismatch_count": total_mismatch_count,
            },
        }
        yield complete_event

        logger.info(
            f"Keyword clearance stream completed: {task_id}, "
            f"total_analyzed={total_analyzed}, match_count={total_match_count}, "
            f"uncertain_count={total_uncertain_count}, mismatch_count={total_mismatch_count}"
        )

    except Exception as e:
        error_message = str(e)
        logger.error(
            f"Error executing keyword clearance stream: {task_id}, error={error_message}",
            exc_info=True,
        )

        update_task_status(task_id, "ERROR", error_message)

        # エラーイベント
        yield {
            "type": "error",
            "message": f"分析中にエラーが発生しました: {error_message}",
            "task_id": task_id,
            "thread_id": thread_id,
            "error": error_message,
        }


async def execute_keyword_clearance_batch_analysis(
    task_id: str,
    invention_claims: str,
    keywords: list[dict],
    target_patent_numbers: list[str],
    use_target_patents: bool = True,
) -> Dict[str, Any]:
    """
    キーワード特許クリアランス分析を実行する（Ver.2: 並列バッチ処理対応）

    Args:
        task_id: タスクID
        invention_claims: 発明製品の説明テキスト
        keywords: キーワード情報のリスト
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

        # use_target_patentsがFalseの場合（ベクトル検索モード）、MCP Serverでベクトル検索と分析を一括実行
        if not use_target_patents:
            logger.info("ベクトル検索モード: MCP Serverでベクトル検索と分析を一括実行します")
            # target_patent_numbers=Noneで呼び出すと、MCP Server側でベクトル検索→分析を実行
            result = await call_mcp_keyword_clearance(
                invention_claims=invention_claims,
                keywords=keywords,
                target_patent_numbers=None,  # Noneを渡すとベクトル検索モードになる
                temperature=0.1,
            )

            # 結果を取得
            summary_table = result.get("summary_table", [])
            claim_evaluations = result.get("claim_evaluations", [])
            total_patents = result.get("total_patents", 0)
            match_count = result.get("match_count", 0)
            uncertain_count = result.get("uncertain_count", 0)
            mismatch_count = result.get("mismatch_count", 0)

            logger.info(
                f"ベクトル検索と分析完了: total_patents={total_patents}, "
                f"match_count={match_count}, uncertain_count={uncertain_count}, mismatch_count={mismatch_count}"
            )

            # タスク結果を更新
            update_task_result(
                task_id=task_id,
                summary_table=summary_table,
                claim_evaluations=claim_evaluations,
                total_patents=total_patents,
                match_count=match_count,
                uncertain_count=uncertain_count,
                mismatch_count=mismatch_count,
            )

            # タスクステータスを更新
            update_task_status(task_id, "COMPLETED")

            logger.info(
                f"Keyword clearance batch analysis completed: {task_id}, "
                f"total_analyzed={total_patents}, match_count={match_count}, "
                f"uncertain_count={uncertain_count}, mismatch_count={mismatch_count}"
            )

            return {
                "status": "completed",
                "task_id": task_id,
                "summary_table": summary_table,
                "claim_evaluations": claim_evaluations,
                "total_patents": total_patents,
                "match_count": match_count,
                "uncertain_count": uncertain_count,
                "mismatch_count": mismatch_count,
            }

        # CSV指定モード: バッチ処理を実行
        actual_target_patent_numbers = target_patent_numbers

        total_patents = len(actual_target_patent_numbers)

        if not actual_target_patent_numbers:
            raise Exception("No patent numbers provided")

        logger.info(f"Total patents to analyze: {total_patents}")

        # バッチ処理の準備
        batch_size = BATCH_SIZE
        batch_count = (total_patents + batch_size - 1) // batch_size

        logger.info(
            f"Starting batch processing: {batch_count} batches "
            f"(max concurrent: {MAX_CONCURRENT_BATCHES})"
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
            task_coro = process_keyword_clearance_batch(
                batch_index=batch_index,
                batch_count=batch_count,
                batch_patent_numbers=batch_patent_numbers,
                invention_claims=invention_claims,
                keywords=keywords,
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
        all_summary_table = []
        all_claim_evaluations = []
        total_match_count = 0
        total_uncertain_count = 0
        total_mismatch_count = 0
        failed_batches = []

        for result in batch_results:
            # 例外が発生した場合
            if isinstance(result, Exception):
                logger.error(f"Batch execution failed with exception: {result}")
                failed_batches.append(str(result))
                continue

            # 成功した場合のみ結果をマージ
            if result.get("success"):
                all_summary_table.extend(result.get("summary_table", []))
                all_claim_evaluations.extend(result.get("claim_evaluations", []))
                total_match_count += result.get("match_count", 0)
                total_uncertain_count += result.get("uncertain_count", 0)
                total_mismatch_count += result.get("mismatch_count", 0)
            else:
                failed_batches.append(
                    f"Batch {result.get('batch_index', '?') + 1}: {result.get('error', 'Unknown error')}"
                )

        # 失敗したバッチがある場合は警告ログ
        if failed_batches:
            logger.warning(
                f"Keyword clearance analysis completed with {len(failed_batches)} failed batch(es): "
                f"{', '.join(failed_batches)}"
            )

        # 最終結果をまとめる
        total_analyzed = len(all_summary_table)

        # タスク更新（完了）
        update_task_result(
            task_id=task_id,
            summary_table=all_summary_table,
            claim_evaluations=all_claim_evaluations,
            total_patents=total_analyzed,
            match_count=total_match_count,
            uncertain_count=total_uncertain_count,
            mismatch_count=total_mismatch_count,
        )
        update_task_status(task_id, "COMPLETED")

        logger.info(
            f"Keyword clearance batch analysis completed: {task_id}, "
            f"total_analyzed={total_analyzed}, match_count={total_match_count}, "
            f"uncertain_count={total_uncertain_count}, mismatch_count={total_mismatch_count}"
        )

        return {
            "status": "completed",
            "task_id": task_id,
            "summary_table": all_summary_table,
            "claim_evaluations": all_claim_evaluations,
            "total_patents": total_analyzed,
            "match_count": total_match_count,
            "uncertain_count": total_uncertain_count,
            "mismatch_count": total_mismatch_count,
        }

    except Exception as e:
        error_message = str(e)
        logger.error(
            f"Error executing keyword clearance batch analysis: {task_id}, error={error_message}",
            exc_info=True,
        )

        update_task_status(task_id, "ERROR", error_message)

        return {
            "status": "error",
            "task_id": task_id,
            "error_message": error_message,
        }
