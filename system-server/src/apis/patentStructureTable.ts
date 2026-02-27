import { Hono } from "hono";
import { authMiddleware } from "../middlewares/auth.js";
import {
  getPatentStructureTableTasksByThreadId,
  getPatentStructureTableTaskByTaskId,
} from "../services/patentStructureTable.js";

const patentStructureTableRouter = new Hono<{
  Variables: {
    userId: string;
  };
}>();

/** スレッドの特許構成表タスク一覧取得API */
patentStructureTableRouter.get(
  "/:threadId/tasks",
  authMiddleware,
  async (c) => {
    try {
      const _userId = c.get("userId") as string;
      const { threadId } = c.req.param();

      const tasks = await getPatentStructureTableTasksByThreadId(threadId);

      return c.json({
        status: "success",
        tasks,
      });
    } catch (error) {
      console.error("特許構成表タスク取得エラー:", error);
      return c.json(
        {
          error: "特許構成表タスクの取得に失敗しました",
          detail:
            error instanceof Error ? error.message : "Unknown error occurred",
        },
        500
      );
    }
  }
);

/** 特許構成表タスク取得API（タスクID指定） */
patentStructureTableRouter.get("/task/:taskId", authMiddleware, async (c) => {
  try {
    const _userId = c.get("userId") as string;
    const { taskId } = c.req.param();

    const task = await getPatentStructureTableTaskByTaskId(taskId);

    if (!task) {
      return c.json({ error: "特許構成表タスクが見つかりません" }, 404);
    }

    return c.json({
      status: "success",
      task,
    });
  } catch (error) {
    console.error("特許構成表タスク取得エラー:", error);
    return c.json(
      {
        error: "特許構成表タスクの取得に失敗しました",
        detail:
          error instanceof Error ? error.message : "Unknown error occurred",
      },
      500
    );
  }
});

export { patentStructureTableRouter };
