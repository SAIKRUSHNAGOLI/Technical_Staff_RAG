/**
 * Keyword Clearance Result Table Component
 * キーワード特許クリアランス対比表をテーブル形式で表示
 */

import React, { useState, useMemo } from "react";
import { Button } from "@/components/shared/ui-elements/button";
import { DownloadIcon, ExternalLinkIcon } from "@radix-ui/react-icons";
import { downloadCSV } from "@/utils/csvParser";
// import { generatePatentUrl } from "@/utils/googlePatentsUrl";
import { SummaryTableItem } from "@/types/entity/KeywordClearance";

interface KeywordClearanceResultTableProps {
  summaryTable: SummaryTableItem[]; // 対比表（サマリー表）データ
  totalPatents: number;
  matchCount: number; // ○ の件数
  uncertainCount: number; // △ の件数
  mismatchCount: number; // × の件数
  csvFileName?: string;
  threadId?: string; // スレッドID（戻るボタン用）
}

/**
 * 対比表行のデータ型
 */
interface KeywordClearanceTableRow {
  patentNumber: string; // 特許番号
  patentTitle: string; // 特許名
  overallJudgment: string; // 判定（○/△/×）
  importanceScore: number; // 重要度スコア
  judgmentReason: string; // 判定理由
  // googlePatentsUrl: string; // Google Patents URL
  comparisonId?: string; // 対比表ID（詳細ページへのリンク用）
}

/**
 * 判定からスコア（点数）に変換する関数
 * - ⚪︎: 100点
 * - △: importance_scoreに基づいて20, 40, 60, 80点にマッピング
 * - ×: 0点
 */
const convertJudgmentToScore = (
  judgment: string,
  importanceScore: number
): number => {
  if (judgment === "○") return 100;
  if (judgment === "×") return 0;
  if (judgment === "△") {
    // importance_scoreに基づいて20, 40, 60, 80点にマッピング
    if (importanceScore <= 25) return 20;
    if (importanceScore <= 50) return 40;
    if (importanceScore <= 75) return 60;
    return 80;
  }
  return 0;
};

/**
 * スコア表示コンポーネント
 */
const ScoreDisplay: React.FC<{
  judgment: string;
  importanceScore: number;
}> = ({ judgment, importanceScore }) => {
  const score = convertJudgmentToScore(judgment, importanceScore);
  const getScoreColor = (score: number): string => {
    if (score === 100) return "text-green-600 font-bold";
    if (score >= 60) return "text-yellow-600 font-semibold";
    if (score >= 20) return "text-yellow-500 font-semibold";
    return "text-red-600 font-semibold";
  };

  return <span className={`text-lg ${getScoreColor(score)}`}>{score}点</span>;
};

export const KeywordClearanceResultTable: React.FC<
  KeywordClearanceResultTableProps
