/**
 * AI Agent選択コンポーネント
 */
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/shared/ui-elements/select";
import { AIAgentType, USAGE_AI_AGENT_TYPE_OPTIONS } from "@/types/enum/AIAgentType";

interface AgentSelectorProps {
  selectedAgent: AIAgentType;
  onAgentChange: (agent: AIAgentType) => void;
  availableAgents?: AIAgentType[]; // 利用可能なエージェント
  disabled?: boolean;
}

export const AgentSelector = ({
  selectedAgent,
  onAgentChange,
  availableAgents,
  disabled = false,
}: AgentSelectorProps) => {
  // 利用可能なエージェントでフィルタリング
  const options = availableAgents
    ? USAGE_AI_AGENT_TYPE_OPTIONS().filter((opt) => availableAgents.includes(opt.value))
    : USAGE_AI_AGENT_TYPE_OPTIONS();

  // 選択されたエージェントのラベルを取得
  const selectedOption = options.find((opt) => opt.value === selectedAgent);

  return (
    <div className="flex items-center gap-2">
      <span className="text-sm text-gray-600 mr-1">AI Agent:</span>
      <Select
        value={selectedAgent}
        onValueChange={(value) => onAgentChange(value as AIAgentType)}
        disabled={disabled}
      >
        <SelectTrigger className="w-auto min-w-48 h-auto py-3 bg-[#F4F5FF] border-[#F4F5FF] hover:bg-[#E8EAFF]">
          <SelectValue placeholder="AI Agentを選択" >
            {selectedOption && <span className="text-sm font-semibold mb-1 pa-1 text-[#1e40af]">{selectedOption.label}</span>}
          </SelectValue>
        </SelectTrigger>
        <SelectContent>
          {options.map((option) => (
            <SelectItem key={option.value} value={option.value}>
              <div className="flex flex-col">
                <span className="text-sm text-bold mb-1 pa-1">{option.label}</span>
                {option.description && (
                  <span className="text-xs text-gray-500">
                    {option.description}
                  </span>
                )}
              </div>
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
};
