/**
 * Patent Word Search API Routes
 *
 * 特許ワード検索のSSE進捗通知・履歴取得エンドポイント
 */

import { Hono } from "hono";
import {
  receiveProgress,
  startSSEConnection,
  getProgressHistory,
  clearProgress,
  getPatentWordSearchTasksByThreadId,
} from "../services/patentWordSearch.js";
import { globalPrisma } from "../libs/dbClient.js";
import { Sender } from "../types/enum/Sender.js";
import { updateThreadTitle } from "../services/thread.js";

const router = new Hono();

/**
 * POST /api/patent-word-search/:threadId/progress
 * AI Agent Serverから進捗を受信
 */
router.post("/:threadId/progress", async (c) => {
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
 * GET /api/patent-word-search/:threadId/progress/stream
 * SSEストリームで進捗をリアルタイム取得
 */
router.get("/:threadId/progress/stream", async (c) => {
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
 * GET /api/patent-word-search/:threadId/progress/history
 * 進捗履歴を取得
 */
router.get("/:threadId/progress/history", async (c) => {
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
 * DELETE /api/patent-word-search/:threadId/progress
 * 進捗をクリア
 */
router.delete("/:threadId/progress", async (c) => {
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

/**
 * POST /patent-word-search/:threadId/messages
 * AI Agent ServerからAIメッセージを受信して保存（内部通信用・認証不要）
 */
router.post("/:threadId/messages", async (c) => {
  try {
    const threadId = c.req.param("threadId");
    const { userId, content, sender, agentType, relatedTaskId } =
      await c.req.json();

    // メッセージをDBに保存
    const message = await globalPrisma.message.create({
      data: {
        userId,
        threadId,
        sender: sender || Sender.AI,
        content,
        agentType: agentType || "PATENT_WORD_SEARCH",
        relatedTaskId,
      },
    });

    // スレッドの更新日時を更新
    await globalPrisma.thread.update({
      where: { threadId },
      data: { updatedAt: new Date() },
    });

    console.log(
      `✅ Patent Word Search AIメッセージ保存成功: threadId=${threadId}, messageId=${message.messageId}`
    );

    // スレッドタイトル自動生成処理（Ver.3: 特許ワード検索専用フォーマット）
    // 検索開始時（検索完了メッセージ受信時）にタイトルを生成
    console.log(`🔍 [DEBUG] タイトル生成チェック開始: threadId=${threadId}, relatedTaskId=${relatedTaskId}`);
    console.log(`🔍 [DEBUG] メッセージ内容: ${content.substring(0, 100)}...`);

    if (content.includes("【検索結果】") || content.includes("検索が完了しました")) {
      console.log(`✓ [DEBUG] 検索完了メッセージを検出`);

      // スレッド情報を取得
      const thread = await globalPrisma.thread.findUnique({
        where: { threadId },
      });

      console.log(`🔍 [DEBUG] スレッド情報: title="${thread?.title}", threadId=${threadId}`);

      // タイトルが "New Thread" の場合のみ自動生成
      if (thread && thread.title === "New Thread") {
        console.log(`✓ [DEBUG] スレッドタイトルが "New Thread" を確認`);

        // 関連タスクから検索パラメータを取得
        const task = await globalPrisma.patentWordSearchTask.findUnique({
          where: { taskId: relatedTaskId },
        });

        console.log(`🔍 [DEBUG] タスク情報: taskId=${relatedTaskId}, keywords=${task?.keywords}, keywordCount=${task?.keywords?.length}`);

        if (task && task.keywords.length > 0) {
          // タイトルを生成: "特許ワード検索 - キーワード1, キーワード2, ..."
          const generatedTitle = `特許ワード検索 - ${task.keywords.join(", ")}`;

          console.log(`🔍 [DEBUG] 生成されたタイトル: "${generatedTitle}"`);

          // スレッドタイトルを更新
          await updateThreadTitle(threadId, userId, generatedTitle);

          console.log(
            `✅ スレッドタイトル自動生成完了（特許ワード検索）: threadId=${threadId}, title="${generatedTitle}"`
          );
        } else {
          console.warn(`⚠️ [DEBUG] タスクが見つからないか、キーワードが空です: task=${!!task}, keywords=${task?.keywords}`);
        }
      } else {
        console.log(`⚠️ [DEBUG] スレッドタイトルが "New Thread" ではありません: "${thread?.title}"`);
      }
    } else {
      console.log(`⚠️ [DEBUG] 検索完了メッセージではありません`);
    }

    return c.json({
      status: "ok",
      message: "メッセージを保存しました",
      messageId: message.messageId,
    });
  } catch (error) {
    console.error("Patent Word Search AIメッセージ保存エラー:", error);
    return c.json(
      {
        error: "メッセージの保存に失敗しました",
        detail: error instanceof Error ? error.message : "Unknown error",
      },
      500
    );
  }
});

/**
 * GET /patent-word-search/:threadId/tasks
 * スレッドIDから特許ワード検索タスク一覧を取得
 */
router.get("/:threadId/tasks", async (c) => {
  try {
    const threadId = c.req.param("threadId");

    const tasks = await getPatentWordSearchTasksByThreadId(threadId);

    return c.json({
      threadId,
      tasks,
    });
  } catch (error) {
    console.error("特許ワード検索タスク取得エラー:", error);
    return c.json(
      {
        error: "特許ワード検索タスクの取得に失敗しました",
        detail: error instanceof Error ? error.message : "Unknown error",
      },
      500
    );
  }
});

export default router;
