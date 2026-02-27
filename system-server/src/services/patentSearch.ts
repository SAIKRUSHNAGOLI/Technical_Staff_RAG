import { globalPrisma } from "../libs/dbClient.js";
import { PatentSearchType } from "../types/enum/PatentSearchType.js";
import type { PatentSearchTask } from "../types/entity/PatentSearchTask.js";

// AI Agent Server URL（環境変数から取得）
const AI_AGENT_SERVER_URL =
  process.env.AI_AGENT_SERVER_URL || "http://localhost:8222";

/**
 * 特許検索タスクを作成
 */
export const createPatentSearchTask = async (
  threadId: string,
  taskId: string,
  inventionDescription: string,
  patentSearchType: PatentSearchType
): Promise<PatentSearchTask> => {
  try {
    const task = await globalPrisma.patentSearchTask.create({
      data: {
        threadId,
        taskId,
        patentSearchType,
        originalQuery: inventionDescription,
        patentSearchQuery: "", // 初期値は空
      },
    });

    return {
      patentSearchTaskId: task.patentSearchTaskId,
      threadId: task.threadId,
      taskId: task.taskId,
      patentSearchType: task.patentSearchType as PatentSearchType,
      originalQuery: task.originalQuery,
      patentSearchQuery: task.patentSearchQuery,
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
    };
  } catch (error) {
    console.error("Failed to create patent search task:", error);
    throw new Error("特許検索タスクの作成に失敗しました");
  }
};

/**
 * 特許検索タスクを更新（検索式を保存）
 */
export const updatePatentSearchTask = async (
  taskId: string,
  patentSearchQuery: string
): Promise<PatentSearchTask> => {
  try {
    const task = await globalPrisma.patentSearchTask.update({
      where: { taskId },
      data: { patentSearchQuery },
    });

    return {
      patentSearchTaskId: task.patentSearchTaskId,
      threadId: task.threadId,
      taskId: task.taskId,
      patentSearchType: task.patentSearchType as PatentSearchType,
      originalQuery: task.originalQuery,
      patentSearchQuery: task.patentSearchQuery,
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
    };
  } catch (error) {
    console.error("Failed to update patent search task:", error);
    throw new Error("特許検索タスクの更新に失敗しました");
  }
};

/**
 * スレッドIDから特許検索タスク一覧を取得
 */
export const getPatentSearchTasksByThreadId = async (
  threadId: string
): Promise<PatentSearchTask[]> => {
  try {
    const tasks = await globalPrisma.patentSearchTask.findMany({
      where: { threadId },
      orderBy: { createdAt: "desc" },
    });

    return tasks.map((task) => ({
      patentSearchTaskId: task.patentSearchTaskId,
      threadId: task.threadId,
      taskId: task.taskId,
      patentSearchType: task.patentSearchType as PatentSearchType,
      originalQuery: task.originalQuery,
      patentSearchQuery: task.patentSearchQuery,
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
    }));
  } catch (error) {
    console.error("Failed to get patent search tasks:", error);
    throw new Error("特許検索タスクの取得に失敗しました");
  }
};

/**
 * タスクIDから特許検索タスクを取得
 */
export const getPatentSearchTaskByTaskId = async (
  taskId: string
): Promise<PatentSearchTask | null> => {
  try {
    const task = await globalPrisma.patentSearchTask.findUnique({
      where: { taskId },
    });

    if (!task) {
      return null;
    }

    return {
      patentSearchTaskId: task.patentSearchTaskId,
      threadId: task.threadId,
      taskId: task.taskId,
      patentSearchType: task.patentSearchType as PatentSearchType,
      originalQuery: task.originalQuery,
      patentSearchQuery: task.patentSearchQuery,
      createdAt: task.createdAt,
      updatedAt: task.updatedAt,
    };
  } catch (error) {
    console.error("Failed to get patent search task:", error);
    throw new Error("特許検索タスクの取得に失敗しました");
  }
};

/**
 * AI Agent Serverに特許検索式生成をリクエスト
 */
export const requestPatentSearchQuery = async (
  inventionDescription: string,
  searchType: PatentSearchType,
  threadId: string,
  taskId: string
): Promise<string> => {
  try {
    const response = await fetch(
      `${AI_AGENT_SERVER_URL}/patent-search/generate`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          invention_description: inventionDescription,
          search_type: searchType,
          thread_id: threadId,
          task_id: taskId,
        }),
      }
    );

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(
        errorData.detail || "AI Agent Serverからエラーが返されました"
      );
    }

    const data = await response.json();
    return data.search_query;
  } catch (error) {
    console.error("Failed to request patent search query:", error);
    throw new Error(
      `特許検索式の生成に失敗しました: ${
        error instanceof Error ? error.message : "Unknown error"
      }`
    );
  }
};
