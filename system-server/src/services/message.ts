import { globalPrisma } from "../libs/dbClient.js";
import { ChatAiLogic } from "../logics/chatAI.js";
import { Sender } from "../types/enum/Sender.js";
import { updateThreadTitle } from "../services/thread.js";
import type { Message, Thread } from "@prisma/client";
import { AIAgentType } from "../types/enum/AIAgentType.js";
import type { AgentOptions } from "../types/req/message/SendMessageWithAgentReq.js";
import { agentDispatcher } from "./agentDispatcher.js";

/**
 * スレッド内のメッセージ一覧を取得する
 * @param threadId スレッドID
 * @param userId ユーザーID（認証用）
 * @returns Message[] メッセージ一覧
 */
export const getMessagesByThreadId = async (
  threadId: string,
  userId: string
): Promise<Message[]> => {
  try {
    // スレッドの所有者確認
    const thread: Thread | null = await globalPrisma.thread.findFirst({
      where: {
        threadId,
        userId,
      },
    });

    if (!thread) {
      throw new Error("スレッドが見つかりません");
    }

    // メッセージ一覧取得
    const messages: Message[] = await globalPrisma.message.findMany({
      where: { threadId },
      orderBy: { createdAt: "asc" },
    });

    return messages;
  } catch (error) {
    console.error("メッセージ一覧の取得に失敗しました:", error);
    throw error;
  }
};

/**
 * ユーザーメッセージを保存し、AI応答を生成・保存する
 * @param threadId スレッドID
 * @param userId ユーザーID
 * @param content メッセージ内容
 * @returns [ユーザーメッセージ, AI応答メッセージ]
 */
export const createMessageAndAIResponse = async (
  threadId: string,
  userId: string,
  content: string
) => {
  try {
    // スレッドの所有者確認
    const thread = await globalPrisma.thread.findFirst({
      where: {
        threadId,
        userId,
      },
    });

    if (!thread) {
      throw new Error("スレッドが見つかりません");
    }

    // ユーザーメッセージを保存
    const userMessage: Message = await globalPrisma.message.create({
      data: {
        userId,
        threadId,
        sender: Sender.USER,
        content,
      },
    });

    // AI応答を生成（AI Agent Server の Chat AI API を呼び出し）
    const aiResponseContent = await ChatAiLogic.generateAIResponse(content);

    // AI応答を保存
    const aiMessage: Message = await globalPrisma.message.create({
      data: {
        userId,
        threadId,
        sender: Sender.AI,
        content: aiResponseContent,
      },
    });

    // スレッドの更新日時を更新
    await globalPrisma.thread.update({
      where: { threadId },
      data: { updatedAt: new Date() },
    });

    // メッセージ数を確認し、タイトル自動生成のタイミングを判定
    const messageCount = await globalPrisma.message.count({
      where: { threadId },
    });

    // タイトル自動更新の条件:
    // 1. 初回の会話（2件目）でタイトルが "New Thread" の場合
    // 2. 5往復目（10件目）の場合
    // 3. 10往復目（20件目）の場合
    const shouldUpdateTitle =
      (messageCount === 2 && thread.title === "New Thread") ||
      messageCount === 10 ||
      messageCount === 20;

    // デバッグログ: タイトル更新条件の確認
    console.log(
      `🔍 [Title Update Check - CHAT_AI] threadId=${threadId}, messageCount=${messageCount}, currentTitle="${thread.title}", shouldUpdateTitle=${shouldUpdateTitle}`
    );

    if (shouldUpdateTitle) {
      try {
        // 直近の会話履歴（最大6件 = 3往復分）を取得
        const recentMessages = await globalPrisma.message.findMany({
          where: { threadId },
          orderBy: { createdAt: "desc" },
          take: 6, // 3往復分
        });

        // 古い順に並び替え
        const messages = recentMessages.reverse().map((m) => ({
          sender: m.sender,
          content: m.content,
        }));

        // AI Agent Server の Chat AI API でタイトルを生成
        // この関数は通常のチャットAI用なので、agentType は CHAT_AI
        const generatedTitle = await ChatAiLogic.generateThreadTitle(
          messages,
          AIAgentType.CHAT_AI
        );

        // スレッド名を更新
        await updateThreadTitle(threadId, userId, generatedTitle);

        console.log(
          `📝 スレッドタイトルを自動更新しました: "${generatedTitle}" (messageCount=${messageCount}, agentType=CHAT_AI)`
        );
      } catch (error) {
        // タイトル生成に失敗してもメッセージ送信は成功として扱う（ベストエフォート）
        const errorMessage =
          error instanceof Error
            ? error.message
            : typeof error === "object"
            ? JSON.stringify(error)
            : String(error);
        console.error(
          `スレッドタイトル生成に失敗しました: ${errorMessage}`,
          error
        );
      }
    }

    return [userMessage, aiMessage];
  } catch (error) {
    console.error("メッセージの作成に失敗しました:", error);
    throw error;
  }
};

