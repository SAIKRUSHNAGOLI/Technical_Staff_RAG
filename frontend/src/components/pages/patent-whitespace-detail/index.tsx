/**
 * Patent Whitespace Detail Page
 * 特許ホワイトスペース探索の詳細情報（請求項ごとの新規性評価）を表示
 */

import { useEffect, useState } from "react";
import { useParams, useNavigate, useSearchParams } from "react-router";
import { Button } from "@/components/shared/ui-elements/button";
import { Skeleton } from "@/components/shared/ui-elements/skeleton";
import {
  ArrowLeftIcon,
  ExternalLinkIcon,
} from "@radix-ui/react-icons";
import type {
  PatentWhitespaceTaskDetail,
  NoveltyClaimDetail,
  ClaimItemDetail,
} from "@/types/entity/PatentWhitespaceTask";
import { PatentWhitespaceApi } from "@/apis/patentWhitespaceApi";
import { useAuthGuard } from "@/hooks/useAuthGuard";

/**
 * 新規性スコアのバッジコンポーネント（全体評価用）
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
        className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-medium border ${getScoreColor(
          score
        )}`}
      >
        {score}
      </span>
      <span className="text-sm text-gray-600">{getScoreLabel(score)}</span>
    </div>
  );
};

/**
 * 新規性評価のバッジコンポーネント（ver2.0: "△"対応）
 * 注意: 新規性評価では○=類似性あり=新規性低い（赤）、✕=類似性なし=新規性高い（緑）
 */
const ProductMatchBadge: React.FC<{ match: string }> = ({ match }) => {
  switch (match) {
    case "○":
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800 border border-red-300">
          ○ 完全一致
        </span>
      );
    case "△":
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800 border border-yellow-300">
          △ 部分一致
        </span>
      );
    case "✕":
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800 border border-green-300">
          ✕ 類似性なし
        </span>
      );
    default:
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800 border border-gray-300">
          {match}
        </span>
      );
  }
};

/**
 * 一致度スコアのバッジコンポーネント（ver2.0で追加）
 * 注意: 新規性評価では低スコア=新規性高い（緑）、高スコア=新規性低い（赤）
 */
