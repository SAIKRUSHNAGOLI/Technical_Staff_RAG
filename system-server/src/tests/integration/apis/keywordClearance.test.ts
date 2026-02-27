import { describe, it, expect, vi, beforeEach } from "vitest";

// 環境変数のモックをhoistedで設定
vi.hoisted(() => {
  process.env.JWT_SECRET = "test_secret";
});

import { Hono } from "hono";
import { keywordClearanceRouter } from "../../../apis/keywordClearance.js";
import { TestAuthHelper } from "../../helpers/authHelper.js";

// サービス関数のモック
vi.mock("../../../services/keywordClearance.js", () => ({
  executeKeywordClearance: vi.fn(),
  getKeywordClearanceTasksByThreadId: vi.fn(),
  getKeywordClearanceTaskByTaskId: vi.fn(),
  getKeywordClearanceDetailsByTaskId: vi.fn(),
  getKeywordClearanceDetailById: vi.fn(),
  getKeywordClearanceDetailByComparisonId: vi.fn(),
}));

// モジュールのインポート（モック後）
import {
  getKeywordClearanceDetailsByTaskId,
  getKeywordClearanceDetailById,
  getKeywordClearanceDetailByComparisonId,
} from "../../../services/keywordClearance.js";
import { getUserById } from "../../../services/user.js";

// getUserIdのモック
vi.mock("../../../services/user.js", () => ({
  getUserById: vi.fn(),
}));

// モックデータ
const mockUser = {
  userId: "test-user-id",
  email: "test@example.com",
  name: "Test User",
  affiliation: "Test Affiliation",
  position: "Test Position",
  createdAt: new Date(),
  updatedAt: new Date(),
};

const mockTaskDetail = {
  keywordClearanceTaskDetailId: "test-detail-id",
  keywordClearanceTaskId: "test-task-id",
  comparisonId: "test-comparison-id",
  patentNumber: "JP2021-123456",
  patentTitle: "テスト特許タイトル",
  overallJudgment: "○",
  judgmentReason: "判定理由のテキスト",
  importanceScore: 0.8,
  matchedKeywords: ["キーワード1", "キーワード2"],
  matchedLocations: ["請求項1", "実施例1"],
  googlePatentsUrl: "https://patents.google.com/patent/JP2021123456",
  claimDetails: [
    {
      patent_number: "JP2021-123456",
      claim_number: "1",
      claim_content: "請求項1の内容",
      claim_item_evaluations: [
        {
          item_number: "1-1",
          item_description: "構成要件1-1の説明",
          evaluation: "○",
          base_keyword: "ベースキーワード",
          matched_word: "マッチした単語",
          explanation: "評価の説明",
        },
      ],
    },
  ],
  createdAt: new Date(),
  updatedAt: new Date(),
};

