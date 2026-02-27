/**
 * Agent Dispatcher Service
 *
 * メッセージとagentTypeに応じて、適切なAI Agentを呼び出す
 */

import { AIAgentType } from "../types/enum/AIAgentType.js";
import type { AgentOptions } from "../types/req/message/SendMessageWithAgentReq.js";
import type { AgentProcessResult } from "../types/service/AgentProcessResult.js";
import { PatentSearchType } from "../types/enum/PatentSearchType.js";
import { globalPrisma } from "../libs/dbClient.js";
import { Prisma } from "@prisma/client";
import { logger } from "../utils/logger.js";

// 既存サービス・ロジックをインポート
import { ChatAiLogic } from "../logics/chatAI.js";
import {
  requestPatentSearchQuery,
  createPatentSearchTask,
  updatePatentSearchTask,
} from "./patentSearch.js";
import {
  executePatentWordSearch,
  continuePatentWordSearchDialogue,
  executePatentWordSearchDirect,
} from "./patentWordSearch.js";
import { extract as extractPatentStructureTable } from "./patentStructureTable.js";
import { executePatentClearanceBackground } from "./patentClearance.js";
import { executeKeywordClearanceBackground } from "./keywordClearance.js";
import {
  executeWhitespaceSearch,
  executeWhitespaceClearanceBackground,
} from "./patentWhitespace.js";
import {
  executeWhitespaceV2Step1,
  executeWhitespaceV2Step2Background,
} from "./patentWhitespaceV2.js";
import * as EnquiryService from "./enquiry.js";

/**
 * AI Agentディスパッチャークラス
 */
export class AgentDispatcher {
  /**
   * メッセージを処理し、適切なAI Agentを呼び出す
   */
  async processMessage(
    threadId: string,
    userId: string,
    content: string,
    agentType: AIAgentType,
    options?: AgentOptions
  ): Promise<AgentProcessResult> {
    switch (agentType) {
      case AIAgentType.CHAT_AI:
        return await this.processChatAI(threadId, userId, content);

      case AIAgentType.PATENT_SEARCH:
        return await this.processPatentSearch(
          threadId,
          userId,
          content,
          options?.searchType
        );

      case AIAgentType.PATENT_WORD_SEARCH:
        return await this.processPatentWordSearch(
          threadId,
          userId,
          content,
          options
        );

      case AIAgentType.PATENT_STRUCTURE_TABLE:
        return await this.processPatentStructureTable(
          threadId,
          userId,
          options?.pdfContent,
          options?.filename
        );

      case AIAgentType.PATENT_CLEARANCE:
        return await this.processPatentClearance(
          threadId,
          userId,
          content,
          options?.inventionClaims,
          options?.targetPatentNumbers,
          options?.useTargetPatents,
          options?.csvFileName
        );

      case AIAgentType.KEYWORD_CLEARANCE:
        return await this.processKeywordClearance(
          threadId,
          userId,
          content,
          options?.inventionClaims,
          options?.keywords,
          options?.targetPatentNumbers,
          options?.useTargetPatents,
          options?.csvFileName
        );

      case AIAgentType.PATENT_WHITESPACE:
        return await this.processPatentWhitespace(
          threadId,
          userId,
          content,
          options?.provisionalClaims,
          options?.targetPatentNumbers,
          options?.relatedTaskId
        );

      case AIAgentType.PATENT_WHITESPACE_V2:
        return await this.processPatentWhitespaceV2(
          threadId,
          userId,
          content,
          options?.provisionalClaims,
          options?.targetPatentNumbers,
          options?.relatedTaskId
        );

      case AIAgentType.TS_AGENT:
        // case AIAgentType.ENQUIRY:
        return await this.processEnquiry(threadId, userId, content);

      default:
        throw new Error(`Unknown agent type: ${agentType}`);
    }
  }

