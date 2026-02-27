import { globalPrisma } from "../libs/dbClient.js";
import { PatentWhitespaceStatus, Prisma } from "@prisma/client";
import { Agent } from "undici";
import { Sender } from "../types/enum/Sender.js";
import { AIAgentType } from "../types/enum/AIAgentType.js";

// AI Agent Server URL
const AI_AGENT_SERVER_URL =
  process.env.AI_AGENT_SERVER_URL || "http://localhost:8222";

/**
 * 対比表のクレーム詳細の型
 */
interface ClaimDetail {
  claim_number: string;
  product_match?: string;
  novelty_assessment?: string;
  rationale: string;
}

/**
 * 対比表の型
 */
interface ComparisonTable {
  comparison_id: string;
  patent_number: string;
  patent_title: string;
  claim_details: ClaimDetail[];
}

/**
 * 新規性評価アイテムの型
 */
interface NoveltyAnalysisItem {
  patent_number: string;
  novelty_score: number;
  comparison_tables: ComparisonTable[];
}

/**
 * 新規性評価結果の型
 */
interface NoveltyAnalysisResult {
  items: NoveltyAnalysisItem[];
  total_patents?: number;
  high_novelty_count?: number;
  low_novelty_count?: number;
}

/**
 * 類似特許の型
 */
interface SimilarPatent {
  patent_number: string;
  title?: string;
  similarity_score?: number;
}

/**
 * 類似特許検索結果の型
 */
interface SimilarPatentsResult {
  patents: SimilarPatent[];
  total_count: number;
}

/**
 * Patent Whitespace進捗情報の型
 */
export interface PatentWhitespaceProgress {
  taskId: string;
  phase:
    | "PHASE1_SEARCHING"
    | "PHASE1_COMPLETED"
    | "PHASE2_PROCESSING"
    | "COMPLETED"
    | "ERROR";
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
  result?: NoveltyAnalysisResult;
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
const progressStore = new Map<string, PatentWhitespaceProgress[]>();

/**
 * SSEメッセージを送信する
 */
const sendSSEMessage = async (
  controller: ReadableStreamDefaultController<Uint8Array>,
  message: { type: string; data: PatentWhitespaceProgress }
) => {
  const encoder = new TextEncoder();
  const data = `data: ${JSON.stringify(message)}\n\n`;
  controller.enqueue(encoder.encode(data));
};

/**
 * Phase 1: 類似特許探索結果の型
 */
export interface WhitespaceSearchResult {
  status: "phase1_completed" | "error";
  message: string;
  taskId: string;
  threadId: string;
  similarPatents?: SimilarPatentsResult;
  totalCount?: number;
  errorMessage?: string;
}

/**
 * Phase 2: 新規性評価結果の型
 */
export interface WhitespaceClearanceResult {
  status: "completed" | "error";
  message: string;
  taskId: string;
  threadId: string;
  noveltyAnalysis?: NoveltyAnalysisResult;
  totalPatents?: number;
  highNoveltyCount?: number;
  lowNoveltyCount?: number;
  errorMessage?: string;
}

/**
 * Phase 1: 類似特許探索を実行する（同期処理）
 */
export const executeWhitespaceSearch = async (
  threadId: string,
  userId: string,
  provisionalClaims: string[]
): Promise<WhitespaceSearchResult> => {
  try {
    // タスクIDを生成
    const taskId = `patent_whitespace_${Date.now()}`;

    // PatentWhitespaceTaskをDBに作成
    const task = await globalPrisma.patentWhitespaceTask.create({
      data: {
        threadId,
        userId,
        taskId,
        provisionalClaims,
        status: PatentWhitespaceStatus.PHASE1_SEARCHING,
      },
    });

    console.log(
      `Phase 1: 類似特許探索開始: threadId=${threadId}, taskId=${taskId}, claims=${provisionalClaims.length}`
    );

    // AI Agent ServerのPhase 1 APIを呼び出し（同期処理）
    // タイムアウト設定: 10分（類似特許探索の長時間処理に対応）
    const response = await fetch(
      `${AI_AGENT_SERVER_URL}/patent-whitespace/search`,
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
          enable_reranking: true,
          reranking_count: 100,
        }),
        signal: AbortSignal.timeout(600000), // 10分 = 600000ms
      }
    );

    if (!response.ok) {
      const errorText = await response.text();
      const errorMessage = `AI Agent Server API call failed: ${response.status} - ${errorText}`;

      // エラーステータスに更新
      await globalPrisma.patentWhitespaceTask.update({
        where: {
          patentWhitespaceTaskId: task.patentWhitespaceTaskId,
        },
        data: {
          status: PatentWhitespaceStatus.ERROR,
          errorMessage,
        },
      });

      throw new Error(errorMessage);
    }

    const result: WhitespaceSearchResult = await response.json();

    // 結果をDBに保存
    if (result.status === "phase1_completed") {
      await globalPrisma.patentWhitespaceTask.update({
        where: {
          patentWhitespaceTaskId: task.patentWhitespaceTaskId,
        },
        data: {
          status: PatentWhitespaceStatus.PHASE1_COMPLETED,
          similarPatents: result.similarPatents
            ? (result.similarPatents as unknown as Prisma.InputJsonValue)
            : Prisma.JsonNull,
          totalCount: result.totalCount || null,
        },
      });

      console.log(
        `Phase 1: 類似特許探索完了: threadId=${threadId}, taskId=${taskId}, ` +
          `totalCount=${result.totalCount}`
      );
    } else {
      // エラーの場合
      await globalPrisma.patentWhitespaceTask.update({
        where: {
          patentWhitespaceTaskId: task.patentWhitespaceTaskId,
        },
        data: {
          status: PatentWhitespaceStatus.ERROR,
          errorMessage: result.errorMessage || "Unknown error",
        },
      });

      console.error(
        `Phase 1: 類似特許探索エラー: threadId=${threadId}, taskId=${taskId}, error=${result.errorMessage}`
      );
    }

    return result;
  } catch (error) {
    console.error("Phase 1: 類似特許探索に失敗しました:", error);
    throw error;
  }
};

