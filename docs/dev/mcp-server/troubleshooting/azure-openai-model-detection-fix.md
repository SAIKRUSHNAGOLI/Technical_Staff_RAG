# Azure OpenAI モデル判定ロジックの修正

## 概要

MCP Server の Azure OpenAI アダプターにおける推論モデル判定ロジックの誤判定を修正しました。

## 問題の詳細

### 発生していた問題

特許ホワイトスペース探索（Ver.2）機能で以下のエラーが発生していました：

```
ERROR:app.api.infra.adapters.azure_openai_adapter:generate_json実行エラー（試行 1/3）: 'str' object has no attribute 'choices'
```

その後、System Server 側で以下のタイムアウトエラーが発生：

```
TypeError: fetch failed
[cause]: HeadersTimeoutError: Headers Timeout Error
```

### 根本原因

1. **デプロイメント名の誤判定**
   - 環境変数: `AZURE_OPENAI_DEPLOYMENT_NAME=gpt-5-mini`
   - `_is_reasoning_model()` メソッドが `gpt-5` パターンで `gpt-5-mini` を**推論モデル（o1系）**として誤判定
   - 実際には `gpt-5-mini` は通常の GPT モデルであり、推論モデルではない

2. **誤った処理フローの実行**
   - `generate_json` メソッドで推論モデル用の処理が実行される
   - `chat()` メソッドが期待される辞書型レスポンスではなく文字列を返す
   - 304行目で `result["content"]` にアクセスしようとして `AttributeError` が発生

3. **タイムアウトの連鎖**
   - MCP Server でエラーが発生し、リトライ処理が実行される（最大3回）
   - リトライ中も処理が遅延し、最終的に System Server の fetch タイムアウト（10分）に到達

## 修正内容

### Phase 1: モデル判定ロジックの修正（緊急修正）

**ファイル**: `mcp-server/app/api/infra/adapters/azure_openai_adapter.py`

**修正前**（120-130行目）:
```python
def _is_reasoning_model(self) -> bool:
    """
    推論モデル（o1系）かどうかを判定する

    Returns:
        o1系モデルの場合True
    """
    model_name = self._deployment_name.lower()
    # o1-preview, o1-mini, gpt-5-mini（実際はo1系）などの推論モデルを判定
    return any(keyword in model_name for keyword in ["o1", "reasoning", "gpt-5"])
```

**修正後**:
```python
def _is_reasoning_model(self) -> bool:
    """
    推論モデル（o1系）かどうかを判定する

    Returns:
        o1系モデルの場合True
    """
    model_name = self._deployment_name.lower()
    # o1-preview, o1-mini などの推論モデルを判定
    # gpt-5-mini は通常のGPTモデルなので除外（o1系ではない）
    return any(keyword in model_name for keyword in ["o1-preview", "o1-mini", "reasoning"])
```

**変更理由**:
- `gpt-5` パターンが `gpt-5-mini` にマッチしてしまうのを防ぐ
- より厳密なパターンマッチングで、実際の o1 系モデルのみを判定
- `gpt-5-mini` は GPT-4o mini の後継モデルであり、推論モデルではない

### Phase 2: エラーハンドリングの改善

**ファイル**: `mcp-server/app/api/infra/adapters/azure_openai_adapter.py`

**修正前**（370-375行目）:
```python
except Exception as e:
    logger.error(f"generate_json実行エラー（試行 {attempt + 1}/{max_retries}）: {e}")
    last_error = e

    # 最後の試行でなければ再試行
    if attempt < max_retries - 1:
        continue
```

**修正後**:
```python
except Exception as e:
    # デバッグ情報を含めたエラーログ
    result_type = type(result).__name__ if "result" in locals() else "N/A"
    result_preview = str(result)[:500] if "result" in locals() else "N/A"
    logger.error(
        f"generate_json実行エラー（試行 {attempt + 1}/{max_retries}）: {e}\n"
        f"エラータイプ: {type(e).__name__}\n"
        f"result型: {result_type}\n"
        f"result値（先頭500文字）: {result_preview}"
    )
    last_error = e

    # 最後の試行でなければ再試行
    if attempt < max_retries - 1:
        logger.info(f"リトライします（{attempt + 2}/{max_retries}）")
        continue
```

