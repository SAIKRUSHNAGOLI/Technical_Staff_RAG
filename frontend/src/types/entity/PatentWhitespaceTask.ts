/**
 * 特許ホワイトスペースタスクステータス
 */
export enum PatentWhitespaceStatus {
  PHASE1_SEARCHING = "PHASE1_SEARCHING", // Phase 1: 類似特許探索中
  PHASE1_COMPLETED = "PHASE1_COMPLETED", // Phase 1: 類似特許探索完了（ユーザー承認待ち）
  PHASE2_PROCESSING = "PHASE2_PROCESSING", // Phase 2: 新規性評価処理中
  COMPLETED = "COMPLETED", // Phase 2: 新規性評価完了
  ERROR = "ERROR", // エラー
}

/**
 * 特許ホワイトスペースタスクエンティティ
 */
export interface PatentWhitespaceTask {
  patentWhitespaceTaskId: string;
  threadId: string;
  userId: string;
  taskId: string;
  provisionalClaims: string[]; // 仮請求項リスト
  status: PatentWhitespaceStatus;

  // Phase 1結果（類似特許探索）
  similarPatents?: SimilarPatentsResult | null; // JSON形式の類似特許リスト
  totalCount?: number; // Phase 1で取得した類似特許の総数

  // Phase 2結果（新規性評価）
  noveltyAnalysis?: NoveltyAnalysisResult | null; // JSON形式の新規性評価結果

  // 統計情報
  totalPatents?: number; // 分析した特許の総数
  highNoveltyCount?: number; // 高新規性特許の数（スコア70以上）
  lowNoveltyCount?: number; // 低新規性特許の数（スコア30未満）

  errorMessage?: string;
  errorDetails?: string;
  processingTimeMs?: number;
  createdAt: Date;
  updatedAt: Date;
}

/**
 * 類似特許データ（Phase 1結果）
 */
export interface SimilarPatent {
  patent_number: string;
  title: string;
  summary?: string;
  claims?: string;
  similarity_score: number; // 類似度スコア（0.0-1.0）
  google_patents_url?: string;
}

/**
 * Phase 1結果: 類似特許リスト
 */
export interface SimilarPatentsResult {
  patents: SimilarPatent[];
  total_count: number;
}

/**
 * 構成要件詳細（ver2.0で追加）
 */
export interface ClaimItemDetail {
  item_number: string; // 構成要件番号（例: "1", "2", "3"）
  item_description: string; // 構成要件の説明
  match_score: number; // 0-100（類似度スコア、低いほど新規性が高い）
  matched_features: string; // 仮請求項の類似する具体的な特徴（該当しない場合は"-"）
  rationale: string; // 判定根拠（技術的な比較と差異点を詳細に説明）
}

/**
 * 請求項詳細（Phase 2結果）
 */
export interface NoveltyClaimDetail {
  claim_item: string; // 請求項番号（例: 請求項1）
  claim_number: string; // 請求項番号（例: "1"）
  claim_content: string; // 請求項の内容
  product_match: string; // 新規性評価（○/△/✕）
  match_score: number; // 0-100（低いほど新規性が高い）
  rationale: string; // 判定の根拠
  claim_item_details?: ClaimItemDetail[]; // 構成要件ごとの詳細評価（ver2.0で追加）
}

/**
 * 対比表データ（Phase 2結果）
 */
export interface NoveltyComparisonTable {
  comparison_id: string;
  patent_number: string;
  patent_title: string;
  claim_details: NoveltyClaimDetail[];
  overall_assessment: string; // 全体評価
}

/**
 * 特許ホワイトスペースタスク詳細エンティティ
 */
export interface PatentWhitespaceTaskDetail {
  patentWhitespaceTaskDetailId: string;
  patentWhitespaceTaskId: string;
  comparisonId: string;
  patentNumber: string;
  patentTitle?: string;
  noveltyScore?: number; // 新規性スコア（0-100）
  comparisonTableData: NoveltyComparisonTable;
  createdAt: Date;
  updatedAt: Date;
}

/**
 * Phase 2結果: 新規性評価結果アイテム
 */
export interface NoveltyAnalysisItem {
  patent_number: string;
  patent_title: string;
  novelty_score: number; // 新規性スコア（0-100）
  summary?: string;
  comparison_tables: NoveltyComparisonTable[];
  google_patents_url?: string;
}

/**
 * Phase 2結果: 新規性評価結果
 */
export interface NoveltyAnalysisResult {
  items: NoveltyAnalysisItem[];
  total_patents: number;
  high_novelty_count: number; // スコア70以上
  low_novelty_count: number; // スコア30未満
}

/**
 * 特許ホワイトスペースタスク取得APIレスポンス
 */
export interface GetPatentWhitespaceTaskResponse {
  status: string;
  task: PatentWhitespaceTask;
}

/**
 * 特許ホワイトスペースタスク一覧取得APIレスポンス
 */
export interface GetPatentWhitespaceTasksResponse {
  status: string;
  tasks: PatentWhitespaceTask[];
}

/**
 * 特許ホワイトスペースタスク詳細情報一覧取得APIレスポンス
 */
export interface GetPatentWhitespaceDetailsResponse {
  status: string;
  details: PatentWhitespaceTaskDetail[];
}

/**
 * 特許ホワイトスペースタスク詳細情報取得APIレスポンス
 */
export interface GetPatentWhitespaceDetailResponse {
  status: string;
  detail: PatentWhitespaceTaskDetail;
}
