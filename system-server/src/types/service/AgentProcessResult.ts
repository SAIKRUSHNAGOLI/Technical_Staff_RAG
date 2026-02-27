/**
 * AI Agent処理結果
 */
export interface AgentProcessResult {
  aiResponse?: string; // AI応答（即座に返答がある場合）
  taskId?: string; // タスクID（非同期処理の場合）
  status: "completed" | "processing" | "phase1_completed"; // phase1_completed: ホワイトスペース探索のPhase 1完了
}
