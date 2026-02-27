# 差分投入機能 設計書

## 概要

Azure Blob Storageに新しく追加されたXMLファイルのみを投入する差分更新機能の設計書です。

## 要件

1. **定期実行対応**: Docker cronコンテナで定期実行
2. **差分検出**: 既に処理済みのファイルをスキップ
3. **エラー継続**: 一部ファイルが失敗しても他のファイルは処理を継続
4. **ログ出力**: stdout/stderr出力（Azure Monitor対応）
5. **監視連携**: JSON出力による監視システム連携

## アーキテクチャ

### 全体構成

```
┌─────────────────────────────────────────────┐
│ 実行環境                                     │
│  - ローカル（Makefile）                      │
│  - Docker手動実行                            │
│  - Docker cron（定期実行）                   │
└──────────────┬──────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────┐
│ run_batch_ingest.py (CLI)                   │
│  - typer でコマンドライン引数処理            │
│  - JSON出力オプション                        │
└──────────────┬──────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────┐
│ BatchIngestJob (ビジネスロジック)           │
│  - 将来のジョブキュー対応を考慮              │
│  - 実行結果のサマリー生成                    │
└──────────────┬──────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────┐
│ PatentSearchIngester (実処理)               │
│  - 差分検出                                  │
│  - XMLパース                                 │
│  - ベクトル化                                │
│  - Azure AI Searchへ投入                    │
└─────────────────────────────────────────────┘
```

### 1. 既存データの判定方法

**データソース**: Azure AI Search インデックス

```python
# patent_code でインデックスを検索
results = search_client.search(
    search_text="*",
    filter=f"patent_code eq '{patent_code}'",
    top=1,
)
# 結果が1件以上あれば既存データ
exists = len(list(results)) > 0
```

- `patent_code`: 特許コード（例: `JP7748603B2`）
- インデックスに存在する場合は既に処理済みと判定

### 2. 差分検出の流れ

```
1. Azure Blob Storageから全XMLファイルのリストを取得
   └─> list_blobs(prefix)

2. 各XMLファイルを処理
   └─> for each xml_file:
       a. patent_codeを抽出
       b. インデックスに存在するかチェック
          └─> _check_patent_exists_in_index(patent_code)
       c. 存在しない場合のみ処理
          └─> _process_single_xml(blob_name)
```

### 3. スキップ vs 強制再処理

| モード | 動作 | 用途 |
|-------|------|------|
| `--skip-existing` （デフォルト） | 既存データをスキップ | 定期実行での差分更新 |
| `--no-skip-existing` | 既存データも上書き | データ更新時の再投入 |
| `--force-reimport` | Last-Modified無視で全件再処理 | スキーマ変更時の全件更新 |

## 実装詳細

### 1. インデックスチェックメソッド

**メソッド**: `_check_patent_exists_in_index()`

**配置場所**: `scripts/data/ingestion/patent_search_ingester.py` の `PatentSearchIngester` クラス

```python
async def _check_patent_exists_in_index(self, patent_code: str) -> bool:
    """
    インデックスに特許が存在するかチェックする

    Args:
        patent_code: 特許コード（例: JP7748603B2）

    Returns:
        存在する場合はTrue
    """
    try:
        # patent_codeでインデックスを検索
        results = await asyncio.to_thread(
            self._search_client.search,
            search_text="*",
            filter=f"patent_code eq '{patent_code}'",
            top=1,
        )
        # 結果が1件以上あれば存在する
        result_list = list(results)
        return len(result_list) > 0
    except Exception as e:
        logger.warning(f"インデックス検索エラー: {str(e)}")
        return False
```

### 2. 処理判定ロジック

**メソッド**: `_should_process_file()`

```python
async def _should_process_file(
    self,
    patent_code: str,
) -> tuple[bool, str]:
    """
    ファイルを処理すべきかどうかを判定する

    Args:
        patent_code: 特許コード（例: JP7748603B2）

    Returns:
        (処理すべきか, 理由)
    """

    # 強制再処理モード
    if self._force_reimport:
        return True, "force_reimport"

    # スキップモード無効
    if not self._skip_existing:
        return True, "no_skip"

    # インデックスに存在するかチェック
    exists = await self._check_patent_exists_in_index(patent_code)
    if exists:
        return False, "already_exists"
    else:
        return True, "new_file"
```

