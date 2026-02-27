/**
 * Patent Whitespace Phase 2 Result Table Component
 * 新規性評価結果をテーブル形式で表示（Phase 2: 新規性評価結果）
 */

import React, { useState, useMemo } from "react";
import { Button } from "@/components/shared/ui-elements/button";
import { ExternalLinkIcon, DownloadIcon } from "@radix-ui/react-icons";
import { useNavigate } from "react-router";
import { generatePatentUrl } from "@/utils/googlePatentsUrl";
import type { NoveltyAnalysisResult } from "@/types/entity/PatentWhitespaceTask";
import {
  convertNoveltyAnalysisToCSV,
  downloadCSV,
} from "@/utils/csvParser";

interface PatentWhitespacePhase2ResultTableProps {
  noveltyAnalysis?: unknown; // JSON形式の新規性評価結果
  totalPatents: number;
  highNoveltyCount: number;
  lowNoveltyCount: number;
}

/**
 * テーブル行のデータ型
 */
interface NoveltyTableRow {
  patentNumber: string;
  patentTitle: string;
  noveltyScore: number;
  summary?: string;
  googlePatentsUrl: string;
  comparisonId?: string;
}

/**
 * 新規性スコアのバッジコンポーネント
 * 70以上=緑、30-69=黄、30未満=赤
 */
const NoveltyScoreBadge: React.FC<{ score: number }> = ({ score }) => {
  const getScoreColor = (score: number): string => {
    if (score >= 70) return "bg-green-100 text-green-800 border-green-300"; // 高新規性
    if (score >= 30) return "bg-yellow-100 text-yellow-800 border-yellow-300"; // 中新規性
    return "bg-red-100 text-red-800 border-red-300"; // 低新規性
  };

  const getScoreLabel = (score: number): string => {
    if (score >= 70) return "高新規性";
    if (score >= 30) return "中新規性";
    return "低新規性";
  };

  return (
    <div className="flex items-center gap-2">
      <span
        className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${getScoreColor(
          score
        )}`}
      >
        {score}
      </span>
      <span className="text-xs text-gray-600">{getScoreLabel(score)}</span>
    </div>
  );
};

export const PatentWhitespacePhase2ResultTable: React.FC<
  PatentWhitespacePhase2ResultTableProps
> = ({
  noveltyAnalysis,
  totalPatents,
  highNoveltyCount,
  lowNoveltyCount,
}) => {
  const navigate = useNavigate();
  const [currentPage, setCurrentPage] = useState(1);
  const [filterText, setFilterText] = useState("");
  const itemsPerPage = 10;

  // JSON データをパースしてテーブル行に変換
  const tableData = useMemo((): NoveltyTableRow[] => {
    try {
      const results = noveltyAnalysis as NoveltyAnalysisResult | undefined;
      if (results && Array.isArray(results.items)) {
        const rows: NoveltyTableRow[] = [];

        for (const item of results.items) {
          const comparisonTables = item.comparison_tables || [];

          for (const table of comparisonTables) {
            rows.push({
              patentNumber: table.patent_number,
              patentTitle: table.patent_title,
              noveltyScore: item.novelty_score,
              summary: item.summary,
              googlePatentsUrl: item.google_patents_url || generatePatentUrl(table.patent_number),
              comparisonId: table.comparison_id,
            });
          }
        }

        return rows;
      }
      return [];
    } catch (error) {
      console.error("データパースエラー:", error);
      return [];
    }
  }, [noveltyAnalysis]);

  // フィルタリング処理
  const filteredData = useMemo(() => {
    if (!filterText) return tableData;

    const lowerFilter = filterText.toLowerCase();
    return tableData.filter(
      (row) =>
        row.patentNumber.toLowerCase().includes(lowerFilter) ||
        row.patentTitle.toLowerCase().includes(lowerFilter) ||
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

  const handleViewDetail = (comparisonId: string) => {
    navigate(`/patent-whitespace/detail/${comparisonId}`);
  };

  /**
   * CSVダウンロードハンドラー
   */
  const handleDownloadCSV = () => {
    try {
      if (!noveltyAnalysis) {
        alert("ダウンロードするデータがありません");
        return;
      }

      // CSV文字列生成
      const csvContent = convertNoveltyAnalysisToCSV(noveltyAnalysis);

      // タイムスタンプ付きファイル名
      const timestamp = new Date()
        .toISOString()
        .replace(/[:.]/g, "-")
        .slice(0, 19);
      const filename = `patent_whitespace_phase2_result_${timestamp}.csv`;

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
            ✨ Phase 2 完了: 新規性評価 {totalPatents}件
          </h3>
          <div className="flex flex-wrap items-center gap-2 mt-2">
            <span className="px-3 py-1 bg-green-100 rounded-full text-xs font-semibold text-green-700 border border-green-300">
              高新規性: {highNoveltyCount}件
            </span>
            <span className="px-3 py-1 bg-red-100 rounded-full text-xs font-semibold text-red-700 border border-red-300">
              低新規性: {lowNoveltyCount}件
            </span>
          </div>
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
          className="flex-1 px-3 py-2 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-green-500"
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
                新規性スコア
              </th>
              <th className="px-4 py-3 text-left font-medium text-gray-700">
                要約
              </th>
              <th className="px-4 py-3 text-left font-medium text-gray-700">
                詳細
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
                  colSpan={6}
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
                    {row.patentNumber}
                  </td>
                  <td className="px-4 py-3 max-w-xs">
                    <div className="line-clamp-2 text-xs">{row.patentTitle}</div>
                  </td>
                  <td className="px-4 py-3">
                    <NoveltyScoreBadge score={row.noveltyScore} />
                  </td>
                  <td className="px-4 py-3 max-w-md">
                    <div className="line-clamp-2 text-xs text-gray-600">
                      {row.summary || "要約なし"}
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    {row.comparisonId && (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleViewDetail(row.comparisonId!)}
                        className="text-xs"
                      >
                        詳細
                      </Button>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <a
                      href={row.googlePatentsUrl}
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
    </div>
  );
};
