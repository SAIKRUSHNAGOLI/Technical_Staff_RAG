import { ThreadRes } from "@/types/res/thread/ThreadRes";
import { MessageRes, MessageResList } from "@/types/res/message/MessageRes";
import { User } from "@/types/entity/User";
import { useCallback, useEffect, useRef, useState } from "react";
import { ThreadApi } from "@/apis/threadApi";
import { useParams } from "react-router";
import { useAtom } from "jotai";
import { aiAgentModeAtom } from "@/stores/ai-agent";

interface UseChatBoxProps {
  user: User;
}

export const useChatBox = ({ user }: UseChatBoxProps) => {
  const [thread, setThread] = useState<ThreadRes | null>(null);
  const [messages, setMessages] = useState<MessageRes[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { threadId } = useParams<{ threadId: string }>();
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [aiAgentMode, setAiAgentMode] = useAtom(aiAgentModeAtom);

  const fetchThread = useCallback(async () => {
    if (!threadId) return;

    try {
      setIsLoading(true);
      setError(null);
      const threadData = await ThreadApi.getThread(threadId, user.userId);
      setThread(threadData);
    } catch (err) {
      setError("スレッドの取得に失敗しました");
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  }, [threadId, user.userId]);

  // メッセージ一覧を取得
  const fetchMessages = useCallback(async () => {
    if (!threadId) return;

    try {
      setIsLoading(true);
      setError(null);
      const response: MessageResList = await ThreadApi.getMessages(
        threadId,
        user.userId
      );
      setMessages(response.messages);
    } catch (err) {
      setError("メッセージの取得に失敗しました");
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  }, [threadId, user.userId]);

  // メッセージを追加する関数（楽観的更新用）
  const addMessage = useCallback((message: MessageRes) => {
    setMessages((prev) => {
      // 既に存在するメッセージの場合は追加しない
      if (prev.some((m) => m.messageId === message.messageId)) {
        return prev;
      }
      return [...prev, message];
    });
  }, []);

  // メッセージを削除する関数（エラー時のロールバック用）
  const removeMessage = useCallback((messageId: string) => {
    setMessages((prev) => prev.filter((m) => m.messageId !== messageId));
  }, []);

  // メッセージが送信された後の処理
  const handleMessageSent = () => {
    // fetchMessages()を削除（楽観的更新に任せる）

    // スレッドタイトル更新イベントを発行（ThreadListで再取得するため）
    window.dispatchEvent(new CustomEvent("thread-list-refresh"));
  };

  // スクロールを最下部に移動
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  // スクロールを最上部に移動
  const scrollToTop = () => {
    const container = messagesEndRef.current?.parentElement;
    container?.scrollTo({ top: 0, behavior: "smooth" });
  };

  // threadIdが変更されたらスレッド詳細とメッセージを取得
  useEffect(() => {
    if (threadId && user.userId) {
      fetchThread();
      fetchMessages().then(() => {
        // メッセージ取得後、少し遅延させてから最下部にスクロール
        setTimeout(() => scrollToBottom(), 100);
      });
    } else {
      setThread(null);
      setMessages([]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [threadId, user.userId]);

  // threadが変更されたらaiAgentModeAtomを更新
  useEffect(() => {
    if (thread?.mode) {
      setAiAgentMode(thread.mode);
    } else {
      setAiAgentMode(null);
    }
  }, [thread?.mode, setAiAgentMode]);

  // メッセージが更新されたらスクロールを最下部に移動
  useEffect(() => {
    scrollToBottom();
  }, [messages, aiAgentMode]);

  return {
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
    setMessages,
    setError,
    setIsLoading,
    scrollToBottom,
    scrollToTop,
    fetchThread,
    fetchMessages,
  };
};
