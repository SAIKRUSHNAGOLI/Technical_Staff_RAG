# Job/Queue管理機能 要件定義書

## 1. 概要

### 1.1 背景

現在の Acompany ODC AI Agent Application では、以下の深刻な課題が存在します：

1. **タスクの永続化が不十分**
   - AI Agent Server の各タスク（Deep Research、Patent Word Search 等）は、メモリ上の辞書型データストア（`_task_store`、`_running_tasks`、`_hearing_sessions`）で管理されており、揮発性です。
   - サーバー再起動時にチャット履歴が消失し、進行中のタスクが中断されます。

2. **水平スケーリングが不可能**
   - メモリストアがインスタンスごとに独立しているため、複数の AI Agent Server インスタンスを起動できません。
   - ロードバランサーによる負荷分散が不可能で、将来的なトラフィック増加に対応できません。

3. **リトライ処理の不足**
   - Deep Research、Patent Search、Patent Structure Table、Patent Clearance にリトライ処理がありません。
   - 一時的なネットワークエラーでタスク全体が失敗し、手動での再実行が必要です。

4. **キャンセル機能の欠如**
   - すべての AI Agent でキャンセル機能がなく、誤って開始したタスクを停止できません。
   - 不要な処理がリソースを消費し続け、コストが増加します。

5. **タイムアウト処理の不統一**
   - Deep Research / Patent Search にはタイムアウト処理がなく、長時間実行タスクがリソースを占有する可能性があります。

### 1.2 目的

Job/Queue 管理機能を導入し、以下を実現します：

1. **非同期バックグラウンドタスクの永続化**
   - Redis を使用してタスク状態、チャット履歴、進捗情報を永続化
   - サーバー再起動時でもタスクを継続可能

2. **水平スケーラビリティの実現**
   - 複数の AI Agent Server インスタンスで同じタスクキューを共有
   - トラフィック増加に対応した負荷分散

3. **信頼性の向上**
   - 自動リトライ処理による一時的な障害からの復旧
   - タスクキャンセル機能による不要な処理の停止

4. **運用性の向上**
   - タスクの優先度制御、並行実行数の制限
   - エラーハンドリングの強化

### 1.3 スコープ

本要件定義では、以下の 6 種類の AI Agent すべてを対象とします：

- **CHAT_AI**: 通常のチャット AI
- **DEEP_RESEARCH**: 化学市場の Deep Research 調査
- **PATENT_SEARCH**: 特許検索式作成
- **PATENT_WORD_SEARCH**: 特許ワード検索
- **PATENT_STRUCTURE_TABLE**: 特許の構成表作成
- **PATENT_CLEARANCE**: 特許クリアランス

---

## 2. 現状の課題

### 2.1 タスクの永続化が不十分（重大な課題）

**問題**:
- AI Agent Server のメモリストア（`_task_store`, `_running_tasks`, `_hearing_sessions`）は揮発性
- サーバー再起動時にチャット履歴が消失（Deep Research、Patent Word Search）
- 進行中のタスクが中断される

**影響**:
- ユーザーが最初からやり直しを強いられる
- ユーザー体験の著しい低下
- サポートコストの増加（月 5 件の問い合わせ）

**現状の対処**:
- タスク未存在時の自動再作成（暫定対処）
- ✅ サーバー再起動時でも対話を継続可能
- ❌ チャット履歴は失われる
- ❌ スケーラビリティの問題は未解決

### 2.2 水平スケーリングが不可能（重大な課題）

**問題**:
- メモリストアがインスタンスごとに独立
- 複数の AI Agent Server インスタンスを起動できない

**影響**:
- ロードバランサーによる負荷分散が不可能
- 将来的なトラフィック増加に対応できない
- 単一障害点（Single Point of Failure）のリスク

### 2.3 リトライ処理の不足（重大な課題）

**問題**:
- Deep Research、Patent Search、Patent Structure Table、Patent Clearance にリトライ処理なし
- Patent Word Search は接続リトライのみ（最大 3 回、1 秒間隔）で、検索処理自体のリトライなし