/**
 * Phase 2: 新規性評価を実行する（同期処理）
 */
export const executeWhitespaceClearance = async (
  taskId: string,
  provisionalClaims: string[],
  targetPatentNumbers: string[]
): Promise<WhitespaceClearanceResult> => {
  try {
    // タスクを取得
    const task = await globalPrisma.patentWhitespaceTask.findUnique({
      where: { taskId },
    });

    if (!task) {
      throw new Error(`タスクが見つかりませんでした: ${taskId}`);
    }

    // ステータスを更新
    await globalPrisma.patentWhitespaceTask.update({
      where: {
        patentWhitespaceTaskId: task.patentWhitespaceTaskId,
      },
      data: {
        status: PatentWhitespaceStatus.PHASE2_PROCESSING,
      },
    });

    console.log(
      `Phase 2: 新規性評価開始: threadId=${task.threadId}, taskId=${taskId}, targetPatents=${targetPatentNumbers.length}`
    );

    // AI Agent ServerのPhase 2 APIを呼び出し（同期処理）
    // タイムアウト: 30分（バッチ処理対応）
    const response = await fetch(
      `${AI_AGENT_SERVER_URL}/patent-whitespace/clearance`,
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
          temperature: 0.1,
        }),
        signal: AbortSignal.timeout(1800000), // 30分 = 1800秒 = 1800000ms
      }
    );

    if (!response.ok) {
      const errorText = await response.text();
      const errorMessage = `AI Agent Server API call failed: ${response.status} - ${errorText}`;

      // エラーステータスに更新
      await globalPrisma.patentWhitespaceTask.update({
        where: {
          patentWhitespaceTaskId: task.patentWhitespaceTaskId,
        },
        data: {
          status: PatentWhitespaceStatus.ERROR,
          errorMessage,
        },
      });

      throw new Error(errorMessage);
    }

    const result: WhitespaceClearanceResult = await response.json();

    // 結果をDBに保存
    if (result.status === "completed") {
      const noveltyAnalysis = result.noveltyAnalysis || { items: [] };

      // PatentWhitespaceTask を更新
      await globalPrisma.patentWhitespaceTask.update({
        where: {
          patentWhitespaceTaskId: task.patentWhitespaceTaskId,
        },
        data: {
          status: PatentWhitespaceStatus.COMPLETED,
          noveltyAnalysis: noveltyAnalysis as unknown as Prisma.InputJsonValue,
          totalPatents: result.totalPatents || null,
          highNoveltyCount: result.highNoveltyCount || null,
          lowNoveltyCount: result.lowNoveltyCount || null,
        },
      });

      // PatentWhitespaceTaskDetail を保存
      const items = noveltyAnalysis.items || [];
      for (const item of items) {
        const comparisonTables = item.comparison_tables || [];

        if (comparisonTables.length === 0) {
          console.warn(
            `特許 ${item.patent_number} に comparison_tables がありません`
          );
          continue;
        }

        for (const comparisonTable of comparisonTables) {
          try {
            await globalPrisma.patentWhitespaceTaskDetail.create({
              data: {
                patentWhitespaceTaskId: task.patentWhitespaceTaskId,
                comparisonId: comparisonTable.comparison_id,
                patentNumber: comparisonTable.patent_number,
                patentTitle: comparisonTable.patent_title,
                noveltyScore: item.novelty_score,
                comparisonTableData:
                  comparisonTable as unknown as Prisma.InputJsonValue,
              },
            });
          } catch (error: unknown) {
            // 重複エラーの場合はスキップ
            if (
              error &&
              typeof error === "object" &&
              "code" in error &&
              error.code === "P2002"
            ) {
              console.warn(
                `comparisonId ${comparisonTable.comparison_id} が既に存在します`
              );
              continue;
            }

            // その他のエラー
            throw error;
          }
        }
      }

      console.log(
        `Phase 2: 新規性評価完了: threadId=${task.threadId}, taskId=${taskId}, ` +
          `totalPatents=${result.totalPatents}, highNoveltyCount=${result.highNoveltyCount}`
      );
    } else {
      // エラーの場合
      await globalPrisma.patentWhitespaceTask.update({
        where: {
          patentWhitespaceTaskId: task.patentWhitespaceTaskId,
        },
        data: {
          status: PatentWhitespaceStatus.ERROR,
          errorMessage: result.errorMessage || "Unknown error",
        },
      });

      console.error(
        `Phase 2: 新規性評価エラー: threadId=${task.threadId}, taskId=${taskId}, error=${result.errorMessage}`
      );
    }

    return result;
  } catch (error) {
    console.error("Phase 2: 新規性評価に失敗しました:", error);
    throw error;
  }
};