### 3. CLIスクリプト

**ファイル**: `scripts/data/ingest/run_batch_ingest.py`

```python
@app.command()
def main(
    prefix: str = typer.Option(
        ...,
        "--prefix",
        help="処理対象のプレフィックス（例: v2/xmls/）",
    ),
    container: str = typer.Option(
        settings.AZURE_STORAGE_CONTAINER_NAME,
        "--container",
        help="Blob Storageコンテナ名",
    ),
    batch_size: int = typer.Option(
        1000,
        "--batch-size",
        help="Azure AI Searchへの一括登録サイズ",
    ),
    skip_existing: bool = typer.Option(
        True,
        "--skip-existing/--no-skip-existing",
        help="既存データをスキップ",
    ),
    max_files: int | None = typer.Option(
        None,
        "--max-files",
        help="処理する最大ファイル数（テスト用）",
    ),
    force_reimport: bool = typer.Option(
        False,
        "--force-reimport",
        help="強制再投入",
    ),
    output_json: bool = typer.Option(
        False,
        "--output-json",
        help="JSON形式で結果を出力",
    ),
) -> None:
    """
    特許データバッチ投入ジョブを実行する
    """
    # BatchIngestJobを実行
    job = BatchIngestJob(
        prefix=prefix,
        container=container,
        batch_size=batch_size,
        skip_existing=skip_existing,
        max_files=max_files,
        force_reimport=force_reimport,
    )
    success = asyncio.run(job.run())

    # 結果を出力
    if output_json:
        summary = job.get_summary()
        print(json.dumps(summary, ensure_ascii=False, indent=2))

    if not success:
        raise typer.Exit(code=1)
```

### 4. ビジネスロジック層

**ファイル**: `scripts/data/ingestion/batch_ingest_job.py`

```python
class BatchIngestJob:
    """
    特許データバッチ投入ジョブ

    このクラスは以下から呼び出される想定:
    - CLIスクリプト (run_batch_ingest.py)
    - Celery Worker
    - Azure Batch Jobs
    - Kubernetes Jobs
    """

    async def run(self) -> bool:
        """
        ジョブを実行する

        Returns:
            True: 正常終了
            False: 異常終了
        """
        # PatentSearchIngesterを使用して処理
        ingester = create_ingester(
            container_name=self._container,
            prefix=self._prefix,
            batch_size=self._batch_size,
            skip_existing=self._skip_existing,
            max_files=self._max_files,
            force_reimport=self._force_reimport,
        )
        await ingester.run()

    def get_summary(self) -> dict[str, Any]:
        """
        ジョブ実行結果のサマリーを取得

        Returns:
            サマリー辞書（監視システム用）
        """
        return {
            "job_name": "patent_batch_ingest",
            "status": "success" if self._result.get("success") else "failed",
            "timestamp": datetime.now().isoformat(),
            "result": self._result,
        }
```

### 5. 定期実行設定

**ファイル**: `scripts/cron/crontab`

Docker cronコンテナ（supercronic）で実行されます：

```cron
# 特許データ定期投入
# 毎日深夜2時（JST）に実行
# 出力はstdout/stderrに送られ、docker logsまたはAzure Monitorで収集される
0 2 * * * cd /usr/src/app && PYTHONPATH=/usr/src/app uv run python scripts/data/ingest/run_batch_ingest.py --prefix v2/xmls/ --skip-existing --output-json
```

**詳細**: `scripts/cron/README.md` を参照してください。

### 6. Makefile

**ファイル**: `scripts/data/ingest/Makefile`

主要なコマンド：

| コマンド | 説明 |
|---------|------|
| `make run PREFIX=v2/xmls/` | 差分投入（既存データをスキップ） |
| `make test PREFIX=v2/xmls/` | テストモード（最初の10件のみ） |
| `make force PREFIX=v2/xmls/` | 全件強制再投入 |
| `make docker-run PREFIX=v2/xmls/` | Docker環境で差分投入 |
| `make docker-test PREFIX=v2/xmls/` | Docker環境でテストモード |

**詳細**: `scripts/data/ingest/Makefile` を参照してください。

## エラーハンドリング

### 1. ファイル処理の継続

- 一部ファイルが失敗しても、他のファイルは処理を継続
- 失敗したファイルは `failed_files` にカウント
- エラーメッセージはログに出力

