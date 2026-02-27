import { globalPrisma } from "../libs/dbClient.js";
import { KeywordClearanceStatus, Prisma } from "@prisma/client";
import { randomUUID } from "crypto";
import { Agent } from "undici";
import { receiveProgress } from "./patentClearanceProgress.js";

// AI Agent Server URL
const AI_AGENT_SERVER_URL =
  process.env.AI_AGENT_SERVER_URL || "http://localhost:8222";

/**
 * キーワード特許クリアランス分析結果の型
 */
export interface KeywordClearanceResult {
  status: "completed" | "error";
  message: string;
  taskId: string;
  threadId: string;
  summaryTable?: unknown; // 対比表（サマリー表）データ（JSON形式）
  claimEvaluations?: unknown; // 請求項・構成要件ごとの評価リスト（JSON形式）
  totalPatents?: number;
  matchCount?: number;
  uncertainCount?: number;
  mismatchCount?: number;
  errorMessage?: string;
}

/**
 * キーワード特許クリアランス分析を実行する（同期処理）
 */
export const executeKeywordClearance = async (
  threadId: string,
  userId: string,
  inventionClaims: string,
  keywords: unknown[],
  targetPatentNumbers: string[],
  useTargetPatents: boolean = false,
  csvFileName?: string
): Promise<KeywordClearanceResult> => {
  try {
    // タスクIDを生成
    const taskId = `keyword_clearance_${Date.now()}`;

    // useTargetPatentsがfalseの場合、targetPatentNumbersを空にしてベクトル検索を実行
    const actualTargetPatentNumbers = useTargetPatents
      ? targetPatentNumbers
      : [];

    // KeywordClearanceTaskをDBに作成
    const task = await globalPrisma.keywordClearanceTask.create({
      data: {
        threadId,
        userId,
        taskId,
        keywords: keywords as unknown as Prisma.InputJsonValue,
        targetPatentNumbers: actualTargetPatentNumbers,
        csvFileName: useTargetPatents ? csvFileName : null,
        status: KeywordClearanceStatus.PROCESSING,
      },
    });

    const searchMode = useTargetPatents ? "CSV指定" : "ベクトル検索";
    console.log(
      `キーワード特許クリアランス分析開始: threadId=${threadId}, taskId=${taskId}, ` +
        `searchMode=${searchMode}, targetPatents=${actualTargetPatentNumbers.length}, keywords=${keywords.length}`
    );

    // AI Agent ServerのKeyword Clearance APIを呼び出し（同期処理）
    // タイムアウト設定: 30分（キーワード特許クリアランス処理の長時間実行に対応）
    const response = await fetch(
      `${AI_AGENT_SERVER_URL}/keyword-clearance/execute`,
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
          keywords: keywords,
          target_patent_numbers: actualTargetPatentNumbers,
          use_target_patents: useTargetPatents,
          temperature: 0.1,
        }),
        signal: AbortSignal.timeout(1800000), // 30分 = 1800000ms
      }
    );

    if (!response.ok) {
      const errorText = await response.text();
      const errorMessage = `AI Agent Server API call failed: ${response.status} - ${errorText}`;

      // エラーステータスに更新
      await globalPrisma.keywordClearanceTask.update({
        where: {
          keywordClearanceTaskId: task.keywordClearanceTaskId,
        },
        data: {
          status: KeywordClearanceStatus.ERROR,
          errorMessage,
        },
      });

      throw new Error(errorMessage);
    }

    const result: KeywordClearanceResult = await response.json();

    // 結果をDBに保存
    if (result.status === "completed") {
      const summaryTable = result.summaryTable || [];
      const claimEvaluations = result.claimEvaluations || [];

      // comparisonIdマッピングを作成
      const comparisonIdMap = new Map<string, string>();

      // summaryTableの各アイテムにcomparisonIdを追加
      const enrichedSummaryTable = (summaryTable as unknown[]).map(
        (item: unknown) => {
          const itemObj = item as Record<string, unknown>;
          const comparisonId = randomUUID();
          const patentKey =
            (itemObj.patent_number as string) ||
            (itemObj.patent_code as string) ||
            "";
          comparisonIdMap.set(patentKey, comparisonId);

          return {
            ...itemObj,
            comparison_id: comparisonId, // comparisonIdを追加
          };
        }
      );

      // KeywordClearanceTask を更新（enrichedSummaryTableを保存）
      await globalPrisma.keywordClearanceTask.update({
        where: {
          keywordClearanceTaskId: task.keywordClearanceTaskId,
        },
        data: {
          status: KeywordClearanceStatus.COMPLETED,
          summaryTable:
            enrichedSummaryTable as unknown as Prisma.InputJsonValue, // comparison_id付き
          claimEvaluations:
            claimEvaluations as unknown as Prisma.InputJsonValue, // JSONデータ
          totalPatents: result.totalPatents || null,
          matchCount: result.matchCount || null,
          uncertainCount: result.uncertainCount || null,
          mismatchCount: result.mismatchCount || null,
        },
      });

      // KeywordClearanceTaskDetail を保存（comparisonIdMapを使用）
      for (const item of summaryTable as unknown[]) {
        try {
          const itemObj = item as Record<string, unknown>;
          const patentKey =
            (itemObj.patent_number as string) ||
            (itemObj.patent_code as string) ||
            "";
          const comparisonId = comparisonIdMap.get(patentKey);

          if (!comparisonId) {
            console.warn(`comparisonId not found for patent: ${patentKey}`);
            continue;
          }

          // この特許に関連するclaimEvaluationsを抽出
          const relatedClaimDetails = Array.isArray(claimEvaluations)
            ? (claimEvaluations as unknown[]).filter((claim: unknown) => {
                const claimObj = claim as Record<string, unknown>;
                return (
                  claimObj.patent_number === itemObj.patent_number ||
                  claimObj.patent_code === itemObj.patent_code
                );
              })
            : [];

          // matchedKeywordsとmatchedLocationsをstring[]に変換
          const matchedKeywords = Array.isArray(itemObj.matched_keywords)
            ? (itemObj.matched_keywords as unknown[]).map((k) => String(k))
            : [];
          const matchedLocations = Array.isArray(itemObj.matched_locations)
            ? (itemObj.matched_locations as unknown[]).map((l) => String(l))
            : [];

          await globalPrisma.keywordClearanceTaskDetail.create({
            data: {
              keywordClearanceTaskId: task.keywordClearanceTaskId,
              comparisonId, // マップから取得したcomparisonId
              patentNumber: (itemObj.patent_number as string) || "",
              patentTitle: (itemObj.patent_title as string) || "",
              overallJudgment: (itemObj.overall_judgment as string) || "",
              judgmentReason: (itemObj.judgment_reason as string) || "",
              importanceScore: (itemObj.importance_score as number) || 0,
              matchedKeywords,
              matchedLocations,
              googlePatentsUrl:
                (itemObj.google_patents_url as string | null) || null,
              claimDetails:
                relatedClaimDetails as unknown as Prisma.InputJsonValue, // JSON
            },
          });
        } catch (error: unknown) {
          // 重複エラーの場合はスキップ
          const prismaError = error as { code?: string };
          if (prismaError.code === "P2002") {
            const itemObj = item as Record<string, unknown>;
            console.warn(
              `comparisonId が既に存在します: patent_number=${itemObj.patent_number}`
            );
            continue;
          }

          // その他のエラー
          const itemObj = item as Record<string, unknown>;
          console.error(
            `KeywordClearanceTaskDetail作成エラー: patent_number=${itemObj.patent_number}`,
            error
          );
          // エラーが発生してもスキップして続行
        }
      }

      console.log(
        `キーワード特許クリアランス分析完了: threadId=${threadId}, taskId=${taskId}, ` +
          `totalPatents=${result.totalPatents}, matchCount=${result.matchCount}, ` +
          `uncertainCount=${result.uncertainCount}, mismatchCount=${result.mismatchCount}, ` +
          `detailRecords=${
            Array.isArray(summaryTable) ? summaryTable.length : 0
          }`
      );
    } else {
      // エラーの場合
      await globalPrisma.keywordClearanceTask.update({
        where: {
          keywordClearanceTaskId: task.keywordClearanceTaskId,
        },
        data: {
          status: KeywordClearanceStatus.ERROR,
          errorMessage: result.errorMessage || "Unknown error",
        },
      });

      console.error(
        `キーワード特許クリアランス分析エラー: threadId=${threadId}, taskId=${taskId}, error=${result.errorMessage}`
      );
    }

    return result;
  } catch (error) {
    console.error("キーワード特許クリアランス分析に失敗しました:", error);
    throw error;
  }
};

