/**
 * Patent Word Search Task Entity
 * 特許ワード検索タスクのエンティティ
 */

/**
 * Patent Word Search Status
 */
export type PatentWordSearchStatus = "SEARCHING" | "COMPLETED" | "ERROR";

/**
 * Patent Word Search Task
 */
export interface PatentWordSearchTask {
  patentWordSearchTaskId: string;
  threadId: string;
  userId: string;
  taskId: string;
  keywordColumnMappings?: KeywordColumnMapping[];
  keywordMatchMode: string;
  keywords: string[];
  targetColumns: string[];
  status: PatentWordSearchStatus;
  resultCount?: number;
  results?: PatentSearchResult[];
  errorMessage?: string;
  createdAt: Date;
  updatedAt: Date;
}

/**
 * Patent Search Result
 * 特許ワード検索結果の1レコード
 */
export interface PatentSearchResult {
  // 特許データフィールド (BigQueryテーブルの全カラム)
  [key: string]: unknown;

  // 代表的なフィールド
  material_text?: string; // 構成要素
  example_name?: string; // 実施例
  title?: string; // タイトル
  claim_text?: string; // 請求項
  usage_text?: string; // 使用用途
}

/**
 * Keyword Column Mapping
 * キーワード・カラムマッピング
 */
export interface KeywordColumnMapping {
  keyword: string;
  targetColumns?: string[];
}

/**
 * Search Parameters
 * 検索パラメータ
 */
export interface SearchParameters {
  // 新しいデータ構造
  keywordColumnMappings?: KeywordColumnMapping[];
  keywordMatchMode: "AND" | "OR";

  // 後方互換性のため維持
  keywords?: string[];
  targetColumns?: string[];
}

/**
 * Search Result Response
 * 検索結果レスポンス
 */
export interface SearchResultResponse {
  taskId: string;
  status: "completed" | "error";
  resultCount: number;
  results: PatentSearchResult[];
  searchParameters: SearchParameters;
}
