/**
 * 特許ホワイトスペース入力コンポーネント
 * 仮請求項リストを入力（1仮請求項1Input方式、動的追加/削除可能）
 */
import { Button } from "@/components/shared/ui-elements/button";
import { Textarea } from "@/components/shared/ui-elements/textarea";
import { Label } from "@/components/shared/ui-elements/label";
import { PlusIcon, TrashIcon } from "@radix-ui/react-icons";
import { useState } from "react";

interface PatentWhitespaceInputProps {
  onSubmit: (provisionalClaims: string[]) => void;
  disabled?: boolean;
}

export const PatentWhitespaceInput = ({
  onSubmit,
  disabled = false,
}: PatentWhitespaceInputProps) => {
  // 初期状態: 2つのテンプレート仮請求項フィールド
  const [claims, setClaims] = useState<string[]>([
    `エポキシ樹脂と、前記エポキシ樹脂を室温〜150℃で硬化させるアミン系硬化剤とを含む硬化性組成物であって、
（a）前記エポキシ樹脂がビスフェノールA型エポキシ樹脂を含むこと、
（b）前記アミン系硬化剤が脂環式ポリアミンを含むこと、
（c）前記硬化性組成物が 1,000～10,000 mPa·s の粘度（25℃）を有すること
を特徴とする硬化性組成物。`,
    `基材上に硬化性組成物を塗布し、次いで 80〜180℃ の温度で加熱硬化させることによって、
前記硬化性組成物を硬化させる硬化物の製造方法であって、
前記硬化性組成物が請求項1に記載の硬化性組成物であることを特徴とする硬化物の製造方法。`
  ]);
  const [error, setError] = useState<string | null>(null);

  const handleClaimChange = (index: number, value: string) => {
    const newClaims = [...claims];
    newClaims[index] = value;
    setClaims(newClaims);
    setError(null);
  };

  const handleAddClaim = () => {
    setClaims([...claims, ""]);
  };

  const handleRemoveClaim = (index: number) => {
    if (claims.length <= 1) {
      setError("最低1つの仮請求項が必要です");
      return;
    }
    const newClaims = claims.filter((_, i) => i !== index);
    setClaims(newClaims);
    setError(null);
  };

  const handleSubmit = () => {
    // バリデーション: 空でない仮請求項をフィルタリング
    const validClaims = claims.filter((claim) => claim.trim() !== "");

    if (validClaims.length === 0) {
      setError("最低1つの仮請求項を入力してください");
      return;
    }

    setError(null);
    onSubmit(validClaims);
  };

  return (
    <div className="w-full space-y-6 p-4 bg-white rounded-lg border border-gray-200">
      <div className="space-y-2">
        <Label className="text-sm font-medium">
          📝 仮請求項リスト <span className="text-red-500">*</span>
        </Label>
        <p className="text-xs text-gray-500">
          💡
          新規性を評価したい発明の仮請求項を入力してください（1仮請求項1フィールド）
        </p>
      </div>

      <div className="space-y-3">
        {claims.map((claim, index) => (
          <div key={index} className="flex items-start gap-2">
            <div className="flex-1 space-y-1">
              <div className="flex items-center gap-2">
                <span className="text-xs font-medium text-gray-500">
                  仮請求項 {index + 1}
                </span>
                {claims.length > 1 && (
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    onClick={() => handleRemoveClaim(index)}
                    disabled={disabled}
                    className="h-5 w-5"
                    title="削除"
                  >
                    <TrashIcon className="h-3 w-3 text-red-500" />
                  </Button>
                )}
              </div>
              <Textarea
                placeholder={`例: 本発明は、高強度かつ耐熱性に優れた樹脂組成物に関する。本組成物は、ポリアミド樹脂（A）100重量部と、強化繊維（B）10～50重量部とを含む。`}
                value={claim}
                onChange={(e) => handleClaimChange(index, e.target.value)}
                disabled={disabled}
                className="max-h-[100px] resize-none overflow-y-auto text-sm"
              />
            </div>
          </div>
        ))}

        <Button
          type="button"
          variant="outline"
          onClick={handleAddClaim}
          disabled={disabled}
          className="flex items-center gap-2 h-auto py-2 px-4 text-xs"
        >
          <PlusIcon className="h-4 w-4" />
          <span>仮請求項を追加</span>
        </Button>
      </div>

      {error && (
        <div className="p-3 bg-red-50 border border-red-200 rounded-md">
          <p className="text-xs text-red-700 flex items-center gap-1">
            <span>⚠️</span>
            {error}
          </p>
        </div>
      )}

      <div className="flex justify-end">
        <Button
          onClick={handleSubmit}
          disabled={
            disabled ||
            claims.filter((c) => c.trim() !== "").length === 0
          }
          className="flex items-center gap-2 h-auto py-2 px-6"
        >
          <span className="text-md">🔍&nbsp;類似特許を探索</span>
        </Button>
      </div>
    </div>
  );
};
