/**
 * 特許クリアランスタスクステータス
 */
export enum PatentClearanceStatus {
  PROCESSING = "PROCESSING",
  COMPLETED = "COMPLETED",
  ERROR = "ERROR",
}

/**
 * 特許クリアランスタスクエンティティ
 */
export interface PatentClearanceTask {
  patentClearanceTaskId: string;
  threadId: string;
  userId: string;
  taskId: string;
  inventionClaims: string;
  targetPatentNumbers: string[];
  useTargetPatents?: boolean; // CSVアップロードを使用するかどうか（True: CSV使用、False: ベクトル検索）
  csvFileName?: string;
  status: PatentClearanceStatus;
  csvContent?: string; // Base64エンコードされたCSV
  totalPatents?: number;
  highRiskCount?: number;
  analysisResults?: unknown; // JSON形式の分析結果
  errorMessage?: string;
  errorDetails?: string;
  processingTimeMs?: number;
  createdAt: Date;
  updatedAt: Date;
}

/**
 * 構成要件詳細（ver3.0で追加）
 */
export interface ClaimItemDetail {
  item_number: string; // 構成要件番号（例: "1", "2", "3"）
  item_description: string; // 構成要件の説明
  match_score: number; // 0-100（一致度スコア）
  matched_features: string; // 一致した開発製品の具体的な特徴（該当しない場合は"-"）
  rationale: string; // 判定根拠（技術的な比較を詳細に説明）
}

/**
 * 請求項詳細
 */
export interface ClaimDetail {
  claim_item: string; // 請求項番号（例: 請求項1）
  claim_number: string; // 請求項番号（例: "1"）
  claim_content: string; // 請求項の内容
  product_match: string; // 開発製品との対比（○/△/✕）
  match_score: number; // 0-100（100=完全一致、1-99=部分一致、0=類似性なし）
  rationale: string; // 判定の根拠
  claim_item_details?: ClaimItemDetail[]; // 構成要件ごとの詳細評価（ver3.0で追加）
}

/**
 * 対比表データ
 */
export interface ComparisonTable {
  comparison_id: string;
  patent_number: string;
  patent_title: string;
  claim_details: ClaimDetail[];
  overall_judgment: string;
}

/**
 * 特許クリアランスタスク詳細エンティティ
 */
export interface PatentClearanceTaskDetail {
  patentClearanceTaskDetailId: string;
  patentClearanceTaskId: string;
  comparisonId: string;
  patentNumber: string;
  patentTitle: string;
  infringementScore: number;
  summary: string;
  googlePatentsUrl?: string;
  claimDetails: ClaimDetail[];
  overallJudgment: string;
  createdAt: Date;
  updatedAt: Date;
}

/**
 * 特許クリアランスタスク取得APIレスポンス
 */
export interface GetPatentClearanceTaskResponse {
  status: string;
  task: PatentClearanceTask;
}

/**
 * 特許クリアランスタスク一覧取得APIレスポンス
 */
export interface GetPatentClearanceTasksResponse {
  status: string;
  tasks: PatentClearanceTask[];
}

/**
 * 特許クリアランスタスク詳細情報一覧取得APIレスポンス
 */
export interface GetPatentClearanceDetailsResponse {
  status: string;
  details: PatentClearanceTaskDetail[];
}

/**
 * 特許クリアランスタスク詳細情報取得APIレスポンス
 */
export interface GetPatentClearanceDetailResponse {
  status: string;
  detail: PatentClearanceTaskDetail;
}
