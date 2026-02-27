# API Directory

## 概要

このディレクトリには、FastAPI のエンドポイント定義が配置されています。各ルートファイルは特定の機能ドメインに対応し、HTTPリクエストを処理します。

## 主要エンドポイント

- `POST /deep-research/execute` - Deep Research 実行
- `POST /patent-search` - 特許検索式生成
- `POST /patent-word-search/search` - 特許ワード検索
- `POST /patent-structure-table/extract` - 特許構成表抽出
- `POST /patent-clearance/analyze` - 特許クリアランス分析

## 関連ドキュメント

- [サービス層](../services/README.md)
- [スキーマ定義](../scheme/README.md)
