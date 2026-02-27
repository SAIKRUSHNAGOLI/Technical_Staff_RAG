import type { Sender } from "../../enum/Sender.js";
import type { AIAgentType } from "../../enum/AIAgentType.js";

export interface MessageRes {
  messageId: string;
  userId: string;
  threadId: string;
  content: string;
  sender: Sender;
  agentType: AIAgentType; // このメッセージで使用したAI Agent
  relatedTaskId?: string; // 関連タスクID（PatentSearchTask, PatentWordSearchTaskなど）
  createdAt: Date;
  updatedAt: Date;
}

export interface MessageResList {
  messages: MessageRes[];
}
