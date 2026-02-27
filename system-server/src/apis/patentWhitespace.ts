import { Hono } from "hono";
import { authMiddleware } from "../middlewares/auth.js";
import {
  getPatentWhitespaceTasksByThreadId,
  getPatentWhitespaceTaskByTaskId,
  getPatentWhitespaceDetailsByTaskId,
  getPatentWhitespaceDetailById,
  getPatentWhitespaceDetailByComparisonId,
  receiveProgress,
  startSSEConnection,
  getProgressHistory,
  clearProgress,
} from "../services/patentWhitespace.js";

const patentWhitespaceRouter = new Hono<{
  Variables: {
    userId: string;
  };
}>();

/**
 * POST /patent-whitespace/:threadId/progress
 * AI Agent Serverから進捗を受信
 */
patentWhitespaceRouter.post("/:threadId/progress", async (c) => {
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
 * GET /patent-whitespace/:threadId/progress/stream
 * SSEストリームで進捗をリアルタイム取得
 */
patentWhitespaceRouter.get("/:threadId/progress/stream", async (c) => {
  try {
    const threadId = c.req.param("threadId");

    // SSE接続を開始
    const sseResponse = startSSEConnection(threadId);

    return sseResponse;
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
 * GET /patent-whitespace/:threadId/progress/history
 * 進捗履歴を取得
 */
patentWhitespaceRouter.get("/:threadId/progress/history", async (c) => {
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
 * DELETE /patent-whitespace/:threadId/progress
 * 進捗をクリア
 */
patentWhitespaceRouter.delete("/:threadId/progress", async (c) => {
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

/** スレッドの特許ホワイトスペースタスク一覧取得API */
patentWhitespaceRouter.get("/:threadId/tasks", authMiddleware, async (c) => {
  try {
    const _userId = c.get("userId") as string;
    const { threadId } = c.req.param();

    const tasks = await getPatentWhitespaceTasksByThreadId(threadId);

    return c.json({
      status: "success",
      tasks,
    });
  } catch (error) {
    console.error("特許ホワイトスペースタスク取得エラー:", error);
    return c.json(
      {
        error: "特許ホワイトスペースタスクの取得に失敗しました",
        detail:
          error instanceof Error ? error.message : "Unknown error occurred",
      },
      500
    );
  }
});

/** 特許ホワイトスペースタスク取得API（タスクID指定） */
patentWhitespaceRouter.get("/task/:taskId", authMiddleware, async (c) => {
  try {
    const _userId = c.get("userId") as string;
    const { taskId } = c.req.param();

    const task = await getPatentWhitespaceTaskByTaskId(taskId);

    if (!task) {
      return c.json(
        { error: "特許ホワイトスペースタスクが見つかりません" },
        404
      );
    }

    return c.json({
      status: "success",
      task,
    });
  } catch (error) {
    console.error("特許ホワイトスペースタスク取得エラー:", error);
    return c.json(
      {
        error: "特許ホワイトスペースタスクの取得に失敗しました",
        detail:
          error instanceof Error ? error.message : "Unknown error occurred",
      },
      500
    );
  }
});

/** 特許ホワイトスペースタスクの詳細情報一覧取得API（タスクID指定） */
patentWhitespaceRouter.get("/:taskId/details", authMiddleware, async (c) => {
  try {
    const _userId = c.get("userId") as string;
    const { taskId } = c.req.param();

    const details = await getPatentWhitespaceDetailsByTaskId(taskId);

    return c.json({
      status: "success",
      details,
    });
  } catch (error) {
    console.error("特許ホワイトスペース詳細情報取得エラー:", error);
    return c.json(
      {
        error: "特許ホワイトスペース詳細情報の取得に失敗しました",
        detail:
          error instanceof Error ? error.message : "Unknown error occurred",
      },
      500
    );
  }
});

/** 特許ホワイトスペースタスクの詳細情報取得API（詳細ID指定） */
patentWhitespaceRouter.get("/details/:detailId", authMiddleware, async (c) => {
  try {
    const _userId = c.get("userId") as string;
    const { detailId } = c.req.param();

    const detail = await getPatentWhitespaceDetailById(detailId);

    if (!detail) {
      return c.json({ error: "詳細情報が見つかりません" }, 404);
    }

    return c.json({
      status: "success",
      detail,
    });
  } catch (error) {
    console.error("特許ホワイトスペース詳細情報取得エラー:", error);
    return c.json(
      {
        error: "特許ホワイトスペース詳細情報の取得に失敗しました",
        detail:
          error instanceof Error ? error.message : "Unknown error occurred",
      },
      500
    );
  }
});

/** 特許ホワイトスペースタスクの詳細情報取得API（comparisonId指定） */
patentWhitespaceRouter.get(
  "/details/comparison/:comparisonId",
  authMiddleware,
  async (c) => {
    try {
      const _userId = c.get("userId") as string;
      const { comparisonId } = c.req.param();

      const detail = await getPatentWhitespaceDetailByComparisonId(
        comparisonId
      );

      if (!detail) {
        return c.json({ error: "詳細情報が見つかりません" }, 404);
      }

      return c.json({
        status: "success",
        detail,
      });
    } catch (error) {
      console.error("特許ホワイトスペース詳細情報取得エラー:", error);
      return c.json(
        {
          error: "特許ホワイトスペース詳細情報の取得に失敗しました",
          detail:
            error instanceof Error ? error.message : "Unknown error occurred",
        },
        500
      );
    }
  }
);

export { patentWhitespaceRouter };
