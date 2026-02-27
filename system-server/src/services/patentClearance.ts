import { globalPrisma } from "../libs/dbClient.js";
import { PatentClearanceStatus, Prisma } from "@prisma/client";
import { Agent } from "undici";
import { receiveProgress } from "./patentClearanceProgress.js";
import { AIAgentType } from "../types/enum/AIAgentType.js";
import { Sender } from "../types/enum/Sender.js";

// AI Agent Server URL
const AI_AGENT_SERVER_URL =
  process.env.AI_AGENT_SERVER_URL || "http://localhost:8222";

/**
 * 特許クリアランス分析結果の型
 */
export interface PatentClearanceResult {
  status: "completed" | "error";
  message: string;
  taskId: string;
  threadId: string;
  analysisResults?: unknown; // JSONデータ ({"items": [...]})
  csvContent?: string; // 後方互換性のため維持
  totalPatents?: number;
  highRiskCount?: number;
  errorMessage?: string;
}

/**
 * 特許クリアランス分析を実行する（同期処理）
 */
export const executePatentClearance = async (
  threadId: string,
  userId: string,
  inventionClaims: string,
  targetPatentNumbers: string[],
  useTargetPatents: boolean = false,
  csvFileName?: string
): Promise<PatentClearanceResult> => {
  try {
    // タスクIDを生成
    const taskId = `patent_clearance_${Date.now()}`;

    // useTargetPatentsがfalseの場合、targetPatentNumbersを空にしてベクトル検索を実行
    const actualTargetPatentNumbers = useTargetPatents
      ? targetPatentNumbers
      : [];

    // PatentClearanceTaskをDBに作成
    const task = await globalPrisma.patentClearanceTask.create({
      data: {
        threadId,
        userId,
        taskId,
        inventionClaims,
        targetPatentNumbers: actualTargetPatentNumbers,
        csvFileName: useTargetPatents ? csvFileName : null,
        status: PatentClearanceStatus.PROCESSING,
      },
    });

    const searchMode = useTargetPatents ? "CSV指定" : "ベクトル検索";
    console.log(
      `特許クリアランス分析開始: threadId=${threadId}, taskId=${taskId}, ` +
        `searchMode=${searchMode}, targetPatents=${actualTargetPatentNumbers.length}`
    );

    // AI Agent ServerのPatent Clearance APIを呼び出し（同期処理）
    // タイムアウト設定: 30分（特許クリアランス処理の長時間実行に対応）
    // Undici Agentを使用してheadersTimeout/bodyTimeoutを設定
    const agent = new Agent({
      headersTimeout: 1800000, // 30分 = 1800000ms
      bodyTimeout: 1800000, // 30分 = 1800000ms
    });

    const response = await fetch(
      `${AI_AGENT_SERVER_URL}/patent-clearance/execute`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          task_id: taskId,
          thread_id: threadId,
          user_id: userId,
          invention_claims: inventionClaims,
          target_patent_numbers: actualTargetPatentNumbers,
          use_target_patents: useTargetPatents,
          temperature: 0.1,
        }),
        // @ts-expect-error - undici Agent型がfetch dispatcherと互換性がある
        dispatcher: agent,
      }
    );

    if (!response.ok) {
      const errorText = await response.text();
      const errorMessage = `AI Agent Server API call failed: ${response.status} - ${errorText}`;

      // エラーステータスに更新
      await globalPrisma.patentClearanceTask.update({
        where: {
          patentClearanceTaskId: task.patentClearanceTaskId,
        },
        data: {
          status: PatentClearanceStatus.ERROR,
          errorMessage,
        },
      });

      throw new Error(errorMessage);
    }

    const result: PatentClearanceResult = await response.json();

    // 結果をDBに保存
    if (result.status === "completed") {
      const analysisResults = result.analysisResults || { items: [] };

      // PatentClearanceTask を更新
      await globalPrisma.patentClearanceTask.update({
        where: {
          patentClearanceTaskId: task.patentClearanceTaskId,
        },
        data: {
          status: PatentClearanceStatus.COMPLETED,
          analysisResults: analysisResults as unknown as Prisma.InputJsonValue, // JSONデータ
          totalPatents: result.totalPatents || null,
          highRiskCount: result.highRiskCount || null,
          csvContent: result.csvContent || null, // オプション（後方互換性）
        },
      });

      // PatentClearanceTaskDetail を保存
      const analysisResultsObj = analysisResults as Record<string, unknown>;
      const items = (analysisResultsObj.items as unknown[]) || [];
      for (const item of items) {
        const itemObj = item as Record<string, unknown>;
        const comparisonTables = (itemObj.comparison_tables as unknown[]) || [];

        if (comparisonTables.length === 0) {
          console.warn(
            `特許 ${itemObj.patent_number} に comparison_tables がありません`
          );
          continue;
        }

        for (const comparisonTable of comparisonTables) {
          try {
            const comparisonTableObj = comparisonTable as Record<
              string,
              unknown
            >;
            await globalPrisma.patentClearanceTaskDetail.create({
              data: {
                patentClearanceTaskId: task.patentClearanceTaskId,
                comparisonId: comparisonTableObj.comparison_id as string,
                patentNumber: comparisonTableObj.patent_number as string,
                patentTitle: comparisonTableObj.patent_title as string,
                infringementScore: itemObj.infringement_score as number,
                summary: itemObj.summary as string,
                googlePatentsUrl:
                  (itemObj.google_patents_url as string | null) || null,
                claimDetails:
                  comparisonTableObj.claim_details as unknown as Prisma.InputJsonValue, // JSON
                overallJudgment: comparisonTableObj.overall_judgment as string,
              },
            });
          } catch (error: unknown) {
            // 重複エラーの場合はスキップ
            const prismaError = error as { code?: string };
            if (prismaError.code === "P2002") {
              const comparisonTableObj = comparisonTable as Record<
                string,
                unknown
              >;
              console.warn(
                `comparisonId ${comparisonTableObj.comparison_id} が既に存在します`
              );
              continue;
            }

            // その他のエラー
            throw error;
          }
        }
      }

      console.log(
        `特許クリアランス分析完了: threadId=${threadId}, taskId=${taskId}, ` +
          `totalPatents=${result.totalPatents}, highRiskCount=${result.highRiskCount}`
      );
    } else {
      // エラーの場合
      await globalPrisma.patentClearanceTask.update({
        where: {
          patentClearanceTaskId: task.patentClearanceTaskId,
        },
        data: {
          status: PatentClearanceStatus.ERROR,
          errorMessage: result.errorMessage || "Unknown error",
        },
      });

      console.error(
        `特許クリアランス分析エラー: threadId=${threadId}, taskId=${taskId}, error=${result.errorMessage}`
      );
    }

    return result;
  } catch (error) {
    console.error("特許クリアランス分析に失敗しました:", error);
    throw error;
  }
};

