/**
 * commitlint configuration
 * 日本語形式の Conventional Commits をチェック
 */
module.exports = {
  extends: ["@commitlint/config-conventional"],
  rules: {
    // 日本語形式のプレフィックスを定義
    "type-enum": [
      2,
      "always",
      [
        "add", // 新機能追加
        "fix", // バグ修正
        "update", // 既存機能の更新
        "docs", // ドキュメント更新
        "style", // コードスタイル変更（セミコロン、フォーマットなど）
        "refactor", // リファクタリング
        "test", // テスト追加/修正
        "chore", // ビルド/ツール関連
        "perf", // パフォーマンス改善
        "ci", // CI/CD関連
        "revert", // コミットの取り消し
        "merge", // マージ
      ],
    ],
    // コミットメッセージの最大長
    "header-max-length": [2, "always", 150],
    // subject（本文）は小文字で始めることを許可
    "subject-case": [0],
  },
};
