import { AIAgentType } from "../../enum/AIAgentType.js";
import { PatentSearchType } from "../../enum/PatentSearchType.js";

/**
 * キーワード・カラムマッピング
 * 特許ワード検索でキーワードごとに異なるカラムを指定するための構造
 */
export interface KeywordColumnMapping {
  keyword: string; // 検索キーワード (例: "アルコール")
  targetColumns?: string[]; // 検索対象カラム (例: ["claim_text"])
}

/**
 * AI Agent固有のオプション
 */
export interface AgentOptions {
  // Deep Research用オプション
  researchType?: string;

  // Patent Search用オプション
  searchType?: PatentSearchType;

  // Patent Word Search用オプション
  relatedTaskId?: string;
  keywordColumnMappings?: KeywordColumnMapping[]; // キーワード・カラムマッピング（カラム別キーワード指定）
  keywordMatchMode?: "AND" | "OR"; // マッチモード
  // Ver.2で追加: フィルタリング条件
  claimDateFrom?: string; // 出願年From (YYYY-MM-DD形式)
  claimDateTo?: string; // 出願年To (YYYY-MM-DD形式)
  stage?: string; // 特許ステータス（無効/審査中/審査請求前/有効）

  // Patent Structure Table用オプション
  pdfContent?: string; // Base64エンコードされたPDFデータ
  filename?: string; // ファイル名

  // Patent Clearance用オプション
  inventionClaims?: string; // 発明製品の説明テキスト
  targetPatentNumbers?: string[]; // クリアランス対象特許番号リスト
  useTargetPatents?: boolean; // CSV指定ON/OFF（True: CSV使用、False: ベクトル検索）
  csvFileName?: string; // CSVファイル名（オプション）

  // Keyword Clearance用オプション
  keywords?: unknown[]; // キーワード情報のリスト

  // Patent Whitespace用オプション
  provisionalClaims?: string[]; // 仮請求項リスト
  // targetPatentNumbers は Patent Clearance と共用
  // relatedTaskId は Patent Word Search と共用
}

/**
 * AI Agent付きメッセージ送信リクエスト
 */
export interface SendMessageWithAgentReq {
  content: string;
  agentType: AIAgentType;
  agentOptions?: AgentOptions;
}
