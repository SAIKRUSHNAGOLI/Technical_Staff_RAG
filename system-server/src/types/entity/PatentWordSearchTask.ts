import { PatentWordSearchStatus } from "../enum/PatentWordSearchStatus.js";

/**
 * キーワード・カラムマッピング
 * 特許ワード検索でキーワードごとに異なるカラムを指定するための構造
 */
export interface KeywordColumnMapping {
  keyword: string; // 検索キーワード (例: "アルコール")
  targetColumns?: string[]; // 検索対象カラム (例: ["claim_text"])
}

/**
 * Patent Word Search Task Entity
 * 特許ワード検索タスクのエンティティ
 */
export interface PatentWordSearchTask {
  patentWordSearchTaskId: string;
  threadId: string;
  userId: string;
  taskId: string;

  // 検索パラメータ（新しいデータ構造）
  keywordColumnMappings?: KeywordColumnMapping[]; // キーワード・カラムマッピング（カラム別キーワード指定）
  keywordMatchMode: string; // "AND" or "OR"

  // 検索パラメータ（後方互換性のため維持）
  keywords: string[];
  targetColumns: string[];

  // ステータス
  status: PatentWordSearchStatus;

  // 検索結果
  resultCount?: number;
  results?: unknown; // JSON

  // エラー情報
  errorMessage?: string;

  // タイムスタンプ
  createdAt: Date;
  updatedAt: Date;
}

/**
 * Patent Word Search Result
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
 * Search Parameters
 * 検索パラメータ
 */
export interface SearchParameters {
  keywords: string[];
  keywordMatchMode: "AND" | "OR";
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
