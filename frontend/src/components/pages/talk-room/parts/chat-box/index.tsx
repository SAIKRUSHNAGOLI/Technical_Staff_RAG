import {
  Card,
  CardContent,
  CardHeader,
  CardFooter,
} from "@/components/shared/ui-elements/card";
import { Button } from "@/components/shared/ui-elements/button";
import { Skeleton } from "@/components/shared/ui-elements/skeleton";
import { ChevronDown, ChevronUp } from "lucide-react";
import { User } from "@/types/entity/User";
import { ChatBoxHeader } from "./parts/chatbox-header";
import { useNavigate, useLocation } from "react-router";
import { MessageInput } from "./parts/message-input";
import { MessageUi } from "./parts/message";
import { MessageWithAgentBadge } from "../message-with-badge";
import { PatentSearchMessage } from "../patent-search-message";
import { PatentWordSearchMessage } from "../patent-word-search-message";
import { PatentStructureTableMessage } from "../patent-structure-table-message";
import { PatentClearanceMessage } from "../patent-clearance-message";
import { KeywordClearanceMessage } from "../keyword-clearance-message";
import { PatentWhitespaceMessage } from "../patent-whitespace-message";
import { PatentWhitespaceV2Message } from "../patent-whitespace-v2-message";
import { ThinkingIndicator } from "../thinking-indicator";
import { useChatBox } from "../../hooks/useChatBox";
import { usePatentSearch } from "../../hooks/usePatentSearch";
import { usePatentWordSearch } from "../../hooks/usePatentWordSearch";
import { usePatentStructureTable } from "../../hooks/usePatentStructureTable";
import { usePatentClearance } from "../../hooks/usePatentClearance";
import { useKeywordClearance } from "../../hooks/useKeywordClearance";
import { usePatentWhitespace } from "../../hooks/usePatentWhitespace";
import { usePatentWhitespaceV2 } from "../../hooks/usePatentWhitespaceV2";
import { useTSAgent } from "@/hooks/useTSAgent";
import { PatentSearchSelector } from "../patent-search-selector";
import { PatentSearchResult } from "../patent-search-result";
import { ContributionModal } from "../contribution-modal";
import { AiAgentMode } from "@/types/enum/AiAgentMode";
import { PatentSearchType } from "@/types/enum/PatentSearchType";
import { AIAgentType } from "@/types/enum/AIAgentType";
import { PatentClearanceStatus } from "@/types/enum/PatentClearanceStatus";
import type { Step1ComparisonTable } from "@/types/entity/PatentWhitespaceV2Task";
import { useState, useEffect, useMemo, useRef } from "react";
import {
  clearanceFeatureEnabled,
  keywordClearanceFeatureEnabled,
} from "@/types/enum/AIAgentType";
import { Toaster } from "sonner";

interface ChatBoxProps {
  user: User;
  initialAgentType?: AIAgentType;
  onAgentTypeChange?: (agentType: AIAgentType) => void;
}