  /**
   * 通常のチャットAI処理
   */
  private async processChatAI(
    threadId: string,
    userId: string,
    content: string
  ): Promise<AgentProcessResult> {
    try {
      // Chat AI ロジックを呼び出し
      const aiResponse = await ChatAiLogic.generateAIResponse(content);

      return {
        aiResponse,
        status: "completed",
      };
    } catch (error) {
      console.error("Chat AI処理エラー:", error);
      throw new Error(
        `Chat AI処理に失敗しました: ${error instanceof Error ? error.message : "Unknown error"}`
      );
    }
  }

  /**
   * 特許検索処理
   */
  private async processPatentSearch(
    threadId: string,
    userId: string,
    content: string,
    searchType?: PatentSearchType
  ): Promise<AgentProcessResult> {
    try {
      if (!searchType) {
        throw new Error("特許検索タイプが指定されていません");
      }

      // タスクIDを生成
      const taskId = `patent_search_${Date.now()}`;

      // PatentSearchTaskを作成
      await createPatentSearchTask(threadId, taskId, content, searchType);

      // 特許検索サービスを呼び出し
      const searchQuery = await requestPatentSearchQuery(
        content,
        searchType,
        threadId,
        taskId
      );

      // 検索式をタスクに保存
      await updatePatentSearchTask(taskId, searchQuery);

      return {
        aiResponse: searchQuery,
        taskId: taskId, // タスクIDを返す
        status: "completed",
      };
    } catch (error) {
      console.error("Patent Search処理エラー:", error);
      throw new Error(
        `特許検索処理に失敗しました: ${error instanceof Error ? error.message : "Unknown error"}`
      );
    }
  }

  /**
   * 特許ワード検索処理
   */
  private async processPatentWordSearch(
    threadId: string,
    userId: string,
    content: string,
    options?: AgentOptions
  ): Promise<AgentProcessResult> {
    console.log(
      "----------------------------------------------------------------"
    );
    console.log("特許ワード検索処理 Service: processPatentWordSearch");
    console.log("threadId: ", threadId);
    console.log("userId: " + userId);
    console.log("content: " + content);
    console.log("options: ", JSON.stringify(options));
    console.log(
      "----------------------------------------------------------------"
    );

    try {
      // ケース1: 直接検索（keywordColumnMappings と keywordMatchMode が存在）
      if (
        options?.keywordColumnMappings &&
        options?.keywordColumnMappings.length > 0
      ) {
        const keywordMatchMode = options.keywordMatchMode || "OR";

        console.log(
          `直接検索を実行: mappings=${options.keywordColumnMappings.length}件, mode=${keywordMatchMode}`
        );

        // 直接検索サービスを呼び出し（Ver.2: フィルタリング条件を追加）
        const result = await executePatentWordSearchDirect(
          threadId,
          userId,
          options.keywordColumnMappings,
          keywordMatchMode,
          options.claimDateFrom,
          options.claimDateTo,
          options.stage
        );

        return {
          taskId: result.task_id,
          status: "processing",
        };
      }

      // ケース2: ヒアリング対話の継続（relatedTaskId が存在）
      if (options?.relatedTaskId) {
        console.log(
          `ヒアリング対話を継続: relatedTaskId=${options.relatedTaskId}`
        );

        // 既存タスクの継続（ヒアリング対話）
        await continuePatentWordSearchDialogue(
          threadId,
          userId,
          content,
          options.relatedTaskId
        );
        return {
          taskId: options.relatedTaskId,
          status: "processing",
        };
      }

      // ケース3: 新規タスク作成（初回実行、ヒアリング方式）
      console.log("新規タスクを作成（ヒアリング方式）");

      const result = await executePatentWordSearch(threadId, userId, content);
      return {
        taskId: result.task_id,
        status: "processing",
      };
    } catch (error) {
      console.error("Patent Word Search処理エラー:", error);
      throw new Error(
        `特許ワード検索処理に失敗しました: ${error instanceof Error ? error.message : "Unknown error"}`
      );
    }
  }