/**
 * スレッドIDから特許ホワイトスペースタスク一覧を取得
 */
export const getPatentWhitespaceTasksByThreadId = async (threadId: string) => {
  try {
    const tasks = await globalPrisma.patentWhitespaceTask.findMany({
      where: { threadId },
      orderBy: { createdAt: "desc" },
    });

    // デバッグログ追加
    // console.log(`[DEBUG] getPatentWhitespaceTasksByThreadId: threadId=${threadId}, tasks count=${tasks.length}`);
    // tasks.forEach((task, index) => {
    //   console.log(`[DEBUG] Task[${index}]: taskId=${task.taskId}, status=${task.status}`);
    //   console.log(`[DEBUG] Task[${index}]: noveltyAnalysis exists=${task.noveltyAnalysis !== null}`);
    //   if (task.noveltyAnalysis) {
    //     const noveltyData = task.noveltyAnalysis as any;
    //     console.log(`[DEBUG] Task[${index}]: noveltyAnalysis.items length=${noveltyData.items?.length}`);
    //     console.log(`[DEBUG] Task[${index}]: noveltyAnalysis sample=`, JSON.stringify(noveltyData).substring(0, 200));
    //   }
    // });
    return tasks.map((task) => ({
      patentWhitespaceTaskId: task.patentWhitespaceTaskId,
      threadId: task.threadId,
      userId: task.userId,
      taskId: task.taskId,
      provisionalClaims: task.provisionalClaims,
      status: task.status,
      similarPatents: task.similarPatents || undefined,
      totalCount: task.totalCount || undefined,
      noveltyAnalysis: task.noveltyAnalysis || undefined,
      totalPatents: task.totalPatents || undefined,
      highNoveltyCount: task.highNoveltyCount || undefined,
      lowNoveltyCount: task.lowNoveltyCount || undefined,
      errorMessage: task.errorMessage || undefined,
      errorDetails: task.errorDetails || undefined,
      processingTimeMs: task.processingTimeMs || undefined,
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
    }));
  } catch (error) {
    console.error("特許ホワイトスペースタスク取得エラー:", error);
    throw new Error("特許ホワイトスペースタスクの取得に失敗しました");
  }
};

