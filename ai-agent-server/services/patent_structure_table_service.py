"""
Patent Structure Table Service

特許の構成表作成のビジネスロジックを提供するサービス層（関数型）
"""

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

# タスク状態管理（メモリストア）
_task_store: Dict[str, Dict[str, Any]] = {}


def create_task(
    task_id: str, thread_id: str, user_id: str, filename: str, file_size_bytes: int
) -> Dict[str, Any]:
    """
    特許構成表作成タスクを作成

    Args:
        task_id: タスクID
        thread_id: スレッドID
        user_id: ユーザーID
        filename: ファイル名
        file_size_bytes: ファイルサイズ（バイト）

    Returns:
        作成されたタスク情報
    """
    task = {
        "task_id": task_id,
        "thread_id": thread_id,
        "user_id": user_id,
        "filename": filename,
        "file_size_bytes": file_size_bytes,
        "status": "PROCESSING",
        "patent_number": None,
        "title": None,
        "claims": None,
        "summary": None,
        "error_message": None,
        "error_details": None,
        "processing_time_ms": None,
        "start_time": time.time(),
    }

    _task_store[task_id] = task
    logger.info(f"Task created: {task_id}")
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
    task_id: str, patent_number: str, title: str, claims: list, summary: str
) -> None:
    """
    タスクの結果を更新

    Args:
        task_id: タスクID
        patent_number: 特許番号
        title: 発明の名称
        claims: 請求項データ
        summary: 全体の概要
    """
    if task_id in _task_store:
        _task_store[task_id]["patent_number"] = patent_number
        _task_store[task_id]["title"] = title
        _task_store[task_id]["claims"] = claims
        _task_store[task_id]["summary"] = summary
        logger.info(f"Task result updated: {task_id}")


async def call_mcp_patent_claim_extract(
    pdf_content: str, filename: str, temperature: float = 0.1
) -> Dict[str, Any]:
    """
    MCP Serverのpatent_claim_extract REST APIを呼び出す

    Args:
        pdf_content: Base64エンコードされたPDFデータ
        filename: ファイル名
        temperature: 温度パラメータ（0.0-2.0）

    Returns:
        構造化された特許請求項データ

    Raises:
        httpx.HTTPError: MCP Server呼び出しエラー
        Exception: その他のエラー
    """
    logger.info(f"Calling MCP Server REST API: filename={filename}")

    # REST API リクエスト形式
    payload = {
        "pdf_content": pdf_content,
        "filename": filename,
        "temperature": temperature,
    }

    try:
        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                f"{MCP_SERVER_URL}/api/v1/mcp/patent/claim-extract",
                json=payload,
                headers={"Content-Type": "application/json"},
            )

            response.raise_for_status()

            result = response.json()

            logger.info(f"MCP Server response received: {len(str(result))} bytes")

            # REST API は直接結果を返す
            return result

    except httpx.TimeoutException as e:
        logger.error(f"MCP Server timeout: {str(e)}")
        raise Exception(
            "処理がタイムアウトしました。PDFファイルが大きすぎる可能性があります。"
        ) from e
    except httpx.HTTPError as e:
        logger.error(f"MCP Server HTTP error: {str(e)}")
        raise Exception(
            "MCP Serverへの接続に失敗しました。時間をおいて再度お試しください。"
        ) from e
    except Exception as e:
        logger.error(f"MCP Server call error: {str(e)}", exc_info=True)
        raise


async def extract_patent_structure(
    task_id: str, pdf_content: str, filename: str
) -> Dict[str, Any]:
    """
    特許構成表を抽出する

    Args:
        task_id: タスクID
        pdf_content: Base64エンコードされたPDFデータ
        filename: ファイル名

    Returns:
        抽出結果
    """
    task = get_task(task_id)
    if not task:
        raise ValueError(f"Task not found: {task_id}")

    try:
        # MCP Serverを呼び出し
        result = await call_mcp_patent_claim_extract(pdf_content, filename)

        # 結果を検証
        if not result:
            raise Exception("MCP Serverから空の結果が返されました")

        patent_number = result.get("patent_number", "")
        title = result.get("title", "")
        claims = result.get("claims", [])
        summary = result.get("summary", "")

        # タスクを更新
        update_task_result(task_id, patent_number, title, claims, summary)
        update_task_status(task_id, "COMPLETED")

        logger.info(
            f"Patent structure extraction completed: {task_id}, "
            f"patent_number={patent_number}, claims_count={len(claims)}"
        )

        return {
            "status": "completed",
            "task_id": task_id,
            "patent_number": patent_number,
            "title": title,
            "claims": claims,
            "summary": summary,
        }

    except Exception as e:
        error_message = str(e)
        logger.error(
            f"Error extracting patent structure: {task_id}, error={error_message}",
            exc_info=True,
        )

        update_task_status(task_id, "ERROR", error_message)

        return {
            "status": "error",
            "task_id": task_id,
            "error_message": error_message,
        }
