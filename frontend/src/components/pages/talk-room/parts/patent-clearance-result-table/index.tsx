/**
 * Patent Clearance Result Table Component
 * 特許クリアランス対比表をテーブル形式で表示
 */

import React, { useState, useMemo } from "react";
import { Button } from "@/components/shared/ui-elements/button";
import { DownloadIcon, ExternalLinkIcon } from "@radix-ui/react-icons";
import {
  parseBase64CSV,
  downloadCSVFromBase64,
  convertAnalysisResultsToCSV,
  downloadCSV,
} from "@/utils/csvParser";
import { generatePatentUrl } from "@/utils/googlePatentsUrl";
import type { ClaimDetail } from "@/types/entity/PatentClearanceTask";

interface PatentClearanceResultTableProps {
  csvContent?: string; // Base64エンコードされたCSV（後方互換性のため）
  analysisResults?: unknown; // JSON形式の分析結果 ({"items": [...]})
  totalPatents: number;
  highRiskCount: number;
  csvFileName?: string;
  taskId?: string; // タスクID（詳細ページへのリンク用、現時点では未使用）
  threadId?: string; // スレッドID（戻るボタン用）
}

/**
 * 対比表行のデータ型
 */
interface ClearanceTableRow {
  patentNumber: string; // 特許番号
  patentTitle: string; // 特許名
  claimItem?: string; // 請求項番号（例: "請求項1"）
  infringementScore: number; // 評価
  summary: string; // 総合判定理由
  googlePatentsUrl: string; // Google Patents URL
  comparisonId?: string; // 対比表ID（詳細ページへのリンク用）
  claimMatchScore?: number; // 請求項ごとの一致度スコア
  claimRationale?: string; // 請求項ごとの判定理由
}

/**
 * 評価のバッジコンポーネント
 */
