import { Hono } from "hono";
import { authMiddleware } from "../middlewares/auth.js";
import {
  getPatentWhitespaceV2TasksByThreadId,
  getPatentWhitespaceV2TaskByTaskId,
  receiveProgress,
  startSSEConnection,
  getProgressHistory,
  clearProgress,
} from "../services/patentWhitespaceV2.js";

const patentWhitespaceV2Router = new Hono<{
  Variables: {
    userId: string;
  };
}>();

/**
 * POST /patent-whitespace-v2/:threadId/progress
 * AI Agent Serverから進捗を受信
 */
patentWhitespaceV2Router.post("/:threadId/progress", async (c) => {
  try {
    const threadId = c.req.param("threadId");
    const progress = await c.req.json();

    await receiveProgress(threadId, progress);

    return c.json({ status: "ok" });
  } catch (error) {
    console.error("進捗受信エラー:", error);
    return c.json(
      {
        error: "進捗受信に失敗しました",
        detail: error instanceof Error ? error.message : "Unknown error",
      },
      500
    );
  }
});

/**
 * GET /patent-whitespace-v2/:threadId/progress/stream
 * SSEストリームで進捗をリアルタイム取得
 */
patentWhitespaceV2Router.get("/:threadId/progress/stream", async (c) => {
  try {
    const threadId = c.req.param("threadId");

    // SSE接続を開始
    const stream = startSSEConnection(threadId);

    // Responseオブジェクトとして返す
    return new Response(stream, {
      headers: {
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-cache",
        Connection: "keep-alive",
      },
    }) as Response;
  } catch (error) {
    console.error("SSE接続エラー:", error);
    return c.json(
      {
        error: "SSE接続に失敗しました",
        detail: error instanceof Error ? error.message : "Unknown error",
      },
      500
    );
  }
});

/**
 * GET /patent-whitespace-v2/:threadId/progress/history
 * 進捗履歴を取得
 */
patentWhitespaceV2Router.get("/:threadId/progress/history", async (c) => {
  try {
    const threadId = c.req.param("threadId");

    const history = await getProgressHistory(threadId);

    return c.json({
      threadId,
      history,
    });
  } catch (error) {
    console.error("進捗履歴取得エラー:", error);
    return c.json(
      {
        error: "進捗履歴取得に失敗しました",
        detail: error instanceof Error ? error.message : "Unknown error",
      },
      500
    );
  }
});

/**
 * DELETE /patent-whitespace-v2/:threadId/progress
 * 進捗をクリア
 */
patentWhitespaceV2Router.delete("/:threadId/progress", async (c) => {
  try {
    const threadId = c.req.param("threadId");

    clearProgress(threadId);

    return c.json({
      status: "ok",
      message: "進捗をクリアしました",
    });
  } catch (error) {
    console.error("進捗クリアエラー:", error);
    return c.json(
      {
        error: "進捗クリアに失敗しました",
        detail: error instanceof Error ? error.message : "Unknown error",
      },
      500
    );
  }
});

/** スレッドの特許ホワイトスペース Ver.2 タスク一覧取得API */
patentWhitespaceV2Router.get("/:threadId/tasks", authMiddleware, async (c) => {
  try {
    const _userId = c.get("userId") as string;
    const { threadId } = c.req.param();

    const tasks = await getPatentWhitespaceV2TasksByThreadId(threadId);

    return c.json({
      status: "success",
      tasks,
    });
  } catch (error) {
    console.error("特許ホワイトスペース Ver.2 タスク取得エラー:", error);
    return c.json(
      {
        error: "特許ホワイトスペース Ver.2 タスクの取得に失敗しました",
        detail:
          error instanceof Error ? error.message : "Unknown error occurred",
      },
      500
    );
  }
});

/** 特許ホワイトスペース Ver.2 タスク取得API（タスクID指定） */
patentWhitespaceV2Router.get("/task/:taskId", authMiddleware, async (c) => {
  try {
    const _userId = c.get("userId") as string;
    const { taskId } = c.req.param();

    const task = await getPatentWhitespaceV2TaskByTaskId(taskId);

    if (!task) {
      return c.json(
        {
          error: "タスクが見つかりません",
          detail: `Task ID: ${taskId}`,
        },
        404
      );
    }

    return c.json({
      status: "success",
      task,
    });
  } catch (error) {
    console.error("特許ホワイトスペース Ver.2 タスク取得エラー:", error);
    return c.json(
      {
        error: "特許ホワイトスペース Ver.2 タスクの取得に失敗しました",
        detail:
          error instanceof Error ? error.message : "Unknown error occurred",
      },
      500
    );
  }
});

export { patentWhitespaceV2Router };
