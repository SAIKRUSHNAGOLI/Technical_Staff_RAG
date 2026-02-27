import { useState, useEffect, useCallback } from "react";
import { KeywordClearanceTask } from "@/types/entity/KeywordClearanceTask";
import { SERVER_URL } from "@/constants/env";

/**
 * キーワード特許クリアランスタスク管理フック
 */
export const useKeywordClearance = (threadId: string | null) => {
  const [tasks, setTasks] = useState<KeywordClearanceTask[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchTasks = useCallback(async () => {
    if (!threadId) {
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const response = await fetch(
        `${SERVER_URL}/keyword-clearance/${threadId}/tasks`,{credentials: "include"}
      );

      if (!response.ok) {
        // エラーレスポンスのContent-Typeをチェック
        const contentType = response.headers.get("content-type");
        if (contentType && contentType.includes("application/json")) {
          const errorData = await response.json();
          throw new Error(
            errorData.error ||
              errorData.detail ||
              "キーワード特許クリアランスタスクの取得に失敗しました"
          );
        } else {
          // HTMLエラーページが返ってきた場合
          const errorText = await response.text();
          console.error("HTMLエラーレスポンス:", errorText.substring(0, 200));
          throw new Error(
            `キーワード特許クリアランスタスクの取得に失敗しました（ステータス: ${response.status}）`
          );
        }
      }

      // レスポンスのContent-Typeをチェック
      const contentType = response.headers.get("content-type");
      if (!contentType || !contentType.includes("application/json")) {
        const responseText = await response.text();
        console.error("JSON以外のレスポンス:", responseText.substring(0, 200));
        throw new Error("サーバーから無効なレスポンスが返されました");
      }

      const data = await response.json();
      setTasks(data.tasks || []);
    } catch (err) {
      console.error("キーワード特許クリアランスタスク取得エラー:", err);
      if (err instanceof SyntaxError && err.message.includes("JSON")) {
        setError(
          "サーバーから無効なレスポンスが返されました。エラーページが表示されている可能性があります。"
        );
      } else {
        setError(
          err instanceof Error ? err.message : "タスクの取得に失敗しました"
        );
      }
    } finally {
      setIsLoading(false);
    }
  }, [threadId]);

  useEffect(() => {
    if (threadId) {
      fetchTasks();
    }
  }, [threadId, fetchTasks]);

  return {
    tasks,
    fetchTasks,
    isLoading,
    error,
  };
};