/**
 * スレッドIDからキーワード特許クリアランスタスク一覧を取得
 */
export const getKeywordClearanceTasksByThreadId = async (threadId: string) => {
  try {
    const tasks = await globalPrisma.keywordClearanceTask.findMany({
      where: { threadId },
      orderBy: { createdAt: "desc" },
    });

    return tasks.map((task) => ({
      keywordClearanceTaskId: task.keywordClearanceTaskId,
      threadId: task.threadId,
      userId: task.userId,
      taskId: task.taskId,
      keywords: task.keywords,
      targetPatentNumbers: task.targetPatentNumbers,
      csvFileName: task.csvFileName || undefined,
      status: task.status,
      summaryTable: task.summaryTable || undefined,
      claimEvaluations: task.claimEvaluations || undefined,
      totalPatents: task.totalPatents || undefined,
      matchCount: task.matchCount || undefined,
      uncertainCount: task.uncertainCount || undefined,
      mismatchCount: task.mismatchCount || undefined,
      errorMessage: task.errorMessage || undefined,
      errorDetails: task.errorDetails || undefined,
      processingTimeMs: task.processingTimeMs || undefined,
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
    }));
  } catch (error) {
    console.error("キーワード特許クリアランスタスク取得エラー:", error);
    throw new Error("キーワード特許クリアランスタスクの取得に失敗しました");
  }
};