describe("Keyword Clearance API Integration Tests", () => {
  let app: Hono;

  beforeEach(async () => {
    app = new Hono();
    app.route("/keyword-clearance", keywordClearanceRouter);
    vi.clearAllMocks();
    vi.mocked(getUserById).mockResolvedValue(mockUser);
  });

  describe("GET /keyword-clearance/:taskId/details", () => {
    it("タスクIDから詳細一覧を取得できる", async () => {
      // Arrange
      const taskId = "test-task-id";
      const headers = await TestAuthHelper.generateBearerHeaders();
      vi.mocked(getKeywordClearanceDetailsByTaskId).mockResolvedValue([
        mockTaskDetail,
      ]);

      // Act
      const res = await app.request(`/keyword-clearance/${taskId}/details`, {
        method: "GET",
        headers,
      });

      // Assert
      expect(res.status).toBe(200);
      const responseData = await res.json();
      expect(responseData.status).toBe("success");
      expect(responseData.details).toHaveLength(1);
      expect(responseData.details[0].comparisonId).toBe(
        mockTaskDetail.comparisonId
      );
      expect(getKeywordClearanceDetailsByTaskId).toHaveBeenCalledWith(taskId);
    });

    it("詳細が存在しない場合は空配列を返す", async () => {
      // Arrange
      const taskId = "nonexistent-task-id";
      const headers = await TestAuthHelper.generateBearerHeaders();
      vi.mocked(getKeywordClearanceDetailsByTaskId).mockResolvedValue([]);

      // Act
      const res = await app.request(`/keyword-clearance/${taskId}/details`, {
        method: "GET",
        headers,
      });

      // Assert
      expect(res.status).toBe(200);
      const responseData = await res.json();
      expect(responseData.status).toBe("success");
      expect(responseData.details).toHaveLength(0);
    });

    it("認証なしで401を返す", async () => {
      // Arrange
      const taskId = "test-task-id";

      // Act
      const res = await app.request(`/keyword-clearance/${taskId}/details`, {
        method: "GET",
      });

      // Assert
      expect(res.status).toBe(401);
      const responseData = await res.json();
      expect(responseData.success).toBe(false);
    });
  });

  describe("GET /keyword-clearance/details/:detailId", () => {
    it("詳細IDから詳細を取得できる", async () => {
      // Arrange
      const detailId = "test-detail-id";
      const headers = await TestAuthHelper.generateBearerHeaders();
      vi.mocked(getKeywordClearanceDetailById).mockResolvedValue(
        mockTaskDetail
      );

      // Act
      const res = await app.request(`/keyword-clearance/details/${detailId}`, {
        method: "GET",
        headers,
      });

      // Assert
      expect(res.status).toBe(200);
      const responseData = await res.json();
      expect(responseData.status).toBe("success");
      expect(responseData.detail.comparisonId).toBe(
        mockTaskDetail.comparisonId
      );
      expect(getKeywordClearanceDetailById).toHaveBeenCalledWith(detailId);
    });

    it("詳細が存在しない場合は404を返す", async () => {
      // Arrange
      const detailId = "nonexistent-detail-id";
      const headers = await TestAuthHelper.generateBearerHeaders();
      vi.mocked(getKeywordClearanceDetailById).mockResolvedValue(null);

      // Act
      const res = await app.request(`/keyword-clearance/details/${detailId}`, {
        method: "GET",
        headers,
      });

      // Assert
      expect(res.status).toBe(404);
      const responseData = await res.json();
      expect(responseData.error).toBe("詳細情報が見つかりません");
    });

    it("認証なしで401を返す", async () => {
      // Arrange
      const detailId = "test-detail-id";

      // Act
      const res = await app.request(`/keyword-clearance/details/${detailId}`, {
        method: "GET",
      });

      // Assert
      expect(res.status).toBe(401);
      const responseData = await res.json();
      expect(responseData.success).toBe(false);
    });
  });

  describe("GET /keyword-clearance/details/comparison/:comparisonId", () => {
    it("comparisonIdから詳細を取得できる", async () => {
      // Arrange
      const comparisonId = "test-comparison-id";
      const headers = await TestAuthHelper.generateBearerHeaders();
      vi.mocked(getKeywordClearanceDetailByComparisonId).mockResolvedValue(
        mockTaskDetail
      );

      // Act
      const res = await app.request(
        `/keyword-clearance/details/comparison/${comparisonId}`,
        {
          method: "GET",
          headers,
        }
      );

      // Assert
      expect(res.status).toBe(200);
      const responseData = await res.json();
      expect(responseData.status).toBe("success");
      expect(responseData.detail.comparisonId).toBe(
        mockTaskDetail.comparisonId
      );
      expect(getKeywordClearanceDetailByComparisonId).toHaveBeenCalledWith(
        comparisonId
      );
    });

    it("詳細が存在しない場合は404を返す", async () => {
      // Arrange
      const comparisonId = "nonexistent-comparison-id";
      const headers = await TestAuthHelper.generateBearerHeaders();
      vi.mocked(getKeywordClearanceDetailByComparisonId).mockResolvedValue(
        null
      );

      // Act
      const res = await app.request(
        `/keyword-clearance/details/comparison/${comparisonId}`,
        {
          method: "GET",
          headers,
        }
      );

      // Assert
      expect(res.status).toBe(404);
      const responseData = await res.json();
      expect(responseData.error).toBe("詳細情報が見つかりません");
    });

    it("認証なしで401を返す", async () => {
      // Arrange
      const comparisonId = "test-comparison-id";

      // Act
      const res = await app.request(
        `/keyword-clearance/details/comparison/${comparisonId}`,
        {
          method: "GET",
        }
      );

      // Assert
      expect(res.status).toBe(401);
      const responseData = await res.json();
      expect(responseData.success).toBe(false);
    });
  });
});
