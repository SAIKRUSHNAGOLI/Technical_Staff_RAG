/**
 * メッセージ入力コンポーネント
 */
import { Button } from "@/components/shared/ui-elements/button";
import { Textarea } from "@/components/shared/ui-elements/textarea";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/shared/ui-elements/select";
import { PaperPlaneIcon } from "@radix-ui/react-icons";
import { BookText } from "lucide-react";
import { FormEvent, useState, useEffect } from "react";
import { User } from "@/types/entity/User";
import { AgentApi } from "@/apis/agentApi";
import { useParams, useNavigate } from "react-router";
import { AIAgentType } from "@/types/enum/AIAgentType";
import { AgentSelector } from "@/components/pages/talk-room/parts/agent-selector";
import { PatentSearchType } from "@/types/enum/PatentSearchType";
import { PdfUpload } from "@/components/pages/talk-room/parts/pdf-upload";
import { PatentClearanceInput } from "@/components/pages/talk-room/parts/patent-clearance-input";
import {
  KeywordClearanceInput,
  CATEGORY_LABELS,
  ClearanceCategory,
} from "@/components/pages/talk-room/parts/keyword-clearance-input";
import { PatentWhitespaceInput } from "@/components/pages/talk-room/parts/patent-whitespace-input";
import { PatentWhitespaceV2Input } from "@/components/pages/talk-room/parts/patent-whitespace-v2-input";
import { PatentWordSearchInput } from "@/components/pages/talk-room/parts/patent-word-search-input";
import { KeywordColumnMapping } from "@/types/entity/PatentWordSearchTask";
import { MessageRes } from "@/types/res/message/MessageRes";
import { generateTempMessageId } from "@/utils/generateTempMessageId";
import { Sender } from "@/types/enum/Sender";

interface MessageInputProps {
  user: User;
  onMessageSent: () => void;
  onMessageSending?: () => void; // メッセージ送信開始時のコールバック
  onAddMessage?: (message: MessageRes) => void; // メッセージを即座に追加するコールバック（楽観的更新用）
  onRemoveMessage?: (messageId: string) => void; // メッセージを削除するコールバック（エラー時のロールバック用）
  onMessageSentWithAgent?: (agentType: AIAgentType) => void; // AI Agent選択モードでメッセージ送信完了時のコールバック
  onPatentSearchExecute?: (message: string) => void;
  onAgentChange?: (agentType: AIAgentType) => void; // エージェント変更時のコールバック
  isPatentSearchMode?: boolean;
  isPatentSearchGenerating?: boolean;
  patentSearchTypeSelected?: boolean;
  // 新しいAI Agent選択機能用
  enableAgentSelector?: boolean; // AI Agent選択UIを有効にするか
  defaultAgentType?: AIAgentType; // デフォルトのAI Agent
  patentSearchType?: PatentSearchType; // 特許検索タイプ
  patentWordSearchTaskId?: string; // 特許ワード検索のTaskID（継続タスク用）
  // TS Agent用
  onOpenContribution?: (question?: string) => void; // Contributionモーダルを開く
  tsAgentFindMatch?: (question: string) => { question: string; answer: string } | null; // TS AgentのQ&Aマッチング
}

