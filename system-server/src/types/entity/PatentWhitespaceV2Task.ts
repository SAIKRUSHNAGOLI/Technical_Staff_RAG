import { PatentWhitespaceV2Status } from "../enum/PatentWhitespaceV2Status.js";

/**
 * Patent Whitespace V2 Task Entity
 * 特許ホワイトスペース探索 Ver.2 タスクのエンティティ
 */
export interface PatentWhitespaceV2Task {
  patentWhitespaceV2TaskId: string; // UUID v7
  threadId: string; // スレッドID
  userId: string; // ユーザーID
  taskId: string; // AI Agent Serverから送信されるタスクID（ユニーク）

  // 入力データ
  provisionalClaims: string[]; // 仮請求項リスト

  // ステータス
  status: PatentWhitespaceV2Status; // タスクのステータス

  // Step1結果（概要リスト）
  comparisonTable?: unknown | null; // 比較表データ（JSON形式）
  totalCount?: number | null; // Step1で取得した類似特許の総数

  // Step2結果（詳細リスト）
  detailedComparisonTable?: unknown | null; // 詳細比較表データ（JSON形式）

  // 統計情報
  totalPatents?: number | null; // 分析した特許の総数
  matchCount?: number | null; // 一致（○）の数
  uncertainCount?: number | null; // 不確実（△）の数
  mismatchCount?: number | null; // 不一致（×）の数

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
 * Patent Whitespace V2 Task Response
 * API レスポンス用の型
 */
export interface PatentWhitespaceV2TaskRes {
  patentWhitespaceV2TaskId: string;
  threadId: string;
  userId: string;
  taskId: string;
  provisionalClaims: string[];
  status: PatentWhitespaceV2Status;
  comparisonTable?: unknown | null;
  totalCount?: number | null;
  detailedComparisonTable?: unknown | null;
  totalPatents?: number | null;
  matchCount?: number | null;
  uncertainCount?: number | null;
  mismatchCount?: number | null;
  errorMessage?: string | null;
  errorDetails?: string | null;
  processingTimeMs?: number | null;
  createdAt: Date;
  updatedAt: Date;
}

/**
 * Step1 比較表データ構造
 */
export interface Step1ComparisonTable {
  provisional_claims: {
    claim_number: string;
    claim_content: string;
    claim_items: {
      item_number: string;
      item_description: string;
    }[];
  }[];
  patents: {
    patent_number: string;
    patent_title: string;
    comparison_results: {
      claim_number: string;
      claim_item_number: string;
      judgment: "○" | "△" | "×";
      reference_location: string;
    }[];
  }[];
  total_count: number;
}

/**
 * Step2 詳細比較表データ構造
 */
export interface Step2DetailedComparisonTable {
  provisional_claims: {
    claim_number: string;
    claim_content: string;
    claim_items: {
      item_number: string;
      item_description: string;
    }[];
  }[];
  patents: {
    patent_number: string;
    patent_title: string;
    comparison_results: {
      claim_number: string;
      claim_item_number: string;
      judgment: "○" | "△" | "×";
      score: number; // 0-100%
      reference_location: string;
      rationale: string;
    }[];
  }[];
  total_count: number;
}
