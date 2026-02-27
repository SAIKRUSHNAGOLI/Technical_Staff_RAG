import { AIAgentType } from "@/types/enum/AIAgentType";
import { PatentSearchType } from "@/types/enum/PatentSearchType";
import { KeywordColumnMapping } from "@/types/entity/PatentWordSearchTask";
import { KeywordInfo } from "@/types/entity/KeywordClearance";

/**
 * AI Agent固有のオプション
 */
export interface AgentOptions {
  // Deep Research用オプション
  researchType?: string;
  relatedTaskId?: string; // 既存タスクの継続時に使用

  // Patent Search用オプション
  searchType?: PatentSearchType;

  // Patent Word Search用オプション
  keywordColumnMappings?: KeywordColumnMapping[];
  keywordMatchMode?: "AND" | "OR";
  // Ver.2で追加: フィルタリング条件
  claimDateFrom?: string; // 出願年From (YYYY-MM-DD形式)
  claimDateTo?: string; // 出願年To (YYYY-MM-DD形式)
  stage?: string; // 特許ステータス（無効/審査中/審査請求前/有効）

  // Patent Structure Table用オプション
  pdfContent?: string;
  filename?: string;

  // Patent Clearance用オプション
  inventionClaims?: string;
  targetPatentNumbers?: string[];
  useTargetPatents?: boolean; // CSVアップロードを使用するかどうか（True: CSV使用、False: ベクトル検索）
  csvFileName?: string; // CSVファイル名（オプション）

  // Keyword Clearance用オプション
  keywords?: KeywordInfo[]; // キーワード情報のリスト

  // Patent Whitespace用オプション
  provisionalClaims?: string[];
}

/**
 * AI Agent付きメッセージ送信リクエスト
 */
export interface SendMessageWithAgentReq {
  content: string;
  agentType: AIAgentType;
  agentOptions?: AgentOptions;
}
