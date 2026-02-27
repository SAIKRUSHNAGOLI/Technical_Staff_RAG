import { AiAgentMode } from "@/types/enum/AiAgentMode";
import { AIAgentType } from "@/types/enum/AIAgentType";

export interface ThreadRes {
  threadId: string;
  title: string;
  mode?: AiAgentMode; // 後方互換性のため残す
  defaultAgentType?: AIAgentType; // デフォルトで使用するAI Agent
  createdAt: Date;
  updatedAt: Date;
}

export interface ThreadListRes {
  threads: ThreadRes[];
}
