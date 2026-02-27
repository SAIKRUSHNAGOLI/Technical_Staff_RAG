// 特許クリアランス検索結果のユーティリティ関数

/**
 * 特許番号から特許情報のURLを生成する関数
 * @param patentId 特許番号
 * @returns 特許情報のURL
 */
export const generatePatentUrl = (patentId: string) => {
  if (!patentId) {
    return "";
  }

  // Formatした特許番号を取得
  let normalizedNumber = patentId.trim();

  // NOTE: 一部ケースは、変換処理が必要: 特快2023-452151 → JP2023452151
  if (
    normalizedNumber.startsWith("特快") ||
    normalizedNumber.startsWith("特許") ||
    normalizedNumber.startsWith("特表") ||
    normalizedNumber.startsWith("特開")
  ) {
    // 1. Replace 特快/特許/特表/特開 with JP
    normalizedNumber = normalizedNumber.replace(/^(特快|特許|特表|特開)/, "JP");
    // 2. - は削除する。
    normalizedNumber = normalizedNumber.replace(/-/g, "");
  } else if (!normalizedNumber.startsWith("JP")) {
    // JP prefixがない場合は追加する。
    if (/^\d+$/.test(normalizedNumber)) {
      normalizedNumber = `JP${normalizedNumber}`;
    }
  }

  // Generate Google Patents URL
  return `https://patents.google.com/patent/${normalizedNumber}/ja`;
};
