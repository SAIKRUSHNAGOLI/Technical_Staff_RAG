/**
 * CSV Parser Utility
 * 特許番号リストの CSV ファイルをパースするユーティリティ
 */

/**
 * CSV ファイルをパースしてデータを配列で返す
 * @param content CSV ファイルの文字列コンテンツ
 * @returns パースされたデータ（配列の配列）
 */
export const parseCSV = (content: string): string[][] => {
  // 改行で分割（CRLF と LF の両方に対応）
  const lines = content.split(/\r?\n/).filter((line) => line.trim() !== "");

  if (lines.length === 0) {
    throw new Error("CSV ファイルが空です");
  }

  // 各行をカンマで分割
  const data = lines.map((line) => {
    // カンマで分割（引用符内のカンマは除外する簡易実装）
    return line.split(",").map((cell) => cell.trim().replace(/^"|"$/g, ""));
  });

  return data;
};

/**
 * パースされた CSV データから特許番号リストを抽出
 * @param data パースされた CSV データ
 * @returns 特許番号のリスト
 */
export const extractPatentNumbers = (data: string[][]): string[] => {
  if (data.length === 0) {
    throw new Error("CSV データが空です");
  }

  // 最初の行がヘッダーかどうかを判定
  const firstRow = data[0];
  const hasHeader =
    firstRow.some((cell) => /特許番号|patent.?number|patent.?no/i.test(cell)) ||
    firstRow[0].match(/^[A-Z]{2}\d{4}-?\d+$/i) === null;

  // ヘッダーがある場合は2行目から、ない場合は1行目から抽出
  const startIndex = hasHeader ? 1 : 0;

  // 特許番号を抽出（1列目から）
  const patentNumbers = data
    .slice(startIndex)
    .map((row) => row[0])
    .filter((cell) => cell && cell.trim() !== "");

  if (patentNumbers.length === 0) {
    throw new Error("特許番号が見つかりませんでした");
  }

  return patentNumbers;
};

/**
 * 特許番号の形式をバリデーション
 * @param patentNumber 特許番号
 * @returns バリデーション結果（true = 有効）
 */
export const validatePatentNumber = (patentNumber: string): boolean => {
  // 特許番号の形式パターン
  // JP2021-12345, JP2021-123456A, JP7748605B2, US2019-234567, EP2020-123456, WO2021-123456 など
  const patterns = [
    /^JP(\d{4}-?\d{1,}|\d{4,10})[A-Z0-9]*$/i, // 日本特許 (年度形式 OR 登録番号形式、種別コード0文字以上)
    /^US\d{4}-?\d{6,7}$/i, // 米国特許 (6桁から7桁)
    /^EP\d{4}-?\d{6,7}$/i, // 欧州特許 (6桁から7桁)
    /^WO\d{4}-?\d{6,7}$/i, // PCT国際出願 (6桁から7桁)
    /^CN\d{4}-?\d{6,7}$/i, // 中国特許 (6桁から7桁)
    /^KR\d{4}-?\d{6,7}$/i, // 韓国特許 (6桁から7桁)
  ];

  return patterns.some((pattern) => pattern.test(patentNumber));
};

/**
 * 特許番号リストをバリデーションして、有効/無効に分類
 * @param patentNumbers 特許番号リスト
 * @returns 有効な特許番号リストと無効な特許番号リスト
 */
export const validatePatentNumbers = (
  patentNumbers: string[]
): { valid: string[]; invalid: string[] } => {
  const valid: string[] = [];
  const invalid: string[] = [];

  for (const number of patentNumbers) {
    if (validatePatentNumber(number)) {
      valid.push(number);
    } else {
      invalid.push(number);
    }
  }

  return { valid, invalid };
};

/**
 * CSV ファイルを読み込んで特許番号リストを抽出
 * @param file CSV ファイル
 * @returns 特許番号リストの Promise
 */
export const readCSVFile = (file: File): Promise<string[]> => {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();

    reader.onload = (event) => {
      try {
        const content = event.target?.result as string;

        if (!content) {
          throw new Error("ファイルの読み込みに失敗しました");
        }

        // CSV パース
        const data = parseCSV(content);

        // 特許番号抽出
        const patentNumbers = extractPatentNumbers(data);

        resolve(patentNumbers);
      } catch (error) {
        reject(error);
      }
    };

    reader.onerror = () => {
      reject(new Error("ファイルの読み込みに失敗しました"));
    };

    reader.readAsText(file);
  });
};

/**
 * Base64 エンコードされた CSV をデコードしてダウンロード
 * @param base64Content Base64 エンコードされた CSV コンテンツ
 * @param filename ダウンロードするファイル名
 */
