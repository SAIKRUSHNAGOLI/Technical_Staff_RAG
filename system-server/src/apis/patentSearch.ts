import { zValidator } from "@hono/zod-validator";
import { Hono } from "hono";
import { authMiddleware } from "../middlewares/auth.js";
import {
  createPatentSearchTask,
  updatePatentSearchTask,
  getPatentSearchTasksByThreadId,
  getPatentSearchTaskByTaskId,
  requestPatentSearchQuery,
} from "../services/patentSearch.js";
import { PatentSearchType } from "../types/enum/PatentSearchType.js";
import { z } from "zod";
import { v7 as uuidv7 } from "uuid";

const patentSearchRouter = new Hono<{
  Variables: {
    userId: string;
  };
}>();

/** 特許検索式生成リクエストスキーマ */
const generateSearchQuerySchema = z.object({
  inventionDescription: z.string().min(1, "発明内容を入力してください"),
  searchType: z.enum(["J_PLATPAT", "GOOGLE_PATENTS", "PATENTSQUARE"]),
});

/** 特許検索式生成API */
patentSearchRouter.post(
  "/:threadId/generate",
  authMiddleware,
  zValidator("json", generateSearchQuerySchema),
  async (c) => {
    try {
      const _userId = c.get("userId") as string;
      const { threadId } = c.req.param();
      const { inventionDescription, searchType } = c.req.valid("json");

      // タスクIDを生成
      const taskId = `patent_search_${uuidv7()}`;

      // 特許検索タスクを作成
      await createPatentSearchTask(
        threadId,
        taskId,
        inventionDescription,
        searchType as PatentSearchType
      );

      // AI Agent Serverに検索式生成をリクエスト
      const searchQuery = await requestPatentSearchQuery(
        inventionDescription,
        searchType as PatentSearchType,
        threadId,
        taskId
      );

      // タスクを更新（検索式を保存）
      const updatedTask = await updatePatentSearchTask(taskId, searchQuery);

      return c.json({
        status: "success",
        message: "特許検索式を生成しました",
        task: updatedTask,
      });
    } catch (error) {
      console.error("特許検索式生成エラー:", error);
      return c.json(
        {
          error: "特許検索式の生成に失敗しました",
          detail:
            error instanceof Error ? error.message : "Unknown error occurred",
        },
        500
      );
    }
  }
);

/** スレッドの特許検索タスク一覧取得API */
patentSearchRouter.get("/:threadId/tasks", authMiddleware, async (c) => {
  try {
    const _userId = c.get("userId") as string;
    const { threadId } = c.req.param();

    const tasks = await getPatentSearchTasksByThreadId(threadId);

    return c.json({
      status: "success",
      tasks,
    });
  } catch (error) {
    console.error("特許検索タスク取得エラー:", error);
    return c.json(
      {
        error: "特許検索タスクの取得に失敗しました",
        detail:
          error instanceof Error ? error.message : "Unknown error occurred",
      },
      500
    );
  }
});

/** 特許検索タスク取得API（タスクID指定） */
patentSearchRouter.get("/task/:taskId", authMiddleware, async (c) => {
  try {
    const _userId = c.get("userId") as string;
    const { taskId } = c.req.param();

    const task = await getPatentSearchTaskByTaskId(taskId);

    if (!task) {
      return c.json({ error: "特許検索タスクが見つかりません" }, 404);
    }

    return c.json({
      status: "success",
      task,
    });
  } catch (error) {
    console.error("特許検索タスク取得エラー:", error);
    return c.json(
      {
        error: "特許検索タスクの取得に失敗しました",
        detail:
          error instanceof Error ? error.message : "Unknown error occurred",
      },
      500
    );
  }
});

export { patentSearchRouter };