**影響**:
- 一時的なネットワークエラーでタスク全体が失敗
- 手動での再実行が必要
- ユーザー体験の低下

### 2.4 キャンセル機能の欠如（中程度の課題）

**問題**:
- すべての AI Agent でキャンセル機能なし

**影響**:
- 誤って開始したタスクを停止できない
- 不要な処理がリソースを消費し続ける
- コスト増加（Azure OpenAI API、MCP Server 呼び出し）

### 2.5 タイムアウト処理の不統一（中程度の課題）

**問題**:
- Deep Research: タイムアウトなし（無限に実行される可能性）
- Patent Search: タイムアウトなし
- Patent Word Search: 30 秒タイムアウト（AI Agent Server 接続のみ）
- Patent Structure Table / Patent Clearance: 300 秒タイムアウト（MCP Server 呼び出しのみ）

**影響**:
- 長時間実行タスクがリソースを占有
- デッドロック状態になる可能性

### 2.6 エラーハンドリングの不足（中程度の課題）

**問題**:
- MCP Server 依存のタスク（Patent Structure Table、Patent Clearance）でエラー時の再実行機能なし
- BigQuery / PostgreSQL エラー時のフォールバック処理なし

**影響**:
- 外部サービスの障害で全体が停止
- 手動での調査・再実行が必要

### 2.7 監視・可観測性の不足（低優先度の課題）

**問題**:
- タスクの実行時間、成功率、失敗率の監視機能なし
- ログが散在（System Server、AI Agent Server、MCP Server）

**影響**:
- 問題の早期発見が困難
- パフォーマンスボトルネックの特定が難しい
- 運用負荷の増加

---

## 3. 機能要件

### FR1: タスクの永続化

**要件**:
- すべての AI Agent のタスク情報を Redis に永続化すること
- サーバー再起動時でもタスク状態を復元できること
- チャット履歴、進捗情報、中間結果を保持すること

**対象データ**:
- タスク ID、Thread ID、User ID
- タスクステータス（waiting, active, completed, failed, cancelled）
- チャット履歴（Deep Research、Patent Word Search）
- 進捗情報（フェーズ、進捗率、メッセージ）
- 中間結果（ヒアリング結果、指示結果、調査結果等）
- 最終結果（レポート、検索結果、対比表等）

**TTL 設定**:
- 完了したタスク: 7 日間保持
- 失敗したタスク: 3 日間保持
- 実行中のタスク: 無期限（完了または失敗まで）

### FR2: Job/Queue イング

**要件**:
- BullMQ を使用してタスクをキューに登録すること
- System Server が Producer、AI Agent Server が Consumer となること
- 各 AI Agent 専用のキューを作成すること

**キュー定義**:
- `chat-ai-queue`: Chat AI タスク
- `deep-research-queue`: Deep Research タスク
- `patent-search-queue`: Patent Search タスク
- `patent-word-search-queue`: Patent Word Search タスク
- `patent-structure-table-queue`: Patent Structure Table タスク
- `patent-clearance-queue`: Patent Clearance タスク

### FR3: リトライ処理

**要件**:
- タスク実行失敗時に自動的にリトライすること
- 指数バックオフ（Exponential Backoff）を使用すること
- リトライ回数の上限を設定すること

**リトライ設定**:
- 最大リトライ回数: 3 回
- バックオフ戦略: 指数バックオフ
  - 1 回目: 1 秒後
  - 2 回目: 2 秒後
  - 3 回目: 4 秒後
- リトライ対象エラー:
  - ネットワークエラー
  - タイムアウトエラー
  - 外部 API エラー（Azure OpenAI API、MCP Server）
  - BigQuery / PostgreSQL エラー

**リトライ除外エラー**:
- バリデーションエラー
- 認証エラー
- ユーザー起因のエラー（不正なパラメータ等）

