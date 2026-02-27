/**
 * 画像表示機能のテスト用モックデータ
 * Base64エンコードされた小さなサンプル画像を含む
 */
import { ClaimImageSchema, PatentClaim } from "@/types/entity/PatentStructureTableTask";

/**
 * 1x1ピクセルの赤色PNG画像（Base64エンコード）
 * テスト用の最小サイズ画像
 */
const SAMPLE_RED_PNG =
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg==";

/**
 * 1x1ピクセルの青色PNG画像（Base64エンコード）
 */
const SAMPLE_BLUE_PNG =
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M/wHwAEBgIApD5fRAAAAABJRU5ErkJggg==";

/**
 * 1x1ピクセルの緑色PNG画像（Base64エンコード）
 */
const SAMPLE_GREEN_PNG =
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPj/HwADBwIAMCbHYQAAAABJRU5ErkJggg==";

/**
 * モック画像データ1: 化合物構造式
 */
export const mockClaimImage1: ClaimImageSchema = {
  imageData: SAMPLE_RED_PNG,
  imageFormat: "png",
  pageNumber: 5,
  positionX: 100,
  positionY: 200,
  width: 400,
  height: 300,
  referenceTag: "【化1】",
};

/**
 * モック画像データ2: 反応スキーム
 */
export const mockClaimImage2: ClaimImageSchema = {
  imageData: SAMPLE_BLUE_PNG,
  imageFormat: "png",
  pageNumber: 6,
  positionX: 150,
  positionY: 250,
  width: 450,
  height: 350,
  referenceTag: "【化2】",
};

/**
 * モック画像データ3: グラフ
 */
export const mockClaimImage3: ClaimImageSchema = {
  imageData: SAMPLE_GREEN_PNG,
  imageFormat: "png",
  pageNumber: 8,
  positionX: 120,
  positionY: 180,
  width: 500,
  height: 400,
  referenceTag: "【図1】",
};

/**
 * 画像データ付きのモック請求項
 */
export const mockClaimWithImages: PatentClaim = {
  claimNumber: "1",
  claimText: "次の構成要素A～Cからなる化合物...",
  claimType: "独立項",
  claimItems: [
    {
      itemNumber: "A",
      description: "ベンゼン環を有する有機化合物であって、【化1】で表される構造を含む",
      referenceNumbers: ["1", "2", "3"],
      images: [mockClaimImage1], // 構成要素Aに紐づく画像
    },
    {
      itemNumber: "B",
      description: "触媒として機能する金属錯体",
      referenceNumbers: ["4", "5"],
      // 画像なし
    },
    {
      itemNumber: "C",
      description: "反応溶媒としての有機溶剤",
      referenceNumbers: ["6"],
      // 画像なし
    },
  ],
  summary: "新規な有機化合物とその製造方法",
  images: [mockClaimImage2, mockClaimImage3], // 請求項全体に紐づく画像
};

/**
 * 画像なしのモック請求項
 */
export const mockClaimWithoutImages: PatentClaim = {
  claimNumber: "2",
  claimText: "請求項1に記載の化合物を用いた製造方法...",
  claimType: "従属項",
  claimItems: [
    {
      itemNumber: "D",
      description: "温度を60℃～80℃に維持する工程",
      referenceNumbers: [],
    },
    {
      itemNumber: "E",
      description: "圧力を0.1MPa～0.5MPaに制御する工程",
      referenceNumbers: [],
    },
  ],
  summary: "請求項1の化合物を用いた製造方法",
  // 画像なし
};

/**
 * テスト用の完全な特許構成表データ
 */
export const mockPatentStructureData = {
  patentNumber: "JP2024-123456",
  title: "新規有機化合物およびその製造方法",
  claims: [mockClaimWithImages, mockClaimWithoutImages],
  summary: "本発明は、新規な有機化合物とその効率的な製造方法に関する。",
};