/**
 * AI Agent付きメッセージを作成し、適切なAI Agentで処理する
 * @param threadId スレッドID
 * @param userId ユーザーID
 * @param content メッセージ内容
 * @param agentType 使用するAI Agent種別
 * @param options AI Agent固有のオプション
 * @returns 処理結果
 */
export const createMessageWithAgent = async (
  threadId: string,
  userId: string,
  content: string,
  agentType: AIAgentType,
  options?: AgentOptions
) => {
  try {
    // スレッドの所有者確認
    const thread = await globalPrisma.thread.findFirst({
      where: {
        threadId,
        userId,
      },
    });

    if (!thread) {
      throw new Error("スレッドが見つかりません");
    }

    // ユーザーメッセージを保存
    const userMessage: Message = await globalPrisma.message.create({
      data: {
        userId,
        threadId,
        sender: Sender.USER,
        content,
        agentType, // AI Agent種別を保存
      },
    });

    // AgentDispatcherを使ってAI Agentを呼び出す
    const result = await agentDispatcher.processMessage(
      threadId,
      userId,
      content,
      agentType,
      options
    );

    // AI応答メッセージをDBに保存（即座に返答がある場合）
    let aiMessage: Message | null = null;
    if (result.aiResponse) {
      aiMessage = await globalPrisma.message.create({
        data: {
          userId,
          threadId,
          sender: Sender.AI,
          content: result.aiResponse,
          agentType,
          relatedTaskId: result.taskId, // タスクIDを関連付け
        },
      });
    }

    // スレッドの更新日時とdefaultAgentTypeを更新
    await globalPrisma.thread.update({
      where: { threadId },
      data: {
        updatedAt: new Date(),
        defaultAgentType: agentType, // 最後に使用したAI Agentを記録
      },
    });

    // メッセージ数を確認し、タイトル自動生成のタイミングを判定
    const messageCount = await globalPrisma.message.count({
      where: { threadId },
    });

    // タイトル自動更新の条件:
    // 1. 初回の会話（2件目）でタイトルが "New Thread" の場合
    // 2. 5往復目（10件目）の場合
    // 3. 10往復目（20件目）の場合
    const shouldUpdateTitle =
      (messageCount === 2 && thread.title === "New Thread") ||
      messageCount === 10 ||
      messageCount === 20;

    // デバッグログ: タイトル更新条件の確認
    console.log(
      `🔍 [Title Update Check] threadId=${threadId}, messageCount=${messageCount}, currentTitle="${
        thread.title
      }", shouldUpdateTitle=${shouldUpdateTitle}, agentType=${agentType}, aiMessage=${
        aiMessage ? "exists" : "null"
      }`
    );

    if (shouldUpdateTitle) {
      try {
        // 直近の会話履歴（最大6件 = 3往復分）を取得
        const recentMessages = await globalPrisma.message.findMany({
          where: { threadId },
          orderBy: { createdAt: "desc" },
          take: 6, // 3往復分
        });

        // 古い順に並び替え
        const messages = recentMessages.reverse().map((m) => ({
          sender: m.sender,
          content: m.content,
        }));

        // AI Agent Server の Chat AI API でタイトルを生成
        // agentType を渡して、Agent別に最適化されたタイトルを生成
        const generatedTitle = await ChatAiLogic.generateThreadTitle(
          messages,
          agentType
        );

        // スレッド名を更新
        await updateThreadTitle(threadId, userId, generatedTitle);

        console.log(
          `📝 スレッドタイトルを自動更新しました: "${generatedTitle}" (messageCount=${messageCount}, agentType=${agentType})`
        );
      } catch (error) {
        // タイトル生成に失敗してもメッセージ送信は成功として扱う（ベストエフォート）
        const errorMessage =
          error instanceof Error
            ? error.message
            : typeof error === "object"
            ? JSON.stringify(error)
            : String(error);
        console.error(
          `スレッドタイトル生成に失敗しました: ${errorMessage}`,
          error
        );
      }
    }

    return {
      userMessage,
      aiMessage,
      taskId: result.taskId,
      status: result.status,
    };
  } catch (error) {
    console.error("AI Agent付きメッセージの作成に失敗しました:", error);
    throw error;
  }
};
