"use client";

import * as React from "react";
import { CalendarIcon } from "lucide-react";
import { format } from "date-fns";
import { ja } from "date-fns/locale";

import { cn } from "@/libs/utils";
import { Button } from "@/components/shared/ui-elements/button";
import { Calendar } from "@/components/shared/ui-elements/calendar";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/shared/ui-elements/popover";

interface DatePickerProps {
  /**
   * 選択された日付
   */
  date?: Date | null;
  /**
   * 日付が選択されたときのコールバック
   */
  onDateChange?: (date: Date | null) => void;
  /**
   * プレースホルダーテキスト
   */
  placeholder?: string;
  /**
   * 無効化フラグ
   */
  disabled?: boolean;
  /**
   * カスタムクラス名
   */
  className?: string;
  /**
   * 年のみ選択モード（デフォルト: false）
   */
  yearOnly?: boolean;
  /**
   * 選択可能な最小日付
   */
  fromDate?: Date;
  /**
   * 選択可能な最大日付
   */
  toDate?: Date;
}

export function DatePicker({
  date,
  onDateChange,
  placeholder = "日付を選択",
  disabled = false,
  className,
  yearOnly = false,
  fromDate,
  toDate,
}: DatePickerProps) {
  const [isOpen, setIsOpen] = React.useState(false);

  const handleDateSelect = (selectedDate: Date | undefined) => {
    if (selectedDate) {
      onDateChange?.(selectedDate);
      setIsOpen(false);
    }
  };

  const handleClear = (e: React.MouseEvent) => {
    e.stopPropagation();
    onDateChange?.(null);
  };

  return (
    <Popover open={isOpen} onOpenChange={setIsOpen}>
      <PopoverTrigger asChild>
        <Button
          variant="outline"
          disabled={disabled}
          className={cn(
            "w-fit h-9 px-3 py-2 justify-start text-left font-normal bg-white border-gray-300 hover:bg-gray-50",
            !date && "text-muted-foreground",
            className
          )}
        >
          <CalendarIcon className="mr-2 h-4 w-4" />
          {date ? (
            <span className="flex items-center gap-2">
              {yearOnly
                ? format(date, "yyyy年", { locale: ja })
                : format(date, "yyyy年MM月dd日", { locale: ja })}
              {!disabled && (
                <button
                  onClick={handleClear}
                  className="ml-1 rounded-sm opacity-70 hover:opacity-100 focus:outline-none"
                  aria-label="クリア"
                >
                  <span className="text-xs">✕</span>
                </button>
              )}
            </span>
          ) : (
            <span>{placeholder}</span>
          )}
        </Button>
      </PopoverTrigger>
      <PopoverContent className="w-auto p-0" align="start">
        <Calendar
          mode="single"
          selected={date || undefined}
          onSelect={handleDateSelect}
          disabled={disabled}
          fromDate={fromDate}
          toDate={toDate}
          captionLayout={yearOnly ? "label" : "dropdown-months"}
          startMonth={fromDate}
          endMonth={toDate || new Date()}
          locale={ja}
          className="rounded-md border"
          yearOnly={yearOnly}
        />
      </PopoverContent>
    </Popover>
  );
}
