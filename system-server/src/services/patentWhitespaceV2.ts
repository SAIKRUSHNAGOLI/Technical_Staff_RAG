import { globalPrisma } from "../libs/dbClient.js";
import { PatentWhitespaceV2Status, Prisma } from "@prisma/client";
import { Agent } from "undici";
import { Sender } from "../types/enum/Sender.js";
import { AIAgentType } from "../types/enum/AIAgentType.js";

// AI Agent Server URL
const AI_AGENT_SERVER_URL =
  process.env.AI_AGENT_SERVER_URL || "http://localhost:8222";

/**
 * Step1: 概要リスト生成結果の型
 */
export interface WhitespaceV2Step1Result {
  status: "step1_completed" | "error";
  message: string;
  taskId: string;
  threadId: string;
  comparisonTable?: unknown;
  totalCount?: number;
  errorMessage?: string;
}

/**
 * Step2: 詳細リスト生成結果の型
 */
export interface WhitespaceV2Step2Result {
  status: "step2_completed" | "error";
  message: string;
  taskId: string;
  threadId: string;
  detailedComparisonTable?: unknown;
  totalPatents?: number;
  matchCount?: number;
  uncertainCount?: number;
  mismatchCount?: number;
  errorMessage?: string;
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
const progressStore = new Map<string, unknown[]>();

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
 * Step1: 概要リスト生成を実行する（同期処理）
 */
export const executeWhitespaceV2Step1 = async (
  threadId: string,
  userId: string,
  provisionalClaims: string[]
): Promise<WhitespaceV2Step1Result> => {
  try {
    // タスクIDを生成
    const taskId = `patent_whitespace_v2_${Date.now()}`;

    // PatentWhitespaceV2TaskをDBに作成
    const task = await globalPrisma.patentWhitespaceV2Task.create({
      data: {
        threadId,
        userId,
        taskId,
        provisionalClaims,
        status: PatentWhitespaceV2Status.STEP1_SEARCHING,
      },
    });

    console.log(
      `Step1: 概要リスト生成開始: threadId=${threadId}, taskId=${taskId}, claims=${provisionalClaims.length}`
    );

    // AI Agent ServerのStep1 APIを呼び出し（同期処理）
    // タイムアウト設定: 10分
    const response = await fetch(
      `${AI_AGENT_SERVER_URL}/patent-whitespace-v2/step1`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          task_id: taskId,
          thread_id: threadId,
          user_id: userId,
          provisional_claims: provisionalClaims,
          top: 1000,
        }),
        signal: AbortSignal.timeout(600000), // 10分 = 600000ms
      }
    );

    if (!response.ok) {
      const errorText = await response.text();
      const errorMessage = `AI Agent Server API call failed: ${response.status} - ${errorText}`;

      // エラーステータスに更新
      await globalPrisma.patentWhitespaceV2Task.update({
        where: {
          patentWhitespaceV2TaskId: task.patentWhitespaceV2TaskId,
        },
        data: {
          status: PatentWhitespaceV2Status.ERROR,
          errorMessage,
        },
      });

      throw new Error(errorMessage);
    }

    const result: WhitespaceV2Step1Result = await response.json();

    // デバッグログ: AI Agent Serverからのレスポンスを確認
    console.log(
      `[PatentWhitespaceV2 Step1] AI Agent Server response:`,
      JSON.stringify(result, null, 2)
    );

    // 結果をDBに保存
    if (result.status === "step1_completed") {
      // camelCase と snake_case の両方に対応（AI Agent Serverのレスポンス形式の違いに対応）
      const resultObj = result as unknown as Record<string, unknown>;
      const comparisonTable =
        resultObj.comparisonTable || resultObj.comparison_table;
      const totalCount = resultObj.totalCount || resultObj.total_count;

      // デバッグログ: comparisonTableの存在を確認
      console.log(
        `[PatentWhitespaceV2 Step1] comparisonTable exists:`,
        comparisonTable !== null && comparisonTable !== undefined,
        `comparisonTable type:`,
        typeof comparisonTable,
        `comparisonTable keys:`,
        comparisonTable && typeof comparisonTable === "object"
          ? Object.keys(comparisonTable)
          : "N/A"
      );

      // comparisonTableが存在しない場合はエラーログを出力
      if (!comparisonTable) {
        console.error(
          `[PatentWhitespaceV2 Step1] ERROR: comparisonTable is missing in AI Agent Server response. ` +
            `taskId=${taskId}, threadId=${threadId}, ` +
            `result keys: ${Object.keys(resultObj).join(", ")}`
        );
      }

      await globalPrisma.patentWhitespaceV2Task.update({
        where: {
          patentWhitespaceV2TaskId: task.patentWhitespaceV2TaskId,
        },
        data: {
          status: PatentWhitespaceV2Status.STEP1_COMPLETED,
          comparisonTable: comparisonTable
            ? (comparisonTable as unknown as Prisma.InputJsonValue)
            : Prisma.JsonNull,
          totalCount: totalCount || null,
        },
      });

      console.log(
        `Step1: 概要リスト生成完了: threadId=${threadId}, taskId=${taskId}, ` +
          `totalCount=${totalCount}, ` +
          `comparisonTable saved: ${
            comparisonTable !== null && comparisonTable !== undefined
          }`
      );
    } else {
      // エラーの場合
      await globalPrisma.patentWhitespaceV2Task.update({
        where: {
          patentWhitespaceV2TaskId: task.patentWhitespaceV2TaskId,
        },
        data: {
          status: PatentWhitespaceV2Status.ERROR,
          errorMessage: result.errorMessage || "Unknown error",
        },
      });

      console.error(
        `Step1: 概要リスト生成エラー: threadId=${threadId}, taskId=${taskId}, error=${result.errorMessage}`
      );
    }

    return result;
  } catch (error) {
    console.error("Step1 execution error:", error);
    throw error;
  }
};

