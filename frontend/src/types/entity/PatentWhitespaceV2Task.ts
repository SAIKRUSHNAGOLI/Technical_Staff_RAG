/**
 * 特許ホワイトスペース探索 Ver.2 タスクステータス
 */
export enum PatentWhitespaceV2Status {
  STEP1_SEARCHING = "STEP1_SEARCHING", // Step1: 類似特許探索中
  STEP1_COMPLETED = "STEP1_COMPLETED", // Step1: 類似特許探索完了（ユーザー承認待ち）
  STEP2_PROCESSING = "STEP2_PROCESSING", // Step2: 詳細分析処理中
  STEP2_COMPLETED = "STEP2_COMPLETED", // Step2: 詳細分析完了
  ERROR = "ERROR", // エラー
}

/**
 * 仮請求項の構成要件
 */
export interface ProvisionalClaimItem {
  item_number: string; // 構成要件番号（"1", "2", "3"など）
  item_description: string; // 構成要件の説明
}

/**
 * 仮請求項
 */
export interface ProvisionalClaim {
  claim_number: string; // 請求項番号
  claim_content: string; // 請求項の内容
  claim_items: ProvisionalClaimItem[]; // 構成要件リスト
}

/**
 * 比較結果（Step1用）
 */
export interface ComparisonResult {
  claim_number: string; // 請求項番号
  claim_item_number: string; // 構成要件番号
  judgment: "○" | "△" | "×"; // 判定
  reference_location: string; // 記載場所
}

/**
 * 詳細比較結果（Step2用）
 */
export interface DetailedComparisonResult {
  claim_number: string; // 請求項番号
  claim_item_number: string; // 構成要件番号
  judgment: "○" | "△" | "×"; // 判定
  score: number; // スコア（0-100%）
  reference_location: string; // 記載場所
  rationale: string; // 根拠
}

/**
 * 特許比較（Step1用）
 */
export interface PatentComparison {
  patent_number: string; // 特許番号
  patent_title: string; // 特許の名称
  comparison_results: ComparisonResult[]; // 比較結果リスト
}

/**
 * 特許詳細比較（Step2用）
 */
export interface PatentDetailedComparison {
  patent_number: string; // 特許番号
  patent_title: string; // 特許の名称
  comparison_results: DetailedComparisonResult[]; // 詳細比較結果リスト
}

/**
 * Step1比較表
 */
export interface Step1ComparisonTable {
  provisional_claims: ProvisionalClaim[]; // 仮請求項リスト
  patents: PatentComparison[]; // 特許比較リスト
  total_count: number; // 取得した特許の総数
}

/**
 * Step2詳細比較表
 */
export interface Step2DetailedComparisonTable {
  provisional_claims: ProvisionalClaim[]; // 仮請求項リスト
  patents: PatentDetailedComparison[]; // 特許詳細比較リスト
  total_count: number; // 分析した特許の総数
  match_count: number; // 一致（○）の数
  uncertain_count: number; // 不確実（△）の数
  mismatch_count: number; // 不一致（×）の数
}

/**
 * 特許ホワイトスペース探索 Ver.2 タスクエンティティ
 */
export interface PatentWhitespaceV2Task {
  patentWhitespaceV2TaskId: string;
  threadId: string;
  userId: string;
  taskId: string;
  provisionalClaims: string[]; // 仮請求項リスト
  status: PatentWhitespaceV2Status;

  // Step1結果（概要リスト）
  comparisonTable?: Step1ComparisonTable | null; // JSON形式の比較表データ
  totalCount?: number; // Step1で取得した類似特許の総数

  // Step2結果（詳細リスト）
  detailedComparisonTable?: Step2DetailedComparisonTable | null; // JSON形式の詳細比較表データ

  // 統計情報
  totalPatents?: number; // 分析した特許の総数
  matchCount?: number; // 一致（○）の数
  uncertainCount?: number; // 不確実（△）の数
  mismatchCount?: number; // 不一致（×）の数

  errorMessage?: string;
  errorDetails?: string;
  processingTimeMs?: number;
  createdAt: Date;
  updatedAt: Date;
}

/**
 * 特許ホワイトスペース探索 Ver.2 タスク取得APIレスポンス
 */
export interface GetPatentWhitespaceV2TaskResponse {
  status: string;
  task: PatentWhitespaceV2Task;
}

/**
 * 特許ホワイトスペース探索 Ver.2 タスク一覧取得APIレスポンス
 */
export interface GetPatentWhitespaceV2TasksResponse {
  status: string;
  tasks: PatentWhitespaceV2Task[];
}
