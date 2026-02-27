# 特許のワード検索 AI Agent 要件 Ver.3

- 作成日: 2025-11-03

## 概要

- 基本要件は、次の Doc と同じ。
  - `docs/requirements/patent/patent-word-search.md`
  - `docs/requirements/patent/patent-word-search.ver.2.md`
- 追加要件は以下のとおりである。

### 追加要件の概要

1. 検索結果は、100 件しか表示されていない状況なので、検索結果の全件表示ができるようにする。

2. 特許のワード検索を開始した時に、Thread Title を`特許ワード検索 - ${検索キーワード1}, ${検索キーワード2}, ...`にして保存する。
