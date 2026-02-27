import { AiAgentMode } from "@/types/enum/AiAgentMode";
import { atom } from "jotai";

/** AIエージェントモードを保持するAtom */
export const aiAgentModeAtom = atom<AiAgentMode | null>(null);
