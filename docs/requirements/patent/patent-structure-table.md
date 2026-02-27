# 特許の構成表作成 AI Agent 要件定義書 Ver.1.0

## 概要

- 特許の構成表を作成する AI Agent

## 機能要件

1. User が特許の構成表作成 AI Agent とやりとりをして、特許の構成表を作成できること。
2. 特許の構成表作成機能では、アップロードした特許の PDF ファイルから、特許の特許請求項を抽出して構造化データとして返せること。
3. 特許の構成表作成機能で作成された構造化データを、Table 形式で表示できること。

## ワークフロー

1. User: UI 上で特許の構成表作成 AI Agent を選択する。
2. User: 特許の PDF ファイルをアップロードする。
3. System Server: 特許の構成表作成 AI Agent を起動する。
4. AI Agent Server: 特許の構成表作成 AI Agent は、MCP Server の `patent_claim_extract` 機能を呼び出す。
5. MCP Server: `patent_claim_extract` 機能は、アップロードした特許の PDF ファイルから、特許の特許請求項を抽出して構造化データとして返す。その後、AI Agent Server に返す。
6. AI Agent Server: 特許の構成表作成 AI Agent は、MCP Server から返ってきた構造化データを System Server に送信する。
7. System Server: 構造化データを Frontend に送信する。
8. Frontend: 構造化データを Table 形式で表示する。
9. User: 構造化データを確認する。

## UI の要件

1. 特許の構成表作成 AI Agent を選択する AIAgentType ドロップダウンの項目を追加する。
2. 特許の PDF ファイルをアップロードする File Input を追加する。
3. 特許の構成表作成機能で作成された構造化データを、Table 形式で表示する Component を追加する。

## AI エージェントに関して

- AI エージェントは、MCP Server の `patent_claim_extract` 機能を利用して、特許の請求項を抽出する。
  - 参考: `mcp-server/app/api/api_v1/mcp/routers/patent.py` の `claim_extract()`