/**
 * タスクIDからキーワード特許クリアランスタスクを取得
 */
export const getKeywordClearanceTaskByTaskId = async (taskId: string) => {
  try {
    const task = await globalPrisma.keywordClearanceTask.findUnique({
      where: { taskId },
    });

    if (!task) {
      return null;
    }

    return {
      keywordClearanceTaskId: task.keywordClearanceTaskId,
      threadId: task.threadId,
      userId: task.userId,
      taskId: task.taskId,
      keywords: task.keywords,
      targetPatentNumbers: task.targetPatentNumbers,
      csvFileName: task.csvFileName || undefined,
      status: task.status,
      summaryTable: task.summaryTable || undefined,
      claimEvaluations: task.claimEvaluations || undefined,
      totalPatents: task.totalPatents || undefined,
      matchCount: task.matchCount || undefined,
      uncertainCount: task.uncertainCount || undefined,
      mismatchCount: task.mismatchCount || undefined,
      errorMessage: task.errorMessage || undefined,
      errorDetails: task.errorDetails || undefined,
      processingTimeMs: task.processingTimeMs || undefined,
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
    };
  } catch (error) {
    console.error("キーワード特許クリアランスタスク取得エラー:", error);
    throw new Error("キーワード特許クリアランスタスクの取得に失敗しました");
  }
};

/**
 * タスクIDから詳細情報一覧を取得
 */