/**
 * スレッドIDから特許クリアランスタスク一覧を取得
 */
export const getPatentClearanceTasksByThreadId = async (threadId: string) => {
  try {
    const tasks = await globalPrisma.patentClearanceTask.findMany({
      where: { threadId },
      orderBy: { createdAt: "desc" },
    });

    return tasks.map((task) => ({
      patentClearanceTaskId: task.patentClearanceTaskId,
      threadId: task.threadId,
      userId: task.userId,
      taskId: task.taskId,
      inventionClaims: task.inventionClaims,
      targetPatentNumbers: task.targetPatentNumbers,
      csvFileName: task.csvFileName || undefined,
      status: task.status,
      csvContent: task.csvContent || undefined,
      totalPatents: task.totalPatents || undefined,
      highRiskCount: task.highRiskCount || undefined,
      analysisResults: task.analysisResults || undefined,
      errorMessage: task.errorMessage || undefined,
      errorDetails: task.errorDetails || undefined,
      processingTimeMs: task.processingTimeMs || undefined,
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
    }));
  } catch (error) {
    console.error("特許クリアランスタスク取得エラー:", error);
    throw new Error("特許クリアランスタスクの取得に失敗しました");
  }
};

/**
 * タスクIDから特許クリアランスタスクを取得
 */
