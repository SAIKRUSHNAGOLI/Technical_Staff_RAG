/**
 * Chat AI Logic
 *
 * AI Agent Server の Chat AI API を呼び出すロジック
 * 従来の ChatAiLogic から AI Agent Server への API 呼び出しに移行
 */

import { AIAgentType } from "../types/enum/AIAgentType.js";

// AI Agent Server URL（環境変数から取得）
const AI_AGENT_SERVER_URL =
  process.env.AI_AGENT_SERVER_URL || "http://localhost:8222";

export class ChatAiLogic {
  private constructor() {}

  /**
   * ユーザーメッセージに対するAI応答を生成する
   * AI Agent Server の /chat-ai/generate エンドポイントを呼び出す
   *
   * @param content ユーザーメッセージの内容
   * @returns AI応答テキスト
   */
  public static async generateAIResponse(content: string): Promise<string> {
    try {
      const response = await fetch(`${AI_AGENT_SERVER_URL}/chat-ai/generate`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          message: content,
          reset_history: false,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        // 422エラーの場合、バリデーションエラーの詳細を表示
        const errorMessage =
          errorData.detail ||
          (Array.isArray(errorData.detail)
            ? JSON.stringify(errorData.detail)
            : errorData.detail) ||
          `AI Agent Server API call failed: ${response.status} ${response.statusText}`;
        throw new Error(errorMessage);
      }

      const data = await response.json();
      return data.response;
    } catch (error) {
      console.error("AI応答の生成に失敗しました:", error);
      return "申し訳ありません、応答を生成できません";
    }
  }

  /**
   * ユーザーとAIのやり取りからスレッド名を自動生成する
   * AI Agent Server の /chat-ai/generate-title エンドポイントを呼び出す
   *
   * @param messages 会話メッセージの配列
   * @param agentType AI Agent の種類（省略時は CHAT_AI）
   * @returns 生成されたスレッド名
   */
  public static async generateThreadTitle(
    messages: { sender: unknown; content: string }[],
    agentType: AIAgentType = AIAgentType.CHAT_AI
  ): Promise<string> {
    try {
      const response = await fetch(
        `${AI_AGENT_SERVER_URL}/chat-ai/generate-title`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            messages: messages,
            agent_type: agentType, // AI Agent の種類を渡す
          }),
        }
      );

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        // 422エラーの場合、バリデーションエラーの詳細を表示
        let errorMessage: string;
        if (errorData.detail) {
          if (Array.isArray(errorData.detail)) {
            errorMessage = JSON.stringify(errorData.detail);
          } else if (typeof errorData.detail === "object") {
            errorMessage = JSON.stringify(errorData.detail);
          } else {
            errorMessage = String(errorData.detail);
          }
        } else {
          errorMessage = `AI Agent Server API call failed: ${response.status} ${response.statusText}`;
        }
        throw new Error(errorMessage);
      }

      const data = await response.json();
      return data.title;
    } catch (error) {
      // エラーの詳細をログに出力
      const errorMessage =
        error instanceof Error ? error.message : String(error);
      console.error(
        `スレッドタイトル生成に失敗しました: ${errorMessage}`,
        error
      );
      return "新しい会話";
    }
  }
}
