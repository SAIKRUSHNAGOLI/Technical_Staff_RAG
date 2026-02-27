import { describe, it, expect, vi, beforeEach } from "vitest";

// 環境変数のモック
vi.stubEnv("AI_AGENT_SERVER_URL", "http://localhost:8222");

// fetch APIのモック
global.fetch = vi.fn();

// モジュールのインポート
import { ChatAiLogic } from "../../../logics/chatAI.js";
import { AIAgentType } from "../../../types/enum/AIAgentType.js";

describe("ChatAiLogic", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe("generateAIResponse", () => {
    it("正常にAI応答を生成できる", async () => {
      // Arrange
      const userContent = "こんにちは、AIさん";
      const expectedResponse =
        "こんにちは！何かお手伝いできることはありますか？";

      vi.mocked(fetch).mockResolvedValue({
        ok: true,
        json: async () => ({
          response: expectedResponse,
          status: "success",
        }),
      } as Response);

      // Act
      const result = await ChatAiLogic.generateAIResponse(userContent);

      // Assert
      expect(result).toBe(expectedResponse);
      expect(fetch).toHaveBeenCalledWith(
        "http://localhost:8222/chat-ai/generate",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            message: userContent,
            reset_history: false,
          }),
        }
      );
    });

    it("エラー発生時にフォールバック応答を返す", async () => {
      // Arrange
      const userContent = "テストメッセージ";

      vi.mocked(fetch).mockResolvedValue({
        ok: false,
        status: 500,
        json: async () => ({ detail: "Server Error" }),
      } as Response);

      // Act
      const result = await ChatAiLogic.generateAIResponse(userContent);

      // Assert
      expect(result).toBe("申し訳ありません、応答を生成できません");
    });

    it("ネットワークエラー時にフォールバック応答を返す", async () => {
      // Arrange
      const userContent = "テストメッセージ";

      vi.mocked(fetch).mockRejectedValue(new Error("Network Error"));

      // Act
      const result = await ChatAiLogic.generateAIResponse(userContent);

      // Assert
      expect(result).toBe("申し訳ありません、応答を生成できません");
    });
  });

  describe("generateThreadTitle", () => {
    it("正常にスレッドタイトルを生成できる", async () => {
      // Arrange
      const messages = [
        { sender: "user", content: "AI技術について教えてください" },
        {
          sender: "ai",
          content: "AI技術は機械学習やディープラーニングなどの分野があります",
        },
      ];
      const expectedTitle = "AI技術について";

      vi.mocked(fetch).mockResolvedValue({
        ok: true,
        json: async () => ({
          title: expectedTitle,
          status: "success",
        }),
      } as Response);

      // Act
      const result = await ChatAiLogic.generateThreadTitle(messages);

      // Assert
      expect(result).toBe(expectedTitle);
      expect(fetch).toHaveBeenCalledWith(
        "http://localhost:8222/chat-ai/generate-title",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            messages: messages,
            agent_type: "CHAT_AI",
          }),
        }
      );
    });

    it("エラー発生時にデフォルトタイトルを返す", async () => {
      // Arrange
      const messages = [{ sender: "user", content: "テストメッセージ" }];

      vi.mocked(fetch).mockResolvedValue({
        ok: false,
        status: 500,
        json: async () => ({ detail: "Server Error" }),
      } as Response);

      // Act
      const result = await ChatAiLogic.generateThreadTitle(messages);

      // Assert
      expect(result).toBe("新しい会話");
    });

    it("ネットワークエラー時にデフォルトタイトルを返す", async () => {
      // Arrange
      const messages = [{ sender: "user", content: "テストメッセージ" }];

      vi.mocked(fetch).mockRejectedValue(new Error("Network Error"));

      // Act
      const result = await ChatAiLogic.generateThreadTitle(messages);

      // Assert
      expect(result).toBe("新しい会話");
    });

    it("異なるagentTypeを指定してスレッドタイトルを生成できる", async () => {
      // Arrange
      const messages = [
        { sender: "user", content: "バイオマスプラスチックの市場調査" },
        {
          sender: "ai",
          content: "バイオマスプラスチックの市場について調査します",
        },
      ];
      const expectedTitle = "バイオマスプラスチックの市場調査";

      vi.mocked(fetch).mockResolvedValue({
        ok: true,
        json: async () => ({
          title: expectedTitle,
          status: "success",
        }),
      } as Response);

      // Act
      const result = await ChatAiLogic.generateThreadTitle(
        messages,
        AIAgentType.CHAT_AI
      );

      // Assert
      expect(result).toBe(expectedTitle);
      expect(fetch).toHaveBeenCalledWith(
        "http://localhost:8222/chat-ai/generate-title",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            messages: messages,
            agent_type: "CHAT_AI",
          }),
        }
      );
    });
  });
});