  /**
   * 特許構成表作成処理（同期処理）
   */
  private async processPatentStructureTable(
    threadId: string,
    userId: string,
    pdfContent?: string,
    filename?: string
  ): Promise<AgentProcessResult> {
    try {
      if (!pdfContent || !filename) {
        throw new Error("PDFコンテンツまたはファイル名が指定されていません");
      }

      // 特許構成表抽出サービスを呼び出し（同期処理）
      const result = await extractPatentStructureTable(
        threadId,
        userId,
        pdfContent,
        filename
      );

      if (result.status === "completed" && result.structuredData) {
        // 成功時
        const { patentNumber, title, claims } = result.structuredData;
        const aiResponse = `特許の構成表が作成されました。\n\n📋 特許番号: ${patentNumber}\n📝 タイトル: ${title}\n📊 請求項数: ${claims.length}件\n\n詳細はテーブル表示をご確認ください。`;

        return {
          aiResponse,
          taskId: result.taskId,
          status: "completed",
        };
      } else {
        // エラー時
        throw new Error(
          result.errorMessage || "特許構成表の抽出に失敗しました"
        );
      }
    } catch (error) {
      console.error("Patent Structure Table処理エラー:", error);
      throw new Error(
        `特許構成表作成処理に失敗しました: ${error instanceof Error ? error.message : "Unknown error"}`
      );
    }
  }

  /**
   * 特許クリアランス処理（同期処理）
   */
  private async processPatentClearance(
    threadId: string,
    userId: string,
    content: string,
    inventionClaims?: string,
    targetPatentNumbers?: string[],
    useTargetPatents?: boolean,
    csvFileName?: string
  ): Promise<AgentProcessResult> {
    try {
      if (!inventionClaims) {
        throw new Error("発明製品の説明が指定されていません");
      }

      // useTargetPatentsがtrueの場合のみ、targetPatentNumbersのチェックを行う
      if (
        useTargetPatents &&
        (!targetPatentNumbers || targetPatentNumbers.length === 0)
      ) {
        throw new Error(
          "CSVアップロードが選択されていますが、特許番号リストが指定されていません"
        );
      }

      // タスクIDを生成
      const taskId = `patent_clearance_${Date.now()}`;

      // PatentClearanceTaskをDBに作成
      await globalPrisma.patentClearanceTask.create({
        data: {
          threadId,
          userId,
          taskId,
          inventionClaims,
          targetPatentNumbers: targetPatentNumbers || [],
          csvFileName: useTargetPatents ? csvFileName : null,
          status: "PROCESSING",
        },
      });

      // バックグラウンドで実行（即座に応答を返す）
      executePatentClearanceBackground(
        threadId,
        userId,
        taskId,
        inventionClaims,
        targetPatentNumbers || [],
        useTargetPatents || false
      ).catch((error) => {
        console.error("Patent Clearance バックグラウンド実行エラー", error);
      });

      // ユーザーには即座に処理開始メッセージを返す
      let aiResponse: string;
      if (useTargetPatents) {
        // CSVアップロードありの場合
        aiResponse = `特許クリアランス分析を開始しました。\n\n📊 対象特許数: ${targetPatentNumbers?.length || 0}件\n\n処理の進行状況はリアルタイムで更新されます。完了までしばらくお待ちください。`;
      } else {
        // ベクトル検索モードの場合
        aiResponse = `特許クリアランス分析を開始しました。\n\n🔍 検索モード: ベクトル検索（類似特許を自動検索）\n\n発明製品の説明に基づいて、類似度の高い特許を検索中です。検索完了後、クリアランス分析を実行します。\n\n処理の進行状況はリアルタイムで更新されます。完了までしばらくお待ちください。`;
      }

      return {
        aiResponse,
        taskId,
        status: "processing",
      };
    } catch (error) {
      const errorMessage =
        error instanceof Error ? error.message : "Unknown error";
      console.error("Patent Clearance処理エラー:", error);
      throw new Error(`特許クリアランス処理に失敗しました: ${errorMessage}`);
    }
  }