const MatchScoreBadge: React.FC<{ score: number }> = ({ score }) => {
  const getColor = (score: number): string => {
    if (score === 100) return "bg-red-100 text-red-800 border-red-300"; // 完全一致（新規性低い）
    if (score >= 50) return "bg-yellow-100 text-yellow-800 border-yellow-300"; // 部分一致
    return "bg-green-100 text-green-800 border-green-300"; // 類似性なし（新規性高い）
  };

  const getLabel = (score: number): string => {
    if (score === 100) return "○";
    if (score > 0) return "△";
    return "✕";
  };

  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border ${getColor(
        score
      )}`}
    >
      {getLabel(score)} {score}点
    </span>
  );
};

export const PatentWhitespaceDetailPage = () => {
  const { comparisonId } = useParams<{ comparisonId: string }>();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const threadId = searchParams.get("threadId");
  const { user, isChecking } = useAuthGuard();
  const [detail, setDetail] = useState<PatentWhitespaceTaskDetail | null>(
    null
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // 認証チェック中またはユーザー情報がない場合は処理をスキップ
    if (isChecking || !user) {
      return;
    }

    if (!comparisonId) {
      setError("比較IDが指定されていません");
      setLoading(false);
      return;
    }

    const fetchDetail = async () => {
      try {
        setLoading(true);
        const response =
          await PatentWhitespaceApi.getPatentWhitespaceDetailByComparisonId(
            comparisonId,
            user.userId
          );
        setDetail(response.detail);
        setError(null);
      } catch (err) {
        console.error("詳細情報取得エラー:", err);
        setError(
          err instanceof Error ? err.message : "詳細情報の取得に失敗しました"
        );
      } finally {
        setLoading(false);
      }
    };

    fetchDetail();
  }, [comparisonId, user, isChecking]);

  const handleBack = () => {
    if (threadId) {
      navigate(`/talk-room/${threadId}`);
    } else {
      navigate(-1);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 p-6">
        <div className="max-w-6xl mx-auto space-y-4">
          <Skeleton className="h-10 w-32" />
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-96 w-full" />
        </div>
      </div>
    );
  }

  if (error || !detail) {
    return (
      <div className="min-h-screen bg-gray-50 p-6">
        <div className="max-w-6xl mx-auto">
          <div className="bg-white rounded-lg shadow p-6">
            <h1 className="text-xl font-bold text-red-600 mb-4">エラー</h1>
            <p className="text-gray-700">{error || "詳細情報が見つかりません"}</p>
            <Button onClick={handleBack} className="mt-4" variant="outline">
              <ArrowLeftIcon className="mr-2" />
              戻る
            </Button>
          </div>
        </div>
      </div>
    );
  }

  const claimDetails: NoveltyClaimDetail[] =
    detail.comparisonTableData?.claim_details || [];

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-6xl mx-auto space-y-6">
        {/* ヘッダー */}
        <div className="flex items-center justify-between">
          <Button onClick={handleBack} variant="outline" size="sm">
            <ArrowLeftIcon className="mr-2 h-4 w-4" />
            戻る
          </Button>
        </div>

        {/* 特許情報カード */}
        <div className="bg-white rounded-lg shadow p-6 space-y-4">
          <div className="flex items-start justify-between">
            <div className="space-y-2">
              <h1 className="text-2xl font-bold text-gray-900">
                {detail.patentTitle || "特許名なし"}
              </h1>
              <div className="flex items-center gap-4">
                <span className="text-sm text-gray-600 font-mono">
                  特許番号: {detail.patentNumber}
                </span>
                <a
                  href={`https://patents.google.com/patent/${detail.patentNumber}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-blue-600 hover:text-blue-800 text-sm"
                >
                  <ExternalLinkIcon className="h-4 w-4" />
                  Google Patentsで開く
                </a>
              </div>
            </div>
            {detail.noveltyScore !== undefined && (
              <NoveltyScoreBadge score={detail.noveltyScore} />
            )}
          </div>

          {detail.comparisonTableData?.overall_assessment && (
            <div className="pt-4 border-t border-gray-200">
              <h2 className="text-sm font-semibold text-gray-700 mb-2">
                全体評価
              </h2>
              <p className="text-sm text-gray-600">
                {detail.comparisonTableData.overall_assessment}
              </p>
            </div>
          )}
        </div>

        {/* 請求項ごとの詳細テーブル */}
        <div className="bg-white rounded-lg shadow overflow-hidden">
          <div className="p-6 border-b border-gray-200">
            <h2 className="text-lg font-semibold text-gray-900">
              請求項ごとの新規性評価
            </h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider w-32">
                    請求項番号
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
                    請求項内容
                  </th>
                  <th className="px-4 py-3 text-center text-xs font-medium text-gray-700 uppercase tracking-wider w-32">
                    新規性評価
                  </th>
                  <th className="px-4 py-3 text-center text-xs font-medium text-gray-700 uppercase tracking-wider w-32">
                    一致度
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
                    根拠・理由
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {claimDetails.length === 0 ? (
                  <tr>
                    <td
                      colSpan={5}
                      className="px-6 py-8 text-center text-gray-500 text-sm"
                    >
                      請求項の詳細情報がありません
                    </td>
                  </tr>
                ) : (
                  claimDetails.map((claim, index) => (
                    <>
                      <tr key={index} className="hover:bg-gray-50">
                        <td className="px-4 py-3 text-sm text-gray-900 font-medium">
                          {claim.claim_item}
                        </td>
                        <td className="px-4 py-3 text-sm text-gray-700">
                          <div className="whitespace-pre-wrap">
                            {claim.claim_content}
                          </div>
                        </td>
                        <td className="px-4 py-3 text-center">
                          <ProductMatchBadge match={claim.product_match} />
                        </td>
                        <td className="px-4 py-3 text-center">
                          <MatchScoreBadge score={claim.match_score} />
                        </td>
                        <td className="px-4 py-3 text-sm text-gray-700">
                          <div className="whitespace-pre-wrap">
                            {claim.rationale}
                          </div>
                        </td>
                      </tr>
                      {/* 構成要件ごとの詳細評価 */}
                      {claim.claim_item_details && claim.claim_item_details.length > 0 && (
                        <tr key={`${index}-details`}>
                          <td colSpan={5} className="px-4 py-4 bg-gray-50">
                            <div className="ml-8">
                              <h4 className="text-sm font-semibold text-gray-900 mb-3">
                                🔍 構成要件ごとの詳細評価
                              </h4>
                              <div className="overflow-x-auto">
                                <table className="w-full border border-gray-300">
                                  <thead>
                                    <tr className="bg-white border-b border-gray-300">
                                      <th className="px-3 py-2 text-left text-xs font-medium text-gray-700 uppercase tracking-wider w-24">
                                        要件No.
                                      </th>
                                      <th className="px-3 py-2 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
                                        構成要件
                                      </th>
                                      <th className="px-3 py-2 text-center text-xs font-medium text-gray-700 uppercase tracking-wider w-32">
                                        一致度
                                      </th>
                                      <th className="px-3 py-2 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
                                        一致した特徴
                                      </th>
                                      <th className="px-3 py-2 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
                                        判定根拠
                                      </th>
                                    </tr>
                                  </thead>
                                  <tbody className="bg-white divide-y divide-gray-200">
                                    {claim.claim_item_details.map((item: ClaimItemDetail, itemIndex: number) => (
                                      <tr
                                        key={`${index}-item-${itemIndex}`}
                                        className="hover:bg-gray-50 transition-colors"
                                      >
                                        <td className="px-3 py-2 text-sm text-gray-900 font-medium">
                                          {item.item_number}
                                        </td>
                                        <td className="px-3 py-2 text-sm text-gray-700">
                                          <div className="whitespace-pre-wrap">
                                            {item.item_description}
                                          </div>
                                        </td>
                                        <td className="px-3 py-2 text-center">
                                          <MatchScoreBadge score={item.match_score} />
                                        </td>
                                        <td className="px-3 py-2 text-sm text-gray-700">
                                          <div className="whitespace-pre-wrap">
                                            {item.matched_features}
                                          </div>
                                        </td>
                                        <td className="px-3 py-2 text-sm text-gray-700">
                                          <div className="whitespace-pre-wrap">
                                            {item.rationale}
                                          </div>
                                        </td>
                                      </tr>
                                    ))}
                                  </tbody>
                                </table>
                              </div>
                            </div>
                          </td>
                        </tr>
                      )}
                    </>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};
