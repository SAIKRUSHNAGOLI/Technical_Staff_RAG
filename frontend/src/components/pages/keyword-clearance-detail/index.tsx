/**
 * Keyword Clearance Detail Page
 * キーワード特許クリアランスの詳細情報（請求項ごとの対比表）を表示
 */

import { useEffect, useState } from "react";
import { useParams, useNavigate, useSearchParams } from "react-router";
import { Button } from "@/components/shared/ui-elements/button";
import { Skeleton } from "@/components/shared/ui-elements/skeleton";
import { Badge } from "@/components/shared/ui-elements/badge";
import { ArrowLeftIcon, DownloadIcon } from "@radix-ui/react-icons";
import type { KeywordClearanceTaskDetail } from "@/types/entity/KeywordClearanceTask";
import type {
  ClaimEvaluationItem,
  ClaimItemEvaluation,
} from "@/types/entity/KeywordClearance";
import { KeywordClearanceApi } from "@/apis/keywordClearanceApi";
import { useAuthGuard } from "@/hooks/useAuthGuard";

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
 * 判定のバッジコンポーネント（スコア表示付き）
 */
const JudgmentBadge: React.FC<{
  judgment: string;
  importanceScore: number;
}> = ({ judgment, importanceScore }) => {
  const getJudgmentColor = (judgment: string): string => {
    if (judgment === "○") return "bg-green-100 text-green-800 border-green-300";
    if (judgment === "△")
      return "bg-yellow-100 text-yellow-800 border-yellow-300";
    return "bg-red-100 text-red-800 border-red-300"; // ×
  };

  const getJudgmentLabel = (judgment: string): string => {
    if (judgment === "○") return "一致可能性あり";
    if (judgment === "△") return "不確実";
    return "不一致";
  };

  const score = convertJudgmentToScore(judgment, importanceScore);
  const getScoreColor = (score: number): string => {
    if (score === 100) return "text-green-600 font-bold";
    if (score >= 60) return "text-yellow-600 font-semibold";
    if (score >= 20) return "text-yellow-500 font-semibold";
    return "text-red-600 font-semibold";
  };

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <span
          className={`inline-flex items-center px-3 py-1 rounded-full text-lg font-medium border ${getJudgmentColor(
            judgment
          )}`}
        >
          {judgment}
        </span>
        <span className="text-sm text-gray-600">
          {getJudgmentLabel(judgment)}
        </span>
      </div>
      <div className="flex items-center gap-2">
        <span className={`text-xl ${getScoreColor(score)}`}>{score}点</span>
      </div>
    </div>
  );
};

/**
 * 評価のバッジコンポーネント
 */
