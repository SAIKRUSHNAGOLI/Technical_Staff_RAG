# 特許のワード検索 AI Agent 要件 Ver.2

- 作成日: 2025-10-28

## 概要

- 基本要件は、`docs/requirements/patent/patent-word-search.md`と同じ。
- 追加要件は以下のとおりである。

### 追加要件の概要

1. 特許のワード検索 AI Agent の検索対象カラムとして、出願年(`claim_date`)と特許のステータス(`stage`)を追加する。
   - つまり、出願年フィルタリングと特許ステータスのフィルタリング機能を追加する。
2. 出願年(`claim_date`)は、レンジ(期間)で選択フィルタリングする。
3. 特許のステータス(`stage`)は、プルダウンメニューで選択フィルタリングする。
   - 内部的には、LIKE 検索で部分一致検索する。
   - 例: `stage LIKE '%有効%'` で「有効」「有効（特許権存続中）」などにマッチ

```python
# 検索対象カラムのリスト: 構成要素, 実施例, タイトル, 請求項, 使用用途, 出願年, 特許のステータス
DEFAULT_TARGET_COLUMNS = [
    "material_text",  # 構成要素
    "example_name",   # 実施例
    "title",          # タイトル
    "claim_text",     # 請求項
    "usage_text"      # 使用用途
    "claim_date", # 出願年 (YYYY/MM/DD)
    "stage",    # 特許のステータス (無効 / 審査中 / 審査請求前 / 有効)
]

# 検索対象ではないが取得して、表示するカラムのリスト
DISPLAY_COLUMNS = [
    "publication_number", # 特許の公開番号
    "gpatent_id", # Google Patents の ID
    "patent_url", # Google Patents の URL
]
```

## UI の要件

- 検索対象カラムの選択肢(CheckBox)とは別に、次の UI を追加する。
  - 出願年(`claim_date`)のレンジを選択するスライダー UI
  - 特許のステータス(`stage`)を選択するプルダウンメニュー UI (選択肢は次のとおり)
    - 無効
    - 審査中
    - 審査請求前
    - 有効
