/**
 * Patent Whitespace Phase 1 Result Table Component
 * 類似特許リストをテーブル形式で表示（Phase 1: 類似特許探索結果）
 */

import React, { useState, useMemo } from "react";
import { Button } from "@/components/shared/ui-elements/button";
import { ExternalLinkIcon, DownloadIcon } from "@radix-ui/react-icons";
import { generatePatentUrl } from "@/utils/googlePatentsUrl";
import type { SimilarPatent, SimilarPatentsResult } from "@/types/entity/PatentWhitespaceTask";
import {
  convertSimilarPatentsToCSV,
  downloadCSV,
} from "@/utils/csvParser";

interface PatentWhitespacePhase1ResultTableProps {
  similarPatents?: unknown; // JSON形式の類似特許リスト
  totalCount: number;
  onExecutePhase2?: () => void; // Phase 2（新規性評価）を実行するコールバック
  disabled?: boolean;
}

/**
 * 類似度スコアのバッジコンポーネント
 * 0.9以上=緑、0.7-0.89=黄、0.7未満=グレー
 */
const SimilarityScoreBadge: React.FC<{ score: number }> = ({ score }) => {
  const getScoreColor = (score: number): string => {
    if (score >= 0.9) return "bg-green-100 text-green-800 border-green-300"; // 高類似度
    if (score >= 0.7) return "bg-yellow-100 text-yellow-800 border-yellow-300"; // 中類似度
    return "bg-gray-100 text-gray-800 border-gray-300"; // 低類似度
  };

  const getScoreLabel = (score: number): string => {
    if (score >= 0.9) return "高類似";
    if (score >= 0.7) return "中類似";
    return "低類似";
  };

  return (
    <div className="flex items-center gap-2">
      <span
        className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${getScoreColor(
          score
        )}`}
      >
        {(score * 100).toFixed(1)}%
      </span>
      <span className="text-xs text-gray-600">{getScoreLabel(score)}</span>
    </div>
  );
};

export const PatentWhitespacePhase1ResultTable: React.FC<
  PatentWhitespacePhase1ResultTableProps
> = ({ similarPatents, totalCount, onExecutePhase2, disabled = false }) => {
  const [currentPage, setCurrentPage] = useState(1);
  const [filterText, setFilterText] = useState("");
  const itemsPerPage = 10;

  // JSON データをパースしてテーブル行に変換
  const tableData = useMemo((): SimilarPatent[] => {
    try {
      const results = similarPatents as SimilarPatentsResult | undefined;
      if (results && Array.isArray(results.patents)) {
        return results.patents;
      }
      return [];
    } catch (error) {
      console.error("データパースエラー:", error);
      return [];
    }
  }, [similarPatents]);

  // フィルタリング処理
  const filteredData = useMemo(() => {
    if (!filterText) return tableData;

    const lowerFilter = filterText.toLowerCase();
    return tableData.filter(
      (row) =>
        row.patent_number.toLowerCase().includes(lowerFilter) ||
        row.title.toLowerCase().includes(lowerFilter) ||
        (row.summary && row.summary.toLowerCase().includes(lowerFilter))
    );
  }, [tableData, filterText]);

  // ページネーション処理
  const paginatedData = useMemo(() => {
    const startIndex = (currentPage - 1) * itemsPerPage;
    const endIndex = startIndex + itemsPerPage;
    return filteredData.slice(startIndex, endIndex);
  }, [filteredData, currentPage]);

  const totalPages = Math.ceil(filteredData.length / itemsPerPage);

  /**
   * CSVダウンロードハンドラー
   */
  const handleDownloadCSV = () => {
    try {
      if (!similarPatents) {
        alert("ダウンロードするデータがありません");
        return;
      }

      // CSV文字列生成
      const csvContent = convertSimilarPatentsToCSV(similarPatents);

      // タイムスタンプ付きファイル名
      const timestamp = new Date()
        .toISOString()
        .replace(/[:.]/g, "-")
        .slice(0, 19);
      const filename = `patent_whitespace_phase1_result_${timestamp}.csv`;

      // ダウンロード実行
      downloadCSV(csvContent, filename);
    } catch (error) {
      console.error("CSV ダウンロードエラー:", error);
      alert("CSV のダウンロードに失敗しました");
    }
  };

  return (
    <div className="w-full space-y-4">
      {/* ヘッダーとCSVダウンロードボタン */}
      <div className="flex items-center justify-between mb-3">
        <div>
          <h3 className="text-lg font-semibold text-gray-800">
            📊 Phase 1 完了: 類似特許 {totalCount}件
          </h3>
        </div>
        <Button
          onClick={handleDownloadCSV}
          variant="outline"
          size="sm"
          className="flex items-center gap-2"
        >
          <DownloadIcon className="h-4 w-4" />
          CSV ダウンロード
        </Button>
      </div>

      {/* フィルター */}
      <div className="flex items-center gap-2">
        <input
          type="text"
          placeholder="🔍 特許番号・タイトル・要約で検索..."
          value={filterText}
          onChange={(e) => {
            setFilterText(e.target.value);
            setCurrentPage(1);
          }}
          className="flex-1 px-3 py-2 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      {/* テーブル */}
      <div className="overflow-x-auto border border-gray-200 rounded-lg">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>
              <th className="px-4 py-3 text-left font-medium text-gray-700">
                特許番号
              </th>
              <th className="px-4 py-3 text-left font-medium text-gray-700">
                特許名
              </th>
              <th className="px-4 py-3 text-left font-medium text-gray-700">
                類似度
              </th>
              <th className="px-4 py-3 text-left font-medium text-gray-700">
                要約
              </th>
              <th className="px-4 py-3 text-left font-medium text-gray-700">
                リンク
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200 bg-white">
            {paginatedData.length === 0 ? (
              <tr>
                <td
                  colSpan={5}
                  className="px-4 py-8 text-center text-gray-500"
                >
                  データがありません
                </td>
              </tr>
            ) : (
              paginatedData.map((row, index) => (
                <tr
                  key={index}
                  className="hover:bg-gray-50 transition-colors"
                >
                  <td className="px-4 py-3 font-mono text-xs">
                    {row.patent_number}
                  </td>
                  <td className="px-4 py-3 max-w-xs">
                    <div className="line-clamp-2 text-xs">{row.title}</div>
                  </td>
                  <td className="px-4 py-3">
                    <SimilarityScoreBadge score={row.similarity_score} />
                  </td>
                  <td className="px-4 py-3 max-w-md">
                    <div className="line-clamp-2 text-xs text-gray-600">
                      {row.summary || "要約なし"}
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <a
                      href={row.google_patents_url || generatePatentUrl(row.patent_number)}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 text-blue-600 hover:text-blue-800 text-xs"
                    >
                      <ExternalLinkIcon className="h-3 w-3" />
                      <span>開く</span>
                    </a>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* ページネーション */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between px-4 py-2 bg-gray-50 rounded-lg border border-gray-200">
          <div className="text-sm text-gray-600">
            {filteredData.length}件中 {(currentPage - 1) * itemsPerPage + 1}-
            {Math.min(currentPage * itemsPerPage, filteredData.length)}件を表示
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setCurrentPage((prev) => Math.max(1, prev - 1))}
              disabled={currentPage === 1}
            >
              前へ
            </Button>
            <span className="text-sm text-gray-600">
              {currentPage} / {totalPages}
            </span>
            <Button
              variant="outline"
              size="sm"
              onClick={() =>
                setCurrentPage((prev) => Math.min(totalPages, prev + 1))
              }
              disabled={currentPage === totalPages}
            >
              次へ
            </Button>
          </div>
        </div>
      )}

      {/* Phase 2実行ボタン */}
      {onExecutePhase2 && (
        <div className="flex flex-col gap-3 p-4 bg-green-50 rounded-lg border border-green-200">
          <div className="text-sm text-green-900">
            💡 類似特許の抽出が完了しました。新規性評価を実行しますか？
          </div>
          <div className="flex justify-end">
            <Button
              onClick={onExecutePhase2}
              disabled={disabled}
              className="flex items-center gap-2 h-auto py-2 px-6 bg-green-600 hover:bg-green-700 disabled:bg-gray-400 disabled:cursor-not-allowed"
            >
              {disabled && (
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
              )}
              <span className="text-md">✨&nbsp;新規性評価を実行{disabled && "中..."}</span>
            </Button>
          </div>
        </div>
      )}
    </div>
  );
};
