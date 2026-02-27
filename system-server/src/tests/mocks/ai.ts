import { vi } from "vitest";

// ChatGoogleGenerativeAIのモック
export const mockChatGoogleGenerativeAI = {
  invoke: vi.fn(),
  pipe: vi.fn(() => ({
    pipe: vi.fn(() => ({
      invoke: vi.fn(),
    })),
  })),
};

// StringOutputParserのモック
export const mockStringOutputParser = {
  parse: vi.fn(),
};

// ChatPromptTemplateのモック
export const mockChatPromptTemplate = {
  fromMessages: vi.fn(() => ({
    pipe: vi.fn(() => ({
      pipe: vi.fn(() => ({
        invoke: vi.fn(),
      })),
    })),
  })),
};

// LangChain関連のモック
vi.mock("@langchain/google-genai", () => ({
  ChatGoogleGenerativeAI: vi.fn(() => mockChatGoogleGenerativeAI),
}));

vi.mock("@langchain/core/output_parsers", () => ({
  StringOutputParser: vi.fn(() => mockStringOutputParser),
}));

vi.mock("@langchain/core/prompts", () => ({
  ChatPromptTemplate: mockChatPromptTemplate,
}));
