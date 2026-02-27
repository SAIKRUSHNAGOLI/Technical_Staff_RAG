# Test Directory

- このディレクトリには、Hono プロジェクトのテストファイルなどが配置されています。

## 構成

```bash
src/tests/
├── README.md                          # このファイル
├── setup.ts                           # テスト環境設定
├── mocks/                             # モックファイル: 外部依存関係や複雑な処理を模擬的に置き換える
├── fixtures/                          # テストデータ: テストで使用する静的なテストデータ
├── unit/                              # 単体テスト
│   ├── services/                      # サービス層テスト
│   ├── logics/                        # ロジック層テスト
│   └── validations/                   # バリデーションテスト
└── integration/                       # 結合テスト(統合テスト)
    └── apis/                          # API統合テスト
```

## テスト実行

```bash
cd server

# 全テスト実行
pnpm test

# 特定のTest ファイル実行
pnpm test src/tests/unit/validations/user.test.ts

# テスト監視モード
pnpm test:watch

# カバレッジ付きテスト実行
pnpm test:coverage
```
