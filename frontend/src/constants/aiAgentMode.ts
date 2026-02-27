import { AiAgentMode } from "@/types/enum/AiAgentMode";

/** AIエージェントモードの表示名マッピング */
export const AI_AGENT_MODE_LABELS: Record<AiAgentMode, string> = {
  [AiAgentMode.NORMAL]: "通常チャット",
  [AiAgentMode.PATENT_SEARCH]: "特許検索式作成",
};

/** AIエージェントモードの説明マッピング */
export const AI_AGENT_MODE_DESCRIPTIONS: Record<AiAgentMode, string> = {
  [AiAgentMode.NORMAL]: "一般的な質問や会話に対応します",
  [AiAgentMode.PATENT_SEARCH]:
    "発明内容から特許検索式を自動生成します（J-PlatPat/Google Patents対応）",
};

/** AIエージェントモードの選択肢リスト */
export const AI_AGENT_MODE_OPTIONS = [
  {
    value: AiAgentMode.NORMAL,
    label: AI_AGENT_MODE_LABELS[AiAgentMode.NORMAL],
    description: AI_AGENT_MODE_DESCRIPTIONS[AiAgentMode.NORMAL],
  },
  {
    value: AiAgentMode.PATENT_SEARCH,
    label: AI_AGENT_MODE_LABELS[AiAgentMode.PATENT_SEARCH],
    description: AI_AGENT_MODE_DESCRIPTIONS[AiAgentMode.PATENT_SEARCH],
  },
];
