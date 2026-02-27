import { useState, useCallback } from "react";
import { PatentWhitespaceV2Api } from "@/apis/patentWhitespaceV2Api";
import type {
  PatentWhitespaceV2Task,
  Step1ComparisonTable,
} from "@/types/entity/PatentWhitespaceV2Task";
import { User } from "@/types/entity/User";

/**
 * 特許ホワイトスペース探索 Ver.2 のカスタムフック
 */
export const usePatentWhitespaceV2 = (threadId: string, user: User) => {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [tasks, setTasks] = useState<PatentWhitespaceV2Task[]>([]);
  const [taskCache, setTaskCache] = useState<
    Map<string, PatentWhitespaceV2Task>
  >(new Map());

  /**
   * 特許ホワイトスペース Ver.2 タスクを取得する（タスクID指定）
   * キャッシュ機能付き
   */
  const fetchTask = useCallback(
    async (taskId: string): Promise<PatentWhitespaceV2Task | null> => {
      // キャッシュにある場合は返す
      if (taskCache.has(taskId)) {
        return taskCache.get(taskId) || null;
      }

      setIsLoading(true);
      setError(null);

      try {
        const response = await PatentWhitespaceV2Api.getPatentWhitespaceV2Task(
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
            : "特許ホワイトスペース Ver.2 タスクの取得に失敗しました";
        setError(errorMessage);
        console.error("特許ホワイトスペース Ver.2 タスク取得エラー:", err);
        return null;
      } finally {
        setIsLoading(false);
      }
    },
    [taskCache, user.userId]
  );

  /**
   * 特許ホワイトスペース Ver.2 タスク一覧を取得する
   */
  const fetchTasks = useCallback(async () => {
    setIsLoading(true);
    setError(null);

    try {
      const response = await PatentWhitespaceV2Api.getPatentWhitespaceV2Tasks(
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
          : "特許ホワイトスペース Ver.2 タスクの取得に失敗しました";
      setError(errorMessage);
      console.error("特許ホワイトスペース Ver.2 タスク取得エラー:", err);
    } finally {
      setIsLoading(false);
    }
  }, [threadId, user.userId]);

  /**
   * Step2（詳細リスト生成）を実行する
   */
  const executeStep2 = useCallback(
    async (
      relatedTaskId: string,
      targetPatentNumbers: string[],
      step1ComparisonTable: Step1ComparisonTable
    ) => {
      setIsLoading(true);
      setError(null);

      try {
        // Step1のタスクを取得して仮請求項を取得
        const step1Task = await fetchTask(relatedTaskId);
        if (!step1Task || !step1Task.provisionalClaims) {
          throw new Error("Step1のタスクが見つかりません");
        }

        await PatentWhitespaceV2Api.executeStep2(
          threadId,
          user.userId,
          relatedTaskId,
          targetPatentNumbers,
          step1Task.provisionalClaims,
          step1ComparisonTable
        );
      } catch (err) {
        const errorMessage =
          err instanceof Error ? err.message : "Step2の実行に失敗しました";
        setError(errorMessage);
        console.error("Step2実行エラー:", err);
        throw err;
      } finally {
        setIsLoading(false);
      }
    },
    [threadId, user.userId, fetchTask]
  );

  return {
    isLoading,
    error,
    tasks,
    fetchTask,
    fetchTasks,
    executeStep2,
  };
};
