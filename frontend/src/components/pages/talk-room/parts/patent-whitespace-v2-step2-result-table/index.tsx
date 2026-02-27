/**
 * Patent Whitespace V2 Step2 Result Table Component
 * 詳細リストを比較表形式で表示（Step2: 詳細リスト生成結果）
 */

import React, { useState, useMemo } from "react";
import { Button } from "@/components/shared/ui-elements/button";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/shared/ui-elements/dialog";
import type {
  Step2DetailedComparisonTable,
  ProvisionalClaim,
  PatentDetailedComparison,
} from "@/types/entity/PatentWhitespaceV2Task";

interface PatentWhitespaceV2Step2ResultTableProps {
  detailedComparisonTable?: Step2DetailedComparisonTable | null;
  totalPatents: number;
  matchCount: number;
  uncertainCount: number;
  mismatchCount: number;
}

// 列幅の定数
const CLAIM_COLUMN_WIDTH = 150; // 仮請求項列の幅（px）
const ITEM_COLUMN_WIDTH = 100; // 要件列の幅（px）
const PATENT_COLUMN_WIDTH = 200; // 特許列の幅（px）

/**
 * テキスト省略表示ヘルパー関数
 */
const truncateText = (text: string, maxLength: number): string => {
  if (text.length <= maxLength) return text;
  return text.substring(0, maxLength) + "...";
};

/**
 * 判定バッジコンポーネント
 */
const JudgmentBadge: React.FC<{ judgment: "○" | "△" | "×" }> = ({
  judgment,
}) => {
  const getJudgmentColor = (judgment: string): string => {
    if (judgment === "○") return "bg-green-100 text-green-800 border-green-300";
    if (judgment === "△")
      return "bg-yellow-100 text-yellow-800 border-yellow-300";
    return "bg-red-100 text-red-800 border-red-300";
  };

  return (
    <span
      className={`inline-flex items-center px-2 py-1 rounded text-xs font-medium border ${getJudgmentColor(
        judgment
      )}`}
    >
      {judgment}
    </span>
  );
};

/**
 * スコアバッジコンポーネント
 */
const ScoreBadge: React.FC<{ score: number }> = ({ score }) => {
  const getScoreColor = (score: number): string => {
    if (score >= 80) return "bg-green-100 text-green-800 border-green-300";
    if (score >= 30) return "bg-yellow-100 text-yellow-800 border-yellow-300";
    return "bg-red-100 text-red-800 border-red-300";
  };

  return (
    <span
      className={`inline-flex items-center px-2 py-1 rounded text-xs font-medium border ${getScoreColor(
        score
      )}`}
    >
      {score}%
    </span>
  );
};

interface DetailModalData {
  claimNumber: string;
  claimContent: string;
  itemNumber: string;
  itemDescription: string;
  judgment: "○" | "△" | "×";
  score: number;
  referenceLocation: string;
  rationale: string;
  patentNumber: string;
  patentTitle: string;
}

export const PatentWhitespaceV2Step2ResultTable: React.FC<
  PatentWhitespaceV2Step2ResultTableProps
