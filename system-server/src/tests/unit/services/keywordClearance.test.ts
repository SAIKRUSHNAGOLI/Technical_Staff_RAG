import { describe, it, expect, vi, beforeEach } from "vitest";
import { executeKeywordClearance } from "../../../services/keywordClearance.js";
import { globalPrisma } from "../../../libs/dbClient.js";
import { KeywordClearanceStatus } from "@prisma/client";

// Prisma と fetch のモック
vi.mock("../../../libs/dbClient.js", () => ({
  globalPrisma: {
    keywordClearanceTask: {
      create: vi.fn(),
      update: vi.fn(),
    },
    keywordClearanceTaskDetail: {
      create: vi.fn(),
    },
  },
}));

// fetch のグローバルモック
global.fetch = vi.fn();

describe("KeywordClearance Service", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe("executeKeywordClearance", () => {
    const mockThreadId = "test-thread-id";
    const mockUserId = "test-user-id";
    const mockInventionClaims = "テスト発明の説明";
    const mockKeywords = [
      {
        title: "キーワード1",
        category: "MOLECULAR_STRUCTURE",
        keyword: {
          base: "ポリイミド",
          top_concept: ["高分子"],
          bottom_concept: ["感光性ポリイミド"],
          synonym: ["PI"],
        },
        importance: 0.8,
      },
    ];
    const mockTargetPatentNumbers = ["JP2021-123456", "JP2020-987654"];
    const mockCsvFileName = "test.csv";

    it("CSV指定モード（useTargetPatents=true）でキーワード特許クリアランスを実行できる", async () => {
      const mockTask = {
        keywordClearanceTaskId: "task-id",
        threadId: mockThreadId,
        userId: mockUserId,
        taskId: "keyword_clearance_test",
        keywords: mockKeywords,
        targetPatentNumbers: mockTargetPatentNumbers,
        csvFileName: mockCsvFileName,
        status: KeywordClearanceStatus.PROCESSING,
      };

      (
        globalPrisma.keywordClearanceTask.create as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue(mockTask);

      const mockApiResponse = {
        status: "completed",
        message: "分析完了",
        taskId: mockTask.taskId,
        threadId: mockThreadId,
        summaryTable: [],
        claimEvaluations: [],
        totalPatents: 2,
        matchCount: 1,
        uncertainCount: 0,
        mismatchCount: 1,
      };

      (
        global.fetch as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue({
        ok: true,
        json: async () => mockApiResponse,
      });

      (
        globalPrisma.keywordClearanceTask.update as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue({
        ...mockTask,
        status: KeywordClearanceStatus.COMPLETED,
      });

      const result = await executeKeywordClearance(
        mockThreadId,
        mockUserId,
        mockInventionClaims,
        mockKeywords,
        mockTargetPatentNumbers,
        true,
        mockCsvFileName
      );

      expect(result.status).toBe("completed");
      expect(globalPrisma.keywordClearanceTask.create).toHaveBeenCalled();
      expect(global.fetch).toHaveBeenCalled();
    });

    it("ベクトル検索モード（useTargetPatents=false）で実行できる", async () => {
      const mockTask = {
        keywordClearanceTaskId: "task-id",
        threadId: mockThreadId,
        userId: mockUserId,
        taskId: "keyword_clearance_test",
        keywords: mockKeywords,
        targetPatentNumbers: [],
        csvFileName: null,
        status: KeywordClearanceStatus.PROCESSING,
      };

      (
        globalPrisma.keywordClearanceTask.create as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue(mockTask);

      const mockApiResponse = {
        status: "completed",
        message: "分析完了",
        taskId: mockTask.taskId,
        threadId: mockThreadId,
        summaryTable: [],
        claimEvaluations: [],
        totalPatents: 0,
        matchCount: 0,
        uncertainCount: 0,
        mismatchCount: 0,
      };

      (
        global.fetch as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue({
        ok: true,
        json: async () => mockApiResponse,
      });

      (
        globalPrisma.keywordClearanceTask.update as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue({
        ...mockTask,
        status: KeywordClearanceStatus.COMPLETED,
      });

      const result = await executeKeywordClearance(
        mockThreadId,
        mockUserId,
        mockInventionClaims,
        mockKeywords,
        mockTargetPatentNumbers,
        false,
        undefined
      );

      expect(result.status).toBe("completed");
      expect(globalPrisma.keywordClearanceTask.create).toHaveBeenCalledWith({
        data: expect.objectContaining({
          targetPatentNumbers: [],
          csvFileName: null,
        }),
      });
    });
  });
});
