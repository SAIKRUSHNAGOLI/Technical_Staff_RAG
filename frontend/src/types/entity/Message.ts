import { Sender } from "../enum/Sender";

export interface Message {
  messageId: string;
  userId: string;
  threadId: string;
  sender: Sender;
  content: string;
  createdAt: Date;
  updatedAt: Date;
}
