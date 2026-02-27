import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    environment: "node",
    globals: true, // describe, it, expectなどをグローバルに使用
    setupFiles: ["./src/tests/setup.ts"], // テストセットアップファイル
    coverage: {
      provider: "v8", // カバレッジプロバイダ
      reporter: ["text", "json", "html"], // カバレッジレポートの形式
      exclude: [
        "node_modules/**",
        "dist/**",
        "src/tests/**",
        "src/vendors/**",
        "**/*.d.ts",
        "**/*.config.*",
      ],
      thresholds: {
        global: {
          branches: 80,
          functions: 80,
          lines: 80,
          statements: 80,
        },
      },
    },
    // テストファイルのパターン
    include: ["src/tests/**/*.test.ts"],
    // テストタイムアウト
    testTimeout: 10000,
  },
});
