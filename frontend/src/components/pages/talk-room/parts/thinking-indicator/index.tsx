/**
 * AI思考中インジケータコンポーネント
 */
import {
  Avatar,
  AvatarFallback,
  AvatarImage,
} from "@/components/shared/ui-elements/avatar";
import { cn } from "@/libs/utils";

interface ThinkingIndicatorProps {
  className?: string;
}

/**
 * AI思考中を示す「・・・」アニメーション表示
 */
export const ThinkingIndicator = ({ className }: ThinkingIndicatorProps) => {
  return (
    <div className={cn("flex items-start gap-4 w-full", className)}>
      {/* AI アバター */}
      <Avatar className="h-10 w-10 bg-green-500">
        <AvatarImage src="/crowd-chem.png" />
        <AvatarFallback>AI</AvatarFallback>
      </Avatar>

      {/* 思考中吹き出し */}
      <div className="rounded-lg p-3 bg-green-100 text-green-900 flex items-center gap-1">
        <div className="flex gap-1 items-center">
          <span className="animate-bounce" style={{ animationDelay: "0ms" }}>
            ・
          </span>
          <span className="animate-bounce" style={{ animationDelay: "150ms" }}>
            ・
          </span>
          <span className="animate-bounce" style={{ animationDelay: "300ms" }}>
            ・
          </span>
        </div>
        <span className="text-base">🤔</span>
      </div>
    </div>
  );
};
