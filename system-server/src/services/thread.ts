import type { Thread } from "../types/entity/Thread.js";
import { globalPrisma } from "../libs/dbClient.js";
import type { Thread as PrismaThread } from "@prisma/client";
import { AiAgentMode } from "../types/enum/AiAgentMode.js";

/**
 * ユーザーのスレッド一覧を取得する。
 * @param userId ユーザーID
 * @returns スレッド一覧
 */
export const getThreadsByUserId = async (userId: string) => {
  try {
    const prismaThreads = await globalPrisma.thread.findMany({
      where: { userId },
      orderBy: { updatedAt: "desc" },
      take: 100, // 最大100件まで取得
    });

    // Prismaの型からアプリケーションの型に変換
    const threads: Thread[] = prismaThreads.map((thread) => ({
      ...thread,
      mode: thread.mode as AiAgentMode,
    }));

    return threads;
  } catch (error) {
    console.error("スレッド一覧の取得に失敗しました:", error);
    throw error;
  }
};

/**
 * 新しいスレッドを作成する。
 * @param userId ユーザーID
 * @param title スレッドのタイトル
 * @param mode AIエージェントモード（任意、デフォルト: NORMAL）
 * @returns 作成されたスレッド
 */
export const createThread = async (
  userId: string,
  title: string,
  mode?: AiAgentMode
) => {
  try {
    const prismaThread = await globalPrisma.thread.create({
      data: {
        userId,
        title: title || "New Thread",
        mode: mode || AiAgentMode.NORMAL,
      } as PrismaThread,
    });

    // Prismaの型からアプリケーションの型に変換
    const thread: Thread = {
      ...prismaThread,
      mode: prismaThread.mode as AiAgentMode,
    };

    return thread;
  } catch (error) {
    console.error("スレッドの作成に失敗しました:", error);
    throw error;
  }
};

/**
 * スレッドの詳細を取得する。
 * @param threadId スレッドID
 * @param userId ユーザーID（認証用）
 * @returns スレッド詳細
 */
export const getThreadById = async (
  threadId: string,
  userId: string
): Promise<Thread> => {
  try {
    const prismaThread = await globalPrisma.thread.findFirst({
      where: {
        threadId,
        userId,
      },
    });

    if (!prismaThread) {
      throw new Error("スレッドが見つかりません");
    }

    // Prismaの型からアプリケーションの型に変換
    const thread: Thread = {
      ...prismaThread,
      mode: prismaThread.mode as AiAgentMode,
    };

    return thread;
  } catch (error) {
    console.error("スレッドの取得に失敗しました:", error);
    throw error;
  }
};

/**
 * スレッドのタイトルを更新する。
 * @param threadId スレッドID
 * @param userId ユーザーID（認証用）
 * @param title 新しいタイトル
 * @returns 更新されたスレッド
 */
export const updateThreadTitle = async (
  threadId: string,
  userId: string,
  title: string
): Promise<Thread> => {
  try {
    console.log(`🔍 [DEBUG updateThreadTitle] 開始: threadId=${threadId}, userId=${userId}, newTitle="${title}"`);

    // まず存在確認
    const existingThread = await getThreadById(threadId, userId);

    if (!existingThread) {
      console.error(`❌ [DEBUG updateThreadTitle] スレッドが見つかりません: threadId=${threadId}, userId=${userId}`);
      throw new Error("スレッドが見つかりません");
    }

    console.log(`✓ [DEBUG updateThreadTitle] 既存スレッド確認: currentTitle="${existingThread.title}"`);

    // threadId のみを where 条件に使用（threadId はユニークキー）
    const prismaUpdatedThread = await globalPrisma.thread.update({
      where: {
        threadId,
      },
      data: {
        title,
      },
    });

    console.log(`✅ [DEBUG updateThreadTitle] DB更新成功: threadId=${threadId}, updatedTitle="${prismaUpdatedThread.title}"`);

    // Prismaの型からアプリケーションの型に変換
    const updatedThread: Thread = {
      ...prismaUpdatedThread,
      mode: prismaUpdatedThread.mode as AiAgentMode,
    };

    return updatedThread;
  } catch (error) {
    console.error("スレッドタイトルの更新に失敗しました:", error);
    throw error;
  }
};

/**
 * スレッドを削除する。
 * @param threadId スレッドID
 * @param userId ユーザーID（認証用）
 */
export const deleteThread = async (
  threadId: string,
  userId: string
): Promise<void> => {
  try {
    // まず存在確認
    const existingThread = await getThreadById(threadId, userId);

    if (!existingThread) {
      throw new Error("スレッドが見つかりません");
    }

    // トランザクションを使用してスレッドとその関連データを削除
    await globalPrisma.$transaction(async (prisma) => {
      // Patent関連データを削除（外部キー制約の順序に従って）

      // 1. PatentSearchTaskを削除（onDelete: Cascadeが設定されていないため明示的に削除）
      await prisma.patentSearchTask.deleteMany({
        where: {
          threadId,
        },
      });

      // 2. 関連するメッセージを削除
      await prisma.message.deleteMany({
        where: {
          threadId,
        },
      });

      // 3. 最後にスレッドを削除
      // 注: 以下は onDelete: Cascade により自動削除される
      // - PatentWordSearchTask
      // - PatentStructureTableTask
      // - PatentClearanceTask（→ PatentClearanceTaskDetail）
      // - PatentWhitespaceTask（→ PatentWhitespaceTaskDetail）
      await prisma.thread.delete({
        where: {
          threadId,
          userId,
        },
      });
    });

    console.log(`スレッド削除完了: threadId=${threadId}, userId=${userId}`);
  } catch (error) {
    console.error("スレッドの削除に失敗しました:", error);
    throw error;
  }
};
