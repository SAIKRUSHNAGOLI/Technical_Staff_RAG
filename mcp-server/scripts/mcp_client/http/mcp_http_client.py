#!/usr/bin/env python3
import asyncio
import json

import httpx
from rich.console import Console

console = Console()

__all__ = [
    "MCPHTTPClient",
]


class MCPHTTPClient:
    """
    MCP HTTP クライアント
    """

    def __init__(
        self,
        base_url: str = "http://localhost:8020",
        verbose: bool = False,
    ) -> None:
        """
        コンストラクタ

        Args:
            base_url: MCPサーバーのURL
            verbose: 詳細出力モード
        """
        self._base_url = base_url
        self._session_id: str | None = None
        self._message_id_counter = 0
        self._verbose = verbose

    async def send_jsonrpc_message(
        self,
        method: str,
        params: dict = None,
        timeout_minutes: float = 5.0,
    ) -> None:
        """
        JSONRPCメッセージを送信する

        Args:
            method: メソッド名
            params: パラメータ
            timeout_minutes: タイムアウト時間（分）

        Returns:
            None
        """

        self._message_id_counter += 1
        message = {"jsonrpc": "2.0", "id": self._message_id_counter, "method": method}
        if params:
            message["params"] = params

        headers = {
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
        }
        # セッションIDがある場合はヘッダーに追加
        if self._session_id:
            headers["mcp-session-id"] = self._session_id

        # タイムアウトを秒に変換して設定
        timeout_seconds = timeout_minutes * 60
        # すべてのタイムアウトを明示的に設定（connect, read, write, pool）
        timeout_config = httpx.Timeout(
            timeout=timeout_seconds,
            connect=60.0,  # 接続タイムアウトは60秒
        )
        async with httpx.AsyncClient(timeout=timeout_config) as client:
            response = await client.post(
                f"{self._base_url}/mcp-http",
                json=message,
                headers=headers,
            )

            if self._verbose:
                console.print(f"レスポンス: {response.status_code}", style="cyan")

            # セッションIDを取得
            if "mcp-session-id" in response.headers:
                self._session_id = response.headers["mcp-session-id"]
                if self._verbose:
                    console.print(
                        f"新しいセッションID: {self._session_id}", style="bold green"
                    )

            if response.status_code == 200:
                result = response.json()
                if self._verbose:
                    console.print("結果:", style="green")
                    console.print_json(json.dumps(result, ensure_ascii=False))
                return result
            else:
                console.print(f"[ERROR] エラー: {response.text}", style="red")
                return None

    async def send_notification(
        self,
        method: str,
        params: dict,
        timeout_seconds: float = 30.0,
    ) -> None:
        """
        JSONRPC通知メッセージを送信する（レスポンスなし）

        Args:
            method: 通知メソッド名
            params: パラメータ
            timeout_seconds: タイムアウト時間（秒）
        """

        message = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params,
        }

        if self._verbose:
            console.print(f"通知送信: {method}", style="yellow")

        headers = {
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
        }

        if self._session_id:
            headers["mcp-session-id"] = self._session_id

        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            response = await client.post(
                f"{self._base_url}/mcp-http",
                json=message,
                headers=headers,
            )
            if self._verbose:
                console.print(f"通知レスポンス: {response.status_code}", style="dim")

    async def test_mcp_flow(self, test_tools: bool = True) -> None:
        """
        MCP通信フローをテストする

        Args:
            test_tools: ツール一覧の取得をテストするか

        Returns:
            None
        """

        console.print("🚀 MCP HTTP テスト開始", style="bold blue")

        try:
            # 初期化メッセージ
            console.print("\n📋 初期化メッセージを送信...", style="bold")
            result = await self.send_jsonrpc_message(
                "initialize",
                {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "test-http-client", "version": "1.0.0"},
                },
            )
            if not result:
                console.print("❌ 初期化に失敗", style="red")
                return

            # initialized通知を送信（MCPプロトコル必須）
            console.print("\n📋 initialized通知を送信...", style="bold")
            await self.send_notification("notifications/initialized", {})

            await asyncio.sleep(1)

            if test_tools:
                # ツール一覧取得
                console.print("\n📋 ツール一覧を取得...", style="bold")
                await self.send_jsonrpc_message("tools/list", {})

                await asyncio.sleep(1)

                # テキスト検索ツール
                console.print("\n📋 テキスト検索ツールテスト...", style="bold")
                await self.send_jsonrpc_message(
                    "tools/call",
                    {
                        "name": "text_search",
                        "arguments": {
                            "text": "Hello world! This is a test text for searching.",
                            "pattern": "test",
                            "case_sensitive": False,
                        },
                    },
                )
        except Exception as e:
            console.print(f"[ERROR] エラー: {e}", style="red")

        console.print("テスト完了", style="bold green")
