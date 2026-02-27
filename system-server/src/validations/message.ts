import { z } from "zod";
import { AIAgentType } from "../types/enum/AIAgentType.js";
import { PatentSearchType } from "../types/enum/PatentSearchType.js";

// メッセージ作成のバリデーションスキーマ
export const createMessageSchema = z
  .object({
    content: z
      .string({
        required_error: "メッセージ内容は必須です",
        invalid_type_error: "メッセージ内容は文字列である必要があります",
      })
      .min(1, "メッセージ内容は必須です")
      .max(10000, "メッセージ内容は10000文字以下である必要があります")
      .describe("メッセージの内容"),
  })
  .describe("メッセージ作成リクエスト");

// AI Agent付きメッセージ送信のバリデーションスキーマ
export const sendMessageWithAgentSchema = z
  .object({
    content: z
      .string({
        required_error: "メッセージ内容は必須です",
        invalid_type_error: "メッセージ内容は文字列である必要があります",
      })
      .min(1, "メッセージ内容は必須です")
      .max(10000, "メッセージ内容は10000文字以下である必要があります")
      .describe("メッセージの内容"),
    agentType: z
      .nativeEnum(AIAgentType, {
        required_error: "AI Agent種別は必須です",
        invalid_type_error: "AI Agent種別が不正です",
      })
      .describe("使用するAI Agent"),
    agentOptions: z
      .object({
        researchType: z.string().optional(),
        searchType: z.nativeEnum(PatentSearchType).optional(),
        relatedTaskId: z.string().optional(),
        pdfContent: z.string().optional(),
        filename: z.string().optional(),
        inventionClaims: z.string().optional(),
        targetPatentNumbers: z.array(z.string()).optional(), // Ver.2: 20件制限を撤廃（並列Batch処理対応）
        useTargetPatents: z.boolean().optional(), // CSV指定ON/OFF（True: CSV使用、False: ベクトル検索）
        csvFileName: z.string().optional(), // CSVファイル名（オプション）
        keywordColumnMappings: z
          .array(
            z.object({
              keyword: z.string(),
              targetColumns: z.array(z.string()).optional(),
            })
          )
          .optional(),
        keywordMatchMode: z.enum(["AND", "OR"]).optional(),
        // Ver.2で追加: フィルタリング条件
        claimDateFrom: z.string().optional(), // 出願年From (YYYY-MM-DD形式)
        claimDateTo: z.string().optional(), // 出願年To (YYYY-MM-DD形式)
        stage: z.string().optional(), // 特許ステータス（無効/審査中/審査請求前/有効）
        // Keyword Clearance用オプション
        keywords: z
          .array(
            z.object({
              title: z.string(),
              category: z.string(),
              keyword: z.object({
                base: z.string(),
                top_concept: z.array(z.string()),
                bottom_concept: z.array(z.string()),
                synonym: z.array(z.string()),
              }),
              importance: z.number(),
            })
          )
          .optional(), // キーワード情報のリスト
        // Patent Whitespace用オプション
        provisionalClaims: z.array(z.string()).optional(), // 仮請求項リスト
      })
      .optional()
      .describe("AI Agent固有のオプション"),
  })
  .describe("AI Agent付きメッセージ送信リクエスト");
