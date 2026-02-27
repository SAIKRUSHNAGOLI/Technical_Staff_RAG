import { useState, useCallback } from "react";
import { PatentSearchApi } from "@/apis/patentSearchApi";
import type { PatentSearchTask } from "@/types/entity/PatentSearchTask";
import { PatentSearchType } from "@/types/enum/PatentSearchType";
import { User } from "@/types/entity/User";

/**
 * 特許検索式作成のカスタムフック
 */
export const usePatentSearch = (threadId: string, user: User) => {
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [tasks, setTasks] = useState<PatentSearchTask[]>([]);

  /**
   * 特許検索式を生成する
   */
  const generate = async (
    inventionDescription: string,
    searchType: PatentSearchType
  ): Promise<PatentSearchTask | null> => {
    setIsGenerating(true);
    setError(null);

    try {
      const response = await PatentSearchApi.generateSearchQuery(
        threadId,
        user.userId,
        {
          inventionDescription,
          searchType,
        }
      );

      // タスク一覧を更新
      await fetchTasks();

      return response.task;
    } catch (err) {
      const errorMessage =
        err instanceof Error ? err.message : "特許検索式の生成に失敗しました";
      setError(errorMessage);
      console.error("特許検索式生成エラー:", err);
      return null;
    } finally {
      setIsGenerating(false);
    }
  };

  /**
   * 特許検索タスク一覧を取得する
   */
  const fetchTasks = useCallback(async () => {
    try {
      const response = await PatentSearchApi.getPatentSearchTasks(
        threadId,
        user.userId
      );
      setTasks(response.tasks);
    } catch (err) {
      console.error("特許検索タスク取得エラー:", err);
    }
  }, [threadId, user.userId]);

  /**
   * 検索タイプに応じたURLを取得する
   */
  const getSearchUrl = (
    searchType: PatentSearchType,
    query?: string
  ): string => {
    const baseUrls = {
      [PatentSearchType.J_PLATPAT]: "https://www.j-platpat.inpit.go.jp/p0100", // J-PlatPat の詳細検索ページのURL
      [PatentSearchType.GOOGLE_PATENTS]: "https://patents.google.com/",
      [PatentSearchType.PATENTSQUARE]: "https://www.patentsquare.com/",
    };

    const baseUrl = baseUrls[searchType];

    // クエリがある場合は検索URLに追加
    if (query && searchType === PatentSearchType.GOOGLE_PATENTS) {
      return `${baseUrl}?q=${encodeURIComponent(query)}`;
    }

    return baseUrl;
  };

  return {
    isGenerating,
    error,
    tasks,
    generate,
    fetchTasks,
    getSearchUrl,
  };
};
