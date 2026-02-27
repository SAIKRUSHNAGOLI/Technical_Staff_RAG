import { AiAgentMode, AIAgentType } from "@prisma/client";

export interface Thread {
  threadId: string;
  userId: string;
  title: string;
  mode: AiAgentMode;
  defaultAgentType: AIAgentType;
  createdAt: Date;
  updatedAt: Date;
}
