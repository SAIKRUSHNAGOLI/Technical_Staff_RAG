/**
 * ScrollArea UI Component
 * スクロール可能なエリアを提供するコンポーネント（シンプル実装版）
 */
import * as React from "react";
import { cn } from "@/libs/utils";

interface ScrollAreaProps extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode;
}

const ScrollArea = React.forwardRef<HTMLDivElement, ScrollAreaProps>(
  ({ className, children, ...props }, ref) => (
    <div ref={ref} className={cn("overflow-auto", className)} {...props}>
      {children}
    </div>
  )
);
ScrollArea.displayName = "ScrollArea";

const ScrollBar = () => null; // プレースホルダー

export { ScrollArea, ScrollBar };
