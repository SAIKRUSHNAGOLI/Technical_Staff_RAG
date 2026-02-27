import { describe, it, expect, vi, beforeEach } from "vitest";
import {
  executeWhitespaceV2Step1,
  executeWhitespaceV2Step2Background,
} from "../../../services/patentWhitespaceV2.js";
import { globalPrisma } from "../../../libs/dbClient.js";
import { PatentWhitespaceV2Status } from "../../../types/enum/PatentWhitespaceV2Status.js";

// Prisma と fetch のモック
vi.mock("../../../libs/dbClient.js", () => ({
  globalPrisma: {
    patentWhitespaceV2Task: {
      create: vi.fn(),
      update: vi.fn(),
      findUnique: vi.fn(),
    },
  },
}));

// fetch のグローバルモック
global.fetch = vi.fn();

describe("PatentWhitespaceV2 Service", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe("executeWhitespaceV2Step1", () => {
    const mockThreadId = "test-thread-id";
    const mockUserId = "test-user-id";
    const mockProvisionalClaims = ["テスト請求項1", "テスト請求項2"];

    it("Step1が正常に実行できる", async () => {
      // Prisma モックの設定
      const mockTask = {
        patentWhitespaceV2TaskId: "task-id",
        threadId: mockThreadId,
        userId: mockUserId,
        taskId: expect.stringContaining("patent_whitespace_v2_"),
        provisionalClaims: mockProvisionalClaims,
        status: PatentWhitespaceV2Status.STEP1_SEARCHING,
      };

      (
        globalPrisma.patentWhitespaceV2Task.create as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue(mockTask);

      // AI Agent Server のモックレスポンス
      const mockAiAgentResponse = {
        status: "step1_completed",
        message: "概要リスト生成が完了しました",
        taskId: mockTask.taskId,
        threadId: mockThreadId,
        comparisonTable: {
          provisional_claims: [],
          patents: [],
          total_count: 0,
        },
        totalCount: 0,
      };

      (
        global.fetch as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue({
        ok: true,
        json: async () => mockAiAgentResponse,
      });

      // 実行
      const result = await executeWhitespaceV2Step1(
        mockThreadId,
        mockUserId,
        mockProvisionalClaims
      );

      // 検証1: タスクが作成されていること
      expect(globalPrisma.patentWhitespaceV2Task.create).toHaveBeenCalled();

      // 検証2: AI Agent Serverが呼ばれていること
      expect(global.fetch).toHaveBeenCalled();

      // 検証3: 結果が正しいこと
      expect(result.status).toBe("step1_completed");
      expect(result.taskId).toBe(mockTask.taskId);
    });

    it("AI Agent Serverエラー時にエラーを返す", async () => {
      // Prisma モックの設定
      const mockTask = {
        patentWhitespaceV2TaskId: "task-id",
        threadId: mockThreadId,
        userId: mockUserId,
        taskId: "test-task-id",
        provisionalClaims: mockProvisionalClaims,
        status: PatentWhitespaceV2Status.STEP1_SEARCHING,
      };

      (
        globalPrisma.patentWhitespaceV2Task.create as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue(mockTask);

      // AI Agent Server のエラーレスポンス
      (
        global.fetch as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue({
        ok: false,
        status: 500,
        text: async () => "Internal Server Error",
      });

      // 実行と検証
      await expect(
        executeWhitespaceV2Step1(
          mockThreadId,
          mockUserId,
          mockProvisionalClaims
        )
      ).rejects.toThrow();

      // エラー時にタスクが更新されていることを確認
      expect(globalPrisma.patentWhitespaceV2Task.update).toHaveBeenCalled();
    });
  });

  describe("executeWhitespaceV2Step2Background", () => {
    const mockThreadId = "test-thread-id";
    const mockUserId = "test-user-id";
    const mockTaskId = "test-task-id";
    const mockProvisionalClaims = ["テスト請求項1"];
    const mockTargetPatentNumbers = ["JP2024-123456"];
    const mockStep1ComparisonTable = {
      provisional_claims: [],
      patents: [],
      total_count: 0,
    };

    it("Step2が正常に実行できる", async () => {
      // Prisma モックの設定
      const mockTask = {
        patentWhitespaceV2TaskId: "task-id",
        threadId: mockThreadId,
        userId: mockUserId,
        taskId: mockTaskId,
        provisionalClaims: mockProvisionalClaims,
        status: PatentWhitespaceV2Status.STEP1_COMPLETED,
      };

      (
        globalPrisma.patentWhitespaceV2Task.findUnique as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue(mockTask);

      // AI Agent Server のモックSSEストリーム
      const mockStreamData = [
        'data: {"type": "progress", "message": "処理中...", "progress": 50}\n\n',
        'data: {"type": "completed", "detailed_comparison_table": {}, "total_patents": 1}\n\n',
      ];

      const mockResponse = {
        ok: true,
        body: {
          getReader: vi.fn(() => ({
            read: vi
              .fn()
              .mockResolvedValueOnce({
                done: false,
                value: new TextEncoder().encode(mockStreamData[0]),
              })
              .mockResolvedValueOnce({
                done: false,
                value: new TextEncoder().encode(mockStreamData[1]),
              })
              .mockResolvedValueOnce({ done: true, value: undefined }),
          })),
        },
      };

      (
        global.fetch as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue(mockResponse);

      // 実行
      await executeWhitespaceV2Step2Background(
        mockTaskId,
        mockProvisionalClaims,
        mockTargetPatentNumbers,
        mockStep1ComparisonTable
      );

      // 検証1: タスクが取得されていること
      expect(globalPrisma.patentWhitespaceV2Task.findUnique).toHaveBeenCalled();

      // 検証2: AI Agent Serverが呼ばれていること
      expect(global.fetch).toHaveBeenCalled();
    });

    it("タスクが見つからない場合にエラーを返す", async () => {
      // Prisma モックの設定（タスクが見つからない）
      (
        globalPrisma.patentWhitespaceV2Task.findUnique as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue(null);

      // 実行と検証
      await expect(
        executeWhitespaceV2Step2Background(
          mockTaskId,
          mockProvisionalClaims,
          mockTargetPatentNumbers,
          mockStep1ComparisonTable
        )
      ).rejects.toThrow();
    });
  });
});
