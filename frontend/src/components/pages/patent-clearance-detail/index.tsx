/**
 * Patent Clearance Detail Page
 * 特許クリアランスの詳細情報（請求項ごとの対比表）を表示
 */

import { useEffect, useState } from "react";
import { useParams, useNavigate, useSearchParams } from "react-router";
import { Button } from "@/components/shared/ui-elements/button";
import { Skeleton } from "@/components/shared/ui-elements/skeleton";
import {
  ArrowLeftIcon,
  // ExternalLinkIcon,
  DownloadIcon,
} from "@radix-ui/react-icons";
import type {
  PatentClearanceTaskDetail,
  ClaimDetail,
  ClaimItemDetail,
} from "@/types/entity/PatentClearanceTask";
import { PatentClearanceApi } from "@/apis/patentClearanceApi";
import { useAuthGuard } from "@/hooks/useAuthGuard";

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

  // 判定記号と色を取得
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
      className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-medium border ${badgeStyle.className}`}
    >
      {badgeStyle.symbol} {normalizedScore}
    </span>
  );
};

/**
 * 製品マッチのバッジコンポーネント（ver3.0: "△"対応）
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
 * 一致度スコアのバッジコンポーネント（ver3.0で追加）
 */
const ScoreBadge: React.FC<{ score: number }> = ({ score }) => {
  const getColor = (score: number): string => {
    if (score === 100) return "bg-red-100 text-red-800 border-red-300"; // 完全一致（高リスク）
    if (score >= 50) return "bg-yellow-100 text-yellow-800 border-yellow-300"; // 部分一致
    return "bg-green-100 text-green-800 border-green-300"; // 類似性なし（低リスク）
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

export const PatentClearanceDetailPage = () => {
  const { comparisonId } = useParams<{ comparisonId: string }>();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const threadId = searchParams.get("threadId");
  const { user, isChecking } = useAuthGuard();
  const [detail, setDetail] = useState<PatentClearanceTaskDetail | null>(null);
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
          await PatentClearanceApi.getPatentClearanceDetailByComparisonId(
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
      // CSV ヘッダー（請求項内容を追加）
      const headers = ["請求項番号", "請求項内容", "製品マッチ", "根拠・理由"];

      // CSV データ行（claim_content を追加）
      const rows = detail.claimDetails.map((claim: ClaimDetail) => [
        claim.claim_item,
        claim.claim_content.replace(/\n/g, " "), // 改行を空白に置換
        claim.product_match,
        claim.rationale.replace(/\n/g, " "), // 改行を空白に置換
      ]);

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
      link.setAttribute("download", `${detail.patentNumber}.csv`);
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

  // ユーザー情報がない場合（useAuthGuardが自動的にリダイレクトするが、念のため）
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
          特許クリアランス詳細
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
            {/* TODO: 特許タイトルは、いったんコメントアウト */}
            {/* <div>
              <h2 className="text-sm font-medium text-gray-500 mb-1">
                特許タイトル
              </h2>
              <p className="text-gray-900">{detail.patentTitle}</p>
            </div> */}
            {/* {detail.googlePatentsUrl && (
              <div>
                <a
                  href={detail.googlePatentsUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 text-blue-600 hover:text-blue-700 text-sm font-medium"
                >
                  <ExternalLinkIcon className="h-4 w-4" />
                  Google Patents で開く
                </a>
              </div>
            )} */}
          </div>

          {/* 右カラム */}
          <div className="space-y-4">
            <div>
              <h2 className="text-sm font-medium text-gray-500 mb-2">評価</h2>
              <InfringementScoreBadge score={detail.infringementScore} />
            </div>
            <div>
              <h2 className="text-sm font-medium text-gray-500 mb-1">
                総合判定理由
              </h2>
              <p className="text-gray-700 text-sm whitespace-pre-wrap">
                {detail.summary}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* 総合判定カード */}
      <div className="bg-white rounded-lg shadow-md p-6 mb-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-3">
          📋 総合判定
        </h2>
        <div className="bg-gray-50 rounded-md p-4">
          <p className="text-gray-800 whitespace-pre-wrap">
            {detail.overallJudgment}
          </p>
        </div>
      </div>

      {/* 請求項詳細テーブル */}
      <div className="bg-white rounded-lg shadow-md overflow-hidden">
        <div className="p-6 border-b border-gray-200">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-gray-900">
              🔍 請求項別の詳細分析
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
                <th className="px-4 py-3 text-center text-xs font-medium text-gray-700 uppercase tracking-wider w-32">
                  製品マッチ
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
              {detail.claimDetails.length === 0 ? (
                <tr>
                  <td
                    colSpan={5}
                    className="px-4 py-8 text-center text-gray-500"
                  >
                    請求項の詳細情報がありません
                  </td>
                </tr>
              ) : (
                detail.claimDetails.map((claim: ClaimDetail, index: number) => (
                  <>
                    <tr
                      key={`${claim.claim_item}-${index}`}
                      className="hover:bg-gray-50 transition-colors"
                    >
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
                        <ScoreBadge score={claim.match_score} />
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-700">
                        <div className="whitespace-pre-wrap">
                          {claim.rationale}
                        </div>
                      </td>
                    </tr>
                    {/* 構成要件ごとの詳細評価 */}
                    {claim.claim_item_details &&
                      claim.claim_item_details.length > 0 && (
                        <tr key={`${claim.claim_item}-${index}-details`}>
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
                                        一致した製品特徴
                                      </th>
                                      <th className="px-3 py-2 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
                                        判定根拠
                                      </th>
                                    </tr>
                                  </thead>
                                  <tbody className="bg-white divide-y divide-gray-200">
                                    {claim.claim_item_details.map(
                                      (
                                        item: ClaimItemDetail,
                                        itemIndex: number
                                      ) => (
                                        <tr
                                          key={`${claim.claim_item}-${index}-item-${itemIndex}`}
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
                                            <ScoreBadge
                                              score={item.match_score}
                                            />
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
                ))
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
