import { useState, useCallback } from "react";
import { PatentClearanceApi } from "@/apis/patentClearanceApi";
import type { PatentClearanceTask } from "@/types/entity/PatentClearanceTask";
import { User } from "@/types/entity/User";

/**
 * 特許クリアランスのカスタムフック
 */
export const usePatentClearance = (threadId: string, user: User) => {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [tasks, setTasks] = useState<PatentClearanceTask[]>([]);
  const [taskCache, setTaskCache] = useState<Map<string, PatentClearanceTask>>(
    new Map()
  );

  /**
   * 特許クリアランスタスクを取得する（タスクID指定）
   * キャッシュ機能付き
   */
  const fetchTask = useCallback(
    async (taskId: string): Promise<PatentClearanceTask | null> => {
      // キャッシュにある場合は返す
      if (taskCache.has(taskId)) {
        return taskCache.get(taskId) || null;
      }

      setIsLoading(true);
      setError(null);

      try {
        const response = await PatentClearanceApi.getPatentClearanceTask(
          taskId,
          user.userId
        );

        // キャッシュに保存
        setTaskCache((prev) => {
          const newCache = new Map(prev);
          newCache.set(taskId, response.task);
          return newCache;
        });

        return response.task;
      } catch (err) {
        const errorMessage =
          err instanceof Error
            ? err.message
            : "特許クリアランスタスクの取得に失敗しました";
        setError(errorMessage);
        console.error("特許クリアランスタスク取得エラー:", err);
        return null;
      } finally {
        setIsLoading(false);
      }
    },
    [taskCache, user.userId]
  );

  /**
   * 特許クリアランスタスク一覧を取得する
   */
  const fetchTasks = useCallback(async () => {
    setIsLoading(true);
    setError(null);

    try {
      const response = await PatentClearanceApi.getPatentClearanceTasks(
        threadId,
        user.userId
      );
      setTasks(response.tasks);

      // キャッシュに保存
      setTaskCache((prev) => {
        const newCache = new Map(prev);
        response.tasks.forEach((task) => {
          newCache.set(task.taskId, task);
        });
        return newCache;
      });
    } catch (err) {
      const errorMessage =
        err instanceof Error
          ? err.message
          : "特許クリアランスタスクの取得に失敗しました";
      setError(errorMessage);
      console.error("特許クリアランスタスク取得エラー:", err);
    } finally {
      setIsLoading(false);
    }
  }, [threadId, user.userId]);

  /**
   * キャッシュをクリアする
   */
  const clearCache = useCallback(() => {
    setTaskCache(new Map());
  }, []);

  return {
    isLoading,
    error,
    tasks,
    fetchTask,
    fetchTasks,
    clearCache,
  };
};
