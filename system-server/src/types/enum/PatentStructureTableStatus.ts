/**
 * Patent Structure Table Task Status
 * 特許の構成表作成タスクのステータス
 */
export enum PatentStructureTableStatus {
  PROCESSING = "PROCESSING", // 処理中
  COMPLETED = "COMPLETED", // 完了
  ERROR = "ERROR", // エラー
}

/**
 * Patent Structure Table Status Labels
 * UI表示用のラベル
 */
export const PATENT_STRUCTURE_TABLE_STATUS_LABELS: Record<
  PatentStructureTableStatus,
  string
> = {
  [PatentStructureTableStatus.PROCESSING]: "処理中",
  [PatentStructureTableStatus.COMPLETED]: "完了",
  [PatentStructureTableStatus.ERROR]: "エラー",
};
