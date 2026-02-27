import { PatentWhitespaceStatus } from "../enum/PatentWhitespaceStatus.js";

/**
 * Patent Whitespace Task Entity
 * 特許ホワイトスペース探索タスクのエンティティ
 */
export interface PatentWhitespaceTask {
  patentWhitespaceTaskId: string; // UUID v7
  threadId: string; // スレッドID
  userId: string; // ユーザーID
  taskId: string; // AI Agent Serverから送信されるタスクID（ユニーク）

  // 入力データ
  provisionalClaims: string[]; // 仮請求項リスト

  // ステータス
  status: PatentWhitespaceStatus; // タスクのステータス

  // Phase 1 結果（類似特許探索）
  similarPatents?: unknown | null; // 類似特許リスト（JSON形式）
  totalCount?: number | null; // 取得した類似特許の総数

  // Phase 2 結果（新規性評価）
  noveltyAnalysis?: unknown | null; // 新規性評価結果（JSON形式）
  totalPatents?: number | null; // 分析した特許の総数
  highNoveltyCount?: number | null; // 高新規性特許の数（スコア70以上）
  lowNoveltyCount?: number | null; // 低新規性特許の数（スコア30未満）

  // エラー情報
  errorMessage?: string | null; // エラーメッセージ
  errorDetails?: string | null; // エラー詳細

  // 処理時間
  processingTimeMs?: number | null; // 処理時間（ミリ秒）

  // タイムスタンプ
  createdAt: Date;
  updatedAt: Date;
}

/**
 * Patent Whitespace Task Response
 * API レスポンス用の型
 */
export interface PatentWhitespaceTaskRes {
  patentWhitespaceTaskId: string;
  threadId: string;
  userId: string;
  taskId: string;
  provisionalClaims: string[];
  status: PatentWhitespaceStatus;
  similarPatents?: unknown | null;
  totalCount?: number | null;
  noveltyAnalysis?: unknown | null;
  totalPatents?: number | null;
  highNoveltyCount?: number | null;
  lowNoveltyCount?: number | null;
  errorMessage?: string | null;
  errorDetails?: string | null;
  processingTimeMs?: number | null;
  createdAt: string; // ISO 8601形式
  updatedAt: string; // ISO 8601形式
}

/**
 * Patent Whitespace Task Detail Entity
 * 特許ホワイトスペース探索の対比表詳細情報
 */
export interface PatentWhitespaceTaskDetail {
  patentWhitespaceTaskDetailId: string; // UUID v7
  patentWhitespaceTaskId: string; // 親タスクのID
  comparisonId: string; // 対比表ID（ユニーク）

  // 対比表データ
  patentNumber: string; // 特許番号
  patentTitle?: string | null; // 特許名
  noveltyScore?: number | null; // 新規性スコア（0-100）
  comparisonTableData: unknown; // 対比表の詳細データ（JSON形式）

  // タイムスタンプ
  createdAt: Date;
  updatedAt: Date;
}

/**
 * Patent Whitespace Task Detail Response
 * API レスポンス用の型
 */
export interface PatentWhitespaceTaskDetailRes {
  patentWhitespaceTaskDetailId: string;
  patentWhitespaceTaskId: string;
  comparisonId: string;
  patentNumber: string;
  patentTitle?: string | null;
  noveltyScore?: number | null;
  comparisonTableData: unknown;
  createdAt: string; // ISO 8601形式
  updatedAt: string; // ISO 8601形式
}