/**
 * Step2: 詳細リスト生成をバックグラウンドで実行（SSEストリーミング対応）
 */
export const executeWhitespaceV2Step2Background = async (
  taskId: string,
  provisionalClaims: string[],
  targetPatentNumbers: string[],
  step1ComparisonTable: unknown
): Promise<void> => {
  try {
    // タスクを取得
    const task = await globalPrisma.patentWhitespaceV2Task.findUnique({
      where: { taskId },
    });

    if (!task) {
      throw new Error(`Task not found: ${taskId}`);
    }

    // ステータスを更新
    await globalPrisma.patentWhitespaceV2Task.update({
      where: { patentWhitespaceV2TaskId: task.patentWhitespaceV2TaskId },
      data: { status: PatentWhitespaceV2Status.STEP2_PROCESSING },
    });

    console.log(
      `Step2: 詳細リスト生成開始: taskId=${taskId}, targetPatents=${targetPatentNumbers.length}`
    );

    // undici Agentを設定（SSEストリーミング対応、1,000件処理対応）
    const agent = new Agent({
      headersTimeout: 7200000, // 2時間（1,000件のバッチ処理対応）
      bodyTimeout: 0, // 無制限（SSEストリーミング用）
    });

    // AI Agent ServerのStep2 APIを呼び出し（SSEストリーミング）
    const response = await fetch(
      `${AI_AGENT_SERVER_URL}/patent-whitespace-v2/step2`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          task_id: taskId,
          thread_id: task.threadId,
          user_id: task.userId,
          provisional_claims: provisionalClaims,
          target_patent_numbers: targetPatentNumbers,
          step1_comparison_table: step1ComparisonTable,
          temperature: 0.1,
        }),
        // @ts-expect-error - undici Agentを使用
        dispatcher: agent,
      }
    );

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(
        `AI Agent Server API call failed: ${response.status} - ${errorText}`
      );
    }

    // SSEストリームを処理
    const reader = response.body?.getReader();
    const decoder = new TextDecoder();

    if (!reader) {
      throw new Error("Response body is not readable");
    }

    // 進捗情報を初期化
    progressStore.set(taskId, []);

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value);
      const lines = chunk.split("\n");

      for (const line of lines) {
        if (line.startsWith("data: ")) {
          try {
            const data = JSON.parse(line.slice(6));
            const progress = progressStore.get(taskId) || [];
            progress.push(data);
            progressStore.set(taskId, progress);

            // SSE接続があれば進捗を送信
            const controller = sseConnections.get(task.threadId);

            // 完了イベントの場合は、phaseを含む進捗イベントを送信
            if (data.type === "completed" && controller) {
              await sendSSEMessage(controller, {
                type: "progress",
                data: {
                  taskId: data.task_id,
                  phase: "STEP2_COMPLETED",
                  message: data.message || "詳細リスト生成が完了しました。",
                  progress: 100,
                  result: {
                    detailed_comparison_table: data.detailed_comparison_table,
                    total_patents: data.total_patents,
                    match_count: data.match_count,
                    uncertain_count: data.uncertain_count,
                    mismatch_count: data.mismatch_count,
                  },
                  timestamp: new Date().toISOString(),
                },
              });
            } else if (controller) {
              // その他のイベントはそのまま送信
              await sendSSEMessage(controller, {
                type: "progress",
                data,
              });
            }

            // 完了イベントの場合、DBを更新
            if (data.type === "completed") {
              await globalPrisma.patentWhitespaceV2Task.update({
                where: {
                  patentWhitespaceV2TaskId: task.patentWhitespaceV2TaskId,
                },
                data: {
                  status: PatentWhitespaceV2Status.STEP2_COMPLETED,
                  detailedComparisonTable: data.detailed_comparison_table
                    ? (data.detailed_comparison_table as unknown as Prisma.InputJsonValue)
                    : Prisma.JsonNull,
                  totalPatents: data.total_patents || null,
                  matchCount: data.match_count || null,
                  uncertainCount: data.uncertain_count || null,
                  mismatchCount: data.mismatch_count || null,
                },
              });

              console.log(
                `Step2: 詳細リスト生成完了: taskId=${taskId}, totalPatents=${data.total_patents}`
              );

              // Step2完了メッセージを作成
              try {
                const completionMessage = `詳細リスト生成が完了しました。\n\n📊 分析結果:\n- 対象特許数: ${
                  data.total_patents || 0
                }件\n- 一致（○）: ${data.match_count || 0}件\n- 不確実（△）: ${
                  data.uncertain_count || 0
                }件\n- 不一致（×）: ${data.mismatch_count || 0}件`;

                await globalPrisma.message.create({
                  data: {
                    userId: task.userId,
                    threadId: task.threadId,
                    sender: Sender.AI,
                    content: completionMessage,
                    agentType: AIAgentType.PATENT_WHITESPACE_V2,
                    relatedTaskId: taskId,
                  },
                });

                // スレッドの更新日時を更新
                await globalPrisma.thread.update({
                  where: { threadId: task.threadId },
                  data: { updatedAt: new Date() },
                });

                console.log(
                  `Step2: 完了メッセージ作成成功: taskId=${taskId}, threadId=${task.threadId}`
                );
              } catch (messageError) {
                console.error(
                  `Step2: 完了メッセージ作成エラー: taskId=${taskId}`,
                  messageError
                );
                // メッセージ作成に失敗しても処理は継続
              }
            }

            // エラーイベントの場合、DBを更新（ただし、完了イベントが既に来ている場合はスキップ）
            if (data.type === "error") {
              // 完了イベントが既に処理されている場合は、エラーを無視
              const currentTask =
                await globalPrisma.patentWhitespaceV2Task.findUnique({
                  where: {
                    patentWhitespaceV2TaskId: task.patentWhitespaceV2TaskId,
                  },
                });

              if (
                currentTask?.status !== PatentWhitespaceV2Status.STEP2_COMPLETED
              ) {
                await globalPrisma.patentWhitespaceV2Task.update({
                  where: {
                    patentWhitespaceV2TaskId: task.patentWhitespaceV2TaskId,
                  },
                  data: {
                    status: PatentWhitespaceV2Status.ERROR,
                    errorMessage: data.message || "Unknown error",
                  },
                });

                console.error(
                  `Step2: 詳細リスト生成エラー: taskId=${taskId}, error=${data.message}`
                );
              } else {
                console.warn(
                  `Step2: エラーイベントを受信しましたが、既に完了しているため無視: taskId=${taskId}, error=${data.message}`
                );
              }
            }
          } catch (e) {
            console.error("Failed to parse SSE data:", e);
          }
        }
      }
    }
  } catch (error) {
    console.error("Step2 execution error:", error);
    throw error;
  }
};