### 2. 自動リトライ機能

失敗したファイルは、次回の差分実行時に自動的に再処理されます：

```
1回目: file_a.xml (成功), file_b.xml (失敗)
  → Azure AI Searchに file_a.xml のみ登録

2回目（差分実行）:
  → file_a.xml はスキップ（インデックスに存在）
  → file_b.xml は再処理される（インデックスにないため）
```

### 3. タイムアウト

長時間かかるファイルはタイムアウトエラーとして記録され、次回の差分実行時に再処理されます。

## ログ出力

### 1. コンソール出力（標準形式）

```
============================================================
特許データ投入処理を開始します
============================================================
プレフィックス: v2/xmls/
バッチサイズ: 1000
既存データスキップ: True
強制再処理: False
最大ファイル数: None
============================================================
XMLファイル一覧を取得中...
処理対象ファイル数: 100件

[1/100] 処理中: v2/xmls/0007748603.xml
✅ 投入完了: JP7748603B2

[2/100] 処理中: v2/xmls/0007748674.xml
⏭️  スキップ: v2/xmls/0007748674.xml (理由: already_exists)

[3/100] 処理中: v2/xmls/0007748675.xml
✅ 投入完了: JP7748675B2

============================================================
処理完了
============================================================
処理時間: 11.42秒
対象ファイル数: 100件
処理成功: 97件
スキップ: 3件
失敗: 0件
投入完了: 97件
============================================================
```

### 2. JSON出力（監視システム連携用）

`--output-json` オプション使用時：

**成功時:**

```json
{
  "job_name": "patent_batch_ingest",
  "status": "success",
  "timestamp": "2025-11-19T16:10:01.925077",
  "result": {
    "prefix": "v2/xmls/",
    "success": true,
    "duration_seconds": 11.42,
    "timestamp": "2025-11-19T16:10:01.906924"
  }
}
```

**失敗時:**

```json
{
  "job_name": "patent_batch_ingest",
  "status": "failed",
  "timestamp": "2025-11-19T16:10:01.925077",
  "result": {
    "prefix": "v2/xmls/",
    "success": false,
    "error": "Connection timeout",
    "error_type": "TimeoutError",
    "duration_seconds": 30.5,
    "timestamp": "2025-11-19T16:10:01.906924"
  }
}
```

### 3. Docker環境でのログ確認

```bash
# リアルタイムでログを確認
docker compose logs -f cron

# 過去のログを確認
docker compose logs --tail 100 cron

# タイムスタンプ付きでログを確認
docker compose logs -t cron
```

### 4. Azure Container Apps（本番環境）

Azure Monitorで自動的にログが収集されます。Log Analyticsで以下のクエリを実行：

```kusto
ContainerAppConsoleLogs_CL
| where ContainerName_s == "cron"
| where TimeGenerated > ago(24h)
| project TimeGenerated, Log_s
| order by TimeGenerated desc
```

## 使用例

### 1. 差分投入（定期実行向け）

```bash
# Makefile使用（ローカル）
cd mcp-server/scripts/data/ingest
make run PREFIX=v2/xmls/

# Makefile使用（Docker）
make docker-run PREFIX=v2/xmls/

# 直接実行
cd mcp-server
PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/
```

### 2. 全件再投入（強制）

```bash
# Makefile使用
cd mcp-server/scripts/data/ingest
make force PREFIX=v2/xmls/

# 直接実行
cd mcp-server
PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --force-reimport
```

### 3. テストモード（最初の10件のみ）

```bash
# Makefile使用
cd mcp-server/scripts/data/ingest
make test PREFIX=v2/xmls/

# 直接実行
cd mcp-server
PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --max-files 10
```

### 4. JSON出力（監視システム連携）

```bash
cd mcp-server
PYTHONPATH=. uv run python scripts/data/ingest/run_batch_ingest.py \
  --prefix v2/xmls/ \
  --output-json
```

### 5. cron設定（Docker cronコンテナ）

**設定ファイル**: `scripts/cron/crontab`

```cron
# 毎日午前2時に差分投入を実行
0 2 * * * cd /usr/src/app && PYTHONPATH=/usr/src/app uv run python scripts/data/ingest/run_batch_ingest.py --prefix v2/xmls/ --skip-existing --output-json

# 2時間ごとに実行
0 */2 * * * cd /usr/src/app && PYTHONPATH=/usr/src/app uv run python scripts/data/ingest/run_batch_ingest.py --prefix v2/xmls/ --skip-existing --output-json
```

