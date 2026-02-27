import { Button } from "@/components/shared/ui-elements/button";
import { Input } from "@/components/shared/ui-elements/input";
import { Trash2, Search, X, Plus } from "lucide-react";
import { useParams, useLocation } from "react-router";
import { User } from "@/types/entity/User";
import { AIAgentType } from "@/types/enum/AIAgentType";
import { useThreadList } from "../../hooks/useThreadList";
import { DeleteThreadModal } from "./delete-thread-modal";
import { useState } from "react";
import { formatText } from "@/utils/textUtils";

interface ThreadListProps {
  user: User;
  // Kept for prop compatibility but no longer used for rendering contributions
  tsAgentContributions?: unknown[];
  tsAgentCurrentUser?: string;
  onDeleteContribution?: (id: string) => void;
  onUpdateContribution?: (id: string, data: { question: string, answer: string, assumption?: string, targetMaterial?: string }) => void;
}

export const ThreadList = ({
  user
}: ThreadListProps) => {
  const { threadId } = useParams<{ threadId: string }>();
  const location = useLocation() as { state: { agentType?: AIAgentType } | null };
  const currentAgentType = location.state?.agentType;

  const [deleteModalState, setDeleteModalState] = useState<{
    isOpen: boolean;
    threadId: string | null;
    threadTitle: string;
  }>({
    isOpen: false,
    threadId: null,
    threadTitle: "",
  });

  const {
    filteredThreads,
    isLoading,
    error,
    isDeleting,
    searchQuery,
    setSearchQuery,
    handleSelectThread,
    handleCreateThread,
    handleDeleteThread,
  } = useThreadList({ user });

  // 削除モーダルを開く
  const openDeleteModal = (threadId: string, threadTitle: string) => {
    setDeleteModalState({
      isOpen: true,
      threadId,
      threadTitle,
    });
  };

  // 削除モーダルを閉じる
  const closeDeleteModal = () => {
    setDeleteModalState({
      isOpen: false,
      threadId: null,
      threadTitle: "",
    });
  };

  // 削除を実行
  const handleConfirmDelete = async () => {
    if (deleteModalState.threadId) {
      await handleDeleteThread(deleteModalState.threadId);
      closeDeleteModal();
    }
  };

  return (
    <div className="w-70 border-r flex flex-col h-full bg-white">
      {/* 新規スレッド作成ボタン */}
      <div className="pt-4 px-4">
        <Button
          onClick={() => handleCreateThread(currentAgentType)}
          className="w-full flex items-center justify-center gap-2 h-auto py-2"
          variant="outline"
        >
          <Plus className="h-4 w-4 text-[#005BAC]" />
          <span className="text-sm font-medium text-[#005BAC] font-semibold">新しいスレッドを作成</span>
        </Button>
      </div>

      {/* スレッド検索 */}
      <div className="p-4 border-b">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
          <Input
            type="text"
            placeholder="スレッドを検索..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-10 pr-10"
          />
          {searchQuery && (
            <Button
              variant="ghost"
              size="sm"
              className="absolute right-1 top-1/2 transform -translate-y-1/2 h-6 w-6 p-0 text-gray-400 hover:text-gray-600"
              onClick={() => setSearchQuery("")}
            >
              <X className="h-4 w-4" />
            </Button>
          )}
        </div>
      </div>

      {/* Thread List (History) */}
      <div className="flex-1 overflow-y-auto">
        {isLoading ? (
          <div className="p-4 text-center">読み込み中...</div>
        ) : error ? (
          <div className="p-4 text-center text-red-500">{error}</div>
        ) : filteredThreads.length === 0 ? (
          <div className="p-4 text-center text-gray-500">
            {searchQuery ? "検索結果がありません" : "スレッドがありません"}
          </div>
        ) : (
          <ul>
            {filteredThreads.map((thread) => (
              <li
                key={thread.threadId}
                className={`p-4 hover:bg-gray-100 ${threadId === thread.threadId ? "bg-gray-100" : ""
                  }`}
              >
                <div className="flex items-center justify-between">
                  <div
                    className="flex-1 cursor-pointer"
                    onClick={() => handleSelectThread(thread.threadId)}
                  >
                    <div className="font-medium truncate mb-1">
                      {formatText(thread.title || "New Thread", 15)}
                    </div>
                    <div className="text-xs text-gray-500">
                      {new Date(thread.createdAt).toLocaleDateString()}
                    </div>
                  </div>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="ml-2 p-1 h-8 w-8 text-gray-500 hover:text-red-500"
                    onClick={(e) => {
                      e.stopPropagation();
                      openDeleteModal(
                        thread.threadId,
                        thread.title || "New Thread"
                      );
                    }}
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* 削除確認モーダル */}
      <DeleteThreadModal
        isOpen={deleteModalState.isOpen}
        onClose={closeDeleteModal}
        onConfirm={handleConfirmDelete}
        threadTitle={deleteModalState.threadTitle}
        isDeleting={isDeleting}
      />
    </div>
  );
};