export const ChatBox = ({ user, initialAgentType, onAgentTypeChange }: ChatBoxProps) => {
  const [selectedSearchType, setSelectedSearchType] =
    useState<PatentSearchType | null>(null);
  const [isThinking, setIsThinking] = useState(false);
  // CardFooter（メッセージ入力エリア）の開閉状態を管理
  const [isFooterOpen, setIsFooterOpen] = useState(true);
  // 現在選択されているAI Agentを追跡（説明表示用）
  const [currentAgentType, setCurrentAgentType] = useState<AIAgentType>(
    initialAgentType || AIAgentType.CHAT_AI
  );
  // TS Agent contribution modal state
  const [isContributionModalOpen, setIsContributionModalOpen] = useState(false);
  const [prefillQuestion, setPrefillQuestion] = useState("");

  const navigate = useNavigate();
  const location = useLocation();

  // TS Agent hook
  const tsAgent = useTSAgent();

  const {
    thread,
    threadId,
    messages,
    messagesEndRef,
    isLoading,
    error,
    handleMessageSent,
    addMessage,
    removeMessage,
    setThread,
    scrollToBottom,
    scrollToTop,
    fetchMessages,
  } = useChatBox({
    user,
  });

  // スレッドIDが変更されたら、思考中状態をリセット（並行処理を可能にする）
  useEffect(() => {
    setIsThinking(false);
  }, [threadId]);

  // スレッドIDまたはthreadが変更されたときに、currentAgentTypeを設定
  useEffect(() => {
    // 優先順位: initialAgentType > thread.defaultAgentType > CHAT_AI
    const agentType =
      initialAgentType || thread?.defaultAgentType || AIAgentType.CHAT_AI;

 

    // TS_AGENT の場合は、thread.mode が NORMAL でも維持したい
    setCurrentAgentType(agentType as AIAgentType);
    
    // エージェントタイプが変更されたら、URLの状態も更新（CHAT_AI以外の場合のみ）
    if (agentType && agentType !== AIAgentType.CHAT_AI && threadId) {
      // 現在の状態と異なる場合のみ更新
      if (location.state?.agentType !== agentType) {
        navigate(location.pathname, {
          state: { agentType },
          replace: true
        });
      }
    }
  }, [threadId, initialAgentType, thread?.defaultAgentType, navigate, location.pathname, location.state?.agentType, messages.length]);

  // Notify parent when agent type changes
  useEffect(() => {
    if (onAgentTypeChange && currentAgentType) {
      onAgentTypeChange(currentAgentType);
    }
  }, [currentAgentType, onAgentTypeChange]);

  // 特許検索機能のフック
  const {
    isGenerating: isPatentSearchGenerating,
    error: patentSearchError,
    tasks: patentSearchTasks,
    generate: generatePatentSearch,
    fetchTasks: fetchPatentSearchTasks,
  } = usePatentSearch(threadId || "", user);

  // 特許ワード検索機能のフック
  const {
    tasks: patentWordSearchTasks,
    fetchTasks: fetchPatentWordSearchTasks,
    taskId: patentWordSearchTaskId,
    isHearingPhase: isPatentWordSearchHearing,
    waitingForUserInput: isPatentWordSearchWaitingForInput,
    connectSSE: connectPatentWordSearchSSE,
  } = usePatentWordSearch({
    user,
    threadId,
    onMessageUpdate: () => {
      handleMessageSent();
      setIsThinking(false); // メッセージ更新時に思考中を解除
    },
  });

  // 特許構成表作成機能のフック
  const {
    tasks: patentStructureTableTasks,
    fetchTasks: fetchPatentStructureTableTasks,
  } = usePatentStructureTable(threadId || "", user);

  // 特許クリアランス機能のフック
  const { tasks: patentClearanceTasks, fetchTasks: fetchPatentClearanceTasks } =
    usePatentClearance(threadId || "", user);

  // キーワード特許クリアランス機能のフック
  const {
    tasks: keywordClearanceTasks,
    fetchTasks: fetchKeywordClearanceTasks,
  } = useKeywordClearance(threadId || null);

  // 特許ホワイトスペース探索機能のフック
  const {
    tasks: patentWhitespaceTasks,
    fetchTasks: fetchPatentWhitespaceTasks,
    executePhase2: executePatentWhitespacePhase2,
    isLoading: isPatentWhitespaceLoading,
  } = usePatentWhitespace(threadId || "", user);

  // 特許ホワイトスペース探索 Ver.2 機能のフック
  const {
    tasks: patentWhitespaceV2Tasks,
    fetchTasks: fetchPatentWhitespaceV2Tasks,
    executeStep2: executePatentWhitespaceV2Step2,
    isLoading: isPatentWhitespaceV2Loading,
  } = usePatentWhitespaceV2(threadId || "", user);

  // 特許検索モードかどうかを判定
  const isPatentSearchMode = thread?.mode === AiAgentMode.PATENT_SEARCH;

  // スレッド変更時、またはメッセージ更新時に特許検索タスクを取得
  // 特許検索モードまたは通常モードで特許検索AI Agentを使用している場合
  useEffect(() => {
    if (threadId) {
      // 特許検索モード、または通常モードで特許検索メッセージがある場合
      const hasPatentSearchMessages = messages.some(
        (msg) => msg.agentType === AIAgentType.PATENT_SEARCH
      );
      if (isPatentSearchMode || hasPatentSearchMessages) {
        fetchPatentSearchTasks();
      }
    }
  }, [threadId, isPatentSearchMode, messages, fetchPatentSearchTasks]);

  // スレッド変更時、またはメッセージ更新時に特許ワード検索タスクを取得
  useEffect(() => {
    if (threadId) {
      const hasPatentWordSearchMessages = messages.some(
        (msg) => msg.agentType === AIAgentType.PATENT_WORD_SEARCH
      );
      if (hasPatentWordSearchMessages) {
        fetchPatentWordSearchTasks();
      }
    }
  }, [threadId, messages, fetchPatentWordSearchTasks]);

  // スレッド変更時、またはメッセージ更新時に特許構成表タスクを取得
  useEffect(() => {
    if (threadId) {
      const hasPatentStructureTableMessages = messages.some(
        (msg) => msg.agentType === AIAgentType.PATENT_STRUCTURE_TABLE
      );
      if (hasPatentStructureTableMessages) {
        fetchPatentStructureTableTasks();
      }
    }
  }, [threadId, messages, fetchPatentStructureTableTasks]);

  // スレッド変更時に特許クリアランスタスクを取得
  useEffect(() => {
    if (threadId) {
      fetchPatentClearanceTasks();
    }
  }, [threadId, fetchPatentClearanceTasks]);

  // 前回のキーワードクリアランスメッセージIDを追跡
  const prevKeywordClearanceMessageIdsRef = useRef<string>("");

  // キーワード特許クリアランスメッセージのIDを取得
  const keywordClearanceMessageIds = useMemo(
    () =>
      messages
        .filter((msg) => msg.agentType === AIAgentType.KEYWORD_CLEARANCE)
        .map((msg) => msg.messageId)
        .join(","),
    [messages]
  );

  // スレッド変更時に前回のメッセージIDをリセット
  useEffect(() => {
    prevKeywordClearanceMessageIdsRef.current = "";
  }, [threadId]);

  // スレッド変更時、またはメッセージ更新時にキーワード特許クリアランスタスクを取得
  useEffect(() => {
    if (threadId) {
      const hasKeywordClearanceMessages = keywordClearanceMessageIds.length > 0;
      const messageIdsChanged =
        prevKeywordClearanceMessageIdsRef.current !==
        keywordClearanceMessageIds;

      if (hasKeywordClearanceMessages && messageIdsChanged) {
        prevKeywordClearanceMessageIdsRef.current = keywordClearanceMessageIds;
        fetchKeywordClearanceTasks();
      }
    }
  }, [threadId, keywordClearanceMessageIds, fetchKeywordClearanceTasks]);

  // スレッド変更時、またはメッセージ更新時に特許ホワイトスペースタスクを取得
  useEffect(() => {
    if (threadId) {
      const hasPatentWhitespaceMessages = messages.some(
        (msg) => msg.agentType === AIAgentType.PATENT_WHITESPACE
      );
      if (hasPatentWhitespaceMessages) {
        fetchPatentWhitespaceTasks();
      }
    }
  }, [threadId, messages, fetchPatentWhitespaceTasks]);

  // スレッド変更時、またはメッセージ更新時に特許ホワイトスペース Ver.2 タスクを取得
  useEffect(() => {
    if (threadId) {
      const hasPatentWhitespaceV2Messages = messages.some(
        (msg) => msg.agentType === AIAgentType.PATENT_WHITESPACE_V2
      );
      if (hasPatentWhitespaceV2Messages) {
        fetchPatentWhitespaceV2Tasks();
      }
    }
  }, [threadId, messages, fetchPatentWhitespaceV2Tasks]);

  console.log("patentSearchTasks", patentSearchTasks);
  console.log("patentWordSearchTasks", patentWordSearchTasks);
  console.log("patentClearanceTasks", patentClearanceTasks);
  console.log("patentWhitespaceTasks", patentWhitespaceTasks);
  console.log("patentWhitespaceV2Tasks", patentWhitespaceV2Tasks);
  return (
    <div className="relative w-full h-full flex">
      <Card className="w-full h-full flex flex-col">
        <CardHeader className="border-b px-4 py-0">
          <ChatBoxHeader
            thread={thread || undefined}
            user={user}
            onTitleUpdate={(updatedThread) => setThread(updatedThread)}
          />
        </CardHeader>

        {/* チャットメッセージ */}
        <CardContent className="overflow-y-auto p-4 space-y-4 flex-1 relative">
          {/* フローティングスクロールボタン */}
          {threadId && (
            <div className="fixed right-8 top-[45%] z-50 flex flex-col gap-2">
              <Button
                variant="outline"
                size="icon"
                className="rounded-full shadow-lg bg-white hover:bg-gray-100"
                onClick={scrollToTop}
                aria-label="一番上にスクロール"
              >
                <ChevronUp className="h-4 w-4" />
              </Button>
              <Button
                variant="outline"
                size="icon"
                className="rounded-full shadow-lg bg-white hover:bg-gray-100"
                onClick={scrollToBottom}
                aria-label="一番下にスクロール"
              >
                <ChevronDown className="h-4 w-4" />
              </Button>
            </div>
          )}
          {isLoading ? (
            <div className="space-y-4">
              <Skeleton className="h-16 w-full" />
              <Skeleton className="h-16 w-full" />
              <Skeleton className="h-16 w-full" />
            </div>
          ) : error ? (
            <div className="text-center text-red-500 p-4">{error}</div>
          ) : !threadId ? (
            <div className="text-center text-gray-500 p-4">
              左側のリストからスレッドを選択するか、新しいスレッドを作成してください
            </div>
          ) : (
            <>
              {/* 特許検索モード：検索タイプ選択 */}
              {isPatentSearchMode && (
                <PatentSearchSelector
                  onSelectSearchType={setSelectedSearchType}
                />
              )}

              {/* 特許検索結果の表示 */}
              {isPatentSearchMode &&
                patentSearchTasks.map((task) => (
                  <PatentSearchResult
                    key={task.patentSearchTaskId}
                    task={task}
                  />
                ))}

              {/* 特許検索エラー表示 */}
              {isPatentSearchMode && patentSearchError && (
                <div className="text-center text-red-500 p-4 bg-red-50 border border-red-200 rounded-md">
                  特許検索エラー: {patentSearchError}
                </div>
              )}

              {/* メッセージ表示 */}
              {messages.length === 0 && !isPatentSearchMode ? (
                <div className="text-center p-8">
                  {/* CHAT_AI: 通常チャット */}
                  {currentAgentType === AIAgentType.CHAT_AI && (
                    <div className="bg-gray-50 rounded-lg p-8 max-w-3xl mx-auto">
                      <h3 className="text-2xl font-semibold text-slate-800 mb-4">
                        💬 通常チャット
                      </h3>
                      <p className="text-gray-700 mb-6">
                        一般的な会話や質問応答に対応します。どのような内容でもお気軽にお尋ねください。
                      </p>
                      <div className="text-sm text-gray-500 space-y-2 text-left max-w-md mx-auto">
                        <p>📝 例:</p>
                        <ul className="list-disc list-inside space-y-1 ml-4">
                          <li>「プラスチックの種類について教えて」</li>
                          <li>「反応速度の計算方法を説明してください」</li>
                          <li>「有機化合物の命名規則について」</li>
                        </ul>
                        <p className="text-xs text-gray-500 mt-4">
                          💡 下部の入力欄からメッセージを送信してください
                        </p>
                      </div>
                    </div>
                  )}

                  {/* PATENT_SEARCH: 特許検索式作成 */}
                  {currentAgentType === AIAgentType.PATENT_SEARCH && (
                    <div className="bg-gray-50 rounded-lg p-8 max-w-3xl mx-auto">
                      <h3 className="text-2xl font-semibold text-slate-800 mb-4">
                        📄 特許検索式作成
                      </h3>
                      <p className="text-gray-700 mb-6">
                        発明内容を入力すると、J-PlatPat や Google Patents
                        で使用できる検索式を自動生成します。
                      </p>
                      <div className="text-sm text-gray-600 space-y-2 text-left max-w-md mx-auto">
                        <p>📝 例:</p>
                        <ul className="list-disc list-inside space-y-1 ml-4">
                          <li>「AIを用いた画像認識システム」</li>
                          <li>「リチウムイオン電池の電極材料」</li>
                          <li>「生分解性プラスチックの製造方法」</li>
                        </ul>
                        <p className="text-xs text-gray-600 mt-4">
                          💡
                          検索サイトを選択してから、発明内容を入力してください
                        </p>
                      </div>
                    </div>
                  )}

                  {/* PATENT_WORD_SEARCH: 特許ワード検索 */}
                  {currentAgentType === AIAgentType.PATENT_WORD_SEARCH && (
                    <div className="bg-gray-50 rounded-lg p-8 max-w-3xl mx-auto">
                      <h3 className="text-2xl font-semibold text-slate-800 mb-4">
                        🔎 特許ワード検索
                      </h3>
                      <p className="text-gray-700 mb-6">
                        特許データベースから、キーワードとカラム指定で特許情報を検索できます。
                      </p>
                      <div className="text-sm text-gray-600 space-y-4 text-left max-w-md mx-auto">
                        {/* 検索可能なカラム */}
                        <div>
                          <p>📝 検索可能なカラム:</p>
                          <ul className="list-disc list-inside space-y-1 ml-4">
                            <li>構成要素（material_text）</li>
                            <li>実施例（example_name）</li>
                            <li>タイトル（title）</li>
                            <li>請求項（claim_text）</li>
                            <li>使用用途（usage_text）</li>
                          </ul>
                        </div>

                        {/* 使用例 */}
                        <div>
                          <p>💡 使用例</p>
                          <ul className="list-disc list-inside space-y-1 ml-4">
                            <li>キーワード1「アルコール」を請求項で検索</li>
                            <li>キーワード2「樹脂」を構成要素で検索</li>
                            <li>
                              マッチモードをORで設定 →
                              どちらかに一致する特許を取得
                            </li>
                          </ul>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* PATENT_STRUCTURE_TABLE: 特許の構成表作成 */}
                  {currentAgentType === AIAgentType.PATENT_STRUCTURE_TABLE && (
                    <div className="bg-gray-50 rounded-lg p-8 max-w-3xl mx-auto">
                      <h3 className="text-2xl font-semibold text-slate-800 mb-4">
                        📋 特許の構成表作成
                      </h3>
                      <p className="text-gray-700 mb-6">
                        特許PDFファイルから請求項を抽出し、構成表を自動作成します。
                      </p>
                      <div className="text-sm text-gray-600 space-y-2 text-left max-w-md mx-auto">
                        <p>📝 利用手順:</p>
                        <ol className="list-decimal list-inside space-y-1 ml-4">
                          <li>下部の入力欄でPDFファイルをアップロード</li>
                          <li>「構成表を作成」ボタンをクリック</li>
                          <li>自動的に請求項を解析して構成表を生成</li>
                        </ol>
                        <p className="text-xs text-gray-600 mt-4">
                          💡 対応形式: PDF（最大10MB）
                        </p>
                      </div>
                    </div>
                  )}

                  {/* PATENT_CLEARANCE: 特許クリアランス */}
                  {clearanceFeatureEnabled &&
                    currentAgentType === AIAgentType.PATENT_CLEARANCE && (
                      <div className="bg-gray-50 rounded-lg p-8 max-w-3xl mx-auto">
                        <h3 className="text-2xl font-semibold text-slate-800 mb-4">
                          ⚖️ 特許クリアランス
                        </h3>
                        <p className="text-gray-700 mb-6">
                          発明製品と既存特許を対比し、一致可能性を分析します。
                        </p>
                        <div className="text-sm text-gray-600 space-y-2 text-left max-w-md mx-auto">
                          <p>📝 利用手順:</p>
                          <ol className="list-decimal list-inside space-y-1 ml-4">
                            <li>発明製品の説明を入力</li>
                            <li>対象特許番号のCSVファイルをアップロード</li>
                            <li>「クリアランス分析を実行」ボタンをクリック</li>
                          </ol>
                          <p className="text-xs text-gray-600 mt-4">
                            💡 CSVには特許番号を1行1件で記載してください
                          </p>
                        </div>
                      </div>
                    )}
                  {/* KEYWORD_CLEARANCE: キーワード特許クリアランス */}
                  {keywordClearanceFeatureEnabled &&
                    currentAgentType === AIAgentType.KEYWORD_CLEARANCE && (
                      <div className="bg-gray-50 rounded-lg p-8 max-w-3xl mx-auto">
                        <h3 className="text-2xl font-semibold text-slate-800 mb-4">
                          🔑 キーワード特許クリアランス
                        </h3>
                        <p className="text-gray-700 mb-6">
                          キーワードを軸に発明製品と既存特許を対比し、一致可能性を分析します。
                        </p>
                        <div className="text-sm text-gray-600 space-y-2 text-left max-w-md mx-auto">
                          <p>📝 利用手順:</p>
                          <ol className="list-decimal list-inside space-y-1 ml-4">
                            <li>発明製品の説明を入力</li>
                            <li>
                              キーワード情報を入力（記載名、カテゴリー、キーワード、重要度）
                            </li>
                            <li>対象特許番号のCSVファイルをアップロード</li>
                            <li>
                              「キーワードクリアランス分析を実行」ボタンをクリック
                            </li>
                          </ol>
                          <p className="text-xs text-gray-600 mt-4">
                            💡 CSVには特許番号を1行1件で記載してください
                          </p>
                        </div>
                      </div>
                    )}
                  {/* TS_AGENT: Technical Staff Agent */}
                  {currentAgentType === AIAgentType.TS_AGENT && (
                    <div className="bg-gray-50 rounded-lg p-8 max-w-3xl mx-auto">
                      <h3 className="text-2xl font-semibold text-slate-800 mb-4">
                        🔧 Technical Staff Agent
                      </h3>
                      <p className="text-gray-700 mb-6">
                        技術スタッフ向けのQ&Aエージェント
                      </p>
                      <div className="text-sm text-gray-600 space-y-2 text-left max-w-md mx-auto">
                        <p>📝 利用方法:</p>
                        <ul className="list-disc list-inside space-y-1 ml-4">
                          <li>技術的な質問を入力してください</li>
                          <li>知識ベースから最適な回答を検索します</li>
                          <li>「Contribute」ボタンで新しいQ&Aを追加できます</li>
                          <li>「My Contributions」で自分の投稿を管理できます</li>
                        </ul>
                        <p className="text-xs text-gray-600 mt-4">
                          💡 Excelファイルで一括アップロードも可能です
                        </p>
                      </div>
                    </div>
                  )}
                  {/* AI思考中インジケータ（メッセージが0件の時も表示） */}
                  {isThinking && <ThinkingIndicator />}
                </div>
              ) : (
                <>
                  {messages.map((message) => {
                    // 特許検索AI Agentからのメッセージの場合
                    if (message.agentType === AIAgentType.PATENT_SEARCH) {
                      // relatedTaskIdを使ってタスクを探す
                      const relatedTask = message.relatedTaskId
                        ? patentSearchTasks.find(
                          (task) => task.taskId === message.relatedTaskId
                        )
                        : undefined;

                      return (
                        <PatentSearchMessage
                          key={message.messageId}
                          message={message}
                          task={relatedTask}
                        />
                      );
                    }

                    // 特許ワード検索AI Agentからのメッセージの場合
                    if (message.agentType === AIAgentType.PATENT_WORD_SEARCH) {
                      // relatedTaskIdを使ってタスクを探す
                      const relatedTask = message.relatedTaskId
                        ? patentWordSearchTasks.find(
                          (
                            task: unknown
                          ): task is {
                            taskId: string;
                            results?: unknown[];
                            keywords?: string[];
                            keywordMatchMode?: string;
                            targetColumns?: string[];
                          } =>
                            typeof task === "object" &&
                            task !== null &&
                            "taskId" in task &&
                            (task as { taskId: string }).taskId ===
                            message.relatedTaskId
                        )
                        : undefined;

                      // このメッセージが最新のAIメッセージかどうか判定
                      const isLatestAIMessage =
                        message.sender === "AI" &&
                        messages.filter((m) => m.sender === "AI").slice(-1)[0]
                          ?.messageId === message.messageId;

                      return (
                        <PatentWordSearchMessage
                          key={message.messageId}
                          message={message}
                          searchResults={
                            (relatedTask?.results || []) as {
                              [key: string]: unknown;
                            }[]
                          }
                          searchParameters={
                            relatedTask
                              ? {
                                keywords: relatedTask.keywords || [],
                                keywordMatchMode:
                                  (relatedTask.keywordMatchMode || "AND") as
                                  | "AND"
                                  | "OR",
                                targetColumns:
                                  relatedTask.targetColumns || [],
                              }
                              : undefined
                          }
                          taskId={relatedTask?.taskId || undefined}
                          isHearingPhase={
                            isPatentWordSearchHearing && isLatestAIMessage
                          }
                          waitingForUserInput={
                            isPatentWordSearchWaitingForInput &&
                            isLatestAIMessage
                          }
                        />
                      );
                    }

                    // 特許構成表AI Agentからのメッセージの場合
                    if (
                      message.agentType === AIAgentType.PATENT_STRUCTURE_TABLE
                    ) {
                      // relatedTaskIdを使ってタスクを探す
                      const relatedTask = message.relatedTaskId
                        ? patentStructureTableTasks.find(
                          (task) => task.taskId === message.relatedTaskId
                        )
                        : undefined;

                      // 構造化データを準備
                      const structureData =
                        relatedTask && relatedTask.claims
                          ? {
                            patentNumber: relatedTask.patentNumber || "",
                            title: relatedTask.title || "",
                            claims: relatedTask.claims,
                            summary: relatedTask.summary || "",
                          }
                          : undefined;

                      return (
                        <PatentStructureTableMessage
                          key={message.messageId}
                          message={message}
                          structureData={structureData}
                        />
                      );
                    }

                    // 特許クリアランスAI Agentからのメッセージの場合
                    if (message.agentType === AIAgentType.PATENT_CLEARANCE) {
                      // relatedTaskIdを使ってタスクを探す
                      const relatedTask = message.relatedTaskId
                        ? patentClearanceTasks.find(
                          (task) => task.taskId === message.relatedTaskId
                        )
                        : undefined;

                      // クリアランスデータを準備（JSON or CSV）
                      const clearanceData = relatedTask
                        ? {
                          analysisResults: relatedTask.analysisResults,
                          csvContent: relatedTask.csvContent,
                          totalPatents: relatedTask.totalPatents || 0,
                          highRiskCount: relatedTask.highRiskCount || 0,
                          csvFileName: relatedTask.csvFileName,
                          taskId: relatedTask.taskId,
                          status: relatedTask.status,
                        }
                        : undefined;

                      // 開始メッセージかどうかを判定
                      const isStartMessage =
                        message.content.includes("開始しました");

                      // 完了メッセージが存在する場合、開始メッセージをスキップ
                      if (
                        isStartMessage &&
                        relatedTask?.status === PatentClearanceStatus.COMPLETED
                      ) {
                        return null; // レンダリングしない
                      }

                      return (
                        <PatentClearanceMessage
                          key={message.messageId}
                          message={message}
                          clearanceData={clearanceData}
                          threadId={threadId || undefined}
                          onDataRefresh={fetchPatentClearanceTasks}
                        />
                      );
                    }

                    // キーワード特許クリアランスAI Agentからのメッセージの場合
                    if (message.agentType === AIAgentType.KEYWORD_CLEARANCE) {
                      // relatedTaskIdを使ってタスクを探す
                      const relatedTask = message.relatedTaskId
                        ? keywordClearanceTasks.find(
                          (task) => task.taskId === message.relatedTaskId
                        )
                        : undefined;

                      // キーワードクリアランスデータを準備
                      const keywordClearanceData =
                        relatedTask &&
                          relatedTask.summaryTable &&
                          Array.isArray(relatedTask.summaryTable)
                          ? {
                            summaryTable: relatedTask.summaryTable,
                            claimEvaluations:
                              relatedTask.claimEvaluations ?? undefined,
                            totalPatents: relatedTask.totalPatents || 0,
                            matchCount: relatedTask.matchCount || 0,
                            uncertainCount: relatedTask.uncertainCount || 0,
                            mismatchCount: relatedTask.mismatchCount || 0,
                            taskId: relatedTask.taskId,
                            threadId: relatedTask.threadId,
                            status: relatedTask.status,
                          }
                          : undefined;

                      return (
                        <KeywordClearanceMessage
                          key={message.messageId}
                          message={message}
                          keywordClearanceData={keywordClearanceData}
                          threadId={threadId || undefined}
                          onDataRefresh={fetchKeywordClearanceTasks}
                        />
                      );
                    }

                    // 特許ホワイトスペース探索AI Agentからのメッセージの場合
                    if (message.agentType === AIAgentType.PATENT_WHITESPACE) {
                      // relatedTaskIdを使ってタスクを探す
                      const relatedTask = message.relatedTaskId
                        ? patentWhitespaceTasks.find(
                          (task) => task.taskId === message.relatedTaskId
                        )
                        : undefined;

                      // ホワイトスペースデータを準備
                      const whitespaceData = relatedTask
                        ? {
                          similarPatents: relatedTask.similarPatents,
                          totalCount: relatedTask.totalCount || 0,
                          noveltyAnalysis: relatedTask.noveltyAnalysis,
                          totalPatents: relatedTask.totalPatents || 0,
                          highNoveltyCount: relatedTask.highNoveltyCount || 0,
                          lowNoveltyCount: relatedTask.lowNoveltyCount || 0,
                          taskId: relatedTask.taskId,
                          status: relatedTask.status,
                        }
                        : undefined;

                      return (
                        <PatentWhitespaceMessage
                          key={message.messageId}
                          message={message}
                          whitespaceData={whitespaceData}
                          threadId={threadId || undefined}
                          isExecutingPhase2={isPatentWhitespaceLoading}
                          onExecutePhase2={async () => {
                            if (relatedTask?.taskId) {
                              // Phase 1で取得した特許番号リストを抽出
                              const targetPatentNumbers =
                                relatedTask.similarPatents &&
                                  typeof relatedTask.similarPatents ===
                                  "object" &&
                                  "patents" in relatedTask.similarPatents
                                  ? (
                                    relatedTask.similarPatents as {
                                      patents: { patent_number: string }[];
                                    }
                                  ).patents.map((p) => p.patent_number)
                                  : [];

                              await executePatentWhitespacePhase2(
                                relatedTask.taskId,
                                targetPatentNumbers
                              );
                            }
                          }}
                          onDataRefresh={fetchPatentWhitespaceTasks}
                        />
                      );
                    }

                    // 特許ホワイトスペース探索 Ver.2 AI Agentからのメッセージの場合
                    if (
                      message.agentType === AIAgentType.PATENT_WHITESPACE_V2
                    ) {
                      // relatedTaskIdを使ってタスクを探す
                      const relatedTask = message.relatedTaskId
                        ? patentWhitespaceV2Tasks.find(
                          (task) => task.taskId === message.relatedTaskId
                        )
                        : undefined;

                      // ホワイトスペース Ver.2 データを準備
                      const whitespaceV2Data = relatedTask
                        ? {
                          comparisonTable: relatedTask.comparisonTable,
                          totalCount: relatedTask.totalCount || 0,
                          detailedComparisonTable:
                            relatedTask.detailedComparisonTable,
                          totalPatents: relatedTask.totalPatents || 0,
                          matchCount: relatedTask.matchCount || 0,
                          uncertainCount: relatedTask.uncertainCount || 0,
                          mismatchCount: relatedTask.mismatchCount || 0,
                          taskId: relatedTask.taskId,
                          status: relatedTask.status,
                        }
                        : undefined;

                      return (
                        <PatentWhitespaceV2Message
                          key={message.messageId}
                          message={message}
                          whitespaceV2Data={whitespaceV2Data}
                          threadId={threadId || undefined}
                          isExecutingStep2={isPatentWhitespaceV2Loading}
                          onExecuteStep2={async () => {
                            if (
                              relatedTask?.taskId &&
                              relatedTask?.comparisonTable
                            ) {
                              // Step1で取得した全ての特許番号リストを抽出
                              const targetPatentNumbers =
                                relatedTask.comparisonTable &&
                                  typeof relatedTask.comparisonTable ===
                                  "object" &&
                                  "patents" in relatedTask.comparisonTable
                                  ? (
                                    relatedTask.comparisonTable as {
                                      patents: { patent_number: string }[];
                                    }
                                  ).patents.map((p) => p.patent_number)
                                  : [];

                              await executePatentWhitespaceV2Step2(
                                relatedTask.taskId,
                                targetPatentNumbers,
                                relatedTask.comparisonTable as Step1ComparisonTable
                              );
                            }
                          }}
                          onDataRefresh={fetchPatentWhitespaceV2Tasks}
                          onMessageUpdate={fetchMessages}
                        />
                      );
                    }

                    // その他のAI Agentからのメッセージ
                    if (message.agentType) {
                      return (
                        <MessageWithAgentBadge
                          key={message.messageId}
                          message={message}
                        />
                      );
                    }

                    // 通常のメッセージ
                    return (
                      <MessageUi key={message.messageId} message={message} />
                    );
                  })}
                  {/* AI思考中インジケータ */}
                  {isThinking && <ThinkingIndicator />}
                </>
              )}
            </>
          )}
          <div ref={messagesEndRef} />
        </CardContent>

        {/* テキスト入力 */}
        <CardFooter
          className={`border-t relative ${isFooterOpen ? "p-4" : "p-2"}`}
        >
          {/* 開閉ボタン（右上に小さく配置） */}
          <Button
            variant="ghost"
            size="default"
            onClick={() => setIsFooterOpen(!isFooterOpen)}
            className="absolute top-2 right-5 w-auto p-2 z-10 hover:bg-gray-100 rounded-full"
            title={isFooterOpen ? "入力エリアを閉じる" : "入力エリアを開く"}
          >
            {isFooterOpen ? (
              <>
                <span className="text-xs text-gray-600">閉じる</span>
                <ChevronDown className="h-4 w-4 text-gray-600" />
              </>
            ) : (
              <>
                <span className="text-xs text-gray-600">開く</span>
                <ChevronUp className="h-4 w-4 text-gray-600" />
              </>
            )}
          </Button>

          {/* メッセージ入力エリア */}
          {isFooterOpen ? (
            <>
              {(() => {
                // 特許ワード検索の最新メッセージからTaskIDを取得
                const patentWordSearchMessages = messages.filter(
                  (msg) => msg.agentType === AIAgentType.PATENT_WORD_SEARCH
                );
                const latestPatentWordSearchMessage =
                  patentWordSearchMessages.length > 0
                    ? patentWordSearchMessages[
                    patentWordSearchMessages.length - 1
                    ]
                    : null;

                // メッセージのrelatedTaskIdを優先し、なければフックのtaskIdを使用
                const currentPatentWordSearchTaskId =
                  latestPatentWordSearchMessage?.relatedTaskId ||
                  patentWordSearchTaskId;

                return (
                  <MessageInput
                    user={user}
                    onMessageSent={() => {
                      handleMessageSent();
                      setIsThinking(false); // メッセージ受信後に思考中を解除
                    }}
                    onMessageSending={() => {
                      setIsThinking(true); // メッセージ送信時に思考中を表示
                    }}
                    onAddMessage={addMessage}
                    onRemoveMessage={removeMessage}
                    onMessageSentWithAgent={async (agentType) => {
                      // AI Agent選択モードでメッセージ送信完了時の処理
                      if (agentType === AIAgentType.PATENT_WORD_SEARCH) {
                        // Patent Word Search の場合は SSE 接続を開始
                        await connectPatentWordSearchSSE();
                      }
                    }}
                    onPatentSearchExecute={async (message) => {
                      if (selectedSearchType) {
                        await generatePatentSearch(message, selectedSearchType);
                        handleMessageSent();
                        setIsThinking(false); // 特許検索完了後に思考中を解除
                      }
                    }}
                    onAgentChange={(agentType) => {
                      setCurrentAgentType(agentType); // エージェント変更時に状態を更新
                      // エージェントタイプを状態に保存
                      navigate(location.pathname, {
                        state: { agentType },
                        replace: true
                      });
                    }}
                    isPatentSearchMode={isPatentSearchMode}
                    isPatentSearchGenerating={isPatentSearchGenerating}
                    patentSearchTypeSelected={selectedSearchType !== null}
                    patentSearchType={selectedSearchType || undefined}
                    // 新しいAI Agent選択機能を有効化（通常モードのスレッドのみ）
                    // 特許検索モードでは、既存の専用APIを使用
                    enableAgentSelector={!isPatentSearchMode}
                    defaultAgentType={currentAgentType}
                    patentWordSearchTaskId={
                      currentPatentWordSearchTaskId || undefined
                    }
                    onOpenContribution={(q) => {
                      setPrefillQuestion(q || "");
                      setIsContributionModalOpen(true);
                    }}
                    tsAgentFindMatch={tsAgent.findBestMatch}
                  />
                );
              })()}
            </>
          ) : (
            <div className="w-full text-center text-xs text-gray-400 py-1">
              入力エリアは閉じています
            </div>
          )}
        </CardFooter>
      </Card>

      {/* Toaster for TS Agent notifications */}
      <Toaster position="top-right" />

      {/* Contribution Modal for TS Agent */}
      <ContributionModal
        isOpen={isContributionModalOpen}
        onClose={() => {
          setIsContributionModalOpen(false);
          setPrefillQuestion("");
        }}
        onSubmit={(data) => tsAgent.addContribution(data)}
        initialQuestion={prefillQuestion}
      />
    </div>
  );
};
