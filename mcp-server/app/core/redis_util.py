"""
Redisユーティリティ関数

ビジネスロジックで使用するRedis関連のヘルパー関数を提供します。
- キャッシュ操作
- レート制限
"""

from redis.asyncio import Redis

from app.core.redis_connection import redis_connection

__all__ = [
    "get_redis",
    "cache_set",
    "cache_get",
    "cache_delete",
    "rate_limit_check",
]


async def get_redis() -> Redis | None:
    """
    Redis接続を取得する

    DI（依存性注入）で使用するためのヘルパー関数です。

    Returns:
        接続インスタンス
    """
    return redis_connection.client


async def cache_set(key: str, value: str, expire: int = 300) -> bool:
    """
    キャッシュに値を設定する

    Args:
        key: キー
        value: 値
        expire: 有効期限（秒）

    Returns:
        True: 保存成功, False: 保存失敗
    """

    redis_conn = await get_redis()
    if not redis_conn:
        return False

    try:
        await redis_conn.setex(key, expire, value)
        return True
    except Exception:
        return False


async def cache_get(key: str) -> str | None:
    """
    キャッシュから値を取得する

    Args:
        key: キャッシュキー

    Returns:
        キャッシュ値
    """

    redis_conn = await get_redis()
    if not redis_conn:
        return None

    try:
        return await redis_conn.get(key)
    except Exception:
        return None


async def cache_delete(key: str) -> bool:
    """
    キャッシュから値を削除する

    Args:
        key: キャッシュキー

    Returns:
        True: 削除成功, False: 削除失敗
    """

    redis_conn = await get_redis()
    if not redis_conn:
        return False

    try:
        result = await redis_conn.delete(key)
        return result > 0
    except Exception:
        return False


async def rate_limit_check(
    user_id: str,
    limit: int = 100,
    window: int = 3600,
) -> bool:
    """
    レート制限チェックを行う

    Args:
        user_id: ユーザーID
        limit: 制限回数
        window: 時間窓（秒）

    Returns:
        True: 制限内, False: 制限超過
    """

    redis_conn = await get_redis()
    if not redis_conn:
        return True  # Redisが無効な場合は制限なし

    try:
        key = f"rate_limit:{user_id}"
        current = await redis_conn.incr(key)
        if current == 1:
            await redis_conn.expire(key, window)
        return current <= limit
    except Exception:
        return True  # エラー時は制限なし
