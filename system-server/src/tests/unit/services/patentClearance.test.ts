import { describe, it, expect, vi, beforeEach } from "vitest";
import { executePatentClearance } from "../../../services/patentClearance.js";
import { globalPrisma } from "../../../libs/dbClient.js";
import { PatentClearanceStatus } from "../../../types/enum/PatentClearanceStatus.js";

// Prisma と fetch のモック
vi.mock("../../../libs/dbClient.js", () => ({
  globalPrisma: {
    patentClearanceTask: {
      create: vi.fn(),
      update: vi.fn(),
    },
    patentClearanceTaskDetail: {
      create: vi.fn(),
    },
  },
}));

// fetch のグローバルモック
global.fetch = vi.fn();

describe("PatentClearance Service", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe("executePatentClearance", () => {
    const mockThreadId = "test-thread-id";
    const mockUserId = "test-user-id";
    const mockInventionClaims = "テスト発明の説明";
    const mockTargetPatentNumbers = ["JP2021-123456", "JP2020-987654"];
    const mockCsvFileName = "test.csv";

    it("CSV指定モード（useTargetPatents=true）で特許クリアランスを実行できる", async () => {
      // Prisma モックの設定
      const mockTask = {
        patentClearanceTaskId: "task-id",
        threadId: mockThreadId,
        userId: mockUserId,
        taskId: expect.stringContaining("patent_clearance_"),
        inventionClaims: mockInventionClaims,
        targetPatentNumbers: mockTargetPatentNumbers,
        csvFileName: mockCsvFileName,
        status: PatentClearanceStatus.PROCESSING,
      };

      (
        globalPrisma.patentClearanceTask.create as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue(mockTask);

      // fetch モックの設定（成功レスポンス）
      const mockApiResponse = {
        status: "completed",
        message: "分析完了",
        taskId: mockTask.taskId,
        threadId: mockThreadId,
        analysisResults: {
          items: [
            {
              patent_number: "JP2021-123456",
              patent_title: "テスト特許",
              comparison_tables: [
                {
                  claim_details: [
                    {
                      claim_number: "1",
                      product_match: "○",
                      match_score: 85,
                      rationale: "テスト根拠",
                    },
                  ],
                },
              ],
            },
          ],
        },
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
        globalPrisma.patentClearanceTask.update as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue({
        ...mockTask,
        status: PatentClearanceStatus.COMPLETED,
      });

      // 実行
      const result = await executePatentClearance(
        mockThreadId,
        mockUserId,
        mockInventionClaims,
        mockTargetPatentNumbers,
        true, // useTargetPatents = true
        mockCsvFileName
      );

      // 検証
      expect(result.status).toBe("completed");
      expect(globalPrisma.patentClearanceTask.create).toHaveBeenCalledWith({
        data: expect.objectContaining({
          threadId: mockThreadId,
          userId: mockUserId,
          inventionClaims: mockInventionClaims,
          targetPatentNumbers: mockTargetPatentNumbers,
          csvFileName: mockCsvFileName,
          status: PatentClearanceStatus.PROCESSING,
        }),
      });

      // AI Agent Server API呼び出しの検証
      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining("/patent-clearance/execute"),
        expect.objectContaining({
          method: "POST",
          body: expect.stringContaining('"use_target_patents":true'),
        })
      );
    });

    it("ベクトル検索モード（useTargetPatents=false）で特許クリアランスを実行できる", async () => {
      // Prisma モックの設定
      const mockTask = {
        patentClearanceTaskId: "task-id",
        threadId: mockThreadId,
        userId: mockUserId,
        taskId: expect.stringContaining("patent_clearance_"),
        inventionClaims: mockInventionClaims,
        targetPatentNumbers: [], // ベクトル検索モードでは空配列
        csvFileName: null,
        status: PatentClearanceStatus.PROCESSING,
      };

      (
        globalPrisma.patentClearanceTask.create as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue(mockTask);

      // fetch モックの設定（成功レスポンス）
      const mockApiResponse = {
        status: "completed",
        message: "分析完了",
        taskId: mockTask.taskId,
        threadId: mockThreadId,
        analysisResults: {
          items: [],
        },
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
        globalPrisma.patentClearanceTask.update as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue({
        ...mockTask,
        status: PatentClearanceStatus.COMPLETED,
      });

      // 実行（useTargetPatents = false）
      const result = await executePatentClearance(
        mockThreadId,
        mockUserId,
        mockInventionClaims,
        mockTargetPatentNumbers, // この配列は無視される
        false, // useTargetPatents = false
        undefined // csvFileName = undefined
      );

      // 検証
      expect(result.status).toBe("completed");
      expect(globalPrisma.patentClearanceTask.create).toHaveBeenCalledWith({
        data: expect.objectContaining({
          targetPatentNumbers: [], // ベクトル検索モードでは空配列
          csvFileName: null,
        }),
      });

      // AI Agent Server API呼び出しの検証
      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining("/patent-clearance/execute"),
        expect.objectContaining({
          method: "POST",
          body: expect.stringContaining('"use_target_patents":false'),
        })
      );
    });

    it("AI Agent Server APIエラー時に適切にエラーハンドリングする", async () => {
      const mockTask = {
        patentClearanceTaskId: "task-id",
        threadId: mockThreadId,
        userId: mockUserId,
        taskId: expect.stringContaining("patent_clearance_"),
      };

      (
        globalPrisma.patentClearanceTask.create as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue(mockTask);

      // fetch モックの設定（エラーレスポンス）
      (
        global.fetch as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue({
        ok: false,
        status: 500,
        text: async () => "Internal Server Error",
      });

      (
        globalPrisma.patentClearanceTask.update as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue({
        ...mockTask,
        status: PatentClearanceStatus.ERROR,
      });

      // エラーが投げられることを検証
      await expect(
        executePatentClearance(
          mockThreadId,
          mockUserId,
          mockInventionClaims,
          mockTargetPatentNumbers,
          true,
          mockCsvFileName
        )
      ).rejects.toThrow();

      // エラーステータスに更新されることを検証
      expect(globalPrisma.patentClearanceTask.update).toHaveBeenCalledWith(
        expect.objectContaining({
          data: expect.objectContaining({
            status: PatentClearanceStatus.ERROR,
          }),
        })
      );
    });
  });
});