### FR4: タスクのキャンセル

**要件**:
- 実行中のタスクをキャンセルできること
- キャンセルリクエストを受け付けた後、適切にクリーンアップすること
- キャンセル後のタスクステータスを `cancelled` に更新すること

**キャンセル方法**:
- Frontend → System Server: `DELETE /api/tasks/:taskId/cancel`
- System Server → BullMQ: `job.remove()` または `job.discard()`
- Worker: キャンセルシグナルを検知してタスクを中断

**クリーンアップ処理**:
- Redis からタスクデータを削除（または cancelled ステータスで保持）
- PostgreSQL の Task テーブルを更新（status: cancelled）
- リソース解放（メモリ、ファイル等）

### FR5: タスクの優先度制御

**要件**:
- タスクに優先度を設定できること
- 高優先度タスクを優先的に処理すること

**優先度レベル**:
- `high`: 10（最優先）
- `normal`: 5（デフォルト）
- `low`: 1（低優先度）

**使用例**:
- ユーザーが明示的に「急ぎ」と指定した場合: `high`
- 通常のタスク: `normal`
- バックグラウンド集計処理: `low`

### FR6: 並行実行数の制限

**要件**:
- 各キューの並行実行数（Concurrency）を制限すること
- リソース不足を防ぐこと

**並行実行数設定**:
- `chat-ai-queue`: 5
- `deep-research-queue`: 2（長時間実行のため少なめ）
- `patent-search-queue`: 3
- `patent-word-search-queue`: 3
- `patent-structure-table-queue`: 2（MCP Server 依存）
- `patent-clearance-queue`: 2（MCP Server 依存）

**動的調整**:
- サーバーリソース（CPU、メモリ）に応じて動的に調整可能

---

## 4. 非機能要件

### NFR1: スケーラビリティ（水平スケーリング対応）

**要件**:
- 複数の AI Agent Server インスタンスでタスクキューを共有できること
- インスタンス数を増やすことで処理性能が向上すること

**目標**:
- AI Agent Server を 1 → 3 インスタンスに増やした場合、処理スループットが 2.5 倍以上になること

### NFR2: 可用性

**要件**:
- Redis の永続化設定（RDB / AOF）により、Redis 再起動時でもデータを復元できること
- Redis ダウン時も System Server が停止しないこと（エラーハンドリング）

**目標**:
- サービス可用性: 99.9%
- Redis ダウンタイム: 月 1 回未満

### NFR3: パフォーマンス

**要件**:
- タスク登録のレイテンシが低いこと
- タスク取得のレイテンシが低いこと

**目標**:
- タスク登録レイテンシ: < 100ms（99 percentile）
- タスク取得レイテンシ: < 10ms（99 percentile）
- タスク実行開始までの遅延: < 500ms（キュー待ち時間を含む）

### NFR4: 保守性

**要件**:
- 既存の Frontend / Backend API は維持すること（互換性）
- PostgreSQL の既存 Task テーブルは残すこと（互換性）
- 段階的移行が可能であること（フィーチャーフラグ）

**互換性保証**:
- ✅ Frontend の API エンドポイントは変更なし
- ✅ PostgreSQL の Task テーブルは引き続き使用（最終結果の保存）
- ✅ フィーチャーフラグ（`USE_JOB_QUEUE`）で新旧実装を切り替え可能

---

## 5. 対象 AI Agent

本機能は、以下のすべての AI Agent に適用します：

### 5.1 CHAT_AI（通常のチャット AI）

- **現状**: 同期処理、短時間実行
- **Job/Queue 化の目的**: 統一性の確保、将来的な拡張に備える
- **優先度**: 低（他の AI Agent 適用後）

### 5.2 DEEP_RESEARCH（Deep Research 調査）

- **現状**: 非同期処理（FastAPI BackgroundTasks）、SSE 使用、長時間実行（数分〜数十分）
- **課題**: チャット履歴の永続化が不十分、リトライ処理なし
- **Job/Queue 化の目的**: チャット履歴の保存・復元、リトライ処理、キャンセル機能
- **優先度**: 最優先

