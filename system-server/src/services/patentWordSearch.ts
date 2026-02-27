import { globalPrisma } from "../libs/dbClient.js";
import { PatentWordSearchStatus, Prisma } from "@prisma/client";

// AI Agent Server URL
const AI_AGENT_SERVER_URL =
  process.env.AI_AGENT_SERVER_URL || "http://localhost:8222";

// 進捗管理用のストア
interface PatentWordSearchProgress {
  threadId: string;
  taskId: string;
  phase: string;
  message: string;
  progressPercentage: number;
  result?: unknown;
  error?: string;
  timestamp: string;
}

// 各スレッドの進捗を管理するMap
const progressStore = new Map<string, PatentWordSearchProgress[]>();

// SSE接続を管理するMap
const sseConnections = new Map<string, Response>();

/**
 * 特許ワード検索を実行する
 */
export const executePatentWordSearch = async (
  threadId: string,
  userId: string,
  userMessage: string
) => {
  try {
    // タスクIDを生成
    const taskId = `patent_word_search_${Date.now()}`;

    // PatentWordSearchTaskをDBに作成
    const patentWordSearchTask = await globalPrisma.patentWordSearchTask.create(
      {
        data: {
          threadId,
          userId,
          taskId,
          keywords: [],
          keywordMatchMode: "OR",
          targetColumns: [],
          status: PatentWordSearchStatus.HEARING,
        },
      }
    );

    // AI Agent ServerのPatent Word Search APIを呼び出し
    const response = await fetch(
      `${AI_AGENT_SERVER_URL}/patent-word-search/execute`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          task_id: taskId,
          thread_id: threadId,
          user_id: userId,
          user_message: userMessage,
        }),
      }
    );

    if (!response.ok) {
      await globalPrisma.patentWordSearchTask.update({
        where: {
          patentWordSearchTaskId: patentWordSearchTask.patentWordSearchTaskId,
        },
        data: {
          status: PatentWordSearchStatus.ERROR,
          errorMessage: `AI Agent Server API call failed: ${response.status}`,
        },
      });
      throw new Error(`AI Agent Server API call failed: ${response.status}`);
    }

    const result = await response.json();

    console.log(
      `Patent Word Search実行開始: threadId=${threadId}, taskId=${taskId}`
    );

    return {
      ...result,
      patentWordSearchTaskId: patentWordSearchTask.patentWordSearchTaskId,
    };
  } catch (error) {
    console.error("Patent Word Search実行開始に失敗しました:", error);
    throw error;
  }
};

/**
 * 特許ワード検索の対話を継続する
 */
export const continuePatentWordSearchDialogue = async (
  threadId: string,
  userId: string,
  userMessage: string,
  relatedTaskId: string
) => {
  try {
    // タスクを取得
    const task = await globalPrisma.patentWordSearchTask.findUnique({
      where: { taskId: relatedTaskId },
    });

    if (!task) {
      throw new Error(`Task not found: ${relatedTaskId}`);
    }

    // AI Agent ServerのDialogue APIを呼び出し
    const response = await fetch(
      `${AI_AGENT_SERVER_URL}/patent-word-search/dialogue`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          task_id: relatedTaskId,
          thread_id: threadId,
          user_id: userId,
          user_message: userMessage,
        }),
      }
    );

    if (!response.ok) {
      throw new Error(`AI Agent Server API call failed: ${response.status}`);
    }

    const result = await response.json();

    console.log(
      `Patent Word Search対話継続: threadId=${threadId}, taskId=${relatedTaskId}`
    );

    return result;
  } catch (error) {
    console.error("Patent Word Search対話継続に失敗しました:", error);
    throw error;
  }
};

/**
 * 進捗情報を受信してSSEクライアントに送信する
 */