const EvaluationBadge: React.FC<{ evaluation: string }> = ({ evaluation }) => {
  const getColor = (evaluation: string): string => {
    if (evaluation === "○")
      return "bg-green-100 text-green-800 border-green-300";
    if (evaluation === "△")
      return "bg-yellow-100 text-yellow-800 border-yellow-300";
    return "bg-red-100 text-red-800 border-red-300"; // ×
  };

  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border ${getColor(
        evaluation
      )}`}
    >
      {evaluation}
    </span>
  );
};

export const KeywordClearanceDetailPage = () => {
  const { comparisonId } = useParams<{ comparisonId: string }>();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const threadId = searchParams.get("threadId");
  const { user, isChecking } = useAuthGuard();
  const [detail, setDetail] = useState<KeywordClearanceTaskDetail | null>(null);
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
        const data =
          await KeywordClearanceApi.getKeywordClearanceDetailByComparisonId(
            comparisonId,
            user.userId
          );
        setDetail(data.detail);
      } catch (err) {
        console.error("詳細情報取得エラー:", err);
        setError(
          err instanceof Error ? err.message : "不明なエラーが発生しました"
        );
      } finally {
        setLoading(false);
      }
    };

    fetchDetail();
  }, [comparisonId, user, isChecking]);

  // CSV ダウンロード処理
  const handleDownloadClaimDetailsCSV = () => {
    if (!detail || detail.claimDetails.length === 0) {
      alert("ダウンロードするデータがありません");
      return;
    }

    try {
      // CSV ヘッダー
      const headers = ["特許番号", "請求項番号", "請求項内容", "構成要件評価"];

      // CSV データ行
      const rows = detail.claimDetails.flatMap((claim: ClaimEvaluationItem) =>
        claim.claim_item_evaluations.map((item: ClaimItemEvaluation) => [
          detail.patentNumber,
          claim.claim_number,
          claim.claim_content.replace(/\n/g, " "),
          `${item.item_number}: ${item.item_description} (${item.evaluation})`,
        ])
      );

      // CSV コンテンツ生成
      const csvContent = [
        headers.join(","),
        ...rows.map((row) =>
          row.map((cell) => `"${cell.replace(/"/g, '""')}"`).join(",")
        ),
      ].join("\n");

      // BOM 付き UTF-8 で Blob 作成
      const bom = new Uint8Array([0xef, 0xbb, 0xbf]);
      const blob = new Blob([bom, csvContent], {
        type: "text/csv;charset=utf-8;",
      });

      // ダウンロードリンク作成
      const link = document.createElement("a");
      const url = URL.createObjectURL(blob);

      link.setAttribute("href", url);
      link.setAttribute(
        "download",
        `keyword_clearance_${detail.patentNumber}.csv`
      );
      link.style.visibility = "hidden";

      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);

      URL.revokeObjectURL(url);
    } catch (error) {
      console.error("CSV ダウンロードエラー:", error);
      alert("CSV のダウンロードに失敗しました");
    }
  };

  // 認証チェック中またはデータロード中
  if (isChecking || loading) {
    return (
      <div className="container mx-auto p-8">
        <Skeleton className="h-12 w-64 mb-6" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  // ユーザー情報がない場合
  if (!user) {
    return null;
  }

  if (error || !detail) {
    return (
      <div className="container mx-auto p-8">
        <div className="text-center text-red-500 p-4 bg-red-50 border border-red-200 rounded-md">
          {error || "詳細情報が見つかりませんでした"}
        </div>
        <Button
          onClick={() =>
            threadId ? navigate(`/talk-room/${threadId}`) : navigate(-1)
          }
          variant="outline"
          className="mt-4"
        >
          <ArrowLeftIcon className="mr-2 h-4 w-4" />
          戻る
        </Button>
      </div>
    );
  }

  return (
    <div className="container mx-auto p-8">
      {/* ヘッダー */}
      <div className="mb-6">
        <Button
          onClick={() =>
            threadId ? navigate(`/talk-room/${threadId}`) : navigate(-1)
          }
          variant="ghost"
          size="sm"
          className="mb-4"
        >
          <ArrowLeftIcon className="mr-2 h-4 w-4" />
          戻る
        </Button>
        <h1 className="text-3xl font-bold text-gray-900">
          🔑 キーワード特許クリアランス詳細
        </h1>
      </div>

      {/* 特許情報カード */}
      <div className="bg-white rounded-lg shadow-md p-6 mb-6">
        <div className="grid md:grid-cols-2 gap-6">
          {/* 左カラム */}
          <div className="space-y-4">
            <div>
              <h2 className="text-sm font-medium text-gray-500 mb-1">
                特許番号
              </h2>
              <p className="text-lg font-semibold text-gray-900">
                {detail.patentNumber}
              </p>
            </div>
          </div>

          {/* 右カラム */}
          <div className="space-y-4">
            <div>
              <h2 className="text-sm font-medium text-gray-500 mb-2">判定</h2>
              <JudgmentBadge
                judgment={detail.overallJudgment}
                importanceScore={detail.importanceScore}
              />
            </div>
          </div>
        </div>
      </div>

      {/* 判定理由カード */}
      <div className="bg-white rounded-lg shadow-md p-6 mb-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-3">
          📋 判定理由
        </h2>
        <div className="bg-gray-50 rounded-md p-4">
          <p className="text-gray-800 whitespace-pre-wrap">
            {detail.judgmentReason}
          </p>
        </div>
      </div>

      {/* マッチしたキーワード情報カード */}
      <div className="bg-white rounded-lg shadow-md p-6 mb-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">
          🔍 マッチしたキーワード情報
        </h2>
        <div className="space-y-4">
          {/* マッチしたキーワード */}
          <div>
            <h3 className="text-sm font-medium text-gray-500 mb-2">
              マッチしたキーワード
            </h3>
            <div className="flex flex-wrap gap-2">
              {detail.matchedKeywords.length > 0 ? (
                detail.matchedKeywords.map((keyword, index) => (
                  <Badge key={index} className="bg-blue-100 text-blue-800">
                    {keyword}
                  </Badge>
                ))
              ) : (
                <span className="text-gray-400 text-sm">-</span>
              )}
            </div>
          </div>

          {/* マッチした箇所 */}
          <div>
            <h3 className="text-sm font-medium text-gray-500 mb-2">
              マッチした箇所
            </h3>
            <div className="bg-gray-50 rounded-md p-3">
              {detail.matchedLocations.length > 0 ? (
                <ul className="list-disc list-inside space-y-1">
                  {detail.matchedLocations.map((location, index) => (
                    <li key={index} className="text-sm text-gray-700">
                      {location}
                    </li>
                  ))}
                </ul>
              ) : (
                <span className="text-gray-400 text-sm">-</span>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* 請求項詳細テーブル */}
      <div className="bg-white rounded-lg shadow-md overflow-hidden">
        <div className="p-6 border-b border-gray-200">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-gray-900">
              📝 請求項別の詳細分析
            </h2>
            <Button
              onClick={handleDownloadClaimDetailsCSV}
              variant="outline"
              size="sm"
              className="flex items-center gap-2"
            >
              <DownloadIcon className="h-4 w-4" />
              CSV ダウンロード
            </Button>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="bg-gray-50 border-b border-gray-200">
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider w-32">
                  請求項番号
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
                  請求項内容
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {detail.claimDetails.length === 0 ? (
                <tr>
                  <td
                    colSpan={2}
                    className="px-4 py-8 text-center text-gray-500"
                  >
                    請求項の詳細情報がありません
                  </td>
                </tr>
              ) : (
                detail.claimDetails.map(
                  (claim: ClaimEvaluationItem, index: number) => (
                    <>
                      <tr
                        key={`${claim.claim_number}-${index}`}
                        className="hover:bg-gray-50 transition-colors"
                      >
                        <td className="px-4 py-3 text-sm text-gray-900 font-medium">
                          請求項{claim.claim_number}
                        </td>
                        <td className="px-4 py-3 text-sm text-gray-700">
                          <div className="whitespace-pre-wrap">
                            {claim.claim_content}
                          </div>
                        </td>
                      </tr>
                      {/* 構成要件ごとの評価 */}
                      {claim.claim_item_evaluations &&
                        claim.claim_item_evaluations.length > 0 && (
                          <tr key={`${claim.claim_number}-${index}-details`}>
                            <td colSpan={2} className="px-4 py-4 bg-gray-50">
                              <div className="ml-8">
                                <h4 className="text-sm font-semibold text-gray-900 mb-3">
                                  🔍 構成要件ごとの評価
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
                                        <th className="px-3 py-2 text-center text-xs font-medium text-gray-700 uppercase tracking-wider w-24">
                                          評価
                                        </th>
                                        <th className="px-3 py-2 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
                                          ベースキーワード
                                        </th>
                                        <th className="px-3 py-2 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
                                          マッチしたワード
                                        </th>
                                        <th className="px-3 py-2 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
                                          説明
                                        </th>
                                      </tr>
                                    </thead>
                                    <tbody className="bg-white divide-y divide-gray-200">
                                      {claim.claim_item_evaluations.map(
                                        (
                                          item: ClaimItemEvaluation,
                                          itemIndex: number
                                        ) => (
                                          <tr
                                            key={`${claim.claim_number}-${index}-item-${itemIndex}`}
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
                                              <EvaluationBadge
                                                evaluation={item.evaluation}
                                              />
                                            </td>
                                            <td className="px-3 py-2 text-sm text-gray-700">
                                              {item.base_keyword}
                                            </td>
                                            <td className="px-3 py-2 text-sm text-gray-700">
                                              {item.matched_word}
                                            </td>
                                            <td className="px-3 py-2 text-sm text-gray-700">
                                              <div className="whitespace-pre-wrap">
                                                {item.explanation}
                                              </div>
                                            </td>
                                          </tr>
                                        )
                                      )}
                                    </tbody>
                                  </table>
                                </div>
                              </div>
                            </td>
                          </tr>
                        )}
                    </>
                  )
                )
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* 戻るボタン */}
      <div className="mt-6">
        <Button
          onClick={() =>
            threadId ? navigate(`/talk-room/${threadId}`) : navigate(-1)
          }
          variant="outline"
        >
          <ArrowLeftIcon className="mr-2 h-4 w-4" />
          一覧に戻る
        </Button>
      </div>
    </div>
  );
};