export const downloadCSVFromBase64 = (
  base64Content: string,
  filename: string = "patent_clearance_result.csv"
): void => {
  try {
    // Base64 デコード
    const binaryString = atob(base64Content);

    // バイナリ文字列を Uint8Array に変換
    const bytes = new Uint8Array(binaryString.length);
    for (let i = 0; i < binaryString.length; i++) {
      bytes[i] = binaryString.charCodeAt(i);
    }

    // TextDecoder で UTF-8 としてデコード
    const decoder = new TextDecoder("utf-8");
    const decodedContent = decoder.decode(bytes);

    // Blob 作成（UTF-8エンコーディングを明示）
    const blob = new Blob([decodedContent], {
      type: "text/csv;charset=utf-8;",
    });

    // ダウンロードリンク作成
    const link = document.createElement("a");
    const url = URL.createObjectURL(blob);

    link.setAttribute("href", url);
    link.setAttribute("download", filename);
    link.style.visibility = "hidden";

    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);

    URL.revokeObjectURL(url);
  } catch (error) {
    console.error("CSV ダウンロードエラー:", error);
    throw new Error("CSV のダウンロードに失敗しました");
  }
};

/**
 * Base64 エンコードされた CSV をパースしてテーブルデータに変換
 * @param base64Content Base64 エンコードされた CSV コンテンツ
 * @returns パースされたテーブルデータ
 */
export const parseBase64CSV = (base64Content: string): string[][] => {
  try {
    // Base64 デコード
    const binaryString = atob(base64Content);

    // バイナリ文字列を Uint8Array に変換
    const bytes = new Uint8Array(binaryString.length);
    for (let i = 0; i < binaryString.length; i++) {
      bytes[i] = binaryString.charCodeAt(i);
    }

    // TextDecoder で UTF-8 としてデコード
    const decoder = new TextDecoder("utf-8");
    const decodedContent = decoder.decode(bytes);

    // CSV パース
    const data = parseCSV(decodedContent);

    return data;
  } catch (error) {
    console.error("CSV パースエラー:", error);
    throw new Error("CSV のパースに失敗しました");
  }
};

/**
 * 特許クリアランス分析結果（JSON）をCSV文字列に変換
 * @param analysisResults JSON形式の分析結果 ({"items": [...]})
 * @returns CSV文字列
 */
export const convertAnalysisResultsToCSV = (
  analysisResults: unknown
): string => {
  try {
    const results = analysisResults as { items?: unknown[] };
    if (!results || !results.items || results.items.length === 0) {
      throw new Error("分析結果が空です");
    }

    // CSV ヘッダー（請求項カラムを追加）
    const headers = [
      "特許番号",
      "請求項",
      "評価",
      "総合判定理由",
      "詳細URL",
      "Google Patents URL",
    ];

    // CSV データ行を生成
    const rows: string[][] = [];

    for (const item of results.items) {
      const i = item as {
        comparison_tables?: unknown[];
        infringement_score?: number;
        summary?: string;
        google_patents_url?: string;
      };
      const comparisonTables = i.comparison_tables || [];

      for (const table of comparisonTables) {
        const t = table as {
          comparison_id?: string;
          patent_number?: string;
          patent_title?: string;
          claim_details?: unknown[];
        };
        // 詳細URLを生成
        const detailUrl = t.comparison_id
          ? `${window.location.origin}/patent-clearance-detail/${t.comparison_id}`
          : "";

        const claimDetails = (t.claim_details || []) as Array<{
          claim_item?: string;
          match_score?: number;
          rationale?: string;
        }>;

        if (claimDetails.length === 0) {
          // 請求項がない場合は従来通り1行作成
          rows.push([
            t.patent_number || "",
            "", // 請求項なし
            String(i.infringement_score || 0),
            (i.summary || "").replace(/\n/g, " "), // 改行を空白に置換
            detailUrl,
            i.google_patents_url || "",
          ]);
        } else {
          // 請求項ごとに1行作成
          let isFirstClaim = true;
          for (const claim of claimDetails) {
            rows.push([
              isFirstClaim ? t.patent_number || "" : "", // 最初の請求項のみ特許番号を表示
              claim.claim_item || "",
              String(claim.match_score || 0),
              (claim.rationale || "").replace(/\n/g, " "), // 改行を空白に置換
              detailUrl,
              i.google_patents_url || "",
            ]);
            isFirstClaim = false;
          }
        }
      }
    }

    // CSV コンテンツ生成（セルをダブルクォートで囲む）
    const csvContent = [
      headers.join(","),
      ...rows.map((row) =>
        row.map((cell) => `"${cell.replace(/"/g, '""')}"`).join(",")
      ),
    ].join("\n");

    return csvContent;
  } catch (error) {
    console.error("CSV 変換エラー:", error);
    throw new Error("CSV への変換に失敗しました");
  }
};