> = ({
  summaryTable,
  totalPatents,
  matchCount,
  uncertainCount,
  mismatchCount,
  csvFileName = "keyword_clearance_result.csv",
  threadId,
}) => {
  const [currentPage, setCurrentPage] = useState(1);
  const [sortColumn, setSortColumn] = useState<
    keyof KeywordClearanceTableRow | null
  >("patentNumber");
  const [sortDirection, setSortDirection] = useState<"asc" | "desc">("asc");
  const [filterText, setFilterText] = useState("");
  const itemsPerPage = 10;

  // summaryTable をテーブル行に変換（comparisonId を追加）
  const tableData = useMemo((): KeywordClearanceTableRow[] => {
    try {
      if (!Array.isArray(summaryTable)) return [];

      return summaryTable.map((item) => ({
        patentNumber: item.patent_number || "",
        patentTitle: item.patent_title || "",
        overallJudgment: item.overall_judgment || "",
        importanceScore: item.importance_score || 0,
        judgmentReason: item.judgment_reason || "",
        // googlePatentsUrl:
        //   item.google_patents_url ||
        //   generatePatentUrl(item.patent_number || ""),
        comparisonId: item.comparison_id, // summaryTableからcomparisonIdを取得
      }));
    } catch (error) {
      console.error("データパースエラー:", error);
      return [];
    }
  }, [summaryTable]);

  // フィルタリング処理
  const filteredData = useMemo(() => {
    if (!filterText) return tableData;

    const lowerFilter = filterText.toLowerCase();
    return tableData.filter(
      (row) =>
        row.patentNumber.toLowerCase().includes(lowerFilter) ||
        row.judgmentReason.toLowerCase().includes(lowerFilter)
    );
  }, [tableData, filterText]);

  // ソート処理
  const sortedData = useMemo(() => {
    if (!sortColumn) return filteredData;

    return [...filteredData].sort((a, b) => {
      // 判定（スコア）でソートする場合、スコア値で比較
      if (sortColumn === "overallJudgment") {
        const aScore = convertJudgmentToScore(
          a.overallJudgment,
          a.importanceScore
        );
        const bScore = convertJudgmentToScore(
          b.overallJudgment,
          b.importanceScore
        );
        return sortDirection === "asc" ? aScore - bScore : bScore - aScore;
      }

      const aValue = a[sortColumn];
      const bValue = b[sortColumn];

      if (typeof aValue === "number" && typeof bValue === "number") {
        return sortDirection === "asc" ? aValue - bValue : bValue - aValue;
      }

      const aStr = String(aValue);
      const bStr = String(bValue);

      if (sortDirection === "asc") {
        return aStr.localeCompare(bStr);
      } else {
        return bStr.localeCompare(aStr);
      }
    });
  }, [filteredData, sortColumn, sortDirection]);

  // ページネーション
  const totalPages = Math.ceil(sortedData.length / itemsPerPage);
  const startIndex = (currentPage - 1) * itemsPerPage;
  const endIndex = startIndex + itemsPerPage;
  const currentData = sortedData.slice(startIndex, endIndex);

  // ソート切り替え
  const handleSort = (column: keyof KeywordClearanceTableRow) => {
    if (sortColumn === column) {
      setSortDirection(sortDirection === "asc" ? "desc" : "asc");
    } else {
      setSortColumn(column);
      setSortDirection("asc");
    }
  };

  // ソートアイコン
  const SortIcon = ({ column }: { column: keyof KeywordClearanceTableRow }) => {
    if (sortColumn !== column)
      return <span className="ml-1 text-gray-400">↕</span>;
    return <span className="ml-1">{sortDirection === "asc" ? "↑" : "↓"}</span>;
  };

  // CSV ダウンロード
  const handleDownload = () => {
    try {
      if (!summaryTable || summaryTable.length === 0) {
        alert("ダウンロードするデータがありません");
        return;
      }

      // summaryTable を CSV 形式に変換
      const headers = [
        "特許番号",
        "判定（スコア）",
        "判定理由",
        "詳細URL",
        // "Google Patents URL",
      ];
      const rows = summaryTable.map((item) => {
        const score = convertJudgmentToScore(
          item.overall_judgment || "",
          item.importance_score || 0
        );
        // 詳細ページのURLを生成
        const detailUrl = item.comparison_id
          ? `${window.location.origin}/keyword-clearance-detail/${
              item.comparison_id
            }${threadId ? `?threadId=${threadId}` : ""}`
          : "";
        return [
          item.patent_number || "",
          `${score}点`,
          item.judgment_reason || "",
          detailUrl,
          item.google_patents_url || "",
        ];
      });

      const csvContent = [headers, ...rows]
        .map((row) => row.map((cell) => `"${cell}"`).join(","))
        .join("\n");

      downloadCSV(csvContent, csvFileName);
    } catch (error) {
      console.error("CSV ダウンロードエラー:", error);
      alert("CSV のダウンロードに失敗しました");
    }
  };

  return (
    <div className="mt-4 bg-white rounded-lg shadow-md">
      {/* ヘッダー */}
      <div className="p-4 border-b border-gray-200">
        <div className="flex items-center justify-between mb-3">
          <div>
            <h3 className="text-lg font-semibold text-gray-800">
              🔑 キーワード特許クリアランス対比表
              {filterText && (
                <span className="text-blue-600 ml-2">
                  ({filteredData.length}件 / 全{tableData.length}件)
                </span>
              )}
              {!filterText && (
                <span className="ml-2">({tableData.length}件)</span>
              )}
            </h3>
            <div className="mt-2 text-sm text-gray-600 flex items-center gap-4">
              <div className="flex items-center gap-2">
                <span className="font-medium">📊 分析特許数:</span>
                <span className="font-semibold">{totalPatents}件</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="font-medium">○:</span>
                <span className="font-semibold text-green-600">
                  {matchCount}件
                </span>
              </div>
              <div className="flex items-center gap-2">
                <span className="font-medium">△:</span>
                <span className="font-semibold text-yellow-600">
                  {uncertainCount}件
                </span>
              </div>
              <div className="flex items-center gap-2">
                <span className="font-medium">×:</span>
                <span className="font-semibold text-red-600">
                  {mismatchCount}件
                </span>
              </div>
            </div>
          </div>
          <Button
            onClick={handleDownload}
            variant="outline"
            size="sm"
            className="flex items-center gap-2"
          >
            <DownloadIcon className="h-4 w-4" />
            CSV ダウンロード
          </Button>
        </div>

        {/* フィルタ入力 */}
        <div className="flex items-center gap-2">
          <input
            type="text"
            placeholder="特許番号、判定理由で絞り込み..."
            value={filterText}
            onChange={(e) => {
              setFilterText(e.target.value);
              setCurrentPage(1);
            }}
            className="flex-1 px-3 py-2 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          {filterText && (
            <Button
              onClick={() => {
                setFilterText("");
                setCurrentPage(1);
              }}
              variant="ghost"
              size="sm"
            >
              クリア
            </Button>
          )}
        </div>
      </div>

      {/* テーブル */}
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="bg-gray-50 border-b border-gray-200">
              <th
                className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort("patentNumber")}
              >
                特許番号
                <SortIcon column="patentNumber" />
              </th>
              <th
                className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort("overallJudgment")}
              >
                判定（スコア）
                <SortIcon column="overallJudgment" />
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
                判定理由
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
                詳細URL
              </th>
              {/* <th className="px-4 py-3 text-center text-xs font-medium text-gray-700 uppercase tracking-wider">
                Google Patents
              </th> */}
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {currentData.length === 0 ? (
              <tr>
                <td colSpan={5} className="px-4 py-8 text-center text-gray-500">
                  {filterText
                    ? "絞り込み条件に一致する結果がありません"
                    : "データがありません"}
                </td>
              </tr>
            ) : (
              currentData.map((row, index) => (
                <tr
                  key={`${row.patentNumber}-${index}`}
                  className="hover:bg-gray-50 transition-colors"
                >
                  <td className="px-4 py-3 text-sm text-gray-900 font-medium">
                    {row.patentNumber}
                  </td>
                  <td className="px-4 py-3 text-sm">
                    <ScoreDisplay
                      judgment={row.overallJudgment}
                      importanceScore={row.importanceScore}
                    />
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-600">
                    <div className="max-w-md">
                      <div className="line-clamp-3" title={row.judgmentReason}>
                        {row.judgmentReason || "-"}
                      </div>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-sm">
                    {row.comparisonId ? (
                      <a
                        href={`/keyword-clearance-detail/${row.comparisonId}${
                          threadId ? `?threadId=${threadId}` : ""
                        }`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 text-blue-600 hover:text-blue-700 text-sm font-medium"
                        title="詳細ページを新しいタブで開く"
                      >
                        <ExternalLinkIcon className="h-4 w-4" />
                        詳細
                      </a>
                    ) : (
                      <span className="text-gray-400 text-sm">-</span>
                    )}
                  </td>
                  {/* <td className="px-4 py-3 text-center">
                    {row.googlePatentsUrl ? (
                      <a
                        href={row.googlePatentsUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 text-blue-600 hover:text-blue-700 text-sm"
                        title="Google Patents で開く"
                      >
                        <ExternalLinkIcon className="h-4 w-4" />
                        開く
                      </a>
                    ) : ( 
                      <span className="text-gray-400 text-sm">-</span>
                    )}
                  </td> */}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* ページネーション */}
      {totalPages > 1 && (
        <div className="px-4 py-3 border-t border-gray-200 flex items-center justify-between">
          <div className="text-sm text-gray-700">
            {startIndex + 1} - {Math.min(endIndex, sortedData.length)} /{" "}
            {sortedData.length}件
            {filterText && (
              <span className="ml-2 text-blue-600">
                (全{tableData.length}件から絞り込み)
              </span>
            )}
          </div>
          <div className="flex items-center gap-2">
            <Button
              onClick={() => setCurrentPage(currentPage - 1)}
              disabled={currentPage === 1}
              variant="outline"
              size="sm"
            >
              前へ
            </Button>
            <div className="text-sm text-gray-700">
              {currentPage} / {totalPages}
            </div>
            <Button
              onClick={() => setCurrentPage(currentPage + 1)}
              disabled={currentPage === totalPages}
              variant="outline"
              size="sm"
            >
              次へ
            </Button>
          </div>
        </div>
      )}
    </div>
  );
};
