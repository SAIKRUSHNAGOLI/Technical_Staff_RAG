/**
 * 特許ホワイトスペース探索 Ver.2 のステータス
 */
export enum PatentWhitespaceV2Status {
  STEP1_SEARCHING = "STEP1_SEARCHING", // Step1: 類似特許探索中
  STEP1_COMPLETED = "STEP1_COMPLETED", // Step1: 類似特許探索完了（ユーザー承認待ち）
  STEP2_PROCESSING = "STEP2_PROCESSING", // Step2: 詳細分析処理中
  STEP2_COMPLETED = "STEP2_COMPLETED", // Step2: 詳細分析完了
  ERROR = "ERROR", // エラー
}
