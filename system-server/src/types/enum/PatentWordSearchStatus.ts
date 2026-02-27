/**
 * Patent Word Search Status
 * 特許ワード検索のステータス
 */
export enum PatentWordSearchStatus {
  SEARCHING = "SEARCHING", // 検索中
  COMPLETED = "COMPLETED", // 完了
  ERROR = "ERROR", // エラー
}

/**
 * Patent Word Search Status Labels
 * UI表示用のラベル
 */
export const PATENT_WORD_SEARCH_STATUS_LABELS: Record<
  PatentWordSearchStatus,
  string
> = {
  [PatentWordSearchStatus.SEARCHING]: "検索中",
  [PatentWordSearchStatus.COMPLETED]: "完了",
  [PatentWordSearchStatus.ERROR]: "エラー",
};
