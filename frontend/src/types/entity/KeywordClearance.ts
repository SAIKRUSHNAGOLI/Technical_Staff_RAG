/**
 * Keyword Clearance関連の型定義
 */

/**
 * キーワード情報の型
 */
export interface KeywordInfo {
  title: string; // 記載名
  category: string; // カテゴリー
  keyword: {
    base: string; // ベースキーワード
    top_concept: string[]; // 上位概念
    bottom_concept: string[]; // 下位概念
    synonym: string[]; // 同義語
  };
  importance: number; // 重要度（0.0-1.0）
}

/**
 * サマリー表の項目型
 */
export interface SummaryTableItem {
  patent_number: string;
  patent_code: string;
  patent_title: string;
  overall_judgment: "○" | "△" | "×";
  judgment_reason: string;
  matched_keywords: string[];
  matched_locations: string[];
  google_patents_url: string;
  importance_score: number;
  comparison_id?: string; // 詳細ページへのリンク用
}

/**
 * 請求項評価の項目型
 */
export interface ClaimEvaluationItem {
  patent_number: string;
  claim_number: string;
  claim_content: string;
  claim_item_evaluations: ClaimItemEvaluation[];
}

/**
 * 構成要件評価の項目型
 */
export interface ClaimItemEvaluation {
  item_number: string;
  item_description: string;
  evaluation: "○" | "△" | "×";
  base_keyword: string;
  matched_word: string;
  explanation: string;
}