### 5.3 PATENT_SEARCH（特許検索式作成）

- **現状**: 同期処理、短時間実行（数秒）
- **Job/Queue 化の目的**: 将来的な拡張に備える、非同期化
- **優先度**: 中

### 5.4 PATENT_WORD_SEARCH（特許ワード検索）

- **現状**: 非同期処理（`asyncio.create_task`）、SSE 使用、メモリベースのタスクストア
- **課題**: タスクストアが揮発性、検索処理自体のリトライなし
- **Job/Queue 化の目的**: タスクストアの永続化、リトライ処理の強化、キャンセル機能
- **優先度**: 最優先

### 5.5 PATENT_STRUCTURE_TABLE（特許構成表作成）

- **現状**: 同期処理、MCP Server 依存、タイムアウト 300 秒
- **課題**: 長時間ブロッキング、リトライ処理なし
- **Job/Queue 化の目的**: 非同期化、リトライ処理、タイムアウト処理の改善
- **優先度**: 高

### 5.6 PATENT_CLEARANCE（特許クリアランス）

- **現状**: 同期処理、MCP Server 依存、タイムアウト 300 秒、対象特許数によって処理時間が変動
- **課題**: 長時間ブロッキング、リトライ処理なし、大量特許の分割処理未対応
- **Job/Queue 化の目的**: 非同期化、リトライ処理、バッチ処理（大量特許の分割処理）
- **優先度**: 高

---

## 6. 技術選定

### 6.1 Job/Queue 管理ライブラリ: BullMQ（Node.js / Redis）

**選定理由**:
- System Server（Node.js / Hono）で統一管理できる
- 成熟したライブラリで機能が豊富（リトライ、優先度、並行実行数制限等）
- Bull Board による管理 UI が利用可能（将来的に導入）
- AI Agent Server は HTTP エンドポイントのみ提供すればよい

**代替案**:
- Celery（Python / Redis）: AI Agent Server 側で管理する場合に適しているが、System Server との連携が複雑化
- 軽量自作（Redis 直接利用）: シンプルだが、機能が限定的

### 6.2 タスクデータの永続化先: Redis（RDB / AOF 有効化）

**選定理由**:
- 高速なメモリベースストレージ
- TTL による自動クリーンアップ機能
- RDB / AOF による永続化オプション
- 既存の Docker Compose 設定に追加しやすい

**永続化設定**:
- **RDB（Redis Database）**: 15 分ごとにスナップショット保存
  ```conf
  save 900 1      # 15分で1回以上の変更があれば保存
  save 300 10     # 5分で10回以上の変更があれば保存
  save 60 10000   # 1分で10000回以上の変更があれば保存
  ```
- **AOF（Append Only File）**: 毎秒同期
  ```conf
  appendonly yes
  appendfsync everysec
  ```

**代替案**:
- PostgreSQL（既存 DB 拡張）: 追加インフラ不要だが、リアルタイム性が劣る
- ハイブリッド（Redis + PostgreSQL）: 最適だが実装が複雑

---

## 7. 制約条件

### 7.1 既存 API の互換性維持

**制約**:
- Frontend の API エンドポイントは変更しないこと
- System Server の統合 API（`POST /threads/:threadId/messages`）は維持すること

**対応**:
- 内部実装のみを Job/Queue 化し、API インターフェースは変更しない

### 7.2 PostgreSQL の既存 Task テーブルの維持

**制約**:
- PostgreSQL の既存 Task テーブル（DeepResearchTask、PatentSearchTask 等）は残すこと
- 最終結果は引き続き PostgreSQL に保存すること

**対応**:
- Redis: 実行中のタスク情報、チャット履歴、進捗情報を保存
- PostgreSQL: 最終結果、タスク基本情報を保存（既存の設計を維持）

### 7.3 開発期間

