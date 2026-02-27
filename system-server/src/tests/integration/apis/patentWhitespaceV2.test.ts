import { describe, it, expect, vi, beforeEach } from "vitest";

// 環境変数のモックをhoistedで設定
vi.hoisted(() => {
  process.env.JWT_SECRET = "test_secret";
});

import { Hono } from "hono";
import { patentWhitespaceV2Router } from "../../../apis/patentWhitespaceV2.js";
import { TestAuthHelper } from "../../helpers/authHelper.js";

// サービス関数のモック
vi.mock("../../../services/patentWhitespaceV2.js", () => ({
  getPatentWhitespaceV2TasksByThreadId: vi.fn(),
  getPatentWhitespaceV2TaskByTaskId: vi.fn(),
}));

// モジュールのインポート（モック後）
import {
  getPatentWhitespaceV2TasksByThreadId,
  getPatentWhitespaceV2TaskByTaskId,
} from "../../../services/patentWhitespaceV2.js";

describe("Patent Whitespace V2 API Integration Tests", () => {
  let app: Hono;

  beforeEach(async () => {
    app = new Hono();
    app.route("/patent-whitespace-v2", patentWhitespaceV2Router);
    vi.clearAllMocks();
  });

  describe("GET /patent-whitespace-v2/:threadId/tasks", () => {
    it("正常にタスク一覧を取得できる", async () => {
      // Arrange
      const threadId = "test-thread-id";
      const mockTasks = [
        {
          patentWhitespaceV2TaskId: "task-1",
          threadId,
          userId: "user-1",
          taskId: "task-id-1",
          provisionalClaims: ["テスト請求項1"],
          status: "STEP1_COMPLETED",
          comparisonTable: null,
          totalCount: 0,
          detailedComparisonTable: null,
          totalPatents: null,
          matchCount: null,
          uncertainCount: null,
          mismatchCount: null,
          errorMessage: null,
          errorDetails: null,
          processingTimeMs: null,
          createdAt: new Date(),
          updatedAt: new Date(),
        },
      ];

      vi.mocked(getPatentWhitespaceV2TasksByThreadId).mockResolvedValue(
        mockTasks as unknown as Awaited<
          ReturnType<typeof getPatentWhitespaceV2TasksByThreadId>
        >
      );

      const token = await TestAuthHelper.generateValidToken("user-1");

      // Act
      const res = await app.request(`/patent-whitespace-v2/${threadId}/tasks`, {
        method: "GET",
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      // Assert
      expect(res.status).toBe(200);
      const json = await res.json();
      expect(json.status).toBe("success");
      expect(json.tasks).toHaveLength(1);
      expect(json.tasks[0].taskId).toBe("task-id-1");
    });

    it("認証なしでアクセスすると401を返す", async () => {
      // Act
      const res = await app.request(
        "/patent-whitespace-v2/test-thread-id/tasks",
        {
          method: "GET",
        }
      );

      // Assert
      expect(res.status).toBe(401);
    });
  });

  describe("GET /patent-whitespace-v2/task/:taskId", () => {
    it("正常にタスクを取得できる", async () => {
      // Arrange
      const taskId = "test-task-id";
      const mockTask = {
        patentWhitespaceV2TaskId: "task-1",
        threadId: "thread-1",
        userId: "user-1",
        taskId,
        provisionalClaims: ["テスト請求項1"],
        status: "STEP1_COMPLETED",
        comparisonTable: null,
        totalCount: 0,
        detailedComparisonTable: null,
        totalPatents: null,
        matchCount: null,
        uncertainCount: null,
        mismatchCount: null,
        errorMessage: null,
        errorDetails: null,
        processingTimeMs: null,
        createdAt: new Date(),
        updatedAt: new Date(),
      };

      vi.mocked(getPatentWhitespaceV2TaskByTaskId).mockResolvedValue(
        mockTask as unknown as Awaited<
          ReturnType<typeof getPatentWhitespaceV2TaskByTaskId>
        >
      );

      const token = await TestAuthHelper.generateValidToken("user-1");

      // Act
      const res = await app.request(`/patent-whitespace-v2/task/${taskId}`, {
        method: "GET",
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      // Assert
      expect(res.status).toBe(200);
      const json = await res.json();
      expect(json.status).toBe("success");
      expect(json.task.taskId).toBe(taskId);
    });

    it("タスクが見つからない場合404を返す", async () => {
      // Arrange
      const taskId = "nonexistent-task-id";

      vi.mocked(getPatentWhitespaceV2TaskByTaskId).mockResolvedValue(null);

      const token = await TestAuthHelper.generateValidToken("user-1");

      // Act
      const res = await app.request(`/patent-whitespace-v2/task/${taskId}`, {
        method: "GET",
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      // Assert
      expect(res.status).toBe(404);
      const json = await res.json();
      expect(json.error).toBe("タスクが見つかりません");
    });
  });
});
