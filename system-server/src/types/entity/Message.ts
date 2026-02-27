import type { Sender } from "../enum/Sender.js";

export interface Message {
  messageId: string;
  userId: string;
  threadId: string;
  sender: Sender;
  content: string;
  createdAt: Date;
  updatedAt: Date;
}