export const receiveProgress = async (
  threadId: string,
  progress: PatentWordSearchProgress
) => {
  try {
    // タスクを取得または作成
    const task = await globalPrisma.patentWordSearchTask.findFirst({
      where: {
        threadId,
        taskId: progress.taskId,
      },
    });

    if (!task) {
      console.warn(`PatentWordSearchTask not found for thread ${threadId}`);
      return;
    }

    // ステータス更新
    const updateData: Record<string, unknown> = {};

    if (progress.phase === "searching") {
      updateData.status = PatentWordSearchStatus.SEARCHING;
    } else if (progress.phase === "completed") {
      updateData.status = PatentWordSearchStatus.COMPLETED;
      if (progress.result) {
        const resultObj = progress.result as Record<string, unknown>;
        const searchParams = resultObj.search_parameters as
          | Record<string, unknown>
          | undefined;
        updateData.resultCount = resultObj.result_count as number;
        updateData.results =
          resultObj.results as unknown as Prisma.InputJsonValue;
        updateData.keywords = (searchParams?.keywords as string[]) || [];
        updateData.keywordMatchMode =
          (searchParams?.keyword_match_mode as string) || "OR";
        updateData.targetColumns =
          (searchParams?.target_columns as string[]) || [];
      }
    } else if (progress.phase === "error") {
      updateData.status = PatentWordSearchStatus.ERROR;
      updateData.errorMessage = progress.error;
    }

    if (Object.keys(updateData).length > 0) {
      await globalPrisma.patentWordSearchTask.update({
        where: { patentWordSearchTaskId: task.patentWordSearchTaskId },
        data: updateData,
      });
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
  let controller: ReadableStreamDefaultController<Uint8Array> | undefined =
    undefined;

  const stream = new ReadableStream({
    async start(ctrl) {
      controller = ctrl;

      try {
        // 初期メッセージを送信
        const initialMessage = `data: ${JSON.stringify({
          type: "connected",
          threadId: threadId,
          message: "SSE接続が確立されました",
          timestamp: new Date().toISOString(),
        })}\n\n`;

        if (controller) {
          controller.enqueue(encoder.encode(initialMessage));
        }

        // DBから既存の進捗を取得
        const existingProgress = await getProgressHistory(threadId);

        // 既存の進捗があれば送信
        if (existingProgress && existingProgress.length > 0) {
          existingProgress.forEach((progress) => {
            try {
              const message = `data: ${JSON.stringify({
                type: "progress",
                data: progress,
              })}\n\n`;
              if (controller) {
                controller.enqueue(encoder.encode(message));
              }
            } catch (error) {
              console.error(`既存進捗送信エラー: ${threadId}`, error);
            }
          });

          console.log(
            `DBから${existingProgress.length}件の進捗を送信: ${threadId}`
          );
        }

        console.log(`SSE接続開始: ${threadId}`);
      } catch (error) {
        console.error(`SSE初期化エラー: ${threadId}`, error);
        if (controller) {
          controller.error(error);
        }
      }
    },

    cancel() {
      // 接続が閉じられた時の処理
      sseConnections.delete(threadId);
      console.log(`SSE接続終了: ${threadId}`);
    },
  });

  // SSE接続をストアに保存
  const response = new Response(stream, {
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache",
      Connection: "keep-alive",
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Allow-Headers": "Cache-Control",
    },
  });

  // コントローラーを保存してメッセージ送信で使用
  if (controller) {
    (
      response as Response & {
        controller?: ReadableStreamDefaultController<Uint8Array>;
      }
    ).controller = controller;
  }
  sseConnections.set(threadId, response);

  return response;
};

/**
 * SSEメッセージを送信する
 */
const sendSSEMessage = async (response: Response, data: unknown) => {
  try {
    const encoder = new TextEncoder();
    const dataObj = data as Record<string, unknown>;
    const message = `data: ${JSON.stringify(data)}\n\n`;

    // コントローラーが利用可能な場合はメッセージを送信
    const controller = (
      response as Response & {
        controller?: ReadableStreamDefaultController<Uint8Array>;
      }
    ).controller;
    if (controller) {
      controller.enqueue(encoder.encode(message));
      console.log("SSEメッセージ送信成功:", dataObj.type);
    } else {
      console.warn("SSEコントローラーが利用できません");
    }
  } catch (error) {
    console.error("SSEメッセージ送信エラー:", error);
  }
};

/**
 * 進捗履歴を取得する
 */
export const getProgressHistory = async (
  threadId: string
): Promise<PatentWordSearchProgress[]> => {
  try {
    // メモリから取得
    const memoryProgress = progressStore.get(threadId) || [];

    // DBから最新のタスク情報も取得
    const task = await globalPrisma.patentWordSearchTask.findFirst({
      where: { threadId },
      orderBy: { createdAt: "desc" },
    });

    if (
      task &&
      task.status === PatentWordSearchStatus.COMPLETED &&
      task.results
    ) {
      // 完了していて結果がある場合は、完了進捗を追加
      const hasCompletedProgress = memoryProgress.some(
        (p) => p.phase === "completed"
      );

      if (!hasCompletedProgress) {
        memoryProgress.push({
          threadId,
          taskId: task.taskId,
          phase: "completed",
          message: `検索が完了しました。${task.resultCount}件の結果が見つかりました。`,
          progressPercentage: 100,
          result: {
            result_count: task.resultCount,
            results: task.results,
            search_parameters: {
              keywords: task.keywords,
              keyword_match_mode: task.keywordMatchMode,
              target_columns: task.targetColumns,
            },
          },
          timestamp: task.updatedAt.toISOString(),
        });
      }
    }

    return memoryProgress;
  } catch (error) {
    console.error("進捗履歴取得エラー:", error);
    return progressStore.get(threadId) || [];
  }
};

/**
 * 進捗をクリアする
 */
export const clearProgress = (threadId: string) => {
  progressStore.delete(threadId);
  sseConnections.delete(threadId);
};

/**
 * 特許ワード検索を直接実行する（ヒアリングなし）
 */
export const executePatentWordSearchDirect = async (
  threadId: string,
  userId: string,
  keywordColumnMappings: Array<{ keyword: string; targetColumns?: string[] }>,
  keywordMatchMode: string,
  // Ver.2で追加: フィルタリング条件
  claimDateFrom?: string,
  claimDateTo?: string,
  stage?: string
) => {
  try {
    // タスクIDを生成
    const taskId = `patent_word_search_${Date.now()}`;

    // PatentWordSearchTaskをDBに作成（デフォルトステータスはSEARCHING）
    const patentWordSearchTask = await globalPrisma.patentWordSearchTask.create(
      {
        data: {
          threadId,
          userId,
          taskId,
          keywords: keywordColumnMappings.map((m) => m.keyword),
          keywordMatchMode,
          targetColumns: [],
          keywordColumnMappings:
            keywordColumnMappings as unknown as Prisma.InputJsonValue, // JSON型
          status: PatentWordSearchStatus.SEARCHING,
          // Ver.2で追加: フィルタリング条件
          claimDateFrom: claimDateFrom ? new Date(claimDateFrom) : null,
          claimDateTo: claimDateTo ? new Date(claimDateTo) : null,
          stage: stage || null,
        },
      }
    );

    // キャメルケースからスネークケースに変換（Python API用）
    const snakeCaseMappings = keywordColumnMappings.map((mapping) => ({
      keyword: mapping.keyword,
      target_columns: mapping.targetColumns, // targetColumns → target_columns
    }));

    // AI Agent ServerのPatent Word Search APIを呼び出し（直接検索）
    // リトライロジック付き（最大3回、各リトライ間に1秒待機）
    let response: Response | null = null;
    let lastError: Error | null = null;
    const maxRetries = 3;
    const retryDelay = 1000; // 1秒

    for (let attempt = 1; attempt <= maxRetries; attempt++) {
      try {
        response = await fetch(
          `${AI_AGENT_SERVER_URL}/patent-word-search/search`,
          {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
            },
            body: JSON.stringify({
              task_id: taskId,
              thread_id: threadId,
              user_id: userId,
              keyword_column_mappings: snakeCaseMappings, // スネークケースに変換済み
              keyword_match_mode: keywordMatchMode,
              // Ver.2で追加: フィルタリング条件
              claim_date_from: claimDateFrom || null,
              claim_date_to: claimDateTo || null,
              stage: stage || null,
            }),
            signal: AbortSignal.timeout(30000), // 30秒タイムアウト
          }
        );
        break; // 成功したらループを抜ける
      } catch (error: unknown) {
        lastError = error instanceof Error ? error : new Error(String(error));
        if (attempt < maxRetries) {
          const errorMessage =
            error instanceof Error ? error.message : String(error);
          console.warn(
            `AI Agent Server接続失敗 (試行 ${attempt}/${maxRetries}): ${errorMessage}。${retryDelay}ms後に再試行します...`
          );
          await new Promise((resolve) => setTimeout(resolve, retryDelay));
        } else {
          throw error; // 最後の試行でも失敗した場合はエラーをスロー
        }
      }
    }

    if (!response) {
      throw lastError || new Error("AI Agent Serverへの接続に失敗しました");
    }

    if (!response.ok) {
      await globalPrisma.patentWordSearchTask.update({
        where: {
          patentWordSearchTaskId: patentWordSearchTask.patentWordSearchTaskId,
        },
        data: {
          status: PatentWordSearchStatus.ERROR,
          errorMessage: `AI Agent Server API call failed: ${response.status}`,
        },
      });
      throw new Error(`AI Agent Server API call failed: ${response.status}`);
    }

    const result = await response.json();

    console.log(
      `Patent Word Search直接検索開始: threadId=${threadId}, taskId=${taskId}`
    );

    return {
      ...result,
      patentWordSearchTaskId: patentWordSearchTask.patentWordSearchTaskId,
    };
  } catch (error) {
    console.error("Patent Word Search直接検索開始に失敗しました:", error);
    throw error;
  }
};