**制約**:
- 開発期間は 3〜4 週間以内とすること

**対応**:
- 段階的移行（フィーチャーフラグ）により、リスクを最小化
- Phase ごとに分割して実装

### 7.4 監視機能の優先度

**制約**:
- 監視機能（ダッシュボード、メトリクス収集、アラート通知）は最小限とすること
- 将来的に拡張可能な設計とすること

**対応**:
- Phase 1 では Job/Queue 機能のみ実装
- Bull Board 等の管理 UI は将来のタスクとして残す

---

## 8. 導入優先度

### 8.1 導入方針

**方針**: 全 AI Agent（6 種類すべて）に対して Job/Queue 管理機能を導入

**理由**:
- すべての AI Agent で統一的なタスク管理を実現
- 将来的な拡張・保守が容易
- 一貫性のあるアーキテクチャ

### 8.2 実装優先度（Phase 別）

#### Phase 1: インフラ準備（必須）
- Redis コンテナの追加（Docker Compose）
- Redis 永続化設定（RDB / AOF）
- BullMQ 統合基盤の実装

**期間**: 1〜2 日

#### Phase 2: 最優先 AI Agent への適用
- **Deep Research**: 非同期・SSE 維持、チャット履歴永続化
- **Patent Word Search**: 非同期・SSE 維持、メモリストア削除

**期間**: 5〜7 日

#### Phase 3: 高優先度 AI Agent への適用
- **Patent Structure Table**: 同期→非同期化、MCP Server 呼び出しを Worker に移行
- **Patent Clearance**: 同期→非同期化、大量特許のバッチ処理対応
- **Patent Search**: 同期→非同期化、Job 化

**期間**: 7〜10 日

#### Phase 4: 低優先度 AI Agent への適用
- **Chat AI**: 短時間処理だが統一性のため Job 化

**期間**: 1〜2 日

#### Phase 5: テスト・デバッグ
- 単体テスト、統合テスト、負荷テスト

**期間**: 3〜4 日

**合計期間**: 約 3〜4 週間

---

## 9. 成功基準

### 9.1 機能面の成功基準

- ✅ すべての AI Agent でタスクが Job/Queue として管理されている
- ✅ サーバー再起動後もチャット履歴が保持される（Deep Research、Patent Word Search）
- ✅ タスク実行失敗時に自動的にリトライされる（最大 3 回）
- ✅ 実行中のタスクをキャンセルできる
- ✅ タスクの優先度制御が機能している
- ✅ 並行実行数の制限が機能している

### 9.2 非機能面の成功基準

- ✅ 複数の AI Agent Server インスタンスで同じタスクキューを共有できる
- ✅ タスク登録レイテンシが 100ms 以内（99 percentile）
- ✅ タスク取得レイテンシが 10ms 以内（99 percentile）
- ✅ Redis 再起動後もタスクデータが復元される
- ✅ 既存の Frontend / Backend API は変更なく動作する

### 9.3 ユーザー体験の成功基準

- ✅ サーバー再起動時でもユーザーが対話を継続できる
- ✅ 一時的なエラーでタスクが失敗しない（リトライにより復旧）
- ✅ 誤って開始したタスクをキャンセルできる
- ✅ タスクの実行状態をリアルタイムで確認できる（SSE）

### 9.4 運用面の成功基準

- ✅ Redis の永続化設定により、データ損失リスクが最小化されている
- ✅ フィーチャーフラグにより、新旧実装を切り替え可能
- ✅ エラーログが適切に出力され、問題の調査が容易
- ✅ 開発期間 3〜4 週間以内に完了

---

## 10. 関連ドキュメント

- [タスクストア永続化 改善計画](../spec-driven-dev/common/task-store.md)
- [Job/Queue 管理機能 設計書](../spec-driven-dev/common/job-que-manage.md)（本要件定義書に基づき作成）

---

**最終更新日**: 2025-11-13
**作成者**: AI Development Team
**バージョン**: 1.0