export const getPatentClearanceTaskByTaskId = async (taskId: string) => {
  try {
    const task = await globalPrisma.patentClearanceTask.findUnique({
      where: { taskId },
    });

    if (!task) {
      return null;
    }

    return {
      patentClearanceTaskId: task.patentClearanceTaskId,
      threadId: task.threadId,
      userId: task.userId,
      taskId: task.taskId,
      inventionClaims: task.inventionClaims,
      targetPatentNumbers: task.targetPatentNumbers,
      csvFileName: task.csvFileName || undefined,
      status: task.status,
      csvContent: task.csvContent || undefined,
      totalPatents: task.totalPatents || undefined,
      highRiskCount: task.highRiskCount || undefined,
      analysisResults: task.analysisResults || undefined,
      errorMessage: task.errorMessage || undefined,
      errorDetails: task.errorDetails || undefined,
      processingTimeMs: task.processingTimeMs || undefined,
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
    };
  } catch (error) {
    console.error("特許クリアランスタスク取得エラー:", error);
    throw new Error("特許クリアランスタスクの取得に失敗しました");
  }
};

/**
 * タスクIDから詳細情報一覧を取得
 */
export const getPatentClearanceDetailsByTaskId = async (taskId: string) => {
  try {
    // まずタスクを取得
    const task = await globalPrisma.patentClearanceTask.findUnique({
      where: { taskId },
    });

    if (!task) {
      throw new Error("タスクが見つかりませんでした");
    }

    // 詳細情報を取得
    const details = await globalPrisma.patentClearanceTaskDetail.findMany({
      where: { patentClearanceTaskId: task.patentClearanceTaskId },
      orderBy: { createdAt: "asc" },
    });

    return details.map((detail) => ({
      patentClearanceTaskDetailId: detail.patentClearanceTaskDetailId,
      patentClearanceTaskId: detail.patentClearanceTaskId,
      comparisonId: detail.comparisonId,
      patentNumber: detail.patentNumber,
      patentTitle: detail.patentTitle,
      infringementScore: detail.infringementScore,
      summary: detail.summary,
      googlePatentsUrl: detail.googlePatentsUrl || undefined,
      claimDetails: detail.claimDetails,
      overallJudgment: detail.overallJudgment,
      createdAt: detail.createdAt,
      updatedAt: detail.updatedAt,
    }));
  } catch (error) {
    console.error("詳細情報取得エラー:", error);
    throw new Error("詳細情報の取得に失敗しました");
  }
};

/**
 * 詳細情報IDから特定の詳細情報を取得
 */
export const getPatentClearanceDetailById = async (detailId: string) => {
  try {
    const detail = await globalPrisma.patentClearanceTaskDetail.findUnique({
      where: { patentClearanceTaskDetailId: detailId },
    });

    if (!detail) {
      return null;
    }

    return {
      patentClearanceTaskDetailId: detail.patentClearanceTaskDetailId,
      patentClearanceTaskId: detail.patentClearanceTaskId,
      comparisonId: detail.comparisonId,
      patentNumber: detail.patentNumber,
      patentTitle: detail.patentTitle,
      infringementScore: detail.infringementScore,
      summary: detail.summary,
      googlePatentsUrl: detail.googlePatentsUrl || undefined,
      claimDetails: detail.claimDetails,
      overallJudgment: detail.overallJudgment,
      createdAt: detail.createdAt,
      updatedAt: detail.updatedAt,
    };
  } catch (error) {
    console.error("詳細情報取得エラー:", error);
    throw new Error("詳細情報の取得に失敗しました");
  }
};

/**
 * comparisonIdから特定の詳細情報を取得
 */
