import { AIAgentType } from "../enum/AIAgentType";

export interface Thread {
  threadId: string;
  userId: string;
  title: string;
  defaultAgentType?: AIAgentType;
  createdAt: Date;
  updatedAt: Date;
}
