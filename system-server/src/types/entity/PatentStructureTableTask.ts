import { PatentStructureTableStatus } from "../enum/PatentStructureTableStatus.js";

/**
 * Patent Structure Table Task Entity
 * 特許の構成表作成タスクのエンティティ
 */
export interface PatentStructureTableTask {
  patentStructureTableTaskId: string;
  threadId: string;
  userId: string;
  taskId: string;
  filename: string;
  fileSizeBytes: number;
  status: PatentStructureTableStatus;
  patentNumber: string | null;
  title: string | null;
  claims: unknown | null; // JSON data
  summary: string | null;
  errorMessage: string | null;
  errorDetails: string | null;
  processingTimeMs: number | null;
  createdAt: Date;
  updatedAt: Date;
}

/**
 * Patent Structure Table Extract Result
 * 特許構成表抽出結果
 */
export interface PatentStructureTableExtractResult {
  status: "completed" | "error";
  message: string;
  taskId: string;
  threadId: string;
  structuredData: {
    patentNumber: string;
    title: string;
    claims: PatentClaim[];
    summary: string;
  } | null;
  errorMessage: string | null;
}

/**
 * Claim Image
 * 請求項に紐づく画像データ（化学構造式など）
 */
export interface ClaimImage {
  imageData: string;
  imageFormat: string;
  pageNumber: number;
  positionX: number;
  positionY: number;
  width: number;
  height: number;
  referenceTag: string | null;
}

/**
 * Patent Claim
 * 特許請求項
 */
export interface PatentClaim {
  claimNumber: string;
  claimItems: PatentClaimItem[];
  summary: string;
  images?: ClaimImage[];
}

/**
 * Patent Claim Item
 * 特許請求項の構成要素
 */
export interface PatentClaimItem {
  itemNumber: string;
  description: string;
  referenceNumbers: string[];
  images?: ClaimImage[];
}