/**
 * SSE接続を開始する
 */
export const startSSEConnection = (
  threadId: string
): ReadableStream<Uint8Array> => {
  return new ReadableStream({
    start(controller) {
      sseConnections.set(threadId, controller);
      console.log(`SSE connection started: threadId=${threadId}`);
    },
    cancel() {
      sseConnections.delete(threadId);
      console.log(`SSE connection closed: threadId=${threadId}`);
    },
  });
};

/**
 * 進捗情報を取得する
 */
export const getProgress = (taskId: string): unknown[] => {
  return progressStore.get(taskId) || [];
};

/**
 * AI Agent Serverから進捗を受信
 */
export const receiveProgress = async (threadId: string, progress: unknown) => {
  const controller = sseConnections.get(threadId);
  if (controller) {
    await sendSSEMessage(controller, {
      type: "progress",
      data: progress,
    });
  }
};

/**
 * 進捗履歴を取得
 */
export const getProgressHistory = async (
  threadId: string
): Promise<unknown[]> => {
  // スレッドIDに関連するすべてのタスクの進捗を取得
  const tasks = await globalPrisma.patentWhitespaceV2Task.findMany({
    where: { threadId },
    orderBy: { createdAt: "desc" },
  });

  const allProgress: unknown[] = [];
  for (const task of tasks) {
    const taskProgress = progressStore.get(task.taskId);
    if (taskProgress) {
      allProgress.push(...taskProgress);
    }
  }

  return allProgress;
};

