import { beforeAll, afterAll, beforeEach } from "vitest";
import * as dotenv from "dotenv";

// テスト用環境変数を読み込む
dotenv.config({ path: ".env.example" });

beforeAll(async () => {
  console.log("テスト環境を初期化しました");
});

afterAll(async () => {
  console.log("テスト環境をクリーンアップしました");
});

beforeEach(async () => {
  // 各テスト前の初期化処理
  console.log("テストケースを開始します");
});
