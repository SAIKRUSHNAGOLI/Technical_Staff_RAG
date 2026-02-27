import {
  CLEARANCE_FEATURE,
  KEYWORD_CLEARANCE_FEATURE,
  WHITESPACE_FEATURE,
  WHITESPACE_V2_FEATURE,
} from "@/constants/env";

console.log("CLEARANCE_FEATURE", CLEARANCE_FEATURE);
console.log("KEYWORD_CLEARANCE_FEATURE", KEYWORD_CLEARANCE_FEATURE);
console.log("WHITESPACE_FEATURE", WHITESPACE_FEATURE);
console.log("WHITESPACE_V2_FEATURE", WHITESPACE_V2_FEATURE);

/** 特許クリアランス機能の有効/無効 */
export const clearanceFeatureEnabled = CLEARANCE_FEATURE === "true";

/** キーワード特許クリアランス機能の有効/無効 */
export const keywordClearanceFeatureEnabled =
  KEYWORD_CLEARANCE_FEATURE === "true";

/** 特許ホワイトスペース探索機能の有効/無効 */
export const whitespaceFeatureEnabled = WHITESPACE_FEATURE === "true";

/** 特許ホワイトスペース探索 Ver.2 機能の有効/無効 */
export const whitespaceV2FeatureEnabled = WHITESPACE_V2_FEATURE === "true";

/**
 * AI Agent Type
 * メッセージごとに使用するAI Agentの種類
 */
export enum AIAgentType {
  CHAT_AI = "CHAT_AI", // 通常のチャットAI
  PATENT_SEARCH = "PATENT_SEARCH", // 特許検索式作成AI Agent
  PATENT_WORD_SEARCH = "PATENT_WORD_SEARCH", // 特許ワード検索AI Agent
  PATENT_STRUCTURE_TABLE = "PATENT_STRUCTURE_TABLE", // 特許の構成表作成AI Agent
  PATENT_CLEARANCE = "PATENT_CLEARANCE", // 特許クリアランス（対比表チェック）AI Agent
  KEYWORD_CLEARANCE = "KEYWORD_CLEARANCE", // キーワード特許クリアランスAI Agent
  PATENT_WHITESPACE = "PATENT_WHITESPACE", // 特許ホワイトスペース探索AI Agent
  PATENT_WHITESPACE_V2 = "PATENT_WHITESPACE_V2", // 特許ホワイトスペース探索AI Agent Ver.2
  TS_AGENT = "TS_AGENT", // Technical Staff Agent
}

/**
 * AI Agent Type Labels
 * UI表示用のラベル
 */
export const AI_AGENT_TYPE_LABELS: Record<AIAgentType, string> = {
  [AIAgentType.CHAT_AI]: "💬 通常チャット",
  [AIAgentType.PATENT_SEARCH]: "📄 特許検索式作成",
  [AIAgentType.PATENT_WORD_SEARCH]: "🔎 特許ワード検索",
  [AIAgentType.PATENT_STRUCTURE_TABLE]: "📋 特許の構成表作成",
  [AIAgentType.PATENT_CLEARANCE]: "⚖️ 特許クリアランス",
  [AIAgentType.KEYWORD_CLEARANCE]: "🔑 キーワード特許クリアランス",
  [AIAgentType.PATENT_WHITESPACE]: "🔍 特許ホワイトスペース探索",
  [AIAgentType.PATENT_WHITESPACE_V2]: "🔍 特許ホワイトスペース探索 Ver.2",
  [AIAgentType.TS_AGENT]: "🔧 Technical Staff Agent",
};

/**
 * AI Agent Type Options
 * セレクトボックス用のオプション
 *
 * - clearanceFeatureEnabled が true の場合、PATENT_CLEARANCE を追加
 * - whitespaceFeatureEnabled が true の場合、PATENT_WHITESPACE を追加
 */
export const AI_AGENT_TYPE_OPTIONS = [
  {
    value: AIAgentType.CHAT_AI,
    label: "💬 通常チャット",
    description: "一般的な会話や質問応答",
  },
  {
    value: AIAgentType.PATENT_SEARCH,
    label: "📄 特許検索式作成",
    description: "J-PlatPat等の特許検索式を生成",
  },
  {
    value: AIAgentType.PATENT_WORD_SEARCH,
    label: "🔎 特許ワード検索",
    description: "特許データをワード検索",
  },
  {
    value: AIAgentType.PATENT_STRUCTURE_TABLE,
    label: "📋 特許の構成表作成",
    description: "PDFから特許請求項を抽出",
  },
  {
    value: AIAgentType.PATENT_CLEARANCE,
    label: "⚖️ 特許クリアランス",
    description: "発明製品と特許の一致可能性を分析",
  },
  {
    value: AIAgentType.PATENT_WHITESPACE,
    label: "🔍 特許ホワイトスペース探索",
    description: "仮請求項から新規性を評価",
  },
  {
    value: AIAgentType.TS_AGENT,
    label: "🔧 Technical Staff Agent",
    description: "技術スタッフ向けのQ&Aエージェント",
  },
] as const;

/**
 * 使用可能な AI Agent Type Options
 * セレクトボックス用のオプション
 *
 * - clearanceFeatureEnabled が true の場合、PATENT_CLEARANCE を追加
 * - keywordClearanceFeatureEnabled が true の場合、KEYWORD_CLEARANCE を追加
 * - whitespaceFeatureEnabled が true の場合、PATENT_WHITESPACE を追加
 * - whitespaceV2FeatureEnabled が true の場合、PATENT_WHITESPACE_V2 を追加
 */
export const USAGE_AI_AGENT_TYPE_OPTIONS = () => {
  return [
    {
      value: AIAgentType.CHAT_AI,
      label: "💬 通常チャット",
      description: "一般的な会話や質問応答",
    },
    {
      value: AIAgentType.PATENT_SEARCH,
      label: "📄 特許検索式作成",
      description: "J-PlatPat等の特許検索式を生成",
    },
    {
      value: AIAgentType.PATENT_WORD_SEARCH,
      label: "🔎 特許ワード検索",
      description: "特許データをワード検索",
    },
    {
      value: AIAgentType.PATENT_STRUCTURE_TABLE,
      label: "📋 特許の構成表作成",
      description: "PDFから特許請求項を抽出",
    },
    ...(clearanceFeatureEnabled
      ? [
        {
          value: AIAgentType.PATENT_CLEARANCE,
          label: "⚖️ 特許クリアランス",
          description: "発明製品と特許の一致可能性を分析",
        },
      ]
      : []),
    ...(keywordClearanceFeatureEnabled
      ? [
        {
          value: AIAgentType.KEYWORD_CLEARANCE,
          label: "🔑 キーワード特許クリアランス",
          description: "キーワードを軸に特許クリアランスを実施",
        },
      ]
      : []),
    ...(whitespaceFeatureEnabled
      ? [
        {
          value: AIAgentType.PATENT_WHITESPACE,
          label: "🔍 特許ホワイトスペース探索",
          description: "仮請求項から新規性を評価",
        },
      ]
      : []),
    ...(whitespaceV2FeatureEnabled
      ? [
        {
          value: AIAgentType.PATENT_WHITESPACE_V2,
          label: "🔍 特許ホワイトスペース探索 Ver.2",
          description: "仮請求項から新規性を評価（比較表形式）",
        },
      ]
      : []),
    {
      value: AIAgentType.TS_AGENT,
      label: "🔧 Technical Staff Agent",
      description: "技術スタッフ向けのQ&Aエージェント",
    },
  ];
};