/**
 * 進捗をクリア
 */
export const clearProgress = async (threadId: string) => {
  // スレッドIDに関連するすべてのタスクの進捗をクリア
  const tasks = await globalPrisma.patentWhitespaceV2Task.findMany({
    where: { threadId },
  });
  tasks.forEach((task) => {
    progressStore.delete(task.taskId);
  });
};

/**
 * スレッドIDから特許ホワイトスペース Ver.2 タスク一覧を取得
 */
export const getPatentWhitespaceV2TasksByThreadId = async (
  threadId: string
) => {
  try {
    const tasks = await globalPrisma.patentWhitespaceV2Task.findMany({
      where: { threadId },
      orderBy: { createdAt: "desc" },
    });

    return tasks.map((task) => ({
      patentWhitespaceV2TaskId: task.patentWhitespaceV2TaskId,
      threadId: task.threadId,
      userId: task.userId,
      taskId: task.taskId,
      provisionalClaims: task.provisionalClaims,
      status: task.status,
      comparisonTable: task.comparisonTable,
      totalCount: task.totalCount,
      detailedComparisonTable: task.detailedComparisonTable,
      totalPatents: task.totalPatents,
      matchCount: task.matchCount,
      uncertainCount: task.uncertainCount,
      mismatchCount: task.mismatchCount,
      errorMessage: task.errorMessage,
      errorDetails: task.errorDetails,
      processingTimeMs: task.processingTimeMs,
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
    }));
  } catch (error) {
    console.error("特許ホワイトスペース Ver.2 タスク取得エラー:", error);
    throw error;
  }
};

/**
 * タスクIDから特許ホワイトスペース Ver.2 タスクを取得
 */
export const getPatentWhitespaceV2TaskByTaskId = async (taskId: string) => {
  try {
    const task = await globalPrisma.patentWhitespaceV2Task.findUnique({
      where: { taskId },
    });

    if (!task) {
      return null;
    }

    return {
      patentWhitespaceV2TaskId: task.patentWhitespaceV2TaskId,
      threadId: task.threadId,
      userId: task.userId,
      taskId: task.taskId,
      provisionalClaims: task.provisionalClaims,
      status: task.status,
      comparisonTable: task.comparisonTable,
      totalCount: task.totalCount,
      detailedComparisonTable: task.detailedComparisonTable,
      totalPatents: task.totalPatents,
      matchCount: task.matchCount,
      uncertainCount: task.uncertainCount,
      mismatchCount: task.mismatchCount,
      errorMessage: task.errorMessage,
      errorDetails: task.errorDetails,
      processingTimeMs: task.processingTimeMs,
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
    };
  } catch (error) {
    console.error("特許ホワイトスペース Ver.2 タスク取得エラー:", error);
    throw error;
  }
};
