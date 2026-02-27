/**
 * Patent Search Result Table Component
 * 特許ワード検索結果をテーブル形式で表示
 */

import React, { useState } from "react";
import {
  PatentSearchResult,
  SearchParameters,
} from "@/types/entity/PatentWordSearchTask";
import { PatentRecordDetailModal } from "../patent-record-detail-modal";

interface PatentSearchResultTableProps {
  taskId: string;
  results: PatentSearchResult[];
  searchParameters: SearchParameters;
}

/**
 * フィルタ状態の型定義
 */
interface ColumnFilters {
  title: string;
  material_text: string;
  example_name: string;
  claim_text: string;
  usage_text: string;
}

export const PatentSearchResultTable: React.FC<
  PatentSearchResultTableProps
> = ({ taskId, results, searchParameters }) => {
  const [currentPage, setCurrentPage] = useState(1);
  const [sortColumn, setSortColumn] = useState<string | null>(null);
  const [sortDirection, setSortDirection] = useState<"asc" | "desc">("asc");
  const [selectedRecord, setSelectedRecord] = useState<PatentSearchResult | null>(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [filters, setFilters] = useState<ColumnFilters>({
    title: "",
    material_text: "",
    example_name: "",
    claim_text: "",
    usage_text: "",
  });
  const itemsPerPage = 20;

  // フィルタリング処理
  const filteredResults = React.useMemo(() => {
    return results.filter((result) => {
      // 各カラムのフィルタをチェック
      const titleMatch = filters.title
        ? (result.title || "").toLowerCase().includes(filters.title.toLowerCase())
        : true;
      const materialMatch = filters.material_text
        ? (result.material_text || "").toLowerCase().includes(filters.material_text.toLowerCase())
        : true;
      const exampleMatch = filters.example_name
        ? (result.example_name || "").toLowerCase().includes(filters.example_name.toLowerCase())
        : true;
      const claimMatch = filters.claim_text
        ? (result.claim_text || "").toLowerCase().includes(filters.claim_text.toLowerCase())
        : true;
      const usageMatch = filters.usage_text
        ? (result.usage_text || "").toLowerCase().includes(filters.usage_text.toLowerCase())
        : true;

      // すべてのフィルタに一致する場合のみ表示
      return titleMatch && materialMatch && exampleMatch && claimMatch && usageMatch;
    });
  }, [results, filters]);

  // ソート処理（フィルタリング後の結果に対して適用）
  const sortedResults = React.useMemo(() => {
    if (!sortColumn) return filteredResults;

    return [...filteredResults].sort((a, b) => {
      const aValue = a[sortColumn] || "";
      const bValue = b[sortColumn] || "";

      if (sortDirection === "asc") {
        return aValue > bValue ? 1 : -1;
      } else {
        return aValue < bValue ? 1 : -1;
      }
    });
  }, [filteredResults, sortColumn, sortDirection]);

  // ページネーション
  const totalPages = Math.ceil(sortedResults.length / itemsPerPage);
  const startIndex = (currentPage - 1) * itemsPerPage;
  const endIndex = startIndex + itemsPerPage;
  const currentResults = sortedResults.slice(startIndex, endIndex);

  // ソート切り替え
  const handleSort = (column: string) => {
    if (sortColumn === column) {
      setSortDirection(sortDirection === "asc" ? "desc" : "asc");
    } else {
      setSortColumn(column);
      setSortDirection("asc");
    }
  };

  // ソートアイコン
  const SortIcon = ({ column }: { column: string }) => {
    if (sortColumn !== column) return <span className="ml-1 text-gray-400">↕</span>;
    return (
      <span className="ml-1">
        {sortDirection === "asc" ? "↑" : "↓"}
      </span>
    );
  };

  // レコードをクリックして詳細を表示
  const handleRowClick = (result: PatentSearchResult) => {
    setSelectedRecord(result);
    setIsModalOpen(true);
  };

  // Modalを閉じる
  const handleCloseModal = () => {
    setIsModalOpen(false);
    setSelectedRecord(null);
  };

  // フィルタ入力を更新
  const handleFilterChange = (column: keyof ColumnFilters, value: string) => {
    setFilters((prev) => ({
      ...prev,
      [column]: value,
    }));
    setCurrentPage(1); // フィルタ変更時は1ページ目に戻る
  };

  // すべてのフィルタをクリア
  const handleClearFilters = () => {
    setFilters({
      title: "",
      material_text: "",
      example_name: "",
      claim_text: "",
      usage_text: "",
    });
    setCurrentPage(1);
  };

  // フィルタが適用されているか判定
  const hasActiveFilters = Object.values(filters).some((value) => value !== "");

  return (
    <div className="mt-4 bg-white rounded-lg shadow-md">
      {/* ヘッダー */}
      <div className="p-4 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-semibold text-gray-800">
              検索結果 {hasActiveFilters && (
                <span className="text-blue-600">
                  ({filteredResults.length}件 / 全{results.length}件)
                </span>
              )}
              {!hasActiveFilters && (
                <span>({results.length}件)</span>
              )}
            </h3>
            <div className="mt-2 text-sm text-gray-600">
              <span className="font-medium">キーワード:</span>{" "}
              {searchParameters.keywords?.join(", ") ||
                searchParameters.keywordColumnMappings?.map(m => m.keyword).join(", ") ||
                "-"}
              <span className="ml-4 font-medium">マッチモード:</span>{" "}
              {searchParameters.keywordMatchMode}
            </div>
          </div>
          {hasActiveFilters && (
            <button
              onClick={handleClearFilters}
              className="px-3 py-1.5 text-sm bg-gray-100 hover:bg-gray-200 border border-gray-300 rounded-md transition-colors"
            >
              フィルタをクリア
            </button>
          )}
        </div>
      </div>

      {/* テーブル */}
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            {/* カラムヘッダー行 */}
            <tr className="bg-gray-50 border-b border-gray-200">
              <th
                className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort("title")}
              >
                タイトル
                <SortIcon column="title" />
              </th>
              <th
                className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort("material_text")}
              >
                構成要素
                <SortIcon column="material_text" />
              </th>
              <th
                className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort("example_name")}
              >
                実施例
                <SortIcon column="example_name" />
              </th>
              <th
                className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort("claim_text")}
              >
                請求項
                <SortIcon column="claim_text" />
              </th>
              <th
                className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort("usage_text")}
              >
                使用用途
                <SortIcon column="usage_text" />
              </th>
            </tr>
            {/* フィルタ入力行 */}
            <tr className={hasActiveFilters ? "bg-blue-50" : "bg-gray-50"}>
              <th className="px-4 py-2">
                <input
                  type="text"
                  placeholder="フィルタ..."
                  value={filters.title}
                  onChange={(e) => handleFilterChange("title", e.target.value)}
                  className="w-full px-2 py-1 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </th>
              <th className="px-4 py-2">
                <input
                  type="text"
                  placeholder="フィルタ..."
                  value={filters.material_text}
                  onChange={(e) => handleFilterChange("material_text", e.target.value)}
                  className="w-full px-2 py-1 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </th>
              <th className="px-4 py-2">
                <input
                  type="text"
                  placeholder="フィルタ..."
                  value={filters.example_name}
                  onChange={(e) => handleFilterChange("example_name", e.target.value)}
                  className="w-full px-2 py-1 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </th>
              <th className="px-4 py-2">
                <input
                  type="text"
                  placeholder="フィルタ..."
                  value={filters.claim_text}
                  onChange={(e) => handleFilterChange("claim_text", e.target.value)}
                  className="w-full px-2 py-1 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </th>
              <th className="px-4 py-2">
                <input
                  type="text"
                  placeholder="フィルタ..."
                  value={filters.usage_text}
                  onChange={(e) => handleFilterChange("usage_text", e.target.value)}
                  className="w-full px-2 py-1 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {currentResults.length === 0 ? (
              <tr>
                <td colSpan={5} className="px-4 py-8 text-center text-gray-500">
                  検索結果がありません
                </td>
              </tr>
            ) : (
              currentResults.map((result, index) => (
                <tr
                  key={`${taskId}-${startIndex + index}`}
                  className="hover:bg-gray-50 transition-colors cursor-pointer"
                  onClick={() => handleRowClick(result)}
                  title="クリックして詳細を表示"
                >
                  <td className="px-4 py-3 text-sm text-gray-900">
                    <div className="max-w-xs">
                      <div className="line-clamp-2" title={result.title || ""}>
                        {result.title || "-"}
                      </div>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-900">
                    <div className="max-w-xs">
                      <div
                        className="line-clamp-2"
                        title={result.material_text || ""}
                      >
                        {result.material_text || "-"}
                      </div>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-900">
                    <div className="max-w-xs">
                      <div
                        className="line-clamp-2"
                        title={result.example_name || ""}
                      >
                        {result.example_name || "-"}
                      </div>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-900">
                    <div className="max-w-xs">
                      <div
                        className="line-clamp-2"
                        title={result.claim_text || ""}
                      >
                        {result.claim_text || "-"}
                      </div>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-900">
                    <div className="max-w-xs">
                      <div
                        className="line-clamp-2"
                        title={result.usage_text || ""}
                      >
                        {result.usage_text || "-"}
                      </div>
                    </div>
                  </td>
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
            {startIndex + 1} - {Math.min(endIndex, sortedResults.length)} / {sortedResults.length}件
            {hasActiveFilters && (
              <span className="ml-2 text-blue-600">(全{results.length}件から絞り込み)</span>
            )}
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setCurrentPage(currentPage - 1)}
              disabled={currentPage === 1}
              className="px-3 py-1 text-sm border border-gray-300 rounded-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              前へ
            </button>
            <div className="text-sm text-gray-700">
              {currentPage} / {totalPages}
            </div>
            <button
              onClick={() => setCurrentPage(currentPage + 1)}
              disabled={currentPage === totalPages}
              className="px-3 py-1 text-sm border border-gray-300 rounded-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              次へ
            </button>
          </div>
        </div>
      )}

      {/* レコード詳細Modal */}
      <PatentRecordDetailModal
        isOpen={isModalOpen}
        onClose={handleCloseModal}
        record={selectedRecord}
      />
    </div>
  );
};