/**
 * CSV文字列をダウンロード
 * @param csvContent CSV文字列
 * @param filename ダウンロードするファイル名
 */
export const downloadCSV = (
  csvContent: string,
  filename: string = "patent_clearance_result.csv"
): void => {
  try {
    // BOM 付き UTF-8 で Blob 作成（Excelで正しく開くため）
    const bom = new Uint8Array([0xef, 0xbb, 0xbf]);
    const blob = new Blob([bom, csvContent], {
      type: "text/csv;charset=utf-8;",
    });

    // ダウンロードリンク作成
    const link = document.createElement("a");
    const url = URL.createObjectURL(blob);

    link.setAttribute("href", url);
    link.setAttribute("download", filename);
    link.style.visibility = "hidden";

    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);

    URL.revokeObjectURL(url);
  } catch (error) {
    console.error("CSV ダウンロードエラー:", error);
    throw new Error("CSV のダウンロードに失敗しました");
  }
};

/**
 * 類似特許リスト（Phase 1結果）をCSV文字列に変換
 * @param similarPatents SimilarPatentsResult型のJSONデータ
 * @returns CSV文字列
 */
export const convertSimilarPatentsToCSV = (similarPatents: unknown): string => {
  try {
    // 型定義（SimilarPatentsResultに対応）
    const results = similarPatents as {
      patents?: Array<{
        patent_number?: string;
        title?: string;
        similarity_score?: number;
        summary?: string;
        google_patents_url?: string;
      }>;
      total_count?: number;
    };

    // データ検証
    if (!results || !results.patents || results.patents.length === 0) {
      throw new Error("類似特許リストが空です");
    }

    // CSV ヘッダー定義
    const headers = [
      "特許番号",
      "特許名",
      "類似度スコア（%）",
      "要約",
      "Google Patents URL",
    ];

    // CSV データ行を生成
    const rows: string[][] = results.patents.map((patent) => [
      patent.patent_number || "",
      patent.title || "",
      ((patent.similarity_score || 0) * 100).toFixed(1), // 0.95 → "95.0"
      (patent.summary || "").replace(/\n/g, " "), // 改行を空白に置換
      patent.google_patents_url || "",
    ]);

    // CSV コンテンツ生成（セルをダブルクォートで囲む）
    const csvContent = [
      headers.join(","),
      ...rows.map((row) =>
        row.map((cell) => `"${cell.replace(/"/g, '""')}"`).join(",")
      ),
    ].join("\n");

    return csvContent;
  } catch (error) {
    console.error("CSV 変換エラー:", error);
    throw new Error("CSV への変換に失敗しました");
  }
};

/**
 * 新規性評価結果（Phase 2結果）をCSV文字列に変換
 * @param noveltyAnalysis NoveltyAnalysisResult型のJSONデータ
 * @returns CSV文字列
 */
export const convertNoveltyAnalysisToCSV = (
  noveltyAnalysis: unknown
): string => {
  try {
    const results = noveltyAnalysis as { items?: unknown[] };
    if (!results || !results.items || results.items.length === 0) {
      throw new Error("新規性評価結果が空です");
    }

    // CSV ヘッダー定義
    const headers = [
      "特許番号",
      "特許名",
      "新規性スコア",
      "要約",
      "詳細URL",
      "Google Patents URL",
    ];

    // CSV データ行を生成
    const rows: string[][] = [];

    for (const item of results.items) {
      const i = item as {
        comparison_tables?: unknown[];
        novelty_score?: number;
        summary?: string;
        google_patents_url?: string;
      };
      const comparisonTables = i.comparison_tables || [];

      for (const table of comparisonTables) {
        const t = table as {
          comparison_id?: string;
          patent_number?: string;
          patent_title?: string;
        };
        // 詳細URLを生成
        const detailUrl = t.comparison_id
          ? `${window.location.origin}/patent-whitespace/detail/${t.comparison_id}`
          : "";

        rows.push([
          t.patent_number || "",
          t.patent_title || "",
          String(i.novelty_score || 0),
          (i.summary || "").replace(/\n/g, " "), // 改行を空白に置換
          detailUrl,
          i.google_patents_url || "",
        ]);
      }
    }

    // CSV コンテンツ生成（セルをダブルクォートで囲む）
    const csvContent = [
      headers.join(","),
      ...rows.map((row) =>
        row.map((cell) => `"${cell.replace(/"/g, '""')}"`).join(",")
      ),
    ].join("\n");

    return csvContent;
  } catch (error) {
    console.error("CSV 変換エラー:", error);
    throw new Error("CSV への変換に失敗しました");
  }
};