/**
 * タスクIDから特許ホワイトスペースタスクを取得
 */
export const getPatentWhitespaceTaskByTaskId = async (taskId: string) => {
  try {
    const task = await globalPrisma.patentWhitespaceTask.findUnique({
      where: { taskId },
    });

    if (!task) {
      return null;
    }

    return {
      patentWhitespaceTaskId: task.patentWhitespaceTaskId,
      threadId: task.threadId,
      userId: task.userId,
      taskId: task.taskId,
      provisionalClaims: task.provisionalClaims,
      status: task.status,
      similarPatents: task.similarPatents || undefined,
      totalCount: task.totalCount || undefined,
      noveltyAnalysis: task.noveltyAnalysis || undefined,
      totalPatents: task.totalPatents || undefined,
      highNoveltyCount: task.highNoveltyCount || undefined,
      lowNoveltyCount: task.lowNoveltyCount || undefined,
      errorMessage: task.errorMessage || undefined,
      errorDetails: task.errorDetails || undefined,
      processingTimeMs: task.processingTimeMs || undefined,
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
    };
  } catch (error) {
    console.error("特許ホワイトスペースタスク取得エラー:", error);
    throw new Error("特許ホワイトスペースタスクの取得に失敗しました");
  }
};

/**
 * タスクIDから詳細情報一覧を取得
 */
