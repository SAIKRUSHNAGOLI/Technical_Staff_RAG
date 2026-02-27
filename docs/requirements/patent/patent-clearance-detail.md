# 特許のクリアランス(対比表)を作成する AI Agent の要件 Ver.2.0

- 作成日: 2025-10-23

## 概要

- 特許のクリアランス(対比表チェック CSV)を作成する AI Agent の機能を拡張する。
  - `mcp-server` 側のスキーマは拡張済み。
- **新しく特許クリアランスの結果として、表示される対比表(サマリー表)の詳細情報を表示できるようにする。**

## 機能要件

1. User が特許のクリアランス AI Agent とやりとりをして、特許のクリアランス対比表(CSV)を作成できること。
2. 特許のクリアランス機能で作成された対比表データを、Table 形式で表示できること。
   - 対比表の詳細ページへのリンクを、各対比表の行に追加する。
   - リンクをクリックすると、対比表の詳細ページに遷移する。
   - リンクは、`/patent-clearance-detail/${PatentClearanceTaskDetail.patentClearanceTaskDetailId}` に遷移する。
3. 特許クリアランスの結果として、表示される対比表(サマリー表)の詳細ページを表示できること。

## ワークフロー

1. User: UI 上で特許のクリアランス AI Agent を選択する。
2. User: 発明製品の説明テキストと、対象の特許番号リストを入力する。
3. System Server: 特許のクリアランス AI Agent を起動する。
4. AI Agent Server: 特許のクリアランス AI Agent は、MCP Server の `clearance()` 機能を呼び出す。
5. MCP Server: `clearance()` 機能は、発明製品の説明テキストと、対象の特許番号リストを比較して、特許のクリアランス対比表の JSON データを作成して返す。その後、AI Agent Server に返す。
6. AI Agent Server: 特許のクリアランス AI Agent は、MCP Server から返ってきた対比表の JSON データを System Server に送信する。
7. System Server: 対比表の JSON データを Frontend に送信する。
8. Frontend: 対比表の JSON データを Table 形式で表示する。
9. User: 対比表を確認することができる。
   - CSV ダウンロードボタンをクリックして、対比表の CSV ファイルをダウンロードできる。
10. User: 対比表の詳細情報を表示することができる。
    - 対比表の詳細情報を表示する Modal をクリックして、詳細情報を表示できる。

## UI の要件

1. 特許のクリアランス AI Agent を選択する AIAgentType ドロップダウンの項目を追加する。
   - 追加済み。
2. 発明製品の説明テキストを入力する Textarea を追加する。
   - 追加済み。
3. 対象の特許番号リストを入力する CSV File を Upload できる File Input を追加する。
   - 追加済み。
4. 特許のクリアランス機能で作成された対比表データを、Table 形式で表示する Component を追加する。

   - 追加済み。
   - 改修内容
     - CSV データではなく、JSON データを表示するように改修する。
     - CSV ダウンロードボタンをクリックすると、JSON データを CSV ファイルとしてダウンロードするように改修する。
     - 対比表の詳細ページへのリンクを、各対比表の行に追加する。
     - リンクをクリックすると、対比表の詳細ページに遷移する。
     - リンクは、`/patent-clearance-detail/${PatentClearanceTaskDetail.patentClearanceTaskDetailId}` に遷移する。

5. **新しく特許クリアランスの詳細情報を表示する Page Component を追加する。**
   - 詳細ページは、別タブで開き、Table 形式で次のような特許クリアランス結果の詳細情報を表示する。
   - 戻るボタンで、サマリー表に戻ることができる。
   - 詳細ページのテーブル表示情報は、CSV ダウンロードボタンをクリックすることで、CSV ファイルとしてダウンロードすることができる。
   - 特許クリアランス結果の詳細情報には、以下の情報(カラム)を表示する。
     - 特許の請求項: `claim_details` の `claim_item`
     - 請求項内容: `claim_details` の `claim_content`
     - 開発製品との比較(クリアランス判定): `claim_details` の `product_match`
       - ○: 一致
         - 赤いハイライト
       - x: 不一致
         - グレーのハイライト
       - -: 該当なし
     - 判定の根拠: `claim_details` の `rationale`
     - 判定: `comparison_tables` の `overall_judgment`
       - 一致: 赤いハイライト
       - 不一致: グレーのハイライト

## System の要件

- `PatentClearanceTaskDetail` (特許クリアランスの詳細情報)Entity を追加する。
- `PatentClearanceTaskDetail` の JSON データを DB に保存する。
- `PatentClearanceTaskDetail` 関連の API を追加する。

## AI エージェントに関して

- AI エージェントは、MCP Server の `clearance()` 機能を利用して、特許のクリアランス対比表の JSON データを作成する。
  - 参考: `mcp-server/app/api/api_v1/mcp/routers/patent.py` の `clearance()`
