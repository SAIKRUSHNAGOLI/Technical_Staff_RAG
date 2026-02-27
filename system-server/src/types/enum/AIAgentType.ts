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
  PATENT_WHITESPACE = "PATENT_WHITESPACE", // 特許ホワイトスペース探索AI Agent
  PATENT_WHITESPACE_V2 = "PATENT_WHITESPACE_V2", // 特許ホワイトスペース探索AI Agent Ver.2
  KEYWORD_CLEARANCE = "KEYWORD_CLEARANCE", // キーワード特許クリアランスAI Agent
  TS_AGENT = "TS_AGENT",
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
  [AIAgentType.PATENT_WHITESPACE]: "🔍 特許ホワイトスペース探索",
  [AIAgentType.PATENT_WHITESPACE_V2]: "🔍 特許ホワイトスペース探索 Ver.2",
  [AIAgentType.KEYWORD_CLEARANCE]: "🔑 キーワード特許クリアランス",
  [AIAgentType.TS_AGENT]: "👨 技術スタッフ",
};

/**
 * AI Agent Type Options
 * セレクトボックス用のオプション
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
    description: "発明製品と既存特許の一致可能性を分析",
  },
  {
    value: AIAgentType.PATENT_WHITESPACE,
    label: "🔍 特許ホワイトスペース探索",
    description: "仮請求項から新規性を評価",
  },
  {
    value: AIAgentType.PATENT_WHITESPACE_V2,
    label: "🔍 特許ホワイトスペース探索 Ver.2",
    description: "仮請求項から新規性を評価（比較表形式）",
  },
  {
    value: AIAgentType.KEYWORD_CLEARANCE,
    label: "🔑 キーワード特許クリアランス",
    description: "キーワードを軸に特許クリアランスを実施",
  },
  {
    value: AIAgentType.TS_AGENT,
    label: "👨 技術スタッフ",
    description: "FAQ検索による質問応答",
  },
];