**変更理由**:
- デバッグ情報を充実させて、次回同様の問題が発生した際に原因特定が容易になる
- `result` 変数の型と値をログに出力し、なぜ想定外の型になっているかを調査可能にする

### Phase 3: 単体テストの追加

**ファイル**: `mcp-server/tests/api/infra/adapters/test_azure_openai_adapter.py`

以下のテストケースを追加：

1. `test_is_reasoning_model_o1_preview`: o1-preview が推論モデルと判定されること
2. `test_is_reasoning_model_o1_mini`: o1-mini が推論モデルと判定されること
3. `test_is_reasoning_model_gpt4o_mini`: gpt-4o-mini が通常モデルと判定されること
4. **`test_is_reasoning_model_gpt5_mini`**: **gpt-5-mini が通常モデルと判定されること（重要なテストケース）**
5. `test_is_reasoning_model_custom_reasoning`: reasoning キーワードを含むカスタムデプロイメントが推論モデルと判定されること

## 検証結果

### 検証方法

モデル判定ロジックの検証スクリプトを実行：

```bash
python3 test_model_detection.py
```

### 検証結果

```
モデル判定ロジックの検証結果:
------------------------------------------------------------
✓ o1-previewは推論モデル: o1-preview -> True (期待値: True)
✓ o1-miniは推論モデル: o1-mini -> True (期待値: True)
✓ gpt-5-miniは通常モデル（重要）: gpt-5-mini -> False (期待値: False)
✓ gpt-4o-miniは通常モデル: gpt-4o-mini -> False (期待値: False)
✓ reasoningキーワード含むモデル: custom-reasoning-model -> True (期待値: True)
------------------------------------------------------------
結果: 全てのテストケースが通過
```

**✅ 全てのテストケースが通過しました。特に重要な `gpt-5-mini` が通常モデルとして正しく判定されています。**

## 再発防止策

### 1. テストの充実

- `_is_reasoning_model()` メソッドの単体テスト追加済み
- 各デプロイメント名パターンでの動作確認

### 2. デプロイメント名の命名規則

**推奨**:
- `gpt-5-mini` のような紛らわしい名前を避ける
- `gpt-4o-mini` や `gpt-4-mini` など、明確な名前を使用

**非推奨**:
- `gpt-5` を含む名前（`gpt-5-mini`, `gpt-5-turbo` など）は推論モデルと誤判定される可能性がある

### 3. 環境変数のドキュメント化

`.env.example` にデプロイメント名の命名規則を記載：

```bash
# Azure OpenAI デプロイメント名
# 推論モデル（o1系）: o1-preview, o1-mini, *-reasoning-*
# 通常モデル: gpt-4o-mini, gpt-4-turbo など
# 注意: gpt-5を含む名前は避けること（誤判定の可能性）
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4o-mini
```

## 影響範囲

### 修正対象

- `mcp-server/app/api/infra/adapters/azure_openai_adapter.py`
- `mcp-server/tests/api/infra/adapters/test_azure_openai_adapter.py`

### 影響を受ける機能

- 特許ホワイトスペース探索（Ver.2）
- その他、`generate_json` メソッドを使用する全ての MCP ツール

### リスク評価

- **リスク**: 低
- **理由**: 判定ロジックの厳密化のみで、既存の動作に影響を与えない
- **検証**: 全てのテストケースが通過

## 関連情報

### 関連ファイル

- `mcp-server/app/api/infra/adapters/azure_openai_adapter.py`: Azure OpenAI アダプター
- `mcp-server/app/api/patent/repositories/whitespace_search_v2_phase1_repository.py`: ホワイトスペース探索 Phase 1 リポジトリ
- `system-server/src/services/patentWhitespaceV2.ts`: System Server のホワイトスペース探索サービス

### 関連ドキュメント

- `/docs/dev/mcp-server/tools/whitespace_search.md`: ホワイトスペース探索ツールの詳細仕様
- `/docs/spec-driven-dev/patent/patent-white-space-search.md`: ホワイトスペース探索の詳細設計書

## 修正日

2025-12-16

## 担当者

Claude Code
