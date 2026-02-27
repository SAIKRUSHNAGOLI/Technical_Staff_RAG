/**
 * Patent Clearance進捗表示コンポーネント
 *
 * バッチ処理の進捗をリアルタイムで表示
 */
import { Progress } from "@/components/shared/ui-elements/progress";
import { PatentClearanceProgress } from "@/hooks/usePatentClearanceProgress";
import { AlertCircle, CheckCircle2, Loader2 } from "lucide-react";

interface PatentClearanceProgressDisplayProps {
  progress: PatentClearanceProgress | null;
}

export const PatentClearanceProgressDisplay = ({
  progress,
}: PatentClearanceProgressDisplayProps) => {
  if (!progress) {
    return null;
  }

  const { phase, message, progress_percentage, batch_info, error } = progress;

  // 進捗バーの色を決定
  const getProgressColor = () => {
    if (phase === "ERROR") return "bg-red-500";
    if (phase === "COMPLETED") return "bg-green-500";
    return "bg-blue-500";
  };

  // アイコンを決定
  const getIcon = () => {
    if (phase === "ERROR") {
      return <AlertCircle className="h-5 w-5 text-red-500" />;
    }
    if (phase === "COMPLETED") {
      return <CheckCircle2 className="h-5 w-5 text-green-500" />;
    }
    return <Loader2 className="h-5 w-5 text-blue-500 animate-spin" />;
  };

  return (
    <div className="w-full p-4 bg-white border border-gray-200 rounded-lg shadow-sm">
      {/* ヘッダー */}
      <div className="flex items-center gap-2 mb-3">
        {getIcon()}
        <span className="font-medium text-sm">
          {phase === "PROCESSING" && "クリアランス分析中..."}
          {phase === "COMPLETED" && "クリアランス分析完了"}
          {phase === "ERROR" && "エラーが発生しました"}
        </span>
        <span className="ml-auto text-sm font-semibold text-gray-700">
          {progress_percentage}%
        </span>
      </div>

      {/* 進捗バー */}
      <div className="mb-3">
        <Progress
          value={progress_percentage}
          className={`h-2 ${getProgressColor()}`}
        />
      </div>

      {/* メッセージ */}
      <p className="text-xs text-gray-600 mb-2">{message}</p>

      {/* バッチ情報 */}
      {batch_info && (
        <div className="grid grid-cols-2 gap-2 text-xs text-gray-600">
          <div className="flex items-center gap-1">
            <span className="font-medium">総特許数:</span>
            <span>{batch_info.total_patents}件</span>
          </div>
          <div className="flex items-center gap-1">
            <span className="font-medium">バッチサイズ:</span>
            <span>{batch_info.batch_size}件</span>
          </div>
          <div className="flex items-center gap-1">
            <span className="font-medium">バッチ進捗:</span>
            <span>
              {batch_info.current_batch} / {batch_info.batch_count}
            </span>
          </div>
          <div className="flex items-center gap-1">
            <span className="font-medium">処理済み:</span>
            <span>
              {batch_info.processed_patents || 0} / {batch_info.total_patents}件
            </span>
          </div>
        </div>
      )}

      {/* エラーメッセージ */}
      {error && (
        <div className="mt-3 p-2 bg-red-50 border border-red-200 rounded text-xs text-red-700">
          <p className="font-medium">エラー詳細:</p>
          <p>{error}</p>
        </div>
      )}

      {/* バッチエラー（batch_info内のerror） */}
      {batch_info?.error && (
        <div className="mt-3 p-2 bg-orange-50 border border-orange-200 rounded text-xs text-orange-700">
          <p className="font-medium">バッチエラー:</p>
          <p>{batch_info.error}</p>
        </div>
      )}
    </div>
  );
};