/**
 * スレッドIDから特許ワード検索タスク一覧を取得
 */
export const getPatentWordSearchTasksByThreadId = async (threadId: string) => {
  try {
    const tasks = await globalPrisma.patentWordSearchTask.findMany({
      where: { threadId },
      orderBy: { createdAt: "desc" },
    });

    return tasks.map((task) => ({
      patentWordSearchTaskId: task.patentWordSearchTaskId,
      threadId: task.threadId,
      userId: task.userId,
      taskId: task.taskId,
      keywords: task.keywords,
      keywordMatchMode: task.keywordMatchMode,
      targetColumns: task.targetColumns,
      status: task.status,
      resultCount: task.resultCount || 0,
      results: task.results || [],
      errorMessage: task.errorMessage || undefined,
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
    }));
  } catch (error) {
    console.error("特許ワード検索タスク取得エラー:", error);
    throw new Error("特許ワード検索タスクの取得に失敗しました");
  }
};

/**
 * タスクIDから特許ワード検索タスクを取得
 */
export const getPatentWordSearchTaskByTaskId = async (taskId: string) => {
  try {
    const task = await globalPrisma.patentWordSearchTask.findUnique({
      where: { taskId },
    });

    if (!task) {
      return null;
    }

    return {
      patentWordSearchTaskId: task.patentWordSearchTaskId,
      threadId: task.threadId,
      userId: task.userId,
      taskId: task.taskId,
      keywords: task.keywords,
      keywordMatchMode: task.keywordMatchMode,
      targetColumns: task.targetColumns,
      status: task.status,
      resultCount: task.resultCount || 0,
      results: task.results || [],
      errorMessage: task.errorMessage || undefined,
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
    };
  } catch (error) {
    console.error("特許ワード検索タスク取得エラー:", error);
    throw new Error("特許ワード検索タスクの取得に失敗しました");
  }
};