const InfringementScoreBadge: React.FC<{ score: number }> = ({ score }) => {
  // スコアを0-100点の範囲に正規化
  const normalizedScore = Math.max(0, Math.min(100, score));

  // スコアを20刻みに丸める（0, 20, 40, 60, 80, 100）
  // ×判定は0点のみ、1~19点は20点に丸める
  // ⚪︎判定は100点のみ、81~99点は80点に丸める
  const roundToNearest20 = (score: number): number => {
    if (score === 0) return 0; // ×判定は0点のみ
    if (score === 100) return 100; // ⚪︎判定は100点のみ
    if (score >= 1 && score <= 19) return 20; // 1~19点は20点に丸める
    if (score >= 81 && score <= 99) return 80; // 81~99点は80点に丸める
    // その他は20刻みに丸める
    return Math.round(score / 20) * 20;
  };

  const roundedScore = roundToNearest20(normalizedScore);

  // 判定記号と色を取得（詳細ページのScoreBadgeと同じスタイル）
  const getBadgeStyle = (
    score: number
  ): {
    symbol: string;
    className: string;
  } => {
    if (score === 100) {
      return {
        symbol: "⚪︎",
        className: "bg-red-100 text-red-800 border-red-300", // 完全一致（高リスク）
      };
    }
    if (score === 0) {
      return {
        symbol: "×",
        className: "bg-green-100 text-green-800 border-green-300", // 類似性なし（低リスク）
      };
    }
    // 20, 40, 60, 80点は△
    return {
      symbol: "△",
      className: "bg-yellow-100 text-yellow-800 border-yellow-300", // 部分一致
    };
  };

  const badgeStyle = getBadgeStyle(roundedScore);

  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border ${badgeStyle.className}`}
    >
      {badgeStyle.symbol} {roundedScore}点
    </span>
  );
};

export const PatentClearanceResultTable: React.FC<
  PatentClearanceResultTableProps
> = ({
  csvContent,
  analysisResults,
  totalPatents,
  highRiskCount,
  csvFileName = "patent_clearance_result.csv",
  threadId,
}) => {
  const [currentPage, setCurrentPage] = useState(1);
  const [sortColumn, setSortColumn] = useState<keyof ClearanceTableRow | null>(
    "infringementScore"
  );
  const [sortDirection, setSortDirection] = useState<"asc" | "desc">("desc");
  const [filterText, setFilterText] = useState("");
  const itemsPerPage = 10;

  // JSON or CSV データをパースしてテーブル行に変換
  const tableData = useMemo((): ClearanceTableRow[] => {
    try {
      // 優先順位: analysisResults > csvContent
      const results = analysisResults as { items?: unknown[] } | undefined;
      if (results && Array.isArray(results.items)) {
        // JSON データから変換
        const rows: ClearanceTableRow[] = [];

        for (const item of results.items) {
          const itemData = item as Record<string, unknown>;
          const comparisonTables = (itemData.comparison_tables || []) as Record<
            string,
            unknown
          >[];

          for (const table of comparisonTables) {
            const claimDetails = (table.claim_details || []) as ClaimDetail[];

            if (claimDetails.length === 0) {
              // 請求項がない場合は従来通り1行作成
              rows.push({
                patentNumber: String(table.patent_number || ""),
                patentTitle: String(table.patent_title || ""),
                infringementScore: Number(itemData.infringement_score || 0),
                summary: String(itemData.summary || ""),
                googlePatentsUrl: generatePatentUrl(
                  String(table.patent_number || "")
                ),
                comparisonId: String(table.comparison_id || ""),
              });
            } else {
              // 請求項ごとに1行作成
              for (const claim of claimDetails) {
                rows.push({
                  patentNumber: String(table.patent_number || ""),
                  patentTitle: String(table.patent_title || ""),
                  claimItem: claim.claim_item,
                  infringementScore: claim.match_score, // 請求項ごとのスコア
                  summary: claim.rationale, // 請求項ごとの判定理由
                  googlePatentsUrl: generatePatentUrl(
                    String(table.patent_number || "")
                  ),
                  comparisonId: String(table.comparison_id || ""),
                  claimMatchScore: claim.match_score,
                  claimRationale: claim.rationale,
                });
              }
            }
          }
        }

        return rows;
      } else if (csvContent) {
        // 後方互換性: CSV データから変換
        const parsedData = parseBase64CSV(csvContent);

        // ヘッダー行をスキップして変換
        return parsedData.slice(1).map((row) => ({
          patentNumber: row[0] || "",
          patentTitle: row[1] || "",
          infringementScore: parseInt(row[2]) || 0,
          summary: row[3] || "",
          googlePatentsUrl: generatePatentUrl(row[0] || ""),
        }));
      }

      return [];
    } catch (error) {
      console.error("データパースエラー:", error);
      return [];
    }
  }, [analysisResults, csvContent]);

  // フィルタリング処理
  const filteredData = useMemo(() => {
    if (!filterText) return tableData;

    const lowerFilter = filterText.toLowerCase();
    return tableData.filter(
      (row) =>
        row.patentNumber.toLowerCase().includes(lowerFilter) ||
        (row.claimItem && row.claimItem.toLowerCase().includes(lowerFilter)) ||
        row.summary.toLowerCase().includes(lowerFilter)
    );
  }, [tableData, filterText]);

  // ソート処理
  const sortedData = useMemo(() => {
    if (!sortColumn) return filteredData;

    return [...filteredData].sort((a, b) => {
      const aValue = a[sortColumn];
      const bValue = b[sortColumn];

      // undefined/null の処理
      if (aValue === undefined || aValue === null) {
        return sortDirection === "asc" ? -1 : 1;
      }
      if (bValue === undefined || bValue === null) {
        return sortDirection === "asc" ? 1 : -1;
      }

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
  const handleSort = (column: keyof ClearanceTableRow) => {
    if (sortColumn === column) {
      setSortDirection(sortDirection === "asc" ? "desc" : "asc");
    } else {
      setSortColumn(column);
      setSortDirection(column === "infringementScore" ? "desc" : "asc");
    }
  };

  // ソートアイコン
  const SortIcon = ({ column }: { column: keyof ClearanceTableRow }) => {
    if (sortColumn !== column)
      return <span className="ml-1 text-gray-400">↕</span>;
    return <span className="ml-1">{sortDirection === "asc" ? "↑" : "↓"}</span>;
  };

  // CSV ダウンロード
  const handleDownload = () => {
    try {
      // 優先順位: analysisResults > csvContent
      const results = analysisResults as { items?: unknown[] } | undefined;
      if (results && Array.isArray(results.items)) {
        // JSON データから CSV を生成してダウンロード
        const csvContent = convertAnalysisResultsToCSV(analysisResults);
        downloadCSV(csvContent, csvFileName);
      } else if (csvContent) {
        // 後方互換性: Base64 エンコードされた CSV をダウンロード
        downloadCSVFromBase64(csvContent, csvFileName);
      } else {
        alert("ダウンロードするデータがありません");
      }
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
              ⚖️ 特許クリアランス対比表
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
                <span className="font-medium">📊 総特許数:</span>
                <span className="font-semibold">{totalPatents}件</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="font-medium">⚠️ 高一致性特許:</span>
                <span className="font-semibold text-red-600">
                  {highRiskCount}件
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
            placeholder="特許番号、請求項、総合判定理由で絞り込み..."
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
                onClick={() => handleSort("claimItem")}
              >
                請求項
                <SortIcon column="claimItem" />
              </th>
              <th
                className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort("infringementScore")}
              >
                評価
                <SortIcon column="infringementScore" />
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
                総合判定理由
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
                <td colSpan={6} className="px-4 py-8 text-center text-gray-500">
                  {filterText
                    ? "絞り込み条件に一致する結果がありません"
                    : "データがありません"}
                </td>
              </tr>
            ) : (
              currentData.map((row, index) => {
                // 同じ特許番号の連続行かどうかを判定
                const prevRow = index > 0 ? currentData[index - 1] : null;
                const shouldShowPatentNumber =
                  !prevRow || prevRow.patentNumber !== row.patentNumber;

                return (
                  <tr
                    key={`${row.patentNumber}-${row.claimItem || ""}-${index}`}
                    className="hover:bg-gray-50 transition-colors"
                  >
                    <td className="px-4 py-3 text-sm text-gray-900 font-medium">
                      {shouldShowPatentNumber ? row.patentNumber : ""}
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-700">
                      {row.claimItem || "-"}
                    </td>
                    <td className="px-4 py-3 text-sm">
                      <InfringementScoreBadge score={row.infringementScore} />
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-600">
                      <div className="max-w-md">
                        <div className="line-clamp-3" title={row.summary}>
                          {row.summary || "-"}
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-sm">
                      {row.comparisonId ? (
                        <a
                          href={`/patent-clearance-detail/${row.comparisonId}${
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
                );
              })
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
