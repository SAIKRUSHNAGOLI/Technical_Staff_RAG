import { describe, it, expect, vi, beforeEach } from "vitest";
import { receiveProgress } from "../../../services/patentClearanceProgress.js";
import { globalPrisma } from "../../../libs/dbClient.js";
import {
  PatentClearanceStatus,
  KeywordClearanceStatus,
} from "@prisma/client";

// Prisma のモック
vi.mock("../../../libs/dbClient.js", () => ({
  globalPrisma: {
    patentClearanceTask: {
      findFirst: vi.fn(),
      update: vi.fn(),
    },
    keywordClearanceTask: {
      findFirst: vi.fn(),
      update: vi.fn(),
    },
  },
}));

describe("PatentClearanceProgress Service", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe("receiveProgress", () => {
    const mockThreadId = "test-thread-id";
    const mockTaskId = "test-task-id";

    it("PatentClearanceTask が存在する場合は PatentClearanceTask を更新する", async () => {
      const mockTask = {
        patentClearanceTaskId: "patent-task-id",
        threadId: mockThreadId,
        taskId: mockTaskId,
        status: PatentClearanceStatus.PROCESSING,
      };

      (
        globalPrisma.patentClearanceTask.findFirst as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue(mockTask);

      const progress = {
        taskId: mockTaskId,
        phase: "COMPLETED" as const,
        message: "完了しました",
        progress_percentage: 100,
      };

      await receiveProgress(mockThreadId, progress);

      // PatentClearanceTask が検索されたことを確認
      expect(globalPrisma.patentClearanceTask.findFirst).toHaveBeenCalledWith({
        where: {
          threadId: mockThreadId,
          taskId: mockTaskId,
        },
      });

      // PatentClearanceTask が更新されたことを確認
      expect(globalPrisma.patentClearanceTask.update).toHaveBeenCalledWith({
        where: { patentClearanceTaskId: "patent-task-id" },
        data: { status: PatentClearanceStatus.COMPLETED },
      });

      // KeywordClearanceTask は検索されていないことを確認
      expect(globalPrisma.keywordClearanceTask.findFirst).not.toHaveBeenCalled();
    });

    it("PatentClearanceTask が存在せず KeywordClearanceTask が存在する場合は KeywordClearanceTask を更新する", async () => {
      const mockKeywordTask = {
        keywordClearanceTaskId: "keyword-task-id",
        threadId: mockThreadId,
        taskId: mockTaskId,
        status: KeywordClearanceStatus.PROCESSING,
      };

      // PatentClearanceTask は null を返す
      (
        globalPrisma.patentClearanceTask.findFirst as unknown as {
          mockResolvedValue: (value: null) => void;
        }
      ).mockResolvedValue(null);

      // KeywordClearanceTask は存在する
      (
        globalPrisma.keywordClearanceTask.findFirst as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue(mockKeywordTask);

      const progress = {
        taskId: mockTaskId,
        phase: "COMPLETED" as const,
        message: "完了しました",
        progress_percentage: 100,
      };

      await receiveProgress(mockThreadId, progress);

      // PatentClearanceTask が検索されたことを確認
      expect(globalPrisma.patentClearanceTask.findFirst).toHaveBeenCalledWith({
        where: {
          threadId: mockThreadId,
          taskId: mockTaskId,
        },
      });

      // KeywordClearanceTask が検索されたことを確認
      expect(globalPrisma.keywordClearanceTask.findFirst).toHaveBeenCalledWith({
        where: {
          threadId: mockThreadId,
          taskId: mockTaskId,
        },
      });

      // KeywordClearanceTask が更新されたことを確認
      expect(globalPrisma.keywordClearanceTask.update).toHaveBeenCalledWith({
        where: { keywordClearanceTaskId: "keyword-task-id" },
        data: { status: KeywordClearanceStatus.COMPLETED },
      });

      // PatentClearanceTask は更新されていないことを確認
      expect(globalPrisma.patentClearanceTask.update).not.toHaveBeenCalled();
    });

    it("PROCESSING フェーズで PatentClearanceTask を PROCESSING ステータスに更新する", async () => {
      const mockTask = {
        patentClearanceTaskId: "patent-task-id",
        threadId: mockThreadId,
        taskId: mockTaskId,
        status: PatentClearanceStatus.PROCESSING,
      };

      (
        globalPrisma.patentClearanceTask.findFirst as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue(mockTask);

      const progress = {
        taskId: mockTaskId,
        phase: "PROCESSING" as const,
        message: "処理中",
        progress_percentage: 50,
      };

      await receiveProgress(mockThreadId, progress);

      expect(globalPrisma.patentClearanceTask.update).toHaveBeenCalledWith({
        where: { patentClearanceTaskId: "patent-task-id" },
        data: { status: PatentClearanceStatus.PROCESSING },
      });
    });

    it("ERROR フェーズで PatentClearanceTask を ERROR ステータスに更新し、エラーメッセージを保存する", async () => {
      const mockTask = {
        patentClearanceTaskId: "patent-task-id",
        threadId: mockThreadId,
        taskId: mockTaskId,
        status: PatentClearanceStatus.PROCESSING,
      };

      (
        globalPrisma.patentClearanceTask.findFirst as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue(mockTask);

      const progress = {
        taskId: mockTaskId,
        phase: "ERROR" as const,
        message: "エラーが発生しました",
        progress_percentage: 0,
        error: "テストエラーメッセージ",
      };

      await receiveProgress(mockThreadId, progress);

      expect(globalPrisma.patentClearanceTask.update).toHaveBeenCalledWith({
        where: { patentClearanceTaskId: "patent-task-id" },
        data: {
          status: PatentClearanceStatus.ERROR,
          errorMessage: "テストエラーメッセージ",
        },
      });
    });

    it("ERROR フェーズで KeywordClearanceTask を ERROR ステータスに更新し、エラーメッセージを保存する", async () => {
      const mockKeywordTask = {
        keywordClearanceTaskId: "keyword-task-id",
        threadId: mockThreadId,
        taskId: mockTaskId,
        status: KeywordClearanceStatus.PROCESSING,
      };

      (
        globalPrisma.patentClearanceTask.findFirst as unknown as {
          mockResolvedValue: (value: null) => void;
        }
      ).mockResolvedValue(null);

      (
        globalPrisma.keywordClearanceTask.findFirst as unknown as {
          mockResolvedValue: (value: unknown) => void;
        }
      ).mockResolvedValue(mockKeywordTask);

      const progress = {
        taskId: mockTaskId,
        phase: "ERROR" as const,
        message: "エラーが発生しました",
        progress_percentage: 0,
        error: "テストエラーメッセージ",
      };

      await receiveProgress(mockThreadId, progress);

      expect(globalPrisma.keywordClearanceTask.update).toHaveBeenCalledWith({
        where: { keywordClearanceTaskId: "keyword-task-id" },
        data: {
          status: KeywordClearanceStatus.ERROR,
          errorMessage: "テストエラーメッセージ",
        },
      });
    });

    it("どちらのタスクも存在しない場合は警告を出力して処理を終了する", async () => {
      // モックコンソール
      const consoleWarnSpy = vi.spyOn(console, "warn").mockImplementation(() => {});

      // どちらのタスクも存在しない
      (
        globalPrisma.patentClearanceTask.findFirst as unknown as {
          mockResolvedValue: (value: null) => void;
        }
      ).mockResolvedValue(null);

      (
        globalPrisma.keywordClearanceTask.findFirst as unknown as {
          mockResolvedValue: (value: null) => void;
        }
      ).mockResolvedValue(null);

      const progress = {
        taskId: mockTaskId,
        phase: "COMPLETED" as const,
        message: "完了しました",
        progress_percentage: 100,
      };

      await receiveProgress(mockThreadId, progress);

      // 警告が出力されたことを確認
      expect(consoleWarnSpy).toHaveBeenCalledWith(
        expect.stringContaining("Task not found for thread")
      );

      // どちらのタスクも更新されていないことを確認
      expect(globalPrisma.patentClearanceTask.update).not.toHaveBeenCalled();
      expect(globalPrisma.keywordClearanceTask.update).not.toHaveBeenCalled();

      consoleWarnSpy.mockRestore();
    });
  });
});