export const getPatentClearanceDetailByComparisonId = async (
  comparisonId: string
) => {
  try {
    const detail = await globalPrisma.patentClearanceTaskDetail.findUnique({
      where: { comparisonId },
    });

    if (!detail) {
      return null;
    }

    return {
      patentClearanceTaskDetailId: detail.patentClearanceTaskDetailId,
      patentClearanceTaskId: detail.patentClearanceTaskId,
      comparisonId: detail.comparisonId,
      patentNumber: detail.patentNumber,
      patentTitle: detail.patentTitle,
      infringementScore: detail.infringementScore,
      summary: detail.summary,
      googlePatentsUrl: detail.googlePatentsUrl || undefined,
      claimDetails: detail.claimDetails,
      overallJudgment: detail.overallJudgment,
      createdAt: detail.createdAt,
      updatedAt: detail.updatedAt,
    };
  } catch (error) {
    console.error("詳細情報取得エラー:", error);
    throw new Error("詳細情報の取得に失敗しました");
  }
};

/**
 * 特許クリアランス分析をバックグラウンドで実行（SSEストリーミング版）
 */
export const executePatentClearanceBackground = async (
  threadId: string,
  userId: string,
  taskId: string,
  inventionClaims: string,
  targetPatentNumbers: string[],
  useTargetPatents: boolean = false
): Promise<void> => {
  try {
    // タスクを取得
    const task = await globalPrisma.patentClearanceTask.findUnique({
      where: { taskId },
    });

    if (!task) {
      throw new Error(`タスクが見つかりませんでした: ${taskId}`);
    }

    const searchMode = useTargetPatents ? "CSV指定" : "ベクトル検索";
    console.log(
      `Patent Clearance (SSE Stream): 分析開始: threadId=${threadId}, taskId=${taskId}, ` +
        `searchMode=${searchMode}, targetPatents=${targetPatentNumbers.length}`
    );

    // AI Agent ServerのSSE Stream APIを呼び出し
    const agent = new Agent({
      headersTimeout: 600000, // 10分（レスポンスヘッダー受信まで）
      bodyTimeout: 0, // 無制限（SSEパケット間の遅延をチェックしない）
    });

    const response = await fetch(
      `${AI_AGENT_SERVER_URL}/patent-clearance/execute-stream`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          task_id: taskId,
          thread_id: threadId,
          user_id: userId,
          invention_claims: inventionClaims,
          target_patent_numbers: targetPatentNumbers,
          use_target_patents: useTargetPatents,
          temperature: 0.1,
        }),
        // @ts-expect-error - undici Agent型がfetch dispatcherと互換性がある
        dispatcher: agent,
      }
    );

    if (!response.ok) {
      const errorText = await response.text();
      const errorMessage = `AI Agent Server Stream API call failed: ${response.status} - ${errorText}`;

      // エラーステータスに更新
      await globalPrisma.patentClearanceTask.update({
        where: {
          patentClearanceTaskId: task.patentClearanceTaskId,
        },
        data: {
          status: PatentClearanceStatus.ERROR,
          errorMessage,
        },
      });

      throw new Error(errorMessage);
    }

    if (!response.body) {
      throw new Error("Response body is null");
    }

    // SSE ストリームを読み取る
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();

      if (done) {
        console.log(
          `Patent Clearance (SSE Stream): ストリーム終了: threadId=${threadId}, taskId=${taskId}`
        );
        break;
      }

      // バッファに追加
      buffer += decoder.decode(value, { stream: true });

      // SSE イベントをパース (data: {json}\n\n 形式)
      const lines = buffer.split("\n\n");
      buffer = lines.pop() || ""; // 最後の不完全な行をバッファに残す

      for (const line of lines) {
        if (!line.trim() || !line.startsWith("data: ")) continue;

        try {
          const eventData = JSON.parse(line.substring(6));
          await handleClearanceProgressEvent(task, eventData);
        } catch (parseError) {
          console.error(
            `Patent Clearance (SSE Stream): イベントパースエラー: ${parseError}`
          );
        }
      }
    }
  } catch (error) {
    console.error("Patent Clearance バックグラウンド実行エラー:", error);

    // エラーステータスに更新
    try {
      await globalPrisma.patentClearanceTask.update({
        where: { taskId },
        data: {
          status: PatentClearanceStatus.ERROR,
          errorMessage: String(error),
        },
      });
    } catch (updateError) {
      console.error("タスクステータス更新エラー:", updateError);
    }

    throw error;
  }
};

