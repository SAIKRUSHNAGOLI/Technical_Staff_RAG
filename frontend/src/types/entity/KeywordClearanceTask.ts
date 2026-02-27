import {
  KeywordInfo,
  SummaryTableItem,
  ClaimEvaluationItem,
} from "./KeywordClearance";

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
  keywords: KeywordInfo[]; // キーワード情報のリスト
  targetPatentNumbers: string[]; // クリアランス対象特許番号リスト
  useTargetPatents?: boolean | null; // CSVアップロードを使用するかどうか（True: CSV使用、False: ベクトル検索）
  csvFileName?: string | null; // アップロードされたCSVファイル名（オプション）

  // ステータス
  status: "PROCESSING" | "COMPLETED" | "ERROR"; // タスクのステータス

  // 分析結果
  summaryTable?: SummaryTableItem[] | null; // 対比表（サマリー表）データ
  claimEvaluations?: ClaimEvaluationItem[] | null; // 請求項・構成要件ごとの評価リスト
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
  createdAt: string; // ISO 8601形式
  updatedAt: string; // ISO 8601形式
}

/**
 * Keyword Clearance Task Detail Entity
 * キーワード特許クリアランスタスク詳細エンティティ
 */
export interface KeywordClearanceTaskDetail {
  keywordClearanceTaskDetailId: string; // UUID v7
  keywordClearanceTaskId: string; // KeywordClearanceTaskへの外部キー
  comparisonId: string; // 対比表の一意識別子（UUID）
  patentNumber: string; // 特許番号
  patentTitle: string; // 特許名
  overallJudgment: string; // 判定（○/△/×）
  judgmentReason: string; // 判定理由
  importanceScore: number; // 重要度スコア
  matchedKeywords: string[]; // マッチしたキーワードリスト
  matchedLocations: string[]; // マッチした箇所リスト
  googlePatentsUrl?: string; // Google Patents URL
  claimDetails: ClaimEvaluationItem[]; // 請求項詳細のリスト
  createdAt: Date; // 作成日時
  updatedAt: Date; // 更新日時
}

/**
 * キーワード特許クリアランスタスク詳細情報取得APIレスポンス
 */
export interface GetKeywordClearanceDetailResponse {
  status: string;
  detail: KeywordClearanceTaskDetail;
}

/**
 * キーワード特許クリアランスタスク詳細情報一覧取得APIレスポンス
 */
export interface GetKeywordClearanceDetailsResponse {
  status: string;
  details: KeywordClearanceTaskDetail[];
}