export const MessageInput = ({
  user,
  onMessageSent,
  onMessageSending,
  onAddMessage,
  onRemoveMessage,
  onMessageSentWithAgent,
  onPatentSearchExecute,
  onAgentChange,
  isPatentSearchMode = false,
  isPatentSearchGenerating = false,
  patentSearchTypeSelected = false,
  enableAgentSelector = false,
  defaultAgentType = AIAgentType.CHAT_AI,
  patentSearchType,
  patentWordSearchTaskId,
  onOpenContribution,
}: MessageInputProps) => {
  const [message, setMessage] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const { threadId } = useParams<{ threadId: string }>();
  const navigate = useNavigate();
  const [selectedAgent, setSelectedAgent] =
    useState<AIAgentType>(defaultAgentType);
  // AI Agent選択モードで特許検索を選んだ時の検索タイプ
  const [selectedPatentSearchType, setSelectedPatentSearchType] =
    useState<PatentSearchType | null>(null);
  // 特許構成表作成用のPDFファイル
  const [pdfContent, setPdfContent] = useState<string | null>(null);
  const [pdfFilename, setPdfFilename] = useState<string | null>(null);
  // 特許クリアランス用のデータ
  const [inventionClaims, setInventionClaims] = useState<string | null>(null);
  const [targetPatentNumbers, setTargetPatentNumbers] = useState<string[]>([]);
  const [csvFileName, setCsvFileName] = useState<string | null>(null);
  const [useTargetPatents, setUseTargetPatents] = useState<boolean>(false);
  // キーワード特許クリアランス用のデータ
  const [keywords, setKeywords] = useState<
    Array<{
      title: string;
      category: string;
      keyword: {
        base: string;
        top_concept: string[];
        bottom_concept: string[];
        synonym: string[];
      };
      importance: number;
    }>
  >([]);
  const [keywordInventionClaims, setKeywordInventionClaims] = useState<
    string | null
  >(null);
  const [keywordTargetPatentNumbers, setKeywordTargetPatentNumbers] = useState<
    string[]
  >([]);
  const [keywordCsvFileName, setKeywordCsvFileName] = useState<string | null>(
    null
  );
  const [keywordUseTargetPatents, setKeywordUseTargetPatents] =
    useState<boolean>(false);
  // 特許ホワイトスペース探索用のデータ
  const [provisionalClaims, setProvisionalClaims] = useState<string[]>([]);
  // 特許ワード検索用のデータ
  const [keywordColumnMappings, setKeywordColumnMappings] = useState<
    KeywordColumnMapping[]
  >([]);
  const [keywordMatchMode, setKeywordMatchMode] = useState<"AND" | "OR">("OR");
  // Ver.2で追加: フィルタリング条件
  const [claimDateFrom, setClaimDateFrom] = useState<Date | null>(null);
  const [claimDateTo, setClaimDateTo] = useState<Date | null>(null);
  const [stage, setStage] = useState<string | null>(null);
  // IME変換状態管理
  const [isComposing, setIsComposing] = useState(false);

  // 特許構成表モードかどうかの判定
  const isPatentStructureTableMode =
    enableAgentSelector && selectedAgent === AIAgentType.PATENT_STRUCTURE_TABLE;

  // 特許クリアランスモードかどうかの判定
  const isPatentClearanceMode =
    enableAgentSelector && selectedAgent === AIAgentType.PATENT_CLEARANCE;

  // キーワード特許クリアランスモードかどうかの判定
  const isKeywordClearanceMode =
    enableAgentSelector && selectedAgent === AIAgentType.KEYWORD_CLEARANCE;

  // 特許ホワイトスペース探索モードかどうかの判定
  const isPatentWhitespaceMode =
    enableAgentSelector && selectedAgent === AIAgentType.PATENT_WHITESPACE;

  // 特許ホワイトスペース探索 Ver.2 モードかどうかの判定
  const isPatentWhitespaceV2Mode =
    enableAgentSelector && selectedAgent === AIAgentType.PATENT_WHITESPACE_V2;

  // 特許ワード検索モードかどうかの判定
  const isPatentWordSearchMode =
    enableAgentSelector && selectedAgent === AIAgentType.PATENT_WORD_SEARCH;

  // デフォルトのAI Agentが変更されたら、選択中のAgentも更新
  useEffect(() => {
    setSelectedAgent(defaultAgentType);
  }, [defaultAgentType]);

  // スレッドIDが変更されたら、ローディング状態をリセット（並行処理を可能にする）
  useEffect(() => {
    setIsLoading(false);
  }, [threadId]);

  // AI Agentが変更されたら、特許検索タイプ・PDFファイル・特許クリアランスデータ・特許ワード検索データをリセット
  useEffect(() => {
    if (selectedAgent !== AIAgentType.PATENT_SEARCH) {
      setSelectedPatentSearchType(null);
    }
    if (selectedAgent !== AIAgentType.PATENT_STRUCTURE_TABLE) {
      setPdfContent(null);
      setPdfFilename(null);
    }

    if (selectedAgent !== AIAgentType.PATENT_CLEARANCE) {
      setInventionClaims(null);
      setTargetPatentNumbers([]);
      setCsvFileName(null);
    }
    if (selectedAgent !== AIAgentType.KEYWORD_CLEARANCE) {
      setKeywordInventionClaims(null);
      setKeywords([]);
      setKeywordTargetPatentNumbers([]);
      setKeywordCsvFileName(null);
    }
    if (selectedAgent !== AIAgentType.PATENT_WHITESPACE) {
      setProvisionalClaims([]);
    }
    if (selectedAgent !== AIAgentType.PATENT_WHITESPACE_V2) {
      setProvisionalClaims([]);
    }
    if (selectedAgent !== AIAgentType.PATENT_WORD_SEARCH) {
      setKeywordColumnMappings([]);
      setKeywordMatchMode("OR");
      // Ver.2で追加: フィルタリング条件もリセット
      setClaimDateFrom(null);
      setClaimDateTo(null);
      setStage(null);
    }
  }, [selectedAgent]);

  // 楽観的更新用のユーザーメッセージを作成する関数
  const createOptimisticUserMessage = (
    content: string,
    agentType: AIAgentType
  ): MessageRes => {
    return {
      messageId: generateTempMessageId(),
      userId: user.userId,
      threadId: threadId!,
      content,
      sender: Sender.USER,
      agentType,
      createdAt: new Date(),
      updatedAt: new Date(),
    };
  };

  const handleSubmit = async (
    e: FormEvent,
    directProvisionalClaims?: string[]
  ) => {
    e.preventDefault();

    // 直接渡された仮請求項がある場合はそれを使用（Reactの状態更新の非同期性を回避）
    const claimsToUse = directProvisionalClaims || provisionalClaims;

    // デバッグログ
    if (isPatentWhitespaceV2Mode) {
      console.log("[PatentWhitespaceV2] handleSubmit called", {
        isPatentWhitespaceV2Mode,
        directProvisionalClaims: directProvisionalClaims?.length || 0,
        provisionalClaims: provisionalClaims.length,
        claimsToUse: claimsToUse.length,
        threadId,
      });
    }

    // 特許構成表・特許クリアランス・特許ホワイトスペース・特許ワード検索の場合は、自動でメッセージを設定
    let messageToSend = message;
    if (isPatentStructureTableMode) {
      messageToSend = "特許構成表の作成";
    } else if (isPatentClearanceMode) {
      // 発明製品のテキスト情報と対象特許のテキスト情報を含むメッセージを生成
      const claimsText = inventionClaims || "（未入力）";
      const fileNameText = csvFileName || "（未設定）";
      const patentNumbersText =
        targetPatentNumbers.length > 0
          ? targetPatentNumbers.join(", ")
          : "（未設定）";

      messageToSend = `【発明製品の情報】
${claimsText}

【対象特許の情報】
ファイル名: ${fileNameText}
特許番号: ${patentNumbersText}`;
    } else if (isKeywordClearanceMode) {
      // キーワード特許クリアランスの場合: 発明製品の説明、キーワード情報、対象特許番号を含むメッセージを生成
      const claimsText = keywordInventionClaims || "（未入力）";
      const fileNameText = keywordCsvFileName || "（未設定）";
      const patentNumbersText =
        keywordTargetPatentNumbers.length > 0
          ? keywordTargetPatentNumbers.join(", ")
          : "（未設定）";
      const keywordsText =
        keywords.length > 0
          ? keywords
            .map((kw, idx) => {
              const categoryLabel =
                CATEGORY_LABELS[kw.category as ClearanceCategory] ||
                kw.category;
              return `${idx + 1}. ${kw.title} (${categoryLabel}): ${kw.keyword.base
                }`;
            })
            .join("\n")
          : "（未入力）";

      messageToSend = `【発明製品の情報】
${claimsText}

【キーワード情報】
${keywordsText}

【対象特許の情報】
ファイル名: ${fileNameText}
特許番号: ${patentNumbersText}`;
    } else if (isPatentWhitespaceMode) {
      // 仮請求項リストを含むメッセージを生成
      const claimsText =
        claimsToUse.length > 0
          ? claimsToUse
            .map((claim, index) => `${index + 1}. ${claim}`)
            .join("\n")
          : "（未入力）";

      messageToSend = `【仮請求項リスト】
${claimsText}

Phase 1（類似特許探索）を実行します`;
    } else if (isPatentWhitespaceV2Mode) {
      // 仮請求項リストを含むメッセージを生成（Ver.2）
      const claimsText =
        claimsToUse.length > 0
          ? claimsToUse
            .map((claim, index) => `${index + 1}. ${claim}`)
            .join("\n")
          : "（未入力）";

      messageToSend = `【仮請求項リスト】
${claimsText}

Step1（概要リスト生成）を実行します`;

      console.log("[PatentWhitespaceV2] Message generated", {
        messageLength: messageToSend.length,
        claimsCount: claimsToUse.length,
      });
    } else if (isPatentWordSearchMode && keywordColumnMappings.length > 0) {
      // 特許ワード検索の場合: キーワード情報を含むメッセージを生成
      // カラム名を日本語に変換するマッピング
      const columnNameMapping: Record<string, string> = {
        material_text: "構成要素",
        example_name: "実施例",
        title: "タイトル",
        claim_text: "請求項",
        usage_text: "使用用途",
      };

      const keywordDetails = keywordColumnMappings
        .map((m) => {
          if (m.targetColumns && m.targetColumns.length > 0) {
            // カラム名を日本語に変換
            const columnNamesJp = m.targetColumns.map(
              (col) => columnNameMapping[col] || col
            );
            return `  - ${m.keyword} (${columnNamesJp.join(", ")})`;
          } else {
            return `  - ${m.keyword} (全カラム)`;
          }
        })
        .join("\n");

      messageToSend = `特許ワード検索

- キーワード・検索対象:
${keywordDetails}
- マッチモード: ${keywordMatchMode}`;
    }

    if (!messageToSend.trim() || !threadId) {
      if (isPatentWhitespaceV2Mode) {
        console.warn("[PatentWhitespaceV2] Early return", {
          messageToSend: messageToSend.trim(),
          threadId,
        });
      }
      return;
    }

    // AI Agent選択モードで特許検索を選んだ場合、検索タイプが必須
    if (enableAgentSelector && selectedAgent === AIAgentType.PATENT_SEARCH) {
      if (!selectedPatentSearchType) {
        return; // 検索タイプが選択されていない場合は送信しない
      }
    }

    // 特許構成表作成を選んだ場合、PDFファイルが必須
    if (isPatentStructureTableMode) {
      if (!pdfContent || !pdfFilename) {
        return; // PDFファイルが選択されていない場合は送信しない
      }
    }

    // 特許クリアランスを選んだ場合、構成表と特許番号リスト（useTargetPatentsがtrueの場合のみ）が必須
    if (isPatentClearanceMode) {
      if (!inventionClaims) {
        return; // データが揃っていない場合は送信しない
      }
      // useTargetPatentsがtrueの場合のみ、特許番号リストをチェック
      if (
        useTargetPatents &&
        (!targetPatentNumbers || targetPatentNumbers.length === 0)
      ) {
        return; // データが揃っていない場合は送信しない
      }
    }

    // キーワード特許クリアランスを選んだ場合、発明製品の説明、キーワード情報と特許番号リスト（keywordUseTargetPatentsがtrueの場合のみ）が必須
    if (isKeywordClearanceMode) {
      if (!keywordInventionClaims || !keywords || keywords.length === 0) {
        return; // データが揃っていない場合は送信しない
      }
      // keywordUseTargetPatentsがtrueの場合のみ、特許番号リストをチェック
      if (
        keywordUseTargetPatents &&
        (!keywordTargetPatentNumbers || keywordTargetPatentNumbers.length === 0)
      ) {
        return; // データが揃っていない場合は送信しない
      }
    }

    // 特許ホワイトスペース探索を選んだ場合、仮請求項リストが必須
    if (isPatentWhitespaceMode) {
      if (!claimsToUse || claimsToUse.length === 0) {
        return; // データが揃っていない場合は送信しない
      }
    }

    // 特許ホワイトスペース探索 Ver.2 を選んだ場合、仮請求項リストが必須
    if (isPatentWhitespaceV2Mode) {
      if (!claimsToUse || claimsToUse.length === 0) {
        console.warn("[PatentWhitespaceV2] Validation failed: no claims", {
          claimsToUse: claimsToUse?.length || 0,
        });
        return; // データが揃っていない場合は送信しない
      }
      console.log("[PatentWhitespaceV2] Validation passed", {
        claimsCount: claimsToUse.length,
      });
    }

    // 楽観的更新用の仮メッセージID（エラー時のロールバック用）
    let optimisticMessageId: string | null = null;

    try {
      setIsLoading(true);

      // メッセージ送信開始を通知（すべてのAI Agentで思考中表示を開始）
      if (onMessageSending) {
        onMessageSending();
      }

      // AI Agent選択機能が有効な場合は、統合APIを使用
      if (enableAgentSelector) {
        // 楽観的更新: ユーザーメッセージを即座に追加
        const optimisticMessage = createOptimisticUserMessage(
          messageToSend,
          selectedAgent
        );
        optimisticMessageId = optimisticMessage.messageId;
        if (onAddMessage) {
          onAddMessage(optimisticMessage);
        }

        const response = await AgentApi.sendMessageWithAgent({
          threadId,
          userId: user.userId,
          content: messageToSend,
          agentType: selectedAgent,
          agentOptions: {
            searchType: selectedPatentSearchType || patentSearchType,
            // 特許ワード検索の場合、relatedTaskIdを含める（継続タスク用）
            relatedTaskId:
              selectedAgent === AIAgentType.PATENT_WORD_SEARCH
                ? patentWordSearchTaskId
                : undefined,
            // 特許ワード検索の場合、キーワード・カラムマッピングとマッチモードを含める
            keywordColumnMappings:
              selectedAgent === AIAgentType.PATENT_WORD_SEARCH &&
                keywordColumnMappings.length > 0
                ? keywordColumnMappings
                : undefined,
            keywordMatchMode:
              selectedAgent === AIAgentType.PATENT_WORD_SEARCH &&
                keywordColumnMappings.length > 0
                ? keywordMatchMode
                : undefined,
            // Ver.2で追加: フィルタリング条件
            claimDateFrom:
              selectedAgent === AIAgentType.PATENT_WORD_SEARCH && claimDateFrom
                ? claimDateFrom.toISOString().split("T")[0]
                : undefined,
            claimDateTo:
              selectedAgent === AIAgentType.PATENT_WORD_SEARCH && claimDateTo
                ? claimDateTo.toISOString().split("T")[0]
                : undefined,
            stage:
              selectedAgent === AIAgentType.PATENT_WORD_SEARCH
                ? stage || undefined
                : undefined,
            // 特許構成表作成の場合、PDFファイル情報を含める
            pdfContent:
              selectedAgent === AIAgentType.PATENT_STRUCTURE_TABLE
                ? pdfContent || undefined
                : undefined,
            filename:
              selectedAgent === AIAgentType.PATENT_STRUCTURE_TABLE
                ? pdfFilename || undefined
                : undefined,
            // 特許クリアランスの場合、構成表と特許番号リストを含める
            inventionClaims:
              selectedAgent === AIAgentType.PATENT_CLEARANCE
                ? inventionClaims || undefined
                : selectedAgent === AIAgentType.KEYWORD_CLEARANCE
                  ? keywordInventionClaims || undefined
                  : undefined,
            targetPatentNumbers:
              selectedAgent === AIAgentType.PATENT_CLEARANCE
                ? targetPatentNumbers
                : selectedAgent === AIAgentType.KEYWORD_CLEARANCE
                  ? keywordTargetPatentNumbers
                  : undefined,
            useTargetPatents:
              selectedAgent === AIAgentType.PATENT_CLEARANCE
                ? useTargetPatents
                : selectedAgent === AIAgentType.KEYWORD_CLEARANCE
                  ? keywordUseTargetPatents
                  : undefined,
            csvFileName:
              selectedAgent === AIAgentType.PATENT_CLEARANCE
                ? csvFileName || undefined
                : selectedAgent === AIAgentType.KEYWORD_CLEARANCE
                  ? keywordCsvFileName || undefined
                  : undefined,
            // キーワード特許クリアランスの場合、キーワード情報を含める
            keywords:
              selectedAgent === AIAgentType.KEYWORD_CLEARANCE
                ? keywords
                : undefined,
            // 特許ホワイトスペース探索の場合、仮請求項リストを含める
            provisionalClaims:
              selectedAgent === AIAgentType.PATENT_WHITESPACE ||
                selectedAgent === AIAgentType.PATENT_WHITESPACE_V2
                ? claimsToUse
                : undefined,
          },
        });

        // サーバーから返ってきた正式なユーザーメッセージで置き換え
        if (onAddMessage && onRemoveMessage && response.userMessage) {
          // 1. 楽観的メッセージを削除（仮IDで識別）
          if (optimisticMessageId) {
            onRemoveMessage(optimisticMessageId);
          }
          // 2. 正式なメッセージを追加
          onAddMessage(response.userMessage);
        }

        // AI応答が即座に返ってきた場合（CHAT_AIなど）も追加
        if (onAddMessage && response.aiMessage) {
          onAddMessage(response.aiMessage);
        }

        setMessage("");
        // PDFファイルもクリア
        setPdfContent(null);
        setPdfFilename(null);
        // 特許クリアランスデータもクリア
        setInventionClaims(null);
        setTargetPatentNumbers([]);
        setCsvFileName(null);
        // キーワード特許クリアランスデータもクリア
        setKeywordInventionClaims(null);
        setKeywords([]);
        setKeywordTargetPatentNumbers([]);
        setKeywordCsvFileName(null);
        // 特許ホワイトスペースデータもクリア
        setProvisionalClaims([]);
        // 特許ワード検索データもクリア
        setKeywordColumnMappings([]);
        setKeywordMatchMode("OR");
        // Ver.2で追加: フィルタリング条件もクリア
        setClaimDateFrom(null);
        setClaimDateTo(null);
        setStage(null);

        // Patent Word Search の場合は、SSE接続を開始して思考中表示を継続
        if (selectedAgent === AIAgentType.PATENT_WORD_SEARCH) {
          // スレッドリスト更新イベントを発行
          window.dispatchEvent(new CustomEvent("thread-list-refresh"));

          // 選択されたAgent typeを親コンポーネントに通知（SSE接続を開始）
          if (onMessageSentWithAgent) {
            onMessageSentWithAgent(selectedAgent);
          }

          // 思考中表示はSSE進捗受信時まで継続
          // SSE経由で進捗を受信した時にonMessageUpdate()が呼ばれ、setIsThinking(false)が実行される
          return;
        }

        // その他のAgentの場合
        // スレッドリスト更新イベントを発行
        window.dispatchEvent(new CustomEvent("thread-list-refresh"));

        // 思考中表示を解除
        onMessageSent();

        // 選択されたAgent typeを親コンポーネントに通知
        if (onMessageSentWithAgent) {
          onMessageSentWithAgent(selectedAgent);
        }

        return;
      }
      // 既存のMode依存ロジック（後方互換性のため維持）
      else if (
        isPatentSearchMode &&
        onPatentSearchExecute &&
        patentSearchTypeSelected
      ) {
        // 楽観的更新: ユーザーメッセージを即座に追加
        const optimisticMessage = createOptimisticUserMessage(
          message,
          AIAgentType.PATENT_SEARCH
        );
        optimisticMessageId = optimisticMessage.messageId;
        if (onAddMessage) {
          onAddMessage(optimisticMessage);
        }

        // 特許検索モードの場合は、特許検索式を生成
        await onPatentSearchExecute(message);
        setMessage("");
        // 特許検索は onPatentSearchExecute 内で onMessageSent を呼ぶ
        return;
      }
      // 旧APIの後方互換性コードは削除済み
      // 現在はすべて統合API（AgentApi）を使用

      setMessage("");
      onMessageSent();
    } catch (error) {
      console.error("メッセージ送信エラー:", error);

      // エラー時: 楽観的に追加したメッセージを削除（ロールバック）
      if (optimisticMessageId && onRemoveMessage) {
        onRemoveMessage(optimisticMessageId);
      }

      // エラー時も思考中表示を解除
      onMessageSent();
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    // Enterでメッセージを送信
    if (e.key === "Enter" && !e.shiftKey) {
      // IME変換中はEnterを無視（変換確定のEnterとして扱う）
      if (isComposing) {
        return;
      }

      e.preventDefault();
      handleSubmit(e);
    }
  };

  // console.group("MessageInput");
  // console.log("message", message);
  // console.log("isHearingPhase", isHearingPhase);
  // console.log("waitingForUserInput", waitingForUserInput);
  // console.groupEnd();

  // 特許検索タイプの選択肢
  const PATENT_SEARCH_TYPE_OPTIONS = [
    {
      value: PatentSearchType.J_PLATPAT,
      label: "🇯🇵 J-PlatPat",
      description: "日本の特許情報プラットフォーム",
    },
    {
      value: PatentSearchType.GOOGLE_PATENTS,
      label: "🌐 Google Patents",
      description: "世界中の特許を検索",
    },
  ];

  return (
    <form onSubmit={handleSubmit} className="w-full space-y-2">
      {/* AI Agent選択UI */}
      {enableAgentSelector && (
        <div className="flex items-center gap-6 flex-wrap mb-4">
          <AgentSelector
            selectedAgent={selectedAgent}
            onAgentChange={(agentType) => {
              setSelectedAgent(agentType);
              onAgentChange?.(agentType);
            }}
            disabled={isLoading || !threadId}
          />

          {/* Contribute button for TS Agent - next to Agent Selector */}
          {selectedAgent === AIAgentType.TS_AGENT && onOpenContribution && (
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenContribution?.(message)}
              disabled={isLoading || !threadId}
              className="ml-2"
            >
              Contribute
            </Button>
          )}

          {/* Show Contributions button for TS Agent */}
          {selectedAgent === AIAgentType.TS_AGENT && (
            <Button
              type="button"
              variant="ghost"
              onClick={() => navigate(`/contributions/${user.userId}`)}
              className="ml-2 flex items-center gap-2 text-blue-600 hover:text-blue-700 hover:bg-blue-50"
            >
              <BookText className="w-4 h-4" />
              Show Contributions
            </Button>
          )}

          {/* 特許検索タイプ選択UI（特許検索が選択されている場合のみ表示） */}
          {selectedAgent === AIAgentType.PATENT_SEARCH && (
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-600 mr-1">検索サイト:</span>
              <Select
                value={selectedPatentSearchType || ""}
                onValueChange={(value) =>
                  setSelectedPatentSearchType(value as PatentSearchType)
                }
                disabled={isLoading || !threadId}
              >
                <SelectTrigger className="w-auto min-w-48 h-auto py-3 bg-[#F4F5FF] border-[#F4F5FF] hover:bg-[#E8EAFF]">
                  <SelectValue placeholder="検索サイトを選択">
                    {selectedPatentSearchType && (
                      <span className="text-sm font-semibold text-[#1e40af]">
                        {
                          PATENT_SEARCH_TYPE_OPTIONS.find(
                            (opt) => opt.value === selectedPatentSearchType
                          )?.label
                        }
                      </span>
                    )}
                  </SelectValue>
                </SelectTrigger>
                <SelectContent>
                  {PATENT_SEARCH_TYPE_OPTIONS.map((option) => (
                    <SelectItem key={option.value} value={option.value}>
                      <div className="flex flex-col">
                        <span className="text-sm font-semibold mb-1">
                          {option.label}
                        </span>
                        <span className="text-xs text-gray-500">
                          {option.description}
                        </span>
                      </div>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          )}

          {/* 特許ワード検索マッチモード選択UI（特許ワード検索が選択されている場合のみ表示） */}
          {selectedAgent === AIAgentType.PATENT_WORD_SEARCH && (
            <>
              {/* マッチモード選択UI */}
              <div className="flex items-center gap-2">
                <span className="text-sm text-gray-600 mr-1">
                  マッチモード:
                </span>
                <Select
                  value={keywordMatchMode}
                  onValueChange={(value) =>
                    setKeywordMatchMode(value as "AND" | "OR")
                  }
                  disabled={isLoading || !threadId}
                >
                  <SelectTrigger className="w-auto min-w-48 h-auto py-3 bg-[#F4F5FF] border-[#F4F5FF] hover:bg-[#E8EAFF]">
                    <SelectValue>
                      <span className="text-sm font-semibold text-[#1e40af]">
                        {keywordMatchMode === "OR"
                          ? "OR（いずれか）"
                          : "AND（すべて）"}
                      </span>
                    </SelectValue>
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="OR">OR（いずれか）</SelectItem>
                    <SelectItem value="AND">AND（すべて）</SelectItem>
                  </SelectContent>
                </Select>
                <span className="text-xs text-gray-500">
                  {keywordMatchMode === "OR"
                    ? "いずれかのキーワードに一致"
                    : "すべてのキーワードに一致"}
                </span>
              </div>

              {/* 特許ステータス選択UI */}
              <div className="flex items-center gap-2">
                <span className="text-sm text-gray-600 mr-1">
                  特許ステータス:
                </span>
                <Select
                  value={stage || "all"}
                  onValueChange={(value) =>
                    setStage(value === "all" ? null : value)
                  }
                  disabled={isLoading || !threadId}
                >
                  <SelectTrigger className="w-auto min-w-48 h-auto py-3 bg-[#F4F5FF] border-[#F4F5FF] hover:bg-[#E8EAFF]">
                    <SelectValue placeholder="すべて">
                      <span className="text-sm font-semibold text-[#1e40af]">
                        {stage || "すべて"}
                      </span>
                    </SelectValue>
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">すべて</SelectItem>
                    <SelectItem value="無効">無効</SelectItem>
                    <SelectItem value="審査中">審査中</SelectItem>
                    <SelectItem value="審査請求前">審査請求前</SelectItem>
                    <SelectItem value="有効">有効</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              {/* 出願年選択UI */}
              <div className="flex items-center gap-2">
                <span className="text-sm text-gray-600 mr-1">出願年:</span>

                {/* 開始年Select */}
                <Select
                  value={
                    claimDateFrom ? claimDateFrom.getFullYear().toString() : ""
                  }
                  onValueChange={(value) => {
                    const year = parseInt(value, 10);
                    setClaimDateFrom(new Date(year, 0, 1));
                  }}
                  disabled={isLoading || !threadId}
                >
                  <SelectTrigger className="w-auto min-w-[160px] h-auto py-3 bg-[#F4F5FF] border-[#F4F5FF] hover:bg-[#E8EAFF]">
                    <SelectValue placeholder="開始年">
                      <span className="text-sm font-semibold text-[#1e40af]">
                        {claimDateFrom
                          ? `${claimDateFrom.getFullYear()}年`
                          : "開始年"}
                      </span>
                    </SelectValue>
                  </SelectTrigger>
                  <SelectContent className="max-h-[300px]">
                    {Array.from(
                      { length: new Date().getFullYear() - 1900 + 1 },
                      (_, i) => {
                        const year = new Date().getFullYear() - i;
                        return (
                          <SelectItem key={year} value={year.toString()}>
                            {year}年
                          </SelectItem>
                        );
                      }
                    )}
                  </SelectContent>
                </Select>

                <span className="text-xs text-gray-500">〜</span>

                {/* 終了年Select */}
                <Select
                  value={
                    claimDateTo ? claimDateTo.getFullYear().toString() : ""
                  }
                  onValueChange={(value) => {
                    const year = parseInt(value, 10);
                    setClaimDateTo(new Date(year, 0, 1));
                  }}
                  disabled={isLoading || !threadId}
                >
                  <SelectTrigger className="w-auto min-w-[160px] h-auto py-3 bg-[#F4F5FF] border-[#F4F5FF] hover:bg-[#E8EAFF]">
                    <SelectValue placeholder="終了年">
                      <span className="text-sm font-semibold text-[#1e40af]">
                        {claimDateTo
                          ? `${claimDateTo.getFullYear()}年`
                          : "終了年"}
                      </span>
                    </SelectValue>
                  </SelectTrigger>
                  <SelectContent className="max-h-[300px]">
                    {Array.from(
                      { length: new Date().getFullYear() - 1900 + 1 },
                      (_, i) => {
                        const year = new Date().getFullYear() - i;
                        return (
                          <SelectItem key={year} value={year.toString()}>
                            {year}年
                          </SelectItem>
                        );
                      }
                    )}
                  </SelectContent>
                </Select>
              </div>
            </>
          )}

          {/* PDFアップロードUI（特許構成表作成が選択されている場合のみ表示） */}
          {selectedAgent === AIAgentType.PATENT_STRUCTURE_TABLE && (
            <div className="w-full">
              <PdfUpload
                onFileSelect={(content, filename) => {
                  setPdfContent(content);
                  setPdfFilename(filename);
                }}
                onFileClear={() => {
                  setPdfContent(null);
                  setPdfFilename(null);
                }}
                disabled={isLoading || !threadId}
                maxSizeMB={10}
              />
            </div>
          )}

          {/* 特許クリアランス入力UI */}
          {selectedAgent === AIAgentType.PATENT_CLEARANCE && (
            <div className="w-full">
              <PatentClearanceInput
                onSubmit={(
                  claims,
                  patentNumbers,
                  fileName,
                  useTargetPatents
                ) => {
                  setInventionClaims(claims);
                  setTargetPatentNumbers(patentNumbers);
                  setCsvFileName(fileName);
                  setUseTargetPatents(useTargetPatents);
                  // 自動的にフォームを送信
                  handleSubmit(new Event("submit") as unknown as FormEvent);
                }}
                disabled={isLoading || !threadId}
              />
            </div>
          )}

          {/* キーワード特許クリアランス入力UI */}
          {selectedAgent === AIAgentType.KEYWORD_CLEARANCE && (
            <div className="w-full">
              <KeywordClearanceInput
                onSubmit={(
                  claims,
                  kwKeywords,
                  patentNumbers,
                  fileName,
                  useTargetPatents
                ) => {
                  setKeywordInventionClaims(claims);
                  setKeywords(kwKeywords);
                  setKeywordTargetPatentNumbers(patentNumbers);
                  setKeywordCsvFileName(fileName);
                  setKeywordUseTargetPatents(useTargetPatents);
                  // 自動的にフォームを送信
                  handleSubmit(new Event("submit") as unknown as FormEvent);
                }}
                disabled={isLoading || !threadId}
              />
            </div>
          )}

          {/* 特許ホワイトスペース入力UI */}
          {selectedAgent === AIAgentType.PATENT_WHITESPACE && (
            <div className="w-full">
              <PatentWhitespaceInput
                onSubmit={(claims) => {
                  setProvisionalClaims(claims);
                  // 自動的にフォームを送信（直接claimsを渡して状態更新の非同期性を回避）
                  handleSubmit(
                    new Event("submit") as unknown as FormEvent,
                    claims
                  );
                }}
                disabled={isLoading || !threadId}
              />
            </div>
          )}

          {/* 特許ホワイトスペース Ver.2 入力UI */}
          {selectedAgent === AIAgentType.PATENT_WHITESPACE_V2 && (
            <div className="w-full">
              <PatentWhitespaceV2Input
                onSubmit={(claims) => {
                  setProvisionalClaims(claims);
                  // 自動的にフォームを送信（直接claimsを渡して状態更新の非同期性を回避）
                  handleSubmit(
                    new Event("submit") as unknown as FormEvent,
                    claims
                  );
                }}
                disabled={isLoading || !threadId}
              />
            </div>
          )}

          {/* 特許ワード検索入力UI（特許ワード検索が選択されている場合のみ表示） */}
          {selectedAgent === AIAgentType.PATENT_WORD_SEARCH && (
            <div className="w-full">
              <PatentWordSearchInput
                onSubmit={(mappings) => {
                  setKeywordColumnMappings(mappings);
                  // 自動的にフォームを送信
                  handleSubmit(new Event("submit") as unknown as FormEvent);
                }}
                disabled={isLoading || !threadId}
              />
            </div>
          )}
        </div>
      )}

      {/* 特許構成表モード・特許クリアランスモード・キーワードクリアランスモード・特許ホワイトスペースモード・特許ワード検索モード以外の場合: Textareaと送信ボタンを横並びで表示 */}
      {!isPatentStructureTableMode &&
        !isPatentClearanceMode &&
        !isKeywordClearanceMode &&
        !isPatentWhitespaceMode &&
        !isPatentWhitespaceV2Mode &&
        !isPatentWordSearchMode && (
          <div className="flex items-end gap-2">
            <Textarea
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              onKeyDown={handleKeyDown}
              onCompositionStart={() => setIsComposing(true)}
              onCompositionEnd={() => setIsComposing(false)}
              placeholder={
                enableAgentSelector
                  ? selectedAgent === AIAgentType.PATENT_SEARCH &&
                    !selectedPatentSearchType
                    ? "まず検索サイトを選択してください..."
                    : selectedAgent === AIAgentType.PATENT_SEARCH
                      ? "発明内容を入力してください（例：AI を用いた画像認識システム）..."
                      : selectedAgent === AIAgentType.PATENT_WORD_SEARCH
                        ? "検索したいキーワードを入力してください（例：ポリマー 樹脂）..."
                        : "メッセージを入力してください..."
                  : isPatentSearchMode && !patentSearchTypeSelected
                    ? "検索タイプを選択してください..."
                    : isPatentSearchMode && isPatentSearchGenerating
                      ? "検索式生成中..."
                      : isPatentSearchMode
                        ? "発明内容を入力してください（例：AI を用いた画像認識システム）..."
                        : "メッセージを入力..."
              }
              className="flex-1 min-h-[80px] resize-none"
              disabled={
                isLoading ||
                !threadId ||
                (enableAgentSelector &&
                  selectedAgent === AIAgentType.PATENT_SEARCH &&
                  !selectedPatentSearchType) ||
                (isPatentSearchMode && !patentSearchTypeSelected) ||
                isPatentSearchGenerating
              }
            />
            <Button
              type="submit"
              size="icon"
              disabled={
                isLoading ||
                !message.trim() ||
                !threadId ||
                (enableAgentSelector &&
                  selectedAgent === AIAgentType.PATENT_SEARCH &&
                  !selectedPatentSearchType) ||
                (isPatentSearchMode && !patentSearchTypeSelected) ||
                isPatentSearchGenerating
              }
              className="h-10 w-10"
            >
              <PaperPlaneIcon className="h-4 w-4" />
            </Button>
          </div>
        )}

      {/* 特許構成表モードの場合: 送信ボタンのみを右寄せで表示 */}
      {isPatentStructureTableMode && (
        <div className="flex justify-end">
          <Button
            type="submit"
            disabled={isLoading || !threadId || !pdfContent || !pdfFilename}
            className="px-6 h-auto py-2"
          >
            <span className="text-md">📋&nbsp;構成表を作成</span>
          </Button>
        </div>
      )}
      <div className="text-xs text-gray-500 mt-2">
        {enableAgentSelector
          ? selectedAgent === AIAgentType.PATENT_SEARCH &&
            !selectedPatentSearchType
            ? "検索サイトを選択してください"
            : isPatentStructureTableMode && (!pdfContent || !pdfFilename)
              ? "" //既にPDFファイルをアップロードを促すヒントがアップロードボタン下にあるため
              : isPatentStructureTableMode
                ? "💡 「構成表を作成」ボタンをクリックして処理を開始"
                : isPatentClearanceMode
                  ? "💡 発明製品の説明とCSVファイルをアップロードして、クリアランス分析を実行してください"
                  : isKeywordClearanceMode
                    ? "💡 発明製品の説明、キーワード情報、CSVファイルをアップロードして、キーワードクリアランス分析を実行してください"
                    : isPatentWhitespaceMode
                      ? "💡 仮請求項を入力して、Phase 1（類似特許探索）を実行してください"
                      : isPatentWordSearchMode
                        ? "💡 キーワードとカラムを指定して、特許ワード検索を実行してください"
                        : "💡 ヒント: Enter で送信、Shift + Enter で改行"
          : isPatentSearchMode && patentSearchTypeSelected
            ? "Enter で検索式生成、Shift + Enter で改行"
            : isPatentSearchMode
              ? "検索タイプを選択してください"
              : "Enter で送信、Shift + Enter で改行"}
        {isPatentSearchGenerating && (
          <span className="text-blue-500 ml-2">検索式生成中...</span>
        )}
      </div>
    </form>
  );
};
