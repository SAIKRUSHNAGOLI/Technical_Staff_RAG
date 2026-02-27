/**
 * 特許ワード検索入力コンポーネント
 * カラム別キーワード直接入力（1キーワード1Input方式）
 * Ver.2: フィルタリング条件追加（出願年、特許ステータス）
 */
import { Button } from "@/components/shared/ui-elements/button";
import { Input } from "@/components/shared/ui-elements/input";
import { Label } from "@/components/shared/ui-elements/label";
import { Checkbox } from "@/components/shared/ui-elements/checkbox";
import { PlusIcon, Cross2Icon } from "@radix-ui/react-icons";
import { useState } from "react";
import { KeywordColumnMapping } from "@/types/entity/PatentWordSearchTask";

interface PatentWordSearchInputProps {
  onSubmit: (
    keywordColumnMappings: KeywordColumnMapping[]
  ) => void;
  disabled?: boolean;
}

/**
 * カラム定義
 * BigQueryテーブルのカラム名と日本語ラベルのマッピング
 */
const COLUMN_OPTIONS = [
  {
    value: "material_text",
    label: "構成要素",
    description: "素材、材料に関する記述",
  },
  {
    value: "example_name",
    label: "実施例",
    description: "実施例に関する記述",
  },
  {
    value: "title",
    label: "タイトル",
    description: "特許のタイトル",
  },
  {
    value: "claim_text",
    label: "請求項",
    description: "請求項（クレーム）に関する記述",
  },
  {
    value: "usage_text",
    label: "使用用途",
    description: "使用用途に関する記述",
  },
];

/**
 * キーワード入力行の型定義
 */
interface KeywordRow {
  id: string; // 一意のID
  keyword: string; // キーワード
  targetColumns: string[]; // 検索対象カラム
}

