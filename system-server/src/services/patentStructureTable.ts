import { globalPrisma } from "../libs/dbClient.js";
import { PatentStructureTableStatus, Prisma } from "@prisma/client";
import type { PatentStructureTableExtractResult } from "../types/entity/PatentStructureTableTask.js";

// AI Agent Server URL
const AI_AGENT_SERVER_URL =
  process.env.AI_AGENT_SERVER_URL || "http://localhost:8222";

/**
 * 画像データを snake_case から camelCase に変換する
 */
const convertImages = (images: unknown[] | undefined): unknown[] => {
  if (!images || !Array.isArray(images)) {
    return [];
  }
  return images.map((img: unknown) => {
    const imgObj = img as Record<string, unknown>;
    return {
      imageData: imgObj.image_data || imgObj.imageData,
      imageFormat: imgObj.image_format || imgObj.imageFormat,
      pageNumber: imgObj.page_number || imgObj.pageNumber,
      positionX: imgObj.position_x || imgObj.positionX,
      positionY: imgObj.position_y || imgObj.positionY,
      width: imgObj.width,
      height: imgObj.height,
      referenceTag: imgObj.reference_tag || imgObj.referenceTag || null,
    };
  });
};

/**
 * snake_case を camelCase に変換する
 */
const convertClaimsToCamelCase = (claims: unknown): unknown => {
  if (!claims || !Array.isArray(claims)) {
    return claims;
  }

  return (claims as unknown[]).map((claim: unknown) => {
    const claimObj = claim as Record<string, unknown>;
    return {
      claimNumber: claimObj.claim_number || claimObj.claimNumber,
      claimItems: (
        (claimObj.claim_items || claimObj.claimItems || []) as unknown[]
      ).map((item: unknown) => {
        const itemObj = item as Record<string, unknown>;
        return {
          itemNumber: itemObj.item_number || itemObj.itemNumber,
          description: itemObj.description,
          referenceNumbers:
            itemObj.reference_numbers || itemObj.referenceNumbers || [],
          images: convertImages(itemObj.images as unknown[]),
        };
      }),
      summary: claimObj.summary,
      images: convertImages(claimObj.images as unknown[]),
    };
  });
};

/**
 * 特許構成表を抽出する（同期処理）
 */
export const extract = async (
  threadId: string,
  userId: string,
  pdfContent: string,
  filename: string
): Promise<PatentStructureTableExtractResult> => {
  try {
    // タスクIDを生成
    const taskId = `patent_structure_table_${Date.now()}`;

    // ファイルサイズを計算（Base64デコード後のサイズ）
    const fileSizeBytes = Math.floor((pdfContent.length * 3) / 4);

    // PatentStructureTableTaskをDBに作成
    const task = await globalPrisma.patentStructureTableTask.create({
      data: {
        threadId,
        userId,
        taskId,
        filename,
        fileSizeBytes,
        status: PatentStructureTableStatus.PROCESSING,
      },
    });

    console.log(
      `Patent Structure Table抽出開始: threadId=${threadId}, taskId=${taskId}, filename=${filename}, size=${fileSizeBytes} bytes`
    );

    // AI Agent ServerのPatent Structure Table APIを呼び出し（同期処理）
    const response = await fetch(
      `${AI_AGENT_SERVER_URL}/patent-structure-table/extract`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          task_id: taskId,
          thread_id: threadId,
          user_id: userId,
          pdf_content: pdfContent,
          filename: filename,
        }),
      }
    );

    if (!response.ok) {
      const errorText = await response.text();
      const errorMessage = `AI Agent Server API call failed: ${response.status} - ${errorText}`;

      // エラーステータスに更新
      await globalPrisma.patentStructureTableTask.update({
        where: {
          patentStructureTableTaskId: task.patentStructureTableTaskId,
        },
        data: {
          status: PatentStructureTableStatus.ERROR,
          errorMessage,
        },
      });

      throw new Error(errorMessage);
    }

    const result: PatentStructureTableExtractResult = await response.json();

    // 結果をDBに保存
    if (result.status === "completed" && result.structuredData) {
      await globalPrisma.patentStructureTableTask.update({
        where: {
          patentStructureTableTaskId: task.patentStructureTableTaskId,
        },
        data: {
          status: PatentStructureTableStatus.COMPLETED,
          patentNumber: result.structuredData.patentNumber,
          title: result.structuredData.title,
          claims: result.structuredData
            .claims as unknown as Prisma.InputJsonValue,
          summary: result.structuredData.summary,
        },
      });

      console.log(
        `Patent Structure Table抽出完了: threadId=${threadId}, taskId=${taskId}, patent=${result.structuredData.patentNumber}`
      );
    } else {
      // エラーの場合
      await globalPrisma.patentStructureTableTask.update({
        where: {
          patentStructureTableTaskId: task.patentStructureTableTaskId,
        },
        data: {
          status: PatentStructureTableStatus.ERROR,
          errorMessage: result.errorMessage || "Unknown error",
        },
      });

      console.error(
        `Patent Structure Table抽出エラー: threadId=${threadId}, taskId=${taskId}, error=${result.errorMessage}`
      );
    }

    return result;
  } catch (error) {
    console.error("Patent Structure Table抽出に失敗しました:", error);
    throw error;
  }
};

/**
 * スレッドIDから特許構成表タスク一覧を取得
 */
export const getPatentStructureTableTasksByThreadId = async (
  threadId: string
) => {
  try {
    const tasks = await globalPrisma.patentStructureTableTask.findMany({
      where: { threadId },
      orderBy: { createdAt: "desc" },
    });

    return tasks.map((task) => ({
      patentStructureTableTaskId: task.patentStructureTableTaskId,
      threadId: task.threadId,
      userId: task.userId,
      taskId: task.taskId,
      filename: task.filename,
      fileSizeBytes: task.fileSizeBytes,
      status: task.status,
      patentNumber: task.patentNumber || undefined,
      title: task.title || undefined,
      claims: task.claims ? convertClaimsToCamelCase(task.claims) : undefined,
      summary: task.summary || undefined,
      errorMessage: task.errorMessage || undefined,
      errorDetails: task.errorDetails || undefined,
      processingTimeMs: task.processingTimeMs || undefined,
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
    }));
  } catch (error) {
    console.error("特許構成表タスク取得エラー:", error);
    throw new Error("特許構成表タスクの取得に失敗しました");
  }
};

/**
 * タスクIDから特許構成表タスクを取得
 */
export const getPatentStructureTableTaskByTaskId = async (taskId: string) => {
  try {
    const task = await globalPrisma.patentStructureTableTask.findUnique({
      where: { taskId },
    });

    if (!task) {
      return null;
    }

    return {
      patentStructureTableTaskId: task.patentStructureTableTaskId,
      threadId: task.threadId,
      userId: task.userId,
      taskId: task.taskId,
      filename: task.filename,
      fileSizeBytes: task.fileSizeBytes,
      status: task.status,
      patentNumber: task.patentNumber || undefined,
      title: task.title || undefined,
      claims: task.claims ? convertClaimsToCamelCase(task.claims) : undefined,
      summary: task.summary || undefined,
      errorMessage: task.errorMessage || undefined,
      errorDetails: task.errorDetails || undefined,
      processingTimeMs: task.processingTimeMs || undefined,
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
    };
  } catch (error) {
    console.error("特許構成表タスク取得エラー:", error);
    throw new Error("特許構成表タスクの取得に失敗しました");
  }
};
