/**
 * Patent Whitespace Task Status
 * 特許ホワイトスペース探索タスクのステータス
 */
export enum PatentWhitespaceStatus {
  PHASE1_SEARCHING = "PHASE1_SEARCHING", // Phase 1: 類似特許探索中
  PHASE1_COMPLETED = "PHASE1_COMPLETED", // Phase 1: 類似特許探索完了（ユーザー承認待ち）
  PHASE2_PROCESSING = "PHASE2_PROCESSING", // Phase 2: 新規性評価処理中
  COMPLETED = "COMPLETED", // Phase 2: 新規性評価完了
  ERROR = "ERROR", // エラー
}

/**
 * Patent Whitespace Status Labels
 * UI表示用のラベル
 */
export const PATENT_WHITESPACE_STATUS_LABELS: Record<
  PatentWhitespaceStatus,
  string
> = {
  [PatentWhitespaceStatus.PHASE1_SEARCHING]: "類似特許探索中",
  [PatentWhitespaceStatus.PHASE1_COMPLETED]: "類似特許探索完了",
  [PatentWhitespaceStatus.PHASE2_PROCESSING]: "新規性評価処理中",
  [PatentWhitespaceStatus.COMPLETED]: "新規性評価完了",
  [PatentWhitespaceStatus.ERROR]: "エラー",
};
