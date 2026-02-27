/**
 * 請求項関連画像
 */
export interface ClaimImageSchema {
  imageData: string; // Base64エンコード画像データ
  imageFormat: string; // 画像形式（png, jpeg, tiff等）
  pageNumber: number; // ページ番号
  positionX: number; // X座標
  positionY: number; // Y座標
  width: number; // 幅（ピクセル）
  height: number; // 高さ（ピクセル）
  referenceTag: string | null; // 参照タグ（【化1】等）
}

/**
 * 特許請求項の構成要素
 */
export interface PatentClaimItem {
  itemNumber: string;
  description: string;
  referenceNumbers: string[];
  images?: ClaimImageSchema[]; // 構成要素関連画像
}

/**
 * 特許請求項
 */
export interface PatentClaim {
  claimNumber: string;
  claimText?: string; // 請求項全文
  claimType?: string; // 独立/従属
  claimItems: PatentClaimItem[];
  summary: string;
  images?: ClaimImageSchema[]; // 請求項関連画像（構成要素に紐づかない）
}

/**
 * 特許構成表の構造化データ
 */
export interface PatentStructureData {
  patentNumber: string;
  title: string;
  claims: PatentClaim[];
  summary: string;
}

/**
 * 特許構成表タスクステータス
 */
export enum PatentStructureTableStatus {
  PROCESSING = "PROCESSING",
  COMPLETED = "COMPLETED",
  ERROR = "ERROR",
}

/**
 * 特許構成表タスクエンティティ
 */
export interface PatentStructureTableTask {
  patentStructureTableTaskId: string;
  threadId: string;
  userId: string;
  taskId: string;
  filename: string;
  fileSizeBytes: number;
  status: PatentStructureTableStatus;
  patentNumber?: string;
  title?: string;
  claims?: PatentClaim[];
  summary?: string;
  errorMessage?: string;
  errorDetails?: string;
  processingTimeMs?: number;
  createdAt: Date;
  updatedAt: Date;
}

/**
 * 特許構成表タスク取得APIレスポンス
 */
export interface GetPatentStructureTableTaskResponse {
  status: string;
  task: PatentStructureTableTask;
}

/**
 * 特許構成表タスク一覧取得APIレスポンス
 */
export interface GetPatentStructureTableTasksResponse {
  status: string;
  tasks: PatentStructureTableTask[];
}