/**
 * SSEイベントを処理してDBを更新
 */
const handleClearanceProgressEvent = async (
  task: {
    patentClearanceTaskId: string;
    threadId: string;
    taskId: string;
  },
  event: Record<string, unknown>
): Promise<void> => {
  const eventType = event.type as string;

  console.log(
    `Patent Clearance (SSE Stream): イベント受信: type=${eventType}, taskId=${task.taskId}`
  );

  switch (eventType) {
    case "connected":
      console.log(`SSE接続確立: ${task.threadId}`);
      // 接続確立を進捗として通知
      await receiveProgress(task.threadId, {
        taskId: task.taskId,
        phase: "PROCESSING",
        message: (event.message as string) || "クリアランス分析を開始します",
        progress_percentage: 0,
      });
      break;

    case "batch_start": {
      console.log(`バッチ処理開始: ${task.threadId}, message=${event.message}`);
      // バッチ開始を進捗として通知
      const batchInfo = event.batch_info as Record<string, unknown> | undefined;
      await receiveProgress(task.threadId, {
        taskId: task.taskId,
        phase: "PROCESSING",
        message: (event.message as string) || "バッチ処理を開始します",
        progress_percentage: 0,
        batch_info: batchInfo
          ? {
              total_patents: (batchInfo.total_patents as number) || 0,
              batch_size: (batchInfo.batch_size as number) || 0,
              batch_count: (batchInfo.batch_count as number) || 0,
              current_batch: 0,
              processed_patents: 0,
            }
          : undefined,
      });
      break;
    }

    case "batch_progress": {
      console.log(
        `バッチ進捗: ${task.threadId}, progress=${event.progress_percentage}%`
      );
      // バッチ進捗を進捗として通知
      // 注意: batch_progressイベントにはbatch_infoが含まれていない可能性があるため、
      // 進捗パーセンテージのみを更新
      await receiveProgress(task.threadId, {
        taskId: task.taskId,
        phase: "PROCESSING",
        message:
          (event.message as string) ||
          `バッチ処理進行中... (${event.progress_percentage}%)`,
        progress_percentage: (event.progress_percentage as number) || 0,
        batch_info: event.batch_info
          ? {
              total_patents:
                ((event.batch_info as Record<string, unknown>)
                  .total_patents as number) || 0,
              batch_size:
                ((event.batch_info as Record<string, unknown>)
                  .batch_size as number) || 0,
              batch_count:
                ((event.batch_info as Record<string, unknown>)
                  .batch_count as number) || 0,
              current_batch:
                ((event.batch_info as Record<string, unknown>)
                  .current_batch as number) || 0,
              processed_patents:
                ((event.batch_info as Record<string, unknown>)
                  .processed_patents as number) || 0,
            }
          : undefined,
      });
      break;
    }

    case "complete": {
      const result = event.result as Record<string, unknown>;
      const analysisResults = result.analysis_results as Record<
        string,
        unknown
      >;
      const totalPatents = result.total_patents as number;
      const highRiskCount = result.high_risk_count as number;

      // DB更新（COMPLETED）
      await globalPrisma.patentClearanceTask.update({
        where: {
          patentClearanceTaskId: task.patentClearanceTaskId,
        },
        data: {
          status: PatentClearanceStatus.COMPLETED,
          analysisResults: analysisResults as unknown as Prisma.InputJsonValue,
          totalPatents: totalPatents || null,
          highRiskCount: highRiskCount || null,
        },
      });

      // PatentClearanceTaskDetail保存
      await saveClearanceTaskDetails(
        task.patentClearanceTaskId,
        analysisResults
      );

      // 完了進捗を通知（FrontendのSSE接続に送信）
      await receiveProgress(task.threadId, {
        taskId: task.taskId,
        phase: "COMPLETED",
        message:
          (event.message as string) ||
          `クリアランス分析が完了しました（分析: ${totalPatents}件）`,
        progress_percentage: 100,
        result: {
          analysisResults,
          totalPatents,
          highRiskCount,
        },
      });

      // AIメッセージ自動作成
      await createClearanceAIMessage(task.threadId, task.taskId, {
        totalPatents,
        highRiskCount,
      });

      console.log(
        `Patent Clearance完了: taskId=${task.taskId}, totalPatents=${totalPatents}, highRiskCount=${highRiskCount}`
      );
      break;
    }

    case "error": {
      const errorMessage = event.error as string;

      // エラーステータスに更新
      await globalPrisma.patentClearanceTask.update({
        where: {
          patentClearanceTaskId: task.patentClearanceTaskId,
        },
        data: {
          status: PatentClearanceStatus.ERROR,
          errorMessage: errorMessage || "Unknown error",
        },
      });

      // エラー進捗を通知（FrontendのSSE接続に送信）
      await receiveProgress(task.threadId, {
        taskId: task.taskId,
        phase: "ERROR",
        message:
          (event.message as string) ||
          `クリアランス分析中にエラーが発生しました: ${errorMessage}`,
        progress_percentage: 0,
        error: errorMessage || "Unknown error",
      });

      console.error(
        `Patent Clearanceエラー: taskId=${task.taskId}, error=${errorMessage}`
      );
      break;
    }

    default:
      console.warn(`未知のイベントタイプ: ${eventType}`);
  }
};