export const getPatentWhitespaceDetailsByTaskId = async (taskId: string) => {
  try {
    // まずタスクを取得
    const task = await globalPrisma.patentWhitespaceTask.findUnique({
      where: { taskId },
    });

    if (!task) {
      throw new Error("タスクが見つかりませんでした");
    }

    // 詳細情報を取得
    const details = await globalPrisma.patentWhitespaceTaskDetail.findMany({
      where: { patentWhitespaceTaskId: task.patentWhitespaceTaskId },
      orderBy: { createdAt: "asc" },
    });

    return details.map((detail) => ({
      patentWhitespaceTaskDetailId: detail.patentWhitespaceTaskDetailId,
      patentWhitespaceTaskId: detail.patentWhitespaceTaskId,
      comparisonId: detail.comparisonId,
      patentNumber: detail.patentNumber,
      patentTitle: detail.patentTitle,
      noveltyScore: detail.noveltyScore,
      comparisonTableData: detail.comparisonTableData,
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
export const getPatentWhitespaceDetailById = async (detailId: string) => {
  try {
    const detail = await globalPrisma.patentWhitespaceTaskDetail.findUnique({
      where: { patentWhitespaceTaskDetailId: detailId },
    });

    if (!detail) {
      return null;
    }

    return {
      patentWhitespaceTaskDetailId: detail.patentWhitespaceTaskDetailId,
      patentWhitespaceTaskId: detail.patentWhitespaceTaskId,
      comparisonId: detail.comparisonId,
      patentNumber: detail.patentNumber,
      patentTitle: detail.patentTitle,
      noveltyScore: detail.noveltyScore,
      comparisonTableData: detail.comparisonTableData,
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
export const getPatentWhitespaceDetailByComparisonId = async (
  comparisonId: string
) => {
  try {
    const detail = await globalPrisma.patentWhitespaceTaskDetail.findUnique({
      where: { comparisonId },
    });

    if (!detail) {
      return null;
    }

    return {
      patentWhitespaceTaskDetailId: detail.patentWhitespaceTaskDetailId,
      patentWhitespaceTaskId: detail.patentWhitespaceTaskId,
      comparisonId: detail.comparisonId,
      patentNumber: detail.patentNumber,
      patentTitle: detail.patentTitle,
      noveltyScore: detail.noveltyScore,
      comparisonTableData: detail.comparisonTableData,
      createdAt: detail.createdAt,
      updatedAt: detail.updatedAt,
    };
  } catch (error) {
    console.error("詳細情報取得エラー:", error);
    throw new Error("詳細情報の取得に失敗しました");
  }
};

/**
 * 進捗を受信してDBに保存・SSEで配信
 */
export const receiveProgress = async (
  threadId: string,
  progress: PatentWhitespaceProgress
) => {
  try {
    // タスクを取得
    const task = await globalPrisma.patentWhitespaceTask.findFirst({
      where: {
        threadId,
        taskId: progress.taskId,
      },
    });

    if (!task) {
      console.warn(`PatentWhitespaceTask not found for thread ${threadId}`);
      return;
    }

    // ステータス更新
    const updateData: Partial<
      Pick<Prisma.PatentWhitespaceTaskUpdateInput, "status" | "errorMessage">
    > = {};

    if (progress.phase === "PHASE1_SEARCHING") {
      updateData.status = PatentWhitespaceStatus.PHASE1_SEARCHING;
    } else if (progress.phase === "PHASE1_COMPLETED") {
      updateData.status = PatentWhitespaceStatus.PHASE1_COMPLETED;
    } else if (progress.phase === "PHASE2_PROCESSING") {
      updateData.status = PatentWhitespaceStatus.PHASE2_PROCESSING;
    } else if (progress.phase === "COMPLETED") {
      // ステータスのみ更新
      // noveltyAnalysisなどの詳細データはexecuteWhitespaceClearance関数のレスポンス処理で更新されるため、
      // ここでは更新しない（DB更新の競合を防ぐため）
      updateData.status = PatentWhitespaceStatus.COMPLETED;
    } else if (progress.phase === "ERROR") {
      updateData.status = PatentWhitespaceStatus.ERROR;
      updateData.errorMessage = progress.error;
    }

    if (Object.keys(updateData).length > 0) {
      await globalPrisma.patentWhitespaceTask.update({
        where: { patentWhitespaceTaskId: task.patentWhitespaceTaskId },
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
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache",
      Connection: "keep-alive",
    },
  });
};

/**
 * 進捗履歴を取得
 */
export const getProgressHistory = async (
  threadId: string
): Promise<PatentWhitespaceProgress[]> => {
  const progress = progressStore.get(threadId);
  return progress || [];
};

/**
 * 進捗をクリア
 */
export const clearProgress = (threadId: string) => {
  progressStore.delete(threadId);
  sseConnections.delete(threadId);
  console.log(`進捗クリア: ${threadId}`);
};

/**
 * Phase 2: 新規性評価をバックグラウンドで実行（SSEストリーミング版）
 */
export const executeWhitespaceClearanceBackground = async (
  taskId: string,
  provisionalClaims: string[],
  targetPatentNumbers: string[]
): Promise<void> => {
  try {
    // タスクを取得
    const task = await globalPrisma.patentWhitespaceTask.findUnique({
      where: { taskId },
    });

    if (!task) {
      throw new Error(`タスクが見つかりませんでした: ${taskId}`);
    }

    // ステータスを更新
    await globalPrisma.patentWhitespaceTask.update({
      where: {
        patentWhitespaceTaskId: task.patentWhitespaceTaskId,
      },
      data: {
        status: PatentWhitespaceStatus.PHASE2_PROCESSING,
      },
    });

    console.log(
      `Phase 2 (SSE Stream): 新規性評価開始: threadId=${task.threadId}, taskId=${taskId}, targetPatents=${targetPatentNumbers.length}`
    );

    // AI Agent ServerのPhase 2 Stream APIを呼び出し
    // タイムアウト設定: undici Agentのdispatcherを使用
    // - headersTimeout: レスポンスヘッダー受信までのタイムアウト（10分）
    // - bodyTimeout: パケット間の遅延タイムアウト（0=無制限、SSEストリーミングに必須）
    const response = await fetch(
      `${AI_AGENT_SERVER_URL}/patent-whitespace/clearance-stream`,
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
          temperature: 0.1,
        }),
        dispatcher: new Agent({
          headersTimeout: 600000, // 10分（レスポンスヘッダー受信まで）
          bodyTimeout: 0, // 無制限（SSEパケット間の遅延をチェックしない）
        }),
      } as RequestInit
    );

    if (!response.ok) {
      const errorText = await response.text();
      const errorMessage = `AI Agent Server Stream API call failed: ${response.status} - ${errorText}`;

      // エラーステータスに更新
      await globalPrisma.patentWhitespaceTask.update({
        where: {
          patentWhitespaceTaskId: task.patentWhitespaceTaskId,
        },
        data: {
          status: PatentWhitespaceStatus.ERROR,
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
          `Phase 2 (SSE Stream): ストリーム終了: threadId=${task.threadId}, taskId=${taskId}`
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

        const dataStr = line.substring(6); // "data: " を削除
        try {
          const event = JSON.parse(dataStr);
          await handleProgressEvent(task, event);
        } catch (parseError) {
          console.error(
            `SSE event parse error: ${parseError}, data: ${dataStr}`
          );
        }
      }
    }

    console.log(
      `Phase 2 (SSE Stream): 処理完了: threadId=${task.threadId}, taskId=${taskId}`
    );
  } catch (error) {
    console.error("Phase 2 (SSE Stream): 処理エラー:", error);

    // タスクを取得してエラーステータスに更新
    const task = await globalPrisma.patentWhitespaceTask.findUnique({
      where: { taskId },
    });

    if (task) {
      await globalPrisma.patentWhitespaceTask.update({
        where: {
          patentWhitespaceTaskId: task.patentWhitespaceTaskId,
        },
        data: {
          status: PatentWhitespaceStatus.ERROR,
          errorMessage: String(error),
        },
      });
    }

    throw error;
  }
};

/**
 * バッチ情報の型
 */
interface BatchInfo {
  total_patents: number;
  batch_size: number;
  batch_count: number;
  current_batch: number;
  processed_patents?: number;
  error?: string;
}

/**
 * SSE イベントを処理してDB更新・進捗通知
 */
const handleProgressEvent = async (
  task: {
    patentWhitespaceTaskId: string;
    taskId: string;
    threadId: string;
    userId: string;
  },
  event: {
    type: string;
    message: string;
    task_id?: string;
    thread_id?: string;
    batch_info?: BatchInfo;
    batch_result?: NoveltyAnalysisResult;
    result?: NoveltyAnalysisResult;
    error?: string;
    progress_percentage?: number;
  }
) => {
  try {
    console.log(
      `Phase 2 SSE Event: type=${event.type}, message=${event.message}`
    );

    // 進捗情報を構築
    const progress: PatentWhitespaceProgress = {
      taskId: event.task_id || task.taskId,
      phase: "PHASE2_PROCESSING",
      message: event.message,
      progress_percentage: event.progress_percentage || 0,
      batch_info: event.batch_info,
      threadId: task.threadId,
      timestamp: new Date().toISOString(),
    };

    switch (event.type) {
      case "connected":
        // 接続確立
        console.log(`SSE接続確立: taskId=${task.taskId}`);
        progress.phase = "PHASE2_PROCESSING";
        break;

      case "batch_start":
        // バッチ処理開始
        console.log(
          `バッチ処理開始: taskId=${task.taskId}, batches=${event.batch_info?.batch_count}`
        );
        progress.phase = "PHASE2_PROCESSING";
        break;

      case "batch_progress":
        // バッチ進行中
        console.log(
          `バッチ進行中: taskId=${task.taskId}, batch=${event.batch_info?.current_batch}/${event.batch_info?.batch_count}`
        );
        progress.phase = "PHASE2_PROCESSING";
        break;

      case "batch_complete":
        // バッチ完了
        console.log(
          `バッチ完了: taskId=${task.taskId}, batch=${event.batch_info?.current_batch}/${event.batch_info?.batch_count}`
        );
        progress.phase = "PHASE2_PROCESSING";
        break;

      case "batch_error":
        // バッチエラー
        console.error(
          `バッチエラー: taskId=${task.taskId}, error=${event.batch_info?.error}`
        );
        progress.phase = "PHASE2_PROCESSING";
        progress.error = event.batch_info?.error;
        break;

      case "complete": {
        // 完了
        console.log(
          `Phase 2 完了: taskId=${task.taskId}, totalPatents=${event.result?.total_patents}`
        );
        progress.phase = "COMPLETED";
        progress.result = event.result;

        // DB更新: COMPLETED ステータス
        const noveltyAnalysis = event.result || { items: [] };
        await globalPrisma.patentWhitespaceTask.update({
          where: {
            patentWhitespaceTaskId: task.patentWhitespaceTaskId,
          },
          data: {
            status: PatentWhitespaceStatus.COMPLETED,
            noveltyAnalysis:
              noveltyAnalysis as unknown as Prisma.InputJsonValue,
            totalPatents: event.result?.total_patents || null,
            highNoveltyCount: event.result?.high_novelty_count || null,
            lowNoveltyCount: event.result?.low_novelty_count || null,
          },
        });

        // PatentWhitespaceTaskDetail を保存
        const items = noveltyAnalysis.items || [];
        for (const item of items) {
          const comparisonTables = item.comparison_tables || [];

          if (comparisonTables.length === 0) {
            console.warn(
              `特許 ${item.patent_number} に comparison_tables がありません`
            );
            continue;
          }

          for (const comparisonTable of comparisonTables) {
            try {
              await globalPrisma.patentWhitespaceTaskDetail.create({
                data: {
                  patentWhitespaceTaskId: task.patentWhitespaceTaskId,
                  comparisonId: comparisonTable.comparison_id,
                  patentNumber: comparisonTable.patent_number,
                  patentTitle: comparisonTable.patent_title,
                  noveltyScore: item.novelty_score,
                  comparisonTableData:
                    comparisonTable as unknown as Prisma.InputJsonValue,
                },
              });
            } catch (error: unknown) {
              // 重複エラーの場合はスキップ
              if (
                error &&
                typeof error === "object" &&
                "code" in error &&
                error.code === "P2002"
              ) {
                console.warn(
                  `comparisonId ${comparisonTable.comparison_id} が既に存在します`
                );
                continue;
              }

              // その他のエラー
              throw error;
            }
          }
        }

        // フェーズ2完了メッセージを作成してDBに保存
        const totalPatents = event.result?.total_patents || 0;
        const highNoveltyCount = event.result?.high_novelty_count || 0;
        const lowNoveltyCount = event.result?.low_novelty_count || 0;

        const aiMessageContent = `新規性評価が完了しました。\n\n📊 分析特許数: ${totalPatents}件\n✅ 高新規性特許数: ${highNoveltyCount}件\n⚠️ 低新規性特許数: ${lowNoveltyCount}件\n\n詳細は対比表をご確認ください。`;

        await globalPrisma.message.create({
          data: {
            userId: task.userId,
            threadId: task.threadId,
            sender: Sender.AI,
            content: aiMessageContent,
            agentType: AIAgentType.PATENT_WHITESPACE,
            relatedTaskId: task.taskId,
          },
        });

        console.log(
          `Phase 2: AI メッセージを作成しました: threadId=${task.threadId}, taskId=${task.taskId}`
        );

        break;
      }

      case "error":
        // エラー
        console.error(
          `Phase 2 エラー: taskId=${task.taskId}, error=${event.error}`
        );
        progress.phase = "ERROR";
        progress.error = event.error;

        // DB更新: ERROR ステータス
        await globalPrisma.patentWhitespaceTask.update({
          where: {
            patentWhitespaceTaskId: task.patentWhitespaceTaskId,
          },
          data: {
            status: PatentWhitespaceStatus.ERROR,
            errorMessage: event.error || "Unknown error",
          },
        });
        break;

      default:
        console.warn(`Unknown event type: ${event.type}`);
    }

    // 進捗をストアに保存
    const existingProgress = progressStore.get(task.threadId) || [];
    existingProgress.push(progress);
    progressStore.set(task.threadId, existingProgress);

    // SSE接続がある場合は進捗を送信
    const sseController = sseConnections.get(task.threadId);
    if (sseController) {
      await sendSSEMessage(sseController, {
        type: "progress",
        data: progress,
      });
    }
  } catch (error) {
    console.error("Progress event handling error:", error);
  }
};
