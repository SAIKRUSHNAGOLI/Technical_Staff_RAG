import { Hono } from "hono";
import { authMiddleware } from "../middlewares/auth.js";
import {
  getKeywordClearanceTasksByThreadId,
  getKeywordClearanceTaskByTaskId,
  getKeywordClearanceDetailsByTaskId,
  getKeywordClearanceDetailById,
  getKeywordClearanceDetailByComparisonId,
} from "../services/keywordClearance.js";
import {
  receiveProgress,
  startSSEConnection,
} from "../services/patentClearanceProgress.js";

const keywordClearanceRouter = new Hono<{
  Variables: {
    userId: string;
  };
}>();

/** スレッドのキーワード特許クリアランスタスク一覧取得API */
keywordClearanceRouter.get("/:threadId/tasks", authMiddleware, async (c) => {
  try {
    const _userId = c.get("userId") as string;
    const { threadId } = c.req.param();

    const tasks = await getKeywordClearanceTasksByThreadId(threadId);

    return c.json({
      status: "success",
      tasks,
    });
  } catch (error) {
    console.error("キーワード特許クリアランスタスク取得エラー:", error);
    return c.json(
      {
        error: "キーワード特許クリアランスタスクの取得に失敗しました",
        detail:
          error instanceof Error ? error.message : "Unknown error occurred",
      },
      500
    );
  }
});

/** キーワード特許クリアランスタスク取得API（タスクID指定） */
keywordClearanceRouter.get("/task/:taskId", authMiddleware, async (c) => {
  try {
    const _userId = c.get("userId") as string;
    const { taskId } = c.req.param();

    const task = await getKeywordClearanceTaskByTaskId(taskId);

    if (!task) {
      return c.json(
        { error: "キーワード特許クリアランスタスクが見つかりません" },
        404
      );
    }

    return c.json({
      status: "success",
      task,
    });
  } catch (error) {
    console.error("キーワード特許クリアランスタスク取得エラー:", error);
    return c.json(
      {
        error: "キーワード特許クリアランスタスクの取得に失敗しました",
        detail:
          error instanceof Error ? error.message : "Unknown error occurred",
      },
      500
    );
  }
});

/** キーワード特許クリアランスタスクの詳細情報一覧取得API（タスクID指定） */
keywordClearanceRouter.get("/:taskId/details", authMiddleware, async (c) => {
  try {
    const _userId = c.get("userId") as string;
    const { taskId } = c.req.param();

    const details = await getKeywordClearanceDetailsByTaskId(taskId);

    return c.json({
      status: "success",
      details,
    });
  } catch (error) {
    console.error("キーワード特許クリアランス詳細情報取得エラー:", error);
    return c.json(
      {
        error: "キーワード特許クリアランス詳細情報の取得に失敗しました",
        detail:
          error instanceof Error ? error.message : "Unknown error occurred",
      },
      500
    );
  }
});

/** キーワード特許クリアランスタスクの詳細情報取得API（詳細ID指定） */
keywordClearanceRouter.get("/details/:detailId", authMiddleware, async (c) => {
  try {
    const _userId = c.get("userId") as string;
    const { detailId } = c.req.param();

    const detail = await getKeywordClearanceDetailById(detailId);

    if (!detail) {
      return c.json({ error: "詳細情報が見つかりません" }, 404);
    }

    return c.json({
      status: "success",
      detail,
    });
  } catch (error) {
    console.error("キーワード特許クリアランス詳細情報取得エラー:", error);
    return c.json(
      {
        error: "キーワード特許クリアランス詳細情報の取得に失敗しました",
        detail:
          error instanceof Error ? error.message : "Unknown error occurred",
      },
      500
    );
  }
});

/** キーワード特許クリアランスタスクの詳細情報取得API（comparisonId指定） */
keywordClearanceRouter.get(
  "/details/comparison/:comparisonId",
  authMiddleware,
  async (c) => {
    try {
      const _userId = c.get("userId") as string;
      const { comparisonId } = c.req.param();

      const detail = await getKeywordClearanceDetailByComparisonId(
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
      console.error("キーワード特許クリアランス詳細情報取得エラー:", error);
      return c.json(
        {
          error: "キーワード特許クリアランス詳細情報の取得に失敗しました",
          detail:
            error instanceof Error ? error.message : "Unknown error occurred",
        },
        500
      );
    }
  }
);

/**
 * POST /keyword-clearance/:threadId/progress
 * 進捗情報を受信（AI Agent Serverからのコールバック）
 */
keywordClearanceRouter.post("/:threadId/progress", async (c) => {
  try {
    const threadId = c.req.param("threadId");
    const progress = await c.req.json();

    await receiveProgress(threadId, progress);

    return c.json({ status: "ok" });
  } catch (error) {
    console.error("キーワード特許クリアランス進捗受信エラー:", error);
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
 * GET /keyword-clearance/:threadId/progress/stream
 * SSEストリームで進捗をリアルタイム取得
 */
keywordClearanceRouter.get("/:threadId/progress/stream", async (c) => {
  try {
    const threadId = c.req.param("threadId");

    // SSE接続を開始
    const sseResponse = startSSEConnection(threadId);

    return sseResponse;
  } catch (error) {
    console.error("キーワード特許クリアランスSSE接続エラー:", error);
    return c.json(
      {
        error: "SSE接続に失敗しました",
        detail: error instanceof Error ? error.message : "Unknown error",
      },
      500
    );
  }
});

export { keywordClearanceRouter };
