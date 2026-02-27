import { ThreadRes } from "@/types/res/thread/ThreadRes";
import { useEffect, useState, useMemo, useCallback } from "react";
import { ThreadApi } from "@/apis/threadApi";
import { useNavigate } from "react-router";
import { User } from "@/types/entity/User";
import { toast } from "sonner";

interface UseThreadListProps {
  user: User;
}

/** スレッド一覧を管理するフック */
export const useThreadList = ({ user }: UseThreadListProps) => {
  const [threads, setThreads] = useState<ThreadRes[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const navigate = useNavigate();

  /** 検索クエリに基づいてフィルタリングされたスレッド一覧 */
  const filteredThreads = useMemo(() => {
    if (!searchQuery.trim()) {
      return threads;
    }

    const query = searchQuery.toLowerCase();
    return threads.filter((thread) => {
      // タイトルで検索
      const titleMatch = thread.title?.toLowerCase().includes(query);
      // 作成日で検索（日付文字列）
      const dateMatch = new Date(thread.createdAt)
        .toLocaleDateString()
        .includes(query);

      return titleMatch || dateMatch;
    });
  }, [threads, searchQuery]);

  // スレッド一覧を取得
  const fetchThreads = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);
      const response = await ThreadApi.getThreads(user.userId);
      setThreads(response.threads);
    } catch (err) {
      setError("スレッド一覧の取得に失敗しました");
      console.error(err);
      toast.error("スレッド一覧の取得に失敗しました");
    } finally {
      setIsLoading(false);
    }
  }, [user.userId]);

  // 新しいスレッドを作成
  const handleCreateThread = async (defaultAgentType?: string) => {
    try {
      
      const newThread = await ThreadApi.createThread(
        user.userId,
        undefined,
        defaultAgentType
      );
      
      setThreads((prev) => [newThread, ...prev]);
      navigate(`/talk-room/${newThread.threadId}`, {
        state: { agentType: defaultAgentType }
      });
      toast.success("スレッドを作成しました");
    } catch (err) {
      setError("スレッドの作成に失敗しました");
      console.error(err);
      toast.error("スレッドの作成に失敗しました");
    }
  };

  // スレッドを選択
  const handleSelectThread = (selectedThreadId: string) => {
    // 選択されたスレッドの情報を取得
    const selectedThread = threads.find(t => t.threadId === selectedThreadId);
    // スレッドのdefaultAgentTypeがあれば、それを状態として渡す
    const agentType = selectedThread?.defaultAgentType;
    
    navigate(`/talk-room/${selectedThreadId}`, {
      state: agentType ? { agentType } : undefined
    });
  };

  // スレッドを削除
  const handleDeleteThread = async (threadId: string) => {
    try {
      setIsDeleting(true);
      await ThreadApi.deleteThread(threadId, user.userId);
      setThreads((prev) =>
        prev.filter((thread) => thread.threadId !== threadId)
      );
      toast.success("スレッドを削除しました");

      // 現在表示中のスレッドが削除された場合、ホームに戻る
      const currentPath = window.location.pathname;
      if (currentPath.includes(`/talk-room/${threadId}`)) {
        navigate("/talk-room");
      }
    } catch (err) {
      console.error(err);
      toast.error("スレッドの削除に失敗しました");
    } finally {
      setIsDeleting(false);
    }
  };

  // コンポーネントマウント時にスレッド一覧を取得
  useEffect(() => {
    if (user.userId) {
      fetchThreads();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user.userId]);

  // スレッド一覧更新イベントをリスン
  useEffect(() => {
    const handleRefresh = () => {
      console.log('🔄 [DEBUG] スレッド一覧更新イベントを受信、再取得を開始...');
      fetchThreads();
    };

    window.addEventListener('thread-list-refresh', handleRefresh);

    return () => {
      window.removeEventListener('thread-list-refresh', handleRefresh);
    };
  }, [fetchThreads]);

  return {
    threads,
    filteredThreads,
    isLoading,
    error,
    isDeleting,
    searchQuery,
    setSearchQuery,
    handleCreateThread,
    handleSelectThread,
    handleDeleteThread,
    fetchThreads, // スレッド一覧を再取得する関数を公開
  };
};
