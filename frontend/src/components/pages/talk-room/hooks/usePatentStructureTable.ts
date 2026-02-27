import { useState, useCallback } from "react";
import { PatentStructureTableApi } from "@/apis/patentStructureTableApi";
import type { PatentStructureTableTask } from "@/types/entity/PatentStructureTableTask";
import { User } from "@/types/entity/User";

/**
 * 特許構成表作成のカスタムフック
 */
export const usePatentStructureTable = (threadId: string, user: User) => {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [tasks, setTasks] = useState<PatentStructureTableTask[]>([]);
  const [taskCache, setTaskCache] = useState<Map<string, PatentStructureTableTask>>(
    new Map()
  );

  /**
   * 特許構成表タスクを取得する（タスクID指定）
   * キャッシュ機能付き
   */
  const fetchTask = useCallback(
    async (taskId: string): Promise<PatentStructureTableTask | null> => {
      // キャッシュにある場合は返す
      if (taskCache.has(taskId)) {
        return taskCache.get(taskId) || null;
      }

      setIsLoading(true);
      setError(null);

      try {
        const response = await PatentStructureTableApi.getPatentStructureTableTask(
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
            : "特許構成表タスクの取得に失敗しました";
        setError(errorMessage);
        console.error("特許構成表タスク取得エラー:", err);
        return null;
      } finally {
        setIsLoading(false);
      }
    },
    [taskCache, user.userId]
  );

  /**
   * 特許構成表タスク一覧を取得する
   */
  const fetchTasks = useCallback(async () => {
    setIsLoading(true);
    setError(null);

    try {
      const response = await PatentStructureTableApi.getPatentStructureTableTasks(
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
          : "特許構成表タスクの取得に失敗しました";
      setError(errorMessage);
      console.error("特許構成表タスク取得エラー:", err);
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