export const PatentWordSearchInput = ({
  onSubmit,
  disabled = false,
}: PatentWordSearchInputProps) => {
  const [keywordRows, setKeywordRows] = useState<KeywordRow[]>([
    {
      id: Date.now().toString(),
      keyword: "",
      targetColumns: [],
    },
  ]);
  const [error, setError] = useState<string | null>(null);

  /**
   * キーワード行を追加
   */
  const addKeywordRow = () => {
    setKeywordRows([
      ...keywordRows,
      {
        id: Date.now().toString(),
        keyword: "",
        targetColumns: [],
      },
    ]);
  };

  /**
   * キーワード行を削除
   */
  const removeKeywordRow = (id: string) => {
    // 最低1行は残す
    if (keywordRows.length === 1) {
      setError("最低1つのキーワードが必要です");
      return;
    }
    setKeywordRows(keywordRows.filter((row) => row.id !== id));
    setError(null);
  };

  /**
   * キーワードを更新
   */
  const updateKeyword = (id: string, keyword: string) => {
    setKeywordRows(
      keywordRows.map((row) => (row.id === id ? { ...row, keyword } : row))
    );
  };

  /**
   * カラム選択をトグル
   */
  const toggleColumn = (id: string, column: string) => {
    setKeywordRows(
      keywordRows.map((row) => {
        if (row.id === id) {
          const targetColumns = row.targetColumns.includes(column)
            ? row.targetColumns.filter((c) => c !== column)
            : [...row.targetColumns, column];
          return { ...row, targetColumns };
        }
        return row;
      })
    );
  };

  /**
   * フォーム送信時のバリデーションと実行
   */
  const handleSubmit = () => {
    // バリデーション1: キーワードが入力されているか
    const hasValidKeyword = keywordRows.some(
      (row) => row.keyword.trim() !== ""
    );
    if (!hasValidKeyword) {
      setError("最低1つのキーワードを入力してください");
      return;
    }

    // バリデーション2: 入力されているキーワードに対してカラムが選択されているか
    const invalidRows = keywordRows.filter(
      (row) => row.keyword.trim() !== "" && row.targetColumns.length === 0
    );

    if (invalidRows.length > 0) {
      setError(
        "キーワードが入力されている場合は、最低1つのカラムを選択してください"
      );
      return;
    }

    // 空のキーワード行をフィルタリング
    const validMappings: KeywordColumnMapping[] = keywordRows
      .filter((row) => row.keyword.trim() !== "")
      .map((row) => ({
        keyword: row.keyword.trim(),
        targetColumns:
          row.targetColumns.length > 0 ? row.targetColumns : undefined,
      }));

    if (validMappings.length === 0) {
      setError("最低1つの有効なキーワードを入力してください");
      return;
    }

    setError(null);
    onSubmit(validMappings);
  };

  return (
    <div className="w-full space-y-4">
      {/* キーワード入力行リスト */}
      <div className="space-y-3 max-h-[300px] overflow-y-auto">
        <Label className="text-sm font-medium">
          🔎 検索キーワード <span className="text-red-500">*</span>
        </Label>

        {keywordRows.map((row, index) => (
          <div
            key={row.id}
            className="space-y-2 p-3 bg-blue-50 rounded-md border border-blue-200"
            style={{ maxHeight: "auto" }}
          >
            {/* キーワード入力 */}
            <div className="flex items-center gap-2 mb-3">
              <span className="text-xs text-gray-500 w-24">
                キーワード {index + 1}:
              </span>
              <Input
                value={row.keyword}
                onChange={(e) => updateKeyword(row.id, e.target.value)}
                placeholder={`キーワードを入力（例: ${
                  index === 0 ? "アルコール" : index === 1 ? "樹脂" : "ポリマー"
                }）`}
                disabled={disabled}
                className="flex-1 bg-white"
              />
              <Button
                type="button"
                variant="ghost"
                size="icon"
                onClick={() => removeKeywordRow(row.id)}
                disabled={disabled || keywordRows.length === 1}
                className="h-8 w-8"
              >
                <Cross2Icon className="h-4 w-4" />
              </Button>
            </div>

            {/* カラム選択 */}
            <div className="flex flex-row space-y-2 gap-2">
              <span className="text-xs text-gray-600 w-24">
                検索対象カラム:
              </span>
              <div className="grid grid-cols-3 gap-2 mt-1">
                {COLUMN_OPTIONS.map((column) => (
                  <div
                    key={column.value}
                    className="flex items-center space-x-2"
                  >
                    <Checkbox
                      id={`${row.id}-${column.value}`}
                      checked={row.targetColumns.includes(column.value)}
                      onCheckedChange={() => toggleColumn(row.id, column.value)}
                      disabled={disabled}
                    />
                    <label
                      htmlFor={`${row.id}-${column.value}`}
                      className="text-xs cursor-pointer"
                    >
                      <span className="font-medium">{column.label}</span>
                      <span className="text-gray-500 ml-1">
                        ({column.description})
                      </span>
                    </label>
                  </div>
                ))}
              </div>
            </div>
          </div>
        ))}

        {/* キーワード追加ボタン */}
        <Button
          type="button"
          variant="outline"
          onClick={addKeywordRow}
          disabled={disabled}
          className="flex items-center gap-1 bg-white text-[#005BAC] h-auto py-1 !border !border-[#005BAC]"
        >
          <PlusIcon className="h-4 w-4 text-[#005BAC]" />
          <span className="text-xs font-semibold text-[#005BAC]">
            キーワードを追加
          </span>
        </Button>
      </div>

      {/* エラーメッセージ */}
      {error && (
        <div className="p-3 bg-red-50 border border-red-200 rounded-md">
          <p className="text-xs text-red-700 flex items-center gap-1">
            <span>⚠️</span>
            {error}
          </p>
        </div>
      )}

      {/* 実行ボタン */}
      <div className="flex justify-end">
        <Button
          onClick={handleSubmit}
          disabled={
            disabled || keywordRows.every((row) => row.keyword.trim() === "")
          }
          className="flex items-center gap-2 h-auto py-2 px-6"
        >
          <span className="text-md">🔍&nbsp;特許ワード検索を実行</span>
        </Button>
      </div>
    </div>
  );
};
