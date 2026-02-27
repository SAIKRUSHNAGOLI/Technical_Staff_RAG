import { Hono } from "hono";
import { zValidator } from "@hono/zod-validator";
import { authMiddleware } from "../middlewares/auth.js";
import {
  createThread,
  getThreadById,
  getThreadsByUserId,
  updateThreadTitle,
  deleteThread,
} from "../services/thread.js";
import {
  getMessagesByThreadId,
  createMessageWithAgent,
} from "../services/message.js";
import {
  createThreadSchema,
  updateThreadTitleSchema,
} from "../validations/thread.js";
import { sendMessageWithAgentSchema } from "../validations/message.js";
import type { Thread } from "../types/entity/Thread.js";
import type { ThreadRes } from "../types/res/thread/ThreadRes.js";
import type { Message } from "@prisma/client";
import { AIAgentType } from "../types/enum/AIAgentType.js";

const threadRouter = new Hono<{
  Variables: {
    userId: string;
  };
}>();

/** スレッド一覧取得API */
threadRouter.get("/", authMiddleware, async (c) => {
  try {
    const userId = c.get("userId") as string;

    const threads = await getThreadsByUserId(userId);

    // フロントエンド用にレスポンス形式を変換
    const responseThreads = threads.map((thread: Thread) => ({
      threadId: thread.threadId,
      title: thread.title,
      mode: thread.mode,
      defaultAgentType: thread.defaultAgentType,
      createdAt: thread.createdAt,
      updatedAt: thread.updatedAt,
    }));

    return c.json({ threads: responseThreads });
  } catch (error) {
    console.error("スレッド一覧取得エラー:", error);
    return c.json({ error: "スレッド一覧の取得に失敗しました" }, 500);
  }
});

/** 新規スレッド作成API */
threadRouter.post(
  "/",
  authMiddleware,
  zValidator("json", createThreadSchema),
  async (c) => {
    try {
      const userId = c.get("userId") as string;
      const { title, mode } = c.req.valid("json");

      const thread: Thread = await createThread(
        userId,
        title || "New Thread",
        mode
      );

      // フロントエンド用にレスポンス形式を変換
      const responseThread: ThreadRes = {
        threadId: thread.threadId,
        title: "New Thread", // デフォルトタイトル
        mode: thread.mode,
        defaultAgentType: thread.defaultAgentType,
        createdAt: thread.createdAt,
        updatedAt: thread.updatedAt,
      };

      return c.json(responseThread);
    } catch (error) {
      console.error("スレッド作成エラー:", error);
      return c.json({ error: "スレッドの作成に失敗しました" }, 500);
    }
  }
);

/** スレッド詳細取得API */
threadRouter.get("/:threadId", authMiddleware, async (c) => {
  try {
    const threadId = c.req.param("threadId");
    const userId = c.get("userId") as string;

    const thread: Thread = await getThreadById(threadId, userId);

    // フロントエンド用にレスポンス形式を変換
    const responseThread: ThreadRes = {
      threadId: thread.threadId,
      title: thread.title,
      mode: thread.mode,
      defaultAgentType: thread.defaultAgentType,
      createdAt: thread.createdAt,
      updatedAt: thread.updatedAt,
    };

    return c.json(responseThread);
  } catch (error) {
    console.error("スレッド詳細取得エラー:", error);
    if (
      error instanceof Error &&
      error.message === "スレッドが見つかりません"
    ) {
      return c.json({ error: "スレッドが見つかりません" }, 404);
    }
    return c.json({ error: "スレッドの取得に失敗しました" }, 500);
  }
});