**コンテナ管理:**

```bash
# cronコンテナの起動
docker compose up cron -d

# ログ確認
docker compose logs -f cron

# 再起動（設定変更後）
docker compose restart cron
```

## パフォーマンス

### 処理時間の目安

- **差分検出**: 0.1秒/ファイル（Azure AI Searchクエリ）
- **XMLパース**: 0.1秒/ファイル
- **Embedding生成**: 0.5-1秒/ファイル
- **投入**: 0.1秒/バッチ（1000件）

**合計**: 約0.7-1.2秒/ファイル

### 例

#### ケース1: 大量の既存データ

- 全ファイル: 1,000件、新規ファイル: 10件
  - 差分検出: 1,000 × 0.1秒 = 100秒（約1.7分）
  - 処理: 10 × 1秒 = 10秒
  - **合計: 約110秒（約2分）**

#### ケース2: 新規データなし

- 全ファイル: 1,000件、新規ファイル: 0件
  - 差分検出のみ: 1,000 × 0.1秒 = 100秒
  - **合計: 約100秒（約1.7分）**

#### ケース3: 初回投入（全件新規）

- 全ファイル: 1,000件、新規ファイル: 1,000件
  - 差分検出: 1,000 × 0.1秒 = 100秒
  - 処理: 1,000 × 1秒 = 1,000秒
  - **合計: 約1,100秒（約18分）**

### 最適化のヒント

1. **バッチサイズ調整**: `--batch-size` で調整（デフォルト: 1000）
2. **並列処理**: 将来的にasyncio.gatherで複数ファイル同時処理
3. **段階的投入**: プレフィックスを分けて実行

## 差分検出の仕組み

### インデックスベースの差分検出

1. **XMLファイル名から特許コードを抽出**
   ```
   v2/xmls/0007748603.xml → JP7748603B2
   ```

2. **Azure AI Searchでpatent_codeを検索**
   ```python
   filter=f"patent_code eq 'JP7748603B2'"
   ```

3. **結果判定**
   - 1件以上ヒット → 既存データ（スキップ）
   - 0件 → 新規データ（処理）

### メリット

- **シンプル**: 追加のテーブルやメタデータ不要
- **高速**: インデックスクエリは0.1秒程度
- **信頼性**: 実際の検索データと同期
- **自動リトライ**: 失敗したファイルは次回自動的に再処理

### デメリットと対策

| デメリット | 対策 |
|----------|------|
| インデックス削除時に全件再処理 | `--force-reimport` フラグで明示的に制御 |
| 差分検出のオーバーヘッド | 0.1秒/ファイルで許容範囲内 |
| 既存データの更新は検出不可 | `--no-skip-existing` で上書きモード |

## 監視・アラート

### Log Analyticsクエリ（失敗検出）

```kusto
ContainerAppConsoleLogs_CL
| where ContainerName_s == "cron"
| where Log_s contains '"status": "failed"'
| project TimeGenerated, Log_s
| order by TimeGenerated desc
```

### アラート設定

1. Azure Portal → Monitor → アラート
2. 上記クエリを使用してアラートルールを作成
3. 失敗時にメール/Slack通知を設定

## 将来の拡張

1. **並列処理**: 複数ファイルを同時に処理（asyncio.gather）
2. **通知機能**: 処理完了時にSlack/メールで通知
3. **リトライ設定**: 失敗時の自動リトライ回数の設定
4. **優先順位**: 特定のファイルパターンを優先的に処理
5. **処理履歴**: 別途ログ管理システムと連携（Elasticsearch等）
6. **ジョブキュー対応**: Celery/Azure Batch/Kubernetes Jobsへの移行

## 関連ドキュメント

- [特許データ投入スクリプト](../../../../docs/mcp-server/scripts/patent_ingestion.md) - 使用方法の詳細
- [定期バッチ処理（cron）](../../cron/README.md) - cron設定とログ管理
- [バッチジョブ実装](../../data/ingestion/batch_ingest_job.py) - ビジネスロジック層
- [CLIスクリプト](../../data/ingest/run_batch_ingest.py) - CLIエントリーポイント
