import { toast } from "sonner";

/**
 * テキストを適切な長さで整形する
 *
 * @param text 整形するテキスト
 * @param maxLength 最大文字数（デフォルト: 30）
 * @returns 整形されたテキスト
 */
export const formatText = (text: string, maxLength: number = 30) => {
  if (!text) return "";
  if (text.length <= maxLength) return text;

  // 最大長を超える場合は切り詰めて「...」を追加
  return text.substring(0, maxLength - 3) + "...";
};

/**
 * テキストをクリップボードにコピーする
 *
 * @param text コピーするテキスト
 * @param clipboardAPI クリップボードAPI（テスト用にオーバーライド可能）
 * @param toastFunction トースト通知関数（テスト用にオーバーライド可能）
 */
export const copyToClipboard = (
  text: string,
  clipboardAPI = navigator.clipboard,
  toastFunction = toast
) => {
  if (!text) {
    toastFunction.error("コピーするテキストがありません");
    return;
  }

  clipboardAPI
    .writeText(text)
    .then(() => {
      toastFunction.success("コピーしました");
    })
    .catch((err) => {
      console.error("クリップボードへのコピーに失敗しました:", err);
      toastFunction.error("コピーに失敗しました");
    });
};

export type LineClampStyle = {
  display: "-webkit-box";
  WebkitBoxOrient: "vertical";
  WebkitLineClamp: number;
  overflow: "hidden";
  textOverflow?: string;
};

/**
 * テキストを n 行でクランプ（省略）するスタイルを返します
 *
 * @param lines 最大行数（例: 3）
 */
export function createLineClampStyle(lines: number): LineClampStyle {
  return {
    display: "-webkit-box",
    WebkitBoxOrient: "vertical",
    WebkitLineClamp: lines,
    overflow: "hidden",
    textOverflow: "ellipsis", // 行末で…を表示
  };
}

/** 3行クランプ用の定義 */
export const clamp3LinesStyle = createLineClampStyle(3);

/**
 * テキストを3行までの改行で整形する
 *
 * @param text 整形するテキスト
 * @param charsPerLine 1行あたりの文字数（デフォルト: 15）
 * @returns 3行までの改行で整形されたテキスト
 */
export const formatTextTo3Lines = (text: string, charsPerLine: number = 15) => {
  if (!text) return "";

  // 入力テキストを改行で分割
  const lines = text.split("\n");
  const formattedLines: string[] = [];

  // 各行を処理
  for (const line of lines) {
    if (line.length <= charsPerLine) {
      formattedLines.push(line);
      continue;
    }

    // 日本語や他の文字にも対応するため、単純な文字列分割を使用
    let remainingText = line;
    while (remainingText.length > 0) {
      formattedLines.push(remainingText.substring(0, charsPerLine));
      remainingText = remainingText.substring(charsPerLine);

      // 3行を超えた場合は処理を終了
      if (formattedLines.length >= 3) {
        break;
      }
    }

    // 3行に達したら処理を終了
    if (formattedLines.length >= 3) {
      break;
    }
  }

  // 3行以上ある場合、3行目の末尾に「...」を追加
  if (
    lines.length > 3 ||
    (formattedLines.length >= 3 &&
      (lines.length > formattedLines.length ||
        formattedLines.some(
          (line, index) => lines[index] && line.length < lines[index].length
        )))
  ) {
    if (formattedLines.length >= 3) {
      formattedLines[2] = formattedLines[2] + "...";
    }
  }

  // 最大3行まで返す
  return formattedLines.slice(0, 3).join("\n");
};