export const getKeywordClearanceDetailsByTaskId = async (taskId: string) => {
  try {
    // まずタスクを取得
    const task = await globalPrisma.keywordClearanceTask.findUnique({
      where: { taskId },
    });

    if (!task) {
      throw new Error("タスクが見つかりませんでした");
    }

    // 詳細情報を取得
    const details = await globalPrisma.keywordClearanceTaskDetail.findMany({
      where: { keywordClearanceTaskId: task.keywordClearanceTaskId },
      orderBy: { createdAt: "asc" },
    });

    return details.map((detail) => ({
      keywordClearanceTaskDetailId: detail.keywordClearanceTaskDetailId,
      keywordClearanceTaskId: detail.keywordClearanceTaskId,
      comparisonId: detail.comparisonId,
      patentNumber: detail.patentNumber,
      patentTitle: detail.patentTitle,
      overallJudgment: detail.overallJudgment,
      judgmentReason: detail.judgmentReason,
      importanceScore: detail.importanceScore,
      matchedKeywords: detail.matchedKeywords,
      matchedLocations: detail.matchedLocations,
      googlePatentsUrl: detail.googlePatentsUrl || undefined,
      claimDetails: detail.claimDetails,
      createdAt: detail.createdAt,
      updatedAt: detail.updatedAt,
    }));
  } catch (error) {
    console.error("キーワード特許クリアランス詳細情報取得エラー:", error);
    throw new Error("詳細情報の取得に失敗しました");
  }
};

/**
 * 詳細情報IDから特定の詳細情報を取得
 */
export const getKeywordClearanceDetailById = async (detailId: string) => {
  try {
    const detail = await globalPrisma.keywordClearanceTaskDetail.findUnique({
      where: { keywordClearanceTaskDetailId: detailId },
    });

    if (!detail) {
      return null;
    }

    return {
      keywordClearanceTaskDetailId: detail.keywordClearanceTaskDetailId,
      keywordClearanceTaskId: detail.keywordClearanceTaskId,
      comparisonId: detail.comparisonId,
      patentNumber: detail.patentNumber,
      patentTitle: detail.patentTitle,
      overallJudgment: detail.overallJudgment,
      judgmentReason: detail.judgmentReason,
      importanceScore: detail.importanceScore,
      matchedKeywords: detail.matchedKeywords,
      matchedLocations: detail.matchedLocations,
      googlePatentsUrl: detail.googlePatentsUrl || undefined,
      claimDetails: detail.claimDetails,
      createdAt: detail.createdAt,
      updatedAt: detail.updatedAt,
    };
  } catch (error) {
    console.error("キーワード特許クリアランス詳細情報取得エラー:", error);
    throw new Error("詳細情報の取得に失敗しました");
  }
};

/**
 * comparisonIdから特定の詳細情報を取得
 */
export const getKeywordClearanceDetailByComparisonId = async (
  comparisonId: string
) => {
  try {
    const detail = await globalPrisma.keywordClearanceTaskDetail.findUnique({
      where: { comparisonId },
    });

    if (!detail) {
      return null;
    }

    return {
      keywordClearanceTaskDetailId: detail.keywordClearanceTaskDetailId,
      keywordClearanceTaskId: detail.keywordClearanceTaskId,
      comparisonId: detail.comparisonId,
      patentNumber: detail.patentNumber,
      patentTitle: detail.patentTitle,
      overallJudgment: detail.overallJudgment,
      judgmentReason: detail.judgmentReason,
      importanceScore: detail.importanceScore,
      matchedKeywords: detail.matchedKeywords,
      matchedLocations: detail.matchedLocations,
      googlePatentsUrl: detail.googlePatentsUrl || undefined,
      claimDetails: detail.claimDetails,
      createdAt: detail.createdAt,
      updatedAt: detail.updatedAt,
    };
  } catch (error) {
    console.error("キーワード特許クリアランス詳細情報取得エラー:", error);
    throw new Error("詳細情報の取得に失敗しました");
  }
};

/**
 * キーワード特許クリアランス分析をバックグラウンドで実行（SSEストリーミング版）
 */
