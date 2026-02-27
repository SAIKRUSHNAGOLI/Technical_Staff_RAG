import { PatentClearanceStatus } from "../enum/PatentClearanceStatus.js";

/**
 * Patent Clearance Task Entity
 * 特許クリアランスタスクのエンティティ
 */
export interface PatentClearanceTask {
  patentClearanceTaskId: string; // UUID v7
  threadId: string; // スレッドID
  userId: string; // ユーザーID
  taskId: string; // AI Agent Serverから送信されるタスクID（ユニーク）

  // 入力データ
  inventionClaims: string; // 発明製品のテキスト
  targetPatentNumbers: string[]; // クリアランス対象特許番号リスト
  csvFileName?: string | null; // アップロードされたCSVファイル名（オプション）

  // ステータス
  status: PatentClearanceStatus; // タスクのステータス

  // 分析結果
  csvContent?: string | null; // Base64エンコードされたCSVファイル
  totalPatents?: number | null; // 分析した特許の総数
  highRiskCount?: number | null; // 高一致性特許の数（スコア70以上）
  analysisResults?: unknown | null; // 詳細な分析結果データ (JSON形式)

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
 * Patent Clearance Task Response
 * API レスポンス用の型
 */
export interface PatentClearanceTaskRes {
  patentClearanceTaskId: string;
  threadId: string;
  userId: string;
  taskId: string;
  inventionClaims: string;
  targetPatentNumbers: string[];
  csvFileName?: string | null;
  status: PatentClearanceStatus;
  csvContent?: string | null;
  totalPatents?: number | null;
  highRiskCount?: number | null;
  analysisResults?: unknown | null;
  errorMessage?: string | null;
  errorDetails?: string | null;
  processingTimeMs?: number | null;
  createdAt: string; // ISO 8601形式
  updatedAt: string; // ISO 8601形式
}

/**
 * Patent Clearance Task Detail Entity
 * 特許クリアランスの対比表詳細情報
 */
export interface PatentClearanceTaskDetail {
  patentClearanceTaskDetailId: string; // UUID v7
  patentClearanceTaskId: string; // 親タスクのID
  comparisonId: string; // 対比表ID（ユニーク）

  // 対比表データ
  patentNumber: string; // 特許番号
  patentTitle: string; // 特許名
  infringementScore: number; // 一致可能性（0-100）
  summary: string; // 一致可能性の要約説明
  googlePatentsUrl?: string | null; // Google Patents URL
  claimDetails: unknown; // 請求項詳細のリスト（JSON形式）
  overallJudgment: string; // 全体の判定結果

  // タイムスタンプ
  createdAt: Date;
  updatedAt: Date;
}

/**
 * Patent Clearance Task Detail Response
 * API レスポンス用の型
 */
export interface PatentClearanceTaskDetailRes {
  patentClearanceTaskDetailId: string;
  patentClearanceTaskId: string;
  comparisonId: string;
  patentNumber: string;
  patentTitle: string;
  infringementScore: number;
  summary: string;
  googlePatentsUrl?: string | null;
  claimDetails: unknown;
  overallJudgment: string;
  createdAt: string; // ISO 8601形式
  updatedAt: string; // ISO 8601形式
}
