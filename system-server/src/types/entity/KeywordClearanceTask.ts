import { KeywordClearanceStatus } from "../enum/KeywordClearanceStatus.js";

/**
 * Keyword Clearance Task Entity
 * キーワード特許クリアランスタスクのエンティティ
 */
export interface KeywordClearanceTask {
  keywordClearanceTaskId: string; // UUID v7
  threadId: string; // スレッドID
  userId: string; // ユーザーID
  taskId: string; // AI Agent Serverから送信されるタスクID（ユニーク）

  // 入力データ
  keywords: unknown; // キーワード情報のリスト（JSON形式）
  targetPatentNumbers: string[]; // クリアランス対象特許番号リスト
  csvFileName?: string | null; // アップロードされたCSVファイル名（オプション）

  // ステータス
  status: KeywordClearanceStatus; // タスクのステータス

  // 分析結果
  summaryTable?: unknown | null; // 対比表（サマリー表）データ（JSON形式）
  claimEvaluations?: unknown | null; // 請求項・構成要件ごとの評価リスト（JSON形式）
  totalPatents?: number | null; // 分析した特許の総数
  matchCount?: number | null; // 一致可能性あり（○）の特許数
  uncertainCount?: number | null; // 不確実（△）の特許数
  mismatchCount?: number | null; // 不一致（×）の特許数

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
 * Keyword Clearance Task Response
 * API レスポンス用の型
 */
export interface KeywordClearanceTaskRes {
  keywordClearanceTaskId: string;
  threadId: string;
  userId: string;
  taskId: string;
  keywords: unknown;
  targetPatentNumbers: string[];
  csvFileName?: string | null;
  status: KeywordClearanceStatus;
  summaryTable?: unknown | null;
  claimEvaluations?: unknown | null;
  totalPatents?: number | null;
  matchCount?: number | null;
  uncertainCount?: number | null;
  mismatchCount?: number | null;
  errorMessage?: string | null;
  errorDetails?: string | null;
  processingTimeMs?: number | null;
  createdAt: string; // ISO 8601形式
  updatedAt: string; // ISO 8601形式
}
