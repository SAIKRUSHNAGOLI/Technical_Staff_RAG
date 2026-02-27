import { useState, useCallback } from "react";
import { PatentWhitespaceApi } from "@/apis/patentWhitespaceApi";
import type { PatentWhitespaceTask } from "@/types/entity/PatentWhitespaceTask";
import { User } from "@/types/entity/User";

/**
 * 特許ホワイトスペース探索のカスタムフック
 */
export const usePatentWhitespace = (threadId: string, user: User) => {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [tasks, setTasks] = useState<PatentWhitespaceTask[]>([]);
  const [taskCache, setTaskCache] = useState<Map<string, PatentWhitespaceTask>>(
    new Map()
  );

  /**
   * 特許ホワイトスペースタスクを取得する（タスクID指定）
   * キャッシュ機能付き
   */
  const fetchTask = useCallback(
    async (taskId: string): Promise<PatentWhitespaceTask | null> => {
      // キャッシュにある場合は返す
      if (taskCache.has(taskId)) {
        return taskCache.get(taskId) || null;
      }

      setIsLoading(true);
      setError(null);

      try {
        const response = await PatentWhitespaceApi.getPatentWhitespaceTask(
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
            : "特許ホワイトスペースタスクの取得に失敗しました";
        setError(errorMessage);
        console.error("特許ホワイトスペースタスク取得エラー:", err);
        return null;
      } finally {
        setIsLoading(false);
      }
    },
    [taskCache, user.userId]
  );

  /**
   * 特許ホワイトスペースタスク一覧を取得する
   */
  const fetchTasks = useCallback(async () => {
    setIsLoading(true);
    setError(null);

    try {
      const response = await PatentWhitespaceApi.getPatentWhitespaceTasks(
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
          : "特許ホワイトスペースタスクの取得に失敗しました";
      setError(errorMessage);
      console.error("特許ホワイトスペースタスク取得エラー:", err);
    } finally {
      setIsLoading(false);
    }
  }, [threadId, user.userId]);

  /**
   * Phase 2（新規性評価）を実行する
   */
  const executePhase2 = useCallback(
    async (relatedTaskId: string, targetPatentNumbers: string[]) => {
      setIsLoading(true);
      setError(null);

      try {
        // Phase 1のタスクデータから provisionalClaims を取得
        const phase1Task = await fetchTask(relatedTaskId);
        if (
          !phase1Task ||
          !phase1Task.provisionalClaims ||
          phase1Task.provisionalClaims.length === 0
        ) {
          throw new Error("Phase 1のタスクデータが見つかりません");
        }

        await PatentWhitespaceApi.executePhase2(
          threadId,
          user.userId,
          relatedTaskId,
          targetPatentNumbers,
          phase1Task.provisionalClaims
        );

        // タスク一覧を再取得
        await fetchTasks();
      } catch (err) {
        const errorMessage =
          err instanceof Error
            ? err.message
            : "Phase 2の実行に失敗しました";
        setError(errorMessage);
        console.error("Phase 2実行エラー:", err);
      } finally {
        setIsLoading(false);
      }
    },
    [threadId, user.userId, fetchTasks, fetchTask]
  );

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
    executePhase2,
    clearCache,
  };
};
