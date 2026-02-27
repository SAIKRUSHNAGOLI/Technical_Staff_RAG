import { BasicLayout } from "@/components/layouts/basic-layout";
import { Button } from "@/components/shared/ui-elements/button";
import { useHomePage } from "./hooks";
import { useNavigate } from "react-router";
import { AIAgentType } from "@/types/enum/AIAgentType";
import { ThreadApi } from "@/apis/threadApi";
import { useUser } from "@/stores/user";
import { useState } from "react";
import {
  clearanceFeatureEnabled,
  keywordClearanceFeatureEnabled,
  whitespaceFeatureEnabled,
  whitespaceV2FeatureEnabled,
} from "@/types/enum/AIAgentType";

/**
 * エントリーポイントとなる Top Page
 */
export const HomePage = () => {
  const { isLoggedIn } = useHomePage();
  const { user } = useUser();
  const navigate = useNavigate();
  const [isCreatingThread, setIsCreatingThread] = useState(false);

  // エージェントを選択してスレッドを作成し、トークルームに遷移
  const handleAgentCardClick = async (agentType: AIAgentType) => {
    if (!user || isCreatingThread) return;

    try {
      setIsCreatingThread(true);
      // 新規スレッドを作成（agentTypeをdefaultAgentTypeとして保存）
      const newThread = await ThreadApi.createThread(user.userId, undefined, agentType);
      // 作成したスレッドIDで遷移し、エージェントタイプを渡す
      navigate(`/talk-room/${newThread.threadId}`, { state: { agentType } });
    } catch (error) {
      console.error("スレッド作成エラー:", error);
    } finally {
      setIsCreatingThread(false);
    }
  };

  if (!isLoggedIn) {
    return null; // ログインチェック中は何も表示しない
  }

  console.log("clearanceFeatureEnabled", clearanceFeatureEnabled);
  console.log("keywordClearanceFeatureEnabled", keywordClearanceFeatureEnabled);
  console.log("whitespaceFeatureEnabled", whitespaceFeatureEnabled);
  console.log("whitespaceV2FeatureEnabled", whitespaceV2FeatureEnabled);

  return (
    <BasicLayout>
      <section className="w-full min-h-screen flex flex-col gap-6 items-center justify-start p-6 pt-12">
        <div className="bg-gradient-to-br from-blue-50 to-purple-50 rounded-lg p-8 max-w-3xl mx-auto">
          <h2 className="text-2xl font-bold text-center mb-6 text-[#005BAC]">
            AI Agentとは？
          </h2>
          <p className="text-gray-700 mb-6 text-center">
            AIエージェントと会話をしながら、
            <br />
            化学データの分析や活用を行うことができます。
          </p>
          <p className="text-gray-700 mb-6 text-center">
            AI エージェントを選択して、会話（スレッド）を始めましょう。
          </p>
          <div className="grid md:grid-cols-3 gap-4 mb-4">
            <div
              className={`bg-white rounded-lg p-4 text-center shadow-xs cursor-pointer transition-all hover:shadow-md hover:scale-105 ${isCreatingThread ? "opacity-50 pointer-events-none" : ""
                }`}
              onClick={() => handleAgentCardClick(AIAgentType.CHAT_AI)}
            >
              <div className="text-xl mb-2">💬</div>
              <h4 className="font-semibold text-gray-800 mb-1">通常チャット</h4>
              <p className="text-sm text-gray-600">一般的な会話や質問応答</p>
            </div>
            <div
              className={`bg-white rounded-lg p-4 text-center shadow-xs cursor-pointer transition-all hover:shadow-md hover:scale-105 ${isCreatingThread ? "opacity-50 pointer-events-none" : ""
                }`}
              onClick={() => handleAgentCardClick(AIAgentType.PATENT_SEARCH)}
            >
              <div className="text-xl mb-2">📋</div>
              <h4 className="font-semibold text-gray-800 mb-1">特許検索</h4>
              <p className="text-sm text-gray-600">特許検索式を自動生成</p>
            </div>
            <div
              className={`bg-white rounded-lg p-4 text-center shadow-xs cursor-pointer transition-all hover:shadow-md hover:scale-105 ${isCreatingThread ? "opacity-50 pointer-events-none" : ""
                }`}
              onClick={() =>
                handleAgentCardClick(AIAgentType.PATENT_WORD_SEARCH)
              }
            >
              <div className="text-xl mb-2">🔍</div>
              <h4 className="font-semibold text-gray-800 mb-1">
                特許ワード検索
              </h4>
              <p className="text-sm text-gray-600">特許データをワード検索</p>
            </div>
          </div>
          <div className="grid md:grid-cols-3 gap-4 mb-12">
            <div
              className={`bg-white rounded-lg p-4 text-center shadow-xs cursor-pointer transition-all hover:shadow-md hover:scale-105 ${isCreatingThread ? "opacity-50 pointer-events-none" : ""
                }`}
              onClick={() =>
                handleAgentCardClick(AIAgentType.PATENT_STRUCTURE_TABLE)
              }
            >
              <div className="text-xl mb-2">📊</div>
              <h4 className="font-semibold text-gray-800 mb-1">
                特許の構成表作成
              </h4>
              <p className="text-sm text-gray-600">PDFから特許請求項を抽出</p>
            </div>
            {clearanceFeatureEnabled && (
              <div
                className={`bg-white rounded-lg p-4 text-center shadow-xs cursor-pointer transition-all hover:shadow-md hover:scale-105 ${isCreatingThread ? "opacity-50 pointer-events-none" : ""
                  }`}
                onClick={() =>
                  handleAgentCardClick(AIAgentType.PATENT_CLEARANCE)
                }
              >
                <div className="text-xl mb-2">⚖️</div>
                <h4 className="font-semibold text-gray-800 mb-1">
                  特許クリアランス
                </h4>
                <p className="text-sm text-gray-600">
                  発明製品と特許の一致可能性を分析
                </p>
              </div>
            )}
            {keywordClearanceFeatureEnabled && (
              <div
                className={`bg-white rounded-lg p-4 text-center shadow-xs cursor-pointer transition-all hover:shadow-md hover:scale-105 ${isCreatingThread ? "opacity-50 pointer-events-none" : ""
                  }`}
                onClick={() =>
                  handleAgentCardClick(AIAgentType.KEYWORD_CLEARANCE)
                }
              >
                <div className="text-xl mb-2">🔑</div>
                <h4 className="font-semibold text-gray-800 mb-1">
                  キーワード特許クリアランス
                </h4>
                <p className="text-sm text-gray-600">
                  キーワードを軸に特許クリアランスを実施
                </p>
              </div>
            )}
            {whitespaceFeatureEnabled && (
              <div
                className={`bg-white rounded-lg p-4 text-center shadow-xs cursor-pointer transition-all hover:shadow-md hover:scale-105 ${isCreatingThread ? "opacity-50 pointer-events-none" : ""
                  }`}
                onClick={() =>
                  handleAgentCardClick(AIAgentType.PATENT_WHITESPACE)
                }
              >
                <div className="text-xl mb-2">🔬</div>
                <h4 className="font-semibold text-gray-800 mb-1">
                  特許ホワイトスペース探索
                </h4>
                <p className="text-sm text-gray-600">新規発明の新規性を評価</p>
              </div>
            )}
            {whitespaceV2FeatureEnabled && (
              <div
                className={`bg-white rounded-lg p-4 text-center shadow-xs cursor-pointer transition-all hover:shadow-md hover:scale-105 ${isCreatingThread ? "opacity-50 pointer-events-none" : ""
                  }`}
                onClick={() =>
                  handleAgentCardClick(AIAgentType.PATENT_WHITESPACE_V2)
                }
              >
                <div className="text-xl mb-2">🔍</div>
                <h4 className="font-semibold text-gray-800 mb-1">
                  特許ホワイトスペース探索 Ver.2
                </h4>
                <p className="text-sm text-gray-600">
                  仮請求項から新規性を評価（比較表形式）
                </p>
              </div>
            )}
            <div
              className={`bg-white rounded-lg p-4 text-center shadow-xs cursor-pointer transition-all hover:shadow-md hover:scale-105 ${isCreatingThread ? "opacity-50 pointer-events-none" : ""
                }`}
              onClick={() => handleAgentCardClick(AIAgentType.TS_AGENT)}
            >
              <div className="text-xl mb-2">🔧</div>
              <h4 className="font-semibold text-gray-800 mb-1">
                Technical Staff Agent
              </h4>
              <p className="text-sm text-gray-600">
                技術スタッフ向けのQ&A
              </p>
            </div>
          </div>
          <div className="mt-8 mb-8 text-center flex justify-center items-center">
            <Button
              onClick={() => {
                navigate("/talk-room");
              }}
              disabled={isCreatingThread}
              className="bg-[#005BAC] hover:bg-[#0072D9] text-white w-fit "
            >
              AI Agentとの会話を始める
            </Button>
          </div>
        </div>
      </section>
    </BasicLayout>
  );
};
