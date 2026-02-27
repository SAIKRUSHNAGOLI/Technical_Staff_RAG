# 特許のクリアランス(対比表チェック CSV)を作成する AI Agent 要件

## 概要

- 特許のクリアランス(対比表チェック CSV)を作成する AI Agent

## 機能要件

1. User が特許のクリアランス AI Agent とやりとりをして、特許のクリアランス対比表(CSV)を作成できること。
2. 特許のクリアランス機能で作成された対比表(CSV)を、Table 形式で表示できること。

## ワークフロー

1. User: UI 上で特許のクリアランス AI Agent を選択する。
2. User: 発明製品の説明テキストと、対象の特許番号リストを入力する。
3. System Server: 特許のクリアランス AI Agent を起動する。
4. AI Agent Server: 特許のクリアランス AI Agent は、MCP Server の `clearance()` 機能を呼び出す。
5. MCP Server: `clearance()` 機能は、発明製品の説明テキストと、対象の特許番号リストを比較して、特許のクリアランス対比表(CSV)を作成して返す。その後、AI Agent Server に返す。
6. AI Agent Server: 特許のクリアランス AI Agent は、MCP Server から返ってきた対比表(CSV)データを System Server に送信する。
7. System Server: 対比表(CSV)データを Frontend に送信する。
8. Frontend: 対比表(CSV)データを Table 形式で表示する。
9. User: 対比表(CSV)データを確認する。

## UI の要件

1. 特許のクリアランス AI Agent を選択する AIAgentType ドロップダウンの項目を追加する。
2. 発明製品の説明テキストを入力する Textarea を追加する。
3. 対象の特許番号リストを入力する CSV File を Upload できる File Input を追加する。
4. 特許のクリアランス機能で作成された対比表(CSV)を、Table 形式で表示する Component を追加する。

## AI エージェントに関して

- AI エージェントは、MCP Server の `clearance()` 機能を利用して、特許のクリアランス対比表(CSV)を作成する。
  - 参考: `mcp-server/app/api/api_v1/mcp/routers/patent.py` の `clearance()`
