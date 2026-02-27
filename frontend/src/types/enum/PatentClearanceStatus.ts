/**
 * Patent Clearance Status
 * 特許クリアランスのステータス
 */
export enum PatentClearanceStatus {
  PROCESSING = "PROCESSING", // 処理中
  COMPLETED = "COMPLETED", // 完了
  ERROR = "ERROR", // エラー
}

/**
 * Patent Clearance Status Labels
 * UI表示用のラベル
 */
export const PATENT_CLEARANCE_STATUS_LABELS: Record<
  PatentClearanceStatus,
  string
> = {
  [PatentClearanceStatus.PROCESSING]: "処理中",
  [PatentClearanceStatus.COMPLETED]: "完了",
  [PatentClearanceStatus.ERROR]: "エラー",
};