/**
 * PatentClearanceTaskDetailを保存
 */
const saveClearanceTaskDetails = async (
  patentClearanceTaskId: string,
  analysisResults: Record<string, unknown>
): Promise<void> => {
  const items = (analysisResults.items as unknown[]) || [];

  for (const item of items) {
    const itemObj = item as Record<string, unknown>;
    const comparisonTables = (itemObj.comparison_tables as unknown[]) || [];

    if (comparisonTables.length === 0) {
      console.warn(
        `特許 ${itemObj.patent_number} に comparison_tables がありません`
      );
      continue;
    }

    for (const comparisonTable of comparisonTables) {
      try {
        const comparisonTableObj = comparisonTable as Record<string, unknown>;
        await globalPrisma.patentClearanceTaskDetail.create({
          data: {
            patentClearanceTaskId,
            comparisonId: comparisonTableObj.comparison_id as string,
            patentNumber: comparisonTableObj.patent_number as string,
            patentTitle: comparisonTableObj.patent_title as string,
            infringementScore: itemObj.infringement_score as number,
            summary: itemObj.summary as string,
            googlePatentsUrl:
              (itemObj.google_patents_url as string | null) || null,
            claimDetails:
              comparisonTableObj.claim_details as unknown as Prisma.InputJsonValue,
            overallJudgment: comparisonTableObj.overall_judgment as string,
          },
        });
      } catch (error: unknown) {
        const prismaError = error as { code?: string };
        if (prismaError.code === "P2002") {
          const comparisonTableObj = comparisonTable as Record<string, unknown>;
          console.warn(
            `comparisonId ${comparisonTableObj.comparison_id} が既に存在します`
          );
          continue;
        }
        throw error;
      }
    }
  }
};

/**
 * AIメッセージを自動作成
 */
const createClearanceAIMessage = async (
  threadId: string,
  taskId: string,
  stats: { totalPatents: number; highRiskCount: number }
): Promise<void> => {
  try {
    const messageContent = `特許クリアランス分析が完了しました。\n\n📊 分析結果:\n- 対象特許数: ${stats.totalPatents}件\n- 高一致性特許: ${stats.highRiskCount}件`;

    // threadIdからuserIdを取得
    const thread = await globalPrisma.thread.findUnique({
      where: { threadId },
      select: { userId: true },
    });

    if (!thread) {
      console.error(`Thread not found: ${threadId}`);
      return;
    }

    await globalPrisma.message.create({
      data: {
        threadId,
        userId: thread.userId,
        sender: Sender.AI,
        content: messageContent,
        agentType: AIAgentType.PATENT_CLEARANCE,
        relatedTaskId: taskId,
      },
    });

    console.log(
      `AIメッセージ自動作成完了: threadId=${threadId}, taskId=${taskId}`
    );
  } catch (error) {
    console.error("AIメッセージ作成エラー:", error);
    // エラーでも処理は継続
  }
};