/** スレッド内のメッセージ一覧取得API */
threadRouter.get("/:threadId/messages", authMiddleware, async (c) => {
  try {
    const threadId = c.req.param("threadId");
    const userId = c.get("userId") as string;

    const messages: Message[] = await getMessagesByThreadId(threadId, userId);

    // フロントエンド用にレスポンス形式を変換
    const responseMessages = messages.map((message) => ({
      messageId: message.messageId,
      content: message.content,
      sender: message.sender,
      agentType: message.agentType || AIAgentType.CHAT_AI,
      relatedTaskId: message.relatedTaskId,
      createdAt: message.createdAt,
    }));

    return c.json({ messages: responseMessages });
  } catch (error) {
    console.error("メッセージ一覧取得エラー:", error);
    if (
      error instanceof Error &&
      error.message === "スレッドが見つかりません"
    ) {
      return c.json({ error: "スレッドが見つかりません" }, 404);
    }
    return c.json({ error: "メッセージの取得に失敗しました" }, 500);
  }
});

/** AI Agent付きメッセージ送信API（統合API） */
threadRouter.post(
  "/:threadId/messages",
  authMiddleware,
  zValidator("json", sendMessageWithAgentSchema),
  async (c) => {
    try {
      const threadId = c.req.param("threadId");
      const userId = c.get("userId") as string;
      const { content, agentType, agentOptions } = c.req.valid("json");

      // AI Agent付きメッセージを作成・処理
      const result = await createMessageWithAgent(
        threadId,
        userId,
        content,
        agentType,
        agentOptions
      );

      // フロントエンド用にレスポンス形式を変換
      const response = {
        userMessage: {
          messageId: result.userMessage.messageId,
          content: result.userMessage.content,
          sender: result.userMessage.sender,
          agentType: result.userMessage.agentType,
          relatedTaskId: result.userMessage.relatedTaskId,
          createdAt: result.userMessage.createdAt,
        },
        aiMessage: result.aiMessage
          ? {
              messageId: result.aiMessage.messageId,
              content: result.aiMessage.content,
              sender: result.aiMessage.sender,
              agentType: result.aiMessage.agentType,
              relatedTaskId: result.aiMessage.relatedTaskId,
              createdAt: result.aiMessage.createdAt,
            }
          : undefined,
        taskId: result.taskId,
        status: result.status,
      };

      return c.json(response);
    } catch (error) {
      console.error("AI Agent付きメッセージ送信エラー:", error);
      if (
        error instanceof Error &&
        error.message === "スレッドが見つかりません"
      ) {
        return c.json({ error: "スレッドが見つかりません" }, 404);
      }
      return c.json(
        {
          error: "メッセージの送信に失敗しました",
          detail: error instanceof Error ? error.message : "Unknown error",
        },
        500
      );
    }
  }
);

/** スレッドタイトル更新API */
threadRouter.patch(
  "/:threadId",
  authMiddleware,
  zValidator("json", updateThreadTitleSchema),
  async (c) => {
    try {
      const threadId = c.req.param("threadId");
      const { title } = c.req.valid("json");
      const userId = c.get("userId") as string;

      const thread: Thread = await updateThreadTitle(threadId, userId, title);

      // フロントエンド用にレスポンス形式を変換
      const responseThread: ThreadRes = {
        threadId: thread.threadId,
        title: thread.title,
        defaultAgentType: thread.defaultAgentType,
        createdAt: thread.createdAt,
        updatedAt: thread.updatedAt,
      };

      return c.json(responseThread);
    } catch (error) {
      console.error("スレッドタイトル更新エラー:", error);
      if (
        error instanceof Error &&
        error.message === "スレッドが見つかりません"
      ) {
        return c.json({ error: "スレッドが見つかりません" }, 404);
      }
      return c.json({ error: "スレッドタイトルの更新に失敗しました" }, 500);
    }
  }
);

/** スレッド削除API */
threadRouter.delete("/:threadId", authMiddleware, async (c) => {
  try {
    const threadId = c.req.param("threadId");
    const userId = c.get("userId") as string;

    await deleteThread(threadId, userId);

    return c.json({ message: "スレッドを削除しました" });
  } catch (error) {
    console.error("スレッド削除エラー:", error);
    if (
      error instanceof Error &&
      error.message === "スレッドが見つかりません"
    ) {
      return c.json({ error: "スレッドが見つかりません" }, 404);
    }
    return c.json({ error: "スレッドの削除に失敗しました" }, 500);
  }
});

export default threadRouter;