  /**
   * キーワード特許クリアランス処理（非同期処理 - SSEストリーミング）
   */
  private async processKeywordClearance(
    threadId: string,
    userId: string,
    content: string,
    inventionClaims?: string,
    keywords?: unknown[],
    targetPatentNumbers?: string[],
    useTargetPatents?: boolean,
    csvFileName?: string
  ): Promise<AgentProcessResult> {
    try {
      if (!inventionClaims || !inventionClaims.trim()) {
        throw new Error("発明製品の説明が指定されていません");
      }
      if (!keywords || keywords.length === 0) {
        throw new Error("キーワード情報が指定されていません");
      }

      // useTargetPatentsがtrueの場合のみ、targetPatentNumbersのチェックを行う
      if (
        useTargetPatents &&
        (!targetPatentNumbers || targetPatentNumbers.length === 0)
      ) {
        throw new Error(
          "CSVアップロードが選択されていますが、特許番号リストが指定されていません"
        );
      }

      // タスクIDを生成
      const taskId = `keyword_clearance_${Date.now()}`;

      // KeywordClearanceTaskをDBに作成
      await globalPrisma.keywordClearanceTask.create({
        data: {
          threadId,
          userId,
          taskId,
          keywords: keywords as Prisma.InputJsonValue,
          targetPatentNumbers: targetPatentNumbers || [],
          csvFileName: useTargetPatents ? csvFileName : null,
          status: "PROCESSING",
        },
      });

      // バックグラウンドで実行（即座に応答を返す）
      executeKeywordClearanceBackground(
        threadId,
        userId,
        taskId,
        inventionClaims,
        keywords,
        targetPatentNumbers || []
      ).catch((error) => {
        console.error("Keyword Clearance バックグラウンド実行エラー", error);
      });

      // ユーザーには即座に処理開始メッセージを返す
      let aiResponse: string;
      if (useTargetPatents) {
        // CSVアップロードありの場合
        aiResponse = `キーワード特許クリアランス分析を開始しました。\n\n📊 対象特許数: ${targetPatentNumbers?.length || 0}件\n🔑 キーワード数: ${keywords.length}件\n\n処理の進行状況はリアルタイムで更新されます。完了までしばらくお待ちください。`;
      } else {
        // ベクトル検索モードの場合
        aiResponse = `キーワード特許クリアランス分析を開始しました。\n\n🔍 検索モード: ベクトル検索（類似特許を自動検索）\n🔑 キーワード数: ${keywords.length}件\n\n発明製品の説明に基づいて、類似度の高い特許を検索中です。検索完了後、クリアランス分析を実行します。\n\n処理の進行状況はリアルタイムで更新されます。完了までしばらくお待ちください。`;
      }

      return {
        aiResponse,
        taskId,
        status: "processing",
      };
    } catch (error) {
      const errorMessage =
        error instanceof Error ? error.message : "Unknown error";
      console.error("Keyword Clearance処理エラー:", error);
      throw new Error(
        `キーワード特許クリアランス処理に失敗しました: ${errorMessage}`
      );
    }
  }

