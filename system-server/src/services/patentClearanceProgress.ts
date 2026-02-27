import { globalPrisma } from "../libs/dbClient.js";
import {
  PatentClearanceStatus,
  KeywordClearanceStatus,
} from "@prisma/client";

/**
 * Patent Clearance進捗情報の型
 */
export interface PatentClearanceProgress {
  taskId: string;
  phase: "PROCESSING" | "COMPLETED" | "ERROR";
  message: string;
  progress_percentage: number;
  batch_info?: {
    total_patents: number;
    batch_size: number;
    batch_count: number;
    current_batch: number;
    processed_patents?: number;
    error?: string;
  };
  result?: unknown;
  error?: string;
  threadId?: string;
  timestamp?: string;
}

/**
 * SSE接続のメモリストア
 */
const sseConnections = new Map<
  string,
  ReadableStreamDefaultController<Uint8Array>
>();

/**
 * 進捗情報のメモリストア
 */
const progressStore = new Map<string, PatentClearanceProgress[]>();

/**
 * SSEメッセージを送信する
 */
const sendSSEMessage = async (
  controller: ReadableStreamDefaultController<Uint8Array>,
  message: { type: string; data: unknown }
) => {
  const encoder = new TextEncoder();
  const data = `data: ${JSON.stringify(message)}\n\n`;
  controller.enqueue(encoder.encode(data));
};

/**
 * 進捗を受信してDBに保存・SSEで配信
 */
export const receiveProgress = async (
  threadId: string,
  progress: PatentClearanceProgress
) => {
  try {
    // タスクを取得（PatentClearanceTask を優先検索）
    const patentTask = await globalPrisma.patentClearanceTask.findFirst({
      where: {
        threadId,
        taskId: progress.taskId,
      },
    });

    // PatentClearanceTaskが見つからない場合、KeywordClearanceTaskを検索
    const keywordTask =
      !patentTask
        ? await globalPrisma.keywordClearanceTask.findFirst({
            where: {
              threadId,
              taskId: progress.taskId,
            },
          })
        : null;

    if (!patentTask && !keywordTask) {
      console.warn(
        `Task not found for thread ${threadId} (taskId: ${progress.taskId})`
      );
      return;
    }

    // ステータス更新
    const updateData: Record<string, unknown> = {};

    if (progress.phase === "PROCESSING") {
      updateData.status = patentTask
        ? PatentClearanceStatus.PROCESSING
        : KeywordClearanceStatus.PROCESSING;
    } else if (progress.phase === "COMPLETED") {
      // ステータスのみ更新
      // analysisResultsなどの詳細データはexecutePatentClearance関数のレスポンス処理で更新されるため、
      // ここでは更新しない（DB更新の競合を防ぐため）
      updateData.status = patentTask
        ? PatentClearanceStatus.COMPLETED
        : KeywordClearanceStatus.COMPLETED;
    } else if (progress.phase === "ERROR") {
      updateData.status = patentTask
        ? PatentClearanceStatus.ERROR
        : KeywordClearanceStatus.ERROR;
      updateData.errorMessage = progress.error;
    }

    if (Object.keys(updateData).length > 0) {
      if (patentTask) {
        await globalPrisma.patentClearanceTask.update({
          where: { patentClearanceTaskId: patentTask.patentClearanceTaskId },
          data: updateData,
        });
      } else if (keywordTask) {
        await globalPrisma.keywordClearanceTask.update({
          where: {
            keywordClearanceTaskId: keywordTask.keywordClearanceTaskId,
          },
          data: updateData,
        });
      }
    }

    // 進捗情報をメモリストアに保存
    if (!progressStore.has(threadId)) {
      progressStore.set(threadId, []);
    }

    const progressList = progressStore.get(threadId)!;
    progressList.push({
      ...progress,
      threadId,
      timestamp: new Date().toISOString(),
    });

    // SSE接続があれば進捗を送信
    const sseResponse = sseConnections.get(threadId);
    if (sseResponse) {
      await sendSSEMessage(sseResponse, {
        type: "progress",
        data: progress,
      });
    }

    console.log(
      `進捗受信・DB保存完了: ${threadId} - ${progress.phase}: ${progress.message}`
    );
  } catch (error) {
    console.error("進捗受信処理エラー:", error);
  }
};

/**
 * SSE接続を開始する
 */
export const startSSEConnection = (threadId: string): Response => {
  const encoder = new TextEncoder();
  let controller: ReadableStreamDefaultController<Uint8Array> | null = null;

  const stream = new ReadableStream({
    async start(ctrl) {
      controller = ctrl;

      try {
        // 初期メッセージを送信
        const initialMessage = `data: ${JSON.stringify({
          type: "connected",
          threadId,
          message: "SSE connection established",
        })}\n\n`;
        ctrl.enqueue(encoder.encode(initialMessage));

        // SSE接続を保存
        sseConnections.set(threadId, ctrl);

        console.log(`SSE接続確立: ${threadId}`);

        // 既存の進捗があれば送信
        const existingProgress = progressStore.get(threadId);
        if (existingProgress && existingProgress.length > 0) {
          for (const progress of existingProgress) {
            await sendSSEMessage(ctrl, {
              type: "progress",
              data: progress,
            });
          }
        }
      } catch (error) {
        console.error("SSE接続開始エラー:", error);
        ctrl.error(error);
      }
    },
    cancel() {
      // 接続が切断されたらクリーンアップ
      if (controller) {
        sseConnections.delete(threadId);
        console.log(`SSE接続終了: ${threadId}`);
      }
    },
  });

  return new Response(stream, {
    status: 200,
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache",
      Connection: "keep-alive",
      "X-Accel-Buffering": "no",
    },
  });
};

/**
 * 進捗履歴を取得
 */
export const getProgressHistory = (threadId: string) => {
  const history = progressStore.get(threadId);
  return history || [];
};

/**
 * 進捗情報をクリア
 */
export const clearProgress = (threadId: string) => {
  progressStore.delete(threadId);
  console.log(`進捗情報クリア: ${threadId}`);
};
