import { PatentSearchType } from "../enum/PatentSearchType";

/** 特許検索タスクエンティティ */
export interface PatentSearchTask {
  patentSearchTaskId: string;
  threadId: string;
  taskId: string;
  patentSearchType: PatentSearchType;
  originalQuery: string;
  patentSearchQuery: string;
  createdAt: Date;
  updatedAt: Date;
}