> = ({
  detailedComparisonTable,
  totalPatents,
  matchCount,
  uncertainCount,
  mismatchCount,
}) => {
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 20; // 一度に表示する特許数
  const [detailModalData, setDetailModalData] =
    useState<DetailModalData | null>(null);

  // 詳細比較表データをパース
  const tableData = useMemo((): {
    provisionalClaims: ProvisionalClaim[];
    patents: PatentDetailedComparison[];
  } => {
    if (!detailedComparisonTable) {
      return { provisionalClaims: [], patents: [] };
    }
    return {
      provisionalClaims: detailedComparisonTable.provisional_claims || [],
      patents: detailedComparisonTable.patents || [],
    };
  }, [detailedComparisonTable]);

  // ページネーション処理
  const paginatedPatents = useMemo(() => {
    const startIndex = (currentPage - 1) * itemsPerPage;
    const endIndex = startIndex + itemsPerPage;
    return tableData.patents.slice(startIndex, endIndex);
  }, [tableData.patents, currentPage]);

  const totalPages = Math.ceil(tableData.patents.length / itemsPerPage);

  return (
    <div className="w-full space-y-4">
      <style>{`
        .table-scroll-container::-webkit-scrollbar {
          height: 12px;
        }
        .table-scroll-container::-webkit-scrollbar-track {
          background: #f1f5f9;
          border-radius: 6px;
        }
        .table-scroll-container::-webkit-scrollbar-thumb {
          background: #94a3b8;
          border-radius: 6px;
        }
        .table-scroll-container::-webkit-scrollbar-thumb:hover {
          background: #64748b;
        }
      `}</style>
      {/* ヘッダー */}
      <div className="flex items-center justify-between mb-3">
        <div>
          <h3 className="text-lg font-semibold text-gray-800">
            📊 Step2 完了: 詳細リスト {totalPatents}件
          </h3>
          <div className="flex items-center gap-4 mt-2 text-sm text-gray-600">
            <span>○: {matchCount}件</span>
            <span>△: {uncertainCount}件</span>
            <span>×: {mismatchCount}件</span>
          </div>
          <p className="text-sm text-gray-600 mt-1">
            構成要件ごとの判定結果を表示しています
          </p>
        </div>
      </div>

      {/* 比較表 */}
      <div className="table-scroll-container overflow-x-scroll border border-gray-200 rounded-lg">
        <table
          className="w-full text-sm border-collapse"
          style={{ tableLayout: "fixed" }}
        >
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>
              <th
                className="px-4 py-3 text-left font-medium text-gray-700 border-r border-gray-200 sticky left-0 bg-gray-50 z-20 shadow-[2px_0_5px_rgba(0,0,0,0.1)]"
                style={{
                  width: `${CLAIM_COLUMN_WIDTH}px`,
                  minWidth: `${CLAIM_COLUMN_WIDTH}px`,
                  maxWidth: `${CLAIM_COLUMN_WIDTH}px`,
                }}
              >
                仮請求項
              </th>
              <th
                className="px-4 py-3 text-left font-medium text-gray-700 border-r border-gray-200 sticky bg-gray-50 z-20 shadow-[2px_0_5px_rgba(0,0,0,0.1)]"
                style={{
                  left: `${CLAIM_COLUMN_WIDTH}px`,
                  width: `${ITEM_COLUMN_WIDTH}px`,
                  minWidth: `${ITEM_COLUMN_WIDTH}px`,
                  maxWidth: `${ITEM_COLUMN_WIDTH}px`,
                }}
              >
                要件
              </th>
              {paginatedPatents.map((patent) => (
                <th
                  key={patent.patent_number}
                  className="px-3 py-3 text-left font-medium text-gray-700"
                  style={{
                    width: `${PATENT_COLUMN_WIDTH}px`,
                    minWidth: `${PATENT_COLUMN_WIDTH}px`,
                    maxWidth: `${PATENT_COLUMN_WIDTH}px`,
                  }}
                >
                  <div className="flex flex-col gap-1">
                    <span className="text-xs font-mono break-all">
                      {patent.patent_number}
                    </span>
                    <span className="text-xs text-gray-600 line-clamp-2 wrap-break-word">
                      {patent.patent_title}
                    </span>
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200 bg-white">
            {tableData.provisionalClaims.map((claim) => (
              <React.Fragment key={claim.claim_number}>
                {/* 構成要件行（仮請求項列は最初の行のみ rowSpan で統合） */}
                {claim.claim_items.map((item, itemIndex) => (
                  <tr key={`${claim.claim_number}-${item.item_number}`}>
                    {/* 仮請求項列（rowSpan で統合） */}
                    {itemIndex === 0 && (
                      <td
                        rowSpan={claim.claim_items.length}
                        className="px-4 py-2 text-gray-700 border-r border-gray-300 sticky left-0 bg-blue-50 z-10 shadow-[2px_0_5px_rgba(0,0,0,0.1)]"
                        style={{
                          width: `${CLAIM_COLUMN_WIDTH}px`,
                          minWidth: `${CLAIM_COLUMN_WIDTH}px`,
                          maxWidth: `${CLAIM_COLUMN_WIDTH}px`,
                        }}
                      >
                        <div className="flex flex-col gap-1">
                          <span className="font-semibold text-sm text-blue-900">
                            請求項{claim.claim_number}
                          </span>
                          <span className="text-xs text-gray-700">
                            {truncateText(claim.claim_content, 30)}
                          </span>
                        </div>
                      </td>
                    )}
                    {/* 要件列 */}
                    <td
                      className="px-4 py-2 text-gray-700 border-r border-gray-300 sticky bg-white z-10 shadow-[2px_0_5px_rgba(0,0,0,0.1)]"
                      style={{
                        left: `${CLAIM_COLUMN_WIDTH}px`,
                        width: `${ITEM_COLUMN_WIDTH}px`,
                        minWidth: `${ITEM_COLUMN_WIDTH}px`,
                        maxWidth: `${ITEM_COLUMN_WIDTH}px`,
                      }}
                    >
                      <div className="flex flex-col gap-1">
                        <span className="font-medium">
                          要件{item.item_number}
                        </span>
                        <span className="text-xs text-gray-600">
                          {truncateText(item.item_description, 20)}
                        </span>
                      </div>
                    </td>
                    {/* 特許列（判定結果） */}
                    {paginatedPatents.map((patent) => {
                      const result = patent.comparison_results.find(
                        (r) =>
                          r.claim_number === claim.claim_number &&
                          r.claim_item_number === item.item_number
                      );
                      const handleCellClick = () => {
                        if (result) {
                          setDetailModalData({
                            claimNumber: claim.claim_number,
                            claimContent: claim.claim_content,
                            itemNumber: item.item_number,
                            itemDescription: item.item_description,
                            judgment: result.judgment,
                            score: result.score,
                            referenceLocation: result.reference_location,
                            rationale: result.rationale,
                            patentNumber: patent.patent_number,
                            patentTitle: patent.patent_title,
                          });
                        }
                      };
                      return (
                        <td
                          key={`${patent.patent_number}-${claim.claim_number}-${item.item_number}`}
                          className={`px-3 py-2 text-center border-r border-gray-200 ${
                            result
                              ? "cursor-pointer hover:bg-gray-50 transition-colors"
                              : ""
                          }`}
                          style={{
                            width: `${PATENT_COLUMN_WIDTH}px`,
                            minWidth: `${PATENT_COLUMN_WIDTH}px`,
                            maxWidth: `${PATENT_COLUMN_WIDTH}px`,
                          }}
                          onClick={handleCellClick}
                        >
                          {result ? (
                            <div className="flex flex-col gap-1 items-center">
                              <div className="flex items-center gap-1">
                                <JudgmentBadge judgment={result.judgment} />
                                <ScoreBadge score={result.score} />
                              </div>
                              <span className="text-xs text-gray-600 line-clamp-2 wrap-break-word">
                                {truncateText(result.reference_location, 30)}
                              </span>
                            </div>
                          ) : (
                            <span className="text-gray-400">-</span>
                          )}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </React.Fragment>
            ))}
          </tbody>
        </table>
      </div>

      {/* ページネーション */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between">
          <Button
            variant="outline"
            onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
            disabled={currentPage === 1}
          >
            前へ
          </Button>
          <span className="text-sm text-gray-600">
            {currentPage} / {totalPages}
          </span>
          <Button
            variant="outline"
            onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
            disabled={currentPage === totalPages}
          >
            次へ
          </Button>
        </div>
      )}

      {/* 詳細モーダル */}
      <Dialog
        open={detailModalData !== null}
        onOpenChange={(open) => {
          if (!open) {
            setDetailModalData(null);
          }
        }}
      >
        <DialogContent className="sm:max-w-2xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>判定結果の詳細</DialogTitle>
            <DialogDescription>
              特許番号: {detailModalData?.patentNumber}
            </DialogDescription>
          </DialogHeader>
          {detailModalData && (
            <div className="space-y-4 py-4">
              {/* 仮請求項 */}
              <div>
                <h3 className="text-sm font-semibold text-gray-700 mb-2">
                  仮請求項
                </h3>
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                  <div className="text-sm font-medium text-blue-900 mb-1">
                    請求項{detailModalData.claimNumber}
                  </div>
                  <div className="text-sm text-gray-700 whitespace-pre-wrap">
                    {detailModalData.claimContent}
                  </div>
                </div>
              </div>

              {/* 要件 */}
              <div>
                <h3 className="text-sm font-semibold text-gray-700 mb-2">
                  要件
                </h3>
                <div className="bg-gray-50 border border-gray-200 rounded-lg p-3">
                  <div className="text-sm font-medium text-gray-900 mb-1">
                    要件{detailModalData.itemNumber}
                  </div>
                  <div className="text-sm text-gray-700 whitespace-pre-wrap">
                    {detailModalData.itemDescription}
                  </div>
                </div>
              </div>

              {/* 判定結果 */}
              <div>
                <h3 className="text-sm font-semibold text-gray-700 mb-2">
                  判定結果
                </h3>
                <div className="flex items-center gap-3">
                  <JudgmentBadge judgment={detailModalData.judgment} />
                  <ScoreBadge score={detailModalData.score} />
                </div>
              </div>

              {/* 記載箇所 */}
              <div>
                <h3 className="text-sm font-semibold text-gray-700 mb-2">
                  記載箇所
                </h3>
                <div className="bg-gray-50 border border-gray-200 rounded-lg p-3">
                  <div className="text-sm text-gray-700 whitespace-pre-wrap">
                    {detailModalData.referenceLocation}
                  </div>
                </div>
              </div>

              {/* 根拠・判定理由 */}
              <div>
                <h3 className="text-sm font-semibold text-gray-700 mb-2">
                  根拠・判定理由
                </h3>
                <div className="bg-gray-50 border border-gray-200 rounded-lg p-3">
                  <div className="text-sm text-gray-700 whitespace-pre-wrap">
                    {detailModalData.rationale}
                  </div>
                </div>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
};