export const executeKeywordClearanceBackground = async (
  threadId: string,
  userId: string,
  taskId: string,
  inventionClaims: string,
  keywords: unknown[],
  targetPatentNumbers: string[]
): Promise<void> => {
  try {
    // タスクを取得
    const task = await globalPrisma.keywordClearanceTask.findUnique({
      where: { taskId },
    });

    if (!task) {
      throw new Error(`タスクが見つかりませんでした: ${taskId}`);
    }

    console.log(
      `Keyword Clearance (SSE Stream): 分析開始: threadId=${threadId}, taskId=${taskId}, ` +
        `targetPatents=${targetPatentNumbers.length}, keywords=${keywords.length}`
    );

    // AI Agent ServerのSSE Stream APIを呼び出し
    const agent = new Agent({
      headersTimeout: 600000, // 10分（レスポンスヘッダー受信まで）
      bodyTimeout: 0, // 無制限（SSEパケット間の遅延をチェックしない）
    });

    const response = await fetch(
      `${AI_AGENT_SERVER_URL}/keyword-clearance/execute-stream`,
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
          keywords: keywords,
          target_patent_numbers: targetPatentNumbers,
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
      await globalPrisma.keywordClearanceTask.update({
        where: {
          keywordClearanceTaskId: task.keywordClearanceTaskId,
        },
        data: {
          status: KeywordClearanceStatus.ERROR,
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
          `Keyword Clearance (SSE Stream): ストリーム終了: threadId=${threadId}, taskId=${taskId}`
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
          await handleKeywordClearanceProgressEvent(task, eventData);
        } catch (parseError) {
          console.error(
            `Keyword Clearance (SSE Stream): イベントパースエラー: ${parseError}`
          );
        }
      }
    }
  } catch (error) {
    console.error("Keyword Clearance バックグラウンド実行エラー:", error);

    // エラーステータスに更新
    try {
      await globalPrisma.keywordClearanceTask.update({
        where: { taskId },
        data: {
          status: KeywordClearanceStatus.ERROR,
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
const handleKeywordClearanceProgressEvent = async (
  task: {
    keywordClearanceTaskId: string;
    threadId: string;
    taskId: string;
  },
  event: Record<string, unknown>
): Promise<void> => {
  const eventType = event.type as string;

  console.log(
    `Keyword Clearance (SSE Stream): イベント受信: type=${eventType}, taskId=${task.taskId}`
  );

  switch (eventType) {
    case "connected":
      console.log(`SSE接続確立: ${task.threadId}`);
      // 接続確立を進捗として通知
      await receiveProgress(task.threadId, {
        taskId: task.taskId,
        phase: "PROCESSING",
        message: (event.message as string) || "キーワード特許クリアランス分析を開始します",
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
      const summaryTable = result.summary_table as Record<string, unknown>[];
      const claimEvaluations = result.claim_evaluations as unknown;
      const totalPatents = result.total_patents as number;
      const matchCount = result.match_count as number;
      const uncertainCount = result.uncertain_count as number;
      const mismatchCount = result.mismatch_count as number;

      // comparisonIdマッピングを作成
      const comparisonIdMap = new Map<string, string>();

      // summaryTableの各アイテムにcomparisonIdを追加
      const enrichedSummaryTable = summaryTable.map(
        (item: Record<string, unknown>) => {
          const comparisonId = randomUUID();
          const patentKey =
            (item.patent_number as string) ||
            (item.patent_code as string) ||
            "";
          comparisonIdMap.set(patentKey, comparisonId);

          return {
            ...item,
            comparison_id: comparisonId, // comparisonIdを追加
          };
        }
      );

      // DB更新（COMPLETED）
      await globalPrisma.keywordClearanceTask.update({
        where: {
          keywordClearanceTaskId: task.keywordClearanceTaskId,
        },
        data: {
          status: KeywordClearanceStatus.COMPLETED,
          summaryTable:
            enrichedSummaryTable as unknown as Prisma.InputJsonValue,
          claimEvaluations: claimEvaluations as unknown as Prisma.InputJsonValue,
          totalPatents: totalPatents || null,
          matchCount: matchCount || null,
          uncertainCount: uncertainCount || null,
          mismatchCount: mismatchCount || null,
        },
      });

      // KeywordClearanceTaskDetail保存（特許ごと）
      await saveKeywordClearanceTaskDetails(
        task.keywordClearanceTaskId,
        summaryTable,
        claimEvaluations,
        comparisonIdMap
      );

      // 完了進捗を通知
      await receiveProgress(task.threadId, {
        taskId: task.taskId,
        phase: "COMPLETED",
        message: `キーワード特許クリアランス分析が完了しました。${totalPatents}件中${matchCount}件の一致可能性あり（○）、${uncertainCount}件の不確実（△）、${mismatchCount}件の不一致（×）の特許が見つかりました。`,
        progress_percentage: 100,
        result: {
          total_patents: totalPatents,
          match_count: matchCount,
          uncertain_count: uncertainCount,
          mismatch_count: mismatchCount,
        },
      });

      console.log(`Keyword Clearance 完了: ${task.taskId}`);
      break;
    }

    case "error": {
      const errorMessage =
        (event.message as string) || "キーワード特許クリアランス分析中にエラーが発生しました";

      // エラーステータスに更新
      await globalPrisma.keywordClearanceTask.update({
        where: {
          keywordClearanceTaskId: task.keywordClearanceTaskId,
        },
        data: {
          status: KeywordClearanceStatus.ERROR,
          errorMessage,
        },
      });

      // エラー進捗を通知
      await receiveProgress(task.threadId, {
        taskId: task.taskId,
        phase: "ERROR",
        message: errorMessage,
        progress_percentage: 0,
      });

      console.error(`Keyword Clearance エラー: ${task.taskId} - ${errorMessage}`);
      break;
    }

    default:
      console.warn(
        `Keyword Clearance: 未知のイベントタイプ: ${eventType}`
      );
      break;
  }
};

/**
 * KeywordClearanceTaskDetail を保存するヘルパー関数
 */
const saveKeywordClearanceTaskDetails = async (
  keywordClearanceTaskId: string,
  summaryTable: Record<string, unknown>[],
  claimEvaluations: unknown,
  comparisonIdMap: Map<string, string>
): Promise<void> => {
  for (const item of summaryTable) {
    try {
      const patentKey =
        (item.patent_number as string) ||
        (item.patent_code as string) ||
        "";
      const comparisonId = comparisonIdMap.get(patentKey);

      if (!comparisonId) {
        console.warn(`comparisonId not found for patent: ${patentKey}`);
        continue;
      }

      // この特許に関連するclaimEvaluationsを抽出
      const relatedClaimDetails = Array.isArray(claimEvaluations)
        ? (claimEvaluations as unknown[]).filter((claim: unknown) => {
            const claimObj = claim as Record<string, unknown>;
            return (
              claimObj.patent_number === item.patent_number ||
              claimObj.patent_code === item.patent_code
            );
          })
        : [];

      // matchedKeywordsとmatchedLocationsをstring[]に変換
      const matchedKeywords = Array.isArray(item.matched_keywords)
        ? (item.matched_keywords as unknown[]).map((k) => String(k))
        : [];
      const matchedLocations = Array.isArray(item.matched_locations)
        ? (item.matched_locations as unknown[]).map((l) => String(l))
        : [];

      await globalPrisma.keywordClearanceTaskDetail.create({
        data: {
          keywordClearanceTaskId,
          comparisonId,
          patentNumber: (item.patent_number as string) || "",
          patentTitle: (item.patent_title as string) || "",
          overallJudgment: (item.overall_judgment as string) || "",
          judgmentReason: (item.judgment_reason as string) || "",
          importanceScore: (item.importance_score as number) || 0,
          matchedKeywords,
          matchedLocations,
          googlePatentsUrl:
            (item.google_patents_url as string | null) || null,
          claimDetails:
            relatedClaimDetails as unknown as Prisma.InputJsonValue,
        },
      });
    } catch (error: unknown) {
      // 重複エラーの場合はスキップ
      const prismaError = error as { code?: string };
      if (prismaError.code === "P2002") {
        console.warn(
          `comparisonId が既に存在します: patent_number=${item.patent_number}`
        );
        continue;
      }

      // その他のエラー
      console.error(
        `KeywordClearanceTaskDetail作成エラー: patent_number=${item.patent_number}`,
        error
      );
      // エラーが発生してもスキップして続行
    }
  }
};
