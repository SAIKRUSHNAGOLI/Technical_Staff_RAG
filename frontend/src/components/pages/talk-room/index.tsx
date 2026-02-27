import { BasicLayout } from "@/components/layouts/basic-layout";
import { ChatBox } from "./parts/chat-box";
import { ThreadList } from "./parts/thread-list";
import { useUser } from "@/stores/user";
import { PageLoading } from "@/components/shared/ui-parts/page-loading";
import { useAuthGuard } from "@/hooks/useAuthGuard";
import { useLocation } from "react-router";
import { AIAgentType } from "@/types/enum/AIAgentType";
import { useTSAgent } from "@/hooks/useTSAgent";
import { useState, useEffect } from "react";

export const TalkRoomPage = () => {
  // 認証ガードを使用
  useAuthGuard();
  const { user } = useUser();
  // const { threadId } = useParams<{ threadId: string }>();

  // ホームページから渡されたエージェントタイプを取得
  const location = useLocation() as { state: { agentType?: AIAgentType } | null };
  const initialAgentType = location.state?.agentType;

  // Track current agent type (can change via dropdown)
  const [currentAgentType, setCurrentAgentType] = useState<AIAgentType | undefined>(initialAgentType);

  // Sync currentAgentType with location state on navigation
  useEffect(() => {
    setCurrentAgentType(initialAgentType);
  }, [initialAgentType]);
  // TS Agent hook for contributions
  const tsAgent = useTSAgent();


  if (!user) {
    return <PageLoading />;
  }

  return (
    <BasicLayout>
      <div className="flex gap-5 w-[98%] h-full relative">
        {/* スレッド一覧 */}
        <ThreadList
          user={user}
          tsAgentContributions={currentAgentType === AIAgentType.TS_AGENT ? tsAgent.qaDatabase : undefined}
          tsAgentCurrentUser={currentAgentType === AIAgentType.TS_AGENT ? user.userId : undefined}
          onDeleteContribution={currentAgentType === AIAgentType.TS_AGENT ? tsAgent.deleteContribution : undefined}
          onUpdateContribution={currentAgentType === AIAgentType.TS_AGENT ? (id, data) => tsAgent.updateContribution(id, data) : undefined}
        />

        {/* チャットボックス - サイドバーを含むコンテナ */}
        <div className="flex-1 py-4 flex relative overflow-hidden">
          <ChatBox
            user={user}
            initialAgentType={initialAgentType}
            onAgentTypeChange={setCurrentAgentType}
          />
        </div>
      </div>
    </BasicLayout>
  );
};