  /**
   * 特許ホワイトスペース探索処理（2段階処理）
   */
  private async processPatentWhitespace(
    threadId: string,
    userId: string,
    content: string,
    provisionalClaims?: string[],
    targetPatentNumbers?: string[],
    relatedTaskId?: string
  ): Promise<AgentProcessResult> {
    try {
      // ケース1: Phase 2（新規性評価）- targetPatentNumbers と relatedTaskId が存在
      if (
        targetPatentNumbers &&
        targetPatentNumbers.length > 0 &&
        relatedTaskId
      ) {
        console.log(
          `Phase 2 (SSE Stream): 新規性評価を開始: relatedTaskId=${relatedTaskId}, targetPatents=${targetPatentNumbers.length}件`
        );

        if (!provisionalClaims || provisionalClaims.length === 0) {
          throw new Error("仮請求項が指定されていません");
        }

        // Phase 2: 新規性評価をバックグラウンドで実行（SSE ストリーミング版）
        // バックグラウンドで実行し、エラーをキャッチしてログ出力
        executeWhitespaceClearanceBackground(
          relatedTaskId,
          provisionalClaims,
          targetPatentNumbers
        ).catch((error) => {
          console.error(
            `Phase 2 (SSE Stream): バックグラウンド実行エラー: relatedTaskId=${relatedTaskId}`,
            error
          );
        });

        // ユーザーには即座に処理開始メッセージを返す
        const aiResponse = `新規性評価を開始しました。\n\n📊 対象特許数: ${targetPatentNumbers.length}件\n\n処理の進行状況はリアルタイムで更新されます。完了までしばらくお待ちください。`;

        return {
          aiResponse,
          taskId: relatedTaskId,
          status: "processing",
        };
      }

      // ケース2: Phase 1（類似特許探索）- provisionalClaims のみ存在
      if (provisionalClaims && provisionalClaims.length > 0) {
        console.log(
          `Phase 1: 類似特許探索を実行: claims=${provisionalClaims.length}件`
        );

        // Phase 1: 類似特許探索サービスを呼び出し（同期処理）
        const result = await executeWhitespaceSearch(
          threadId,
          userId,
          provisionalClaims
        );

        if (result.status === "phase1_completed") {
          // 成功時
          const totalCount = result.totalCount || 0;
          const aiResponse = `類似特許探索が完了しました。\n\n🔍 類似特許数: ${totalCount}件\n\n新規性評価を実行しますか？`;

          return {
            aiResponse,
            taskId: result.taskId,
            status: "phase1_completed",
          };
        } else {
          // エラー時
          throw new Error(result.errorMessage || "類似特許探索に失敗しました");
        }
      }

      // どちらのケースにも該当しない場合はエラー
      throw new Error(
        "仮請求項が指定されていません。特許ホワイトスペース探索を実行するには仮請求項を入力してください。"
      );
    } catch (error) {
      console.error("Patent Whitespace処理エラー:", error);
      throw new Error(
        `特許ホワイトスペース探索処理に失敗しました: ${error instanceof Error ? error.message : "Unknown error"}`
      );
    }
  }

