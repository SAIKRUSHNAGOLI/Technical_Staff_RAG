import type { MessageRes } from "./MessageRes.js";

/**
 * AI Agent付きメッセージ送信レスポンス
 */
export interface SendMessageWithAgentRes {
  userMessage: MessageRes;
  aiMessage?: MessageRes; // CHAT_AIの場合は即座に返答
  taskId?: string; // Deep Research / Patent Searchの場合はタスクID
  status: "completed" | "processing";
}