  /**
   * 特許ホワイトスペース探索 Ver.2 処理（2段階処理）
   */
  private async processPatentWhitespaceV2(
    threadId: string,
    userId: string,
    content: string,
    provisionalClaims?: string[],
    targetPatentNumbers?: string[],
    relatedTaskId?: string
  ): Promise<AgentProcessResult> {
    try {
      // ケース1: Step2（詳細リスト生成）- targetPatentNumbers と relatedTaskId が存在
      if (
        targetPatentNumbers &&
        targetPatentNumbers.length > 0 &&
        relatedTaskId
      ) {
        console.log(
          `Step2 (SSE Stream): 詳細リスト生成を開始: relatedTaskId=${relatedTaskId}, targetPatents=${targetPatentNumbers.length}件`
        );

        if (!provisionalClaims || provisionalClaims.length === 0) {
          throw new Error("仮請求項が指定されていません");
        }

        // Step1の結果を取得
        const task = await globalPrisma.patentWhitespaceV2Task.findUnique({
          where: { taskId: relatedTaskId },
        });

        if (!task || !task.comparisonTable) {
          throw new Error("Step1の結果が見つかりません");
        }

        // Step2: 詳細リスト生成をバックグラウンドで実行（SSE ストリーミング版）
        executeWhitespaceV2Step2Background(
          relatedTaskId,
          provisionalClaims,
          targetPatentNumbers,
          task.comparisonTable as unknown
        ).catch((error) => {
          console.error(
            `Step2 (SSE Stream): バックグラウンド実行エラー: relatedTaskId=${relatedTaskId}`,
            error
          );
        });

        // ユーザーには即座に処理開始メッセージを返す
        const aiResponse = `詳細リスト生成を開始しました。\n\n📊 対象特許数: ${targetPatentNumbers.length}件\n\n処理の進行状況はリアルタイムで更新されます。完了までしばらくお待ちください。`;

        return {
          aiResponse,
          taskId: relatedTaskId,
          status: "processing",
        };
      }

      // ケース2: Step1（概要リスト生成）- provisionalClaims のみ存在
      if (provisionalClaims && provisionalClaims.length > 0) {
        console.log(
          `Step1: 概要リスト生成を実行: claims=${provisionalClaims.length}件`
        );

        // Step1: 概要リスト生成サービスを呼び出し（同期処理）
        const result = await executeWhitespaceV2Step1(
          threadId,
          userId,
          provisionalClaims
        );

        if (result.status === "step1_completed") {
          // 成功時
          const totalCount = result.totalCount || 0;
          const aiResponse = `概要リスト生成が完了しました。\n\n🔍 類似特許数: ${totalCount}件\n\n詳細リストを生成しますか？`;

          return {
            aiResponse,
            taskId: result.taskId,
            status: "phase1_completed",
          };
        } else {
          // エラー時
          throw new Error(
            result.errorMessage || "概要リスト生成に失敗しました"
          );
        }
      }

      // どちらのケースにも該当しない場合はエラー
      throw new Error(
        "仮請求項が指定されていません。特許ホワイトスペース探索 Ver.2 を実行するには仮請求項を入力してください。"
      );
    } catch (error) {
      console.error("Patent Whitespace V2処理エラー:", error);
      throw new Error(
        `特許ホワイトスペース探索 Ver.2 処理に失敗しました: ${error instanceof Error ? error.message : "Unknown error"
        }`
      );
    }
  }


  private async processEnquiry(
    threadId: string,
    userId: string,
    content: string
  ): Promise<AgentProcessResult> {
    try {
      logger.info("Enquiry処理開始", { threadId, userId });

      const stream = await EnquiryService.createEnquiryStream({
        question: content,
        userId,
        userName: "User",
      });

      // Convert stream to string
      const chunks: Buffer[] = [];
      for await (const chunk of stream) {
        chunks.push(Buffer.from(chunk));
      }
      const aiResponse = Buffer.concat(chunks).toString('utf-8');

      return {
        aiResponse,
        status: "completed",
      };
    } catch (enquiryError: unknown) {
      const errorMessage = enquiryError instanceof Error ? enquiryError.message : 'Unknown error';
      logger.warn("AI Agent Server接続エラー、フォールバックを使用", { error: errorMessage });

      let fallbackMessage = "⚠️ Technical Staff Agentは現在利用できません。";

      const statusCode = (enquiryError as { statusCode?: number })?.statusCode;
      if (statusCode === 503) {
        fallbackMessage += "\n\n🔧 AI Agent Serverが起動していない可能性があります。\nシステム管理者にお問い合わせください。";
      } else if (statusCode === 504) {
        fallbackMessage += "\n\n⏱️ AI Agent Serverがタイムアウトしました。\nしばらくしてから再度お試しください。";
      } else {
        fallbackMessage += "\n\n通常のチャットAIで回答します。";
      }

      try {
        const fallbackResponse = await ChatAiLogic.generateAIResponse(content);
        return {
          aiResponse: `${fallbackMessage}\n\n---\n\n${fallbackResponse}`,
          status: "completed",
        };
      } catch {
        return {
          aiResponse: `${fallbackMessage}\n\n申し訳ございませんが、現在システムに問題が発生しています。\nしばらくしてから再度お試しいただくか、システム管理者にお問い合わせください。`,
          status: "completed",
        };
      }
    }
  }
}

/**
 * AI Agentディスパッチャーのシングルトンインスタンス
 */
export const agentDispatcher = new AgentDispatcher();