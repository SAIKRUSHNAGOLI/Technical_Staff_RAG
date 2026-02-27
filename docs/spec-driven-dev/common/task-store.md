# タスクストア永続化 改善計画

## 概要

AI Agent Serverの各タスク（特許ワード検索、Deep Researchなど）は、現在メモリ上の辞書型データストア（`_task_store`）で管理されています。この揮発性ストレージの課題を解決し、サーバー再起動時でもタスク状態を保持できるよう、タスクストアを永続化する改善計画です。

---

## 1. 現状の課題

### 1.1 メモリベースのタスクストアの問題点

**現在の実装:**

```python
# ai-agent-server/services/patent_word_search_service.py

# グローバル状態管理（メモリ上の辞書）
_task_store: Dict[str, Dict[str, Any]] = {}

def create_task(task_id: str, thread_id: str, user_id: str, user_message: str):
    task = {
        "task_id": task_id,
        "thread_id": thread_id,
        "user_id": user_id,
        "status": "HEARING",
        "chat_history": ChatHistory(),  # メモリ上のオブジェクト
        "keywords": [],
        # ...
    }
    _task_store[task_id] = task
    return task
```

**問題点:**

1. **サーバー再起動時のデータ消失**
   - AI Agent Serverが再起動されると、すべてのタスク情報が失われる
   - ユーザーの対話履歴（`chat_history`）が消失
   - 進行中のタスクが中断される

2. **スケーラビリティの制限**
   - 複数のAI Agent Serverインスタンスを起動できない（タスクストアがインスタンスごとに独立）
   - 水平スケーリングが不可能

3. **データの一貫性**
   - System ServerのDB（PostgreSQL）とAI Agent Serverのメモリストアでタスク情報が二重管理
   - データ不整合のリスク

4. **障害復旧の困難さ**
   - プロセスクラッシュ時に復旧不可能
   - 手動での再実行が必要

### 1.2 現在の暫定対処

**2025年10月15日実装の対処法:**

```python
# タスクが見つからない場合の自動再作成
task = get_task(task_id)
if not task:
    logger.warning(f"Task not found in memory store, recreating: {task_id}")
    task = create_task(task_id, thread_id, user_id, user_message)
```

**効果:**
- ✅ サーバー再起動時でも対話を継続可能
- ✅ ユーザー体験への影響を最小化

**限界:**
- ❌ チャット履歴は失われる（AIが再度質問する必要がある）
- ❌ タスクの中間状態は復元できない
- ❌ スケーラビリティの問題は未解決

---

## 2. 目指す状態

### 2.1 永続化されたタスクストア

```
┌─────────────────────┐
│ AI Agent Server #1  │
│                     │
│  ┌──────────────┐   │         ┌──────────────┐
│  │  Service層   │◄──┼────────►│    Redis     │
│  └──────────────┘   │         │  (永続化層)   │
└─────────────────────┘         │              │
                                │ - タスク状態  │
┌─────────────────────┐         │ - チャット履歴│
│ AI Agent Server #2  │         │ - 検索結果    │
│                     │         │ - TTL管理     │
│  ┌──────────────┐   │         └──────────────┘
│  │  Service層   │◄──┼────────►        ▲
│  └──────────────┘   │                  │
└─────────────────────┘                  │
                                         │
                              ┌──────────▼──────┐
                              │   PostgreSQL    │
                              │  (System Server) │
                              │                 │
                              │ - タスク基本情報 │
                              │ - 最終結果       │
                              └─────────────────┘
```

### 2.2 期待される効果

1. **サーバー再起動時の状態保持**
   - チャット履歴を含むすべてのタスク情報を保持
   - シームレスな復旧

2. **水平スケーリング対応**
   - 複数のAI Agent Serverインスタンスで同じタスクストアを共有
   - ロードバランサーによる負荷分散が可能

3. **障害復旧の容易化**
   - プロセスクラッシュ時も自動復旧
   - タスクの継続実行が可能

4. **データの一貫性向上**
   - 単一の信頼できるデータソース
   - System ServerのDBとの同期が明確化

---

## 3. 解決策の選択肢

### 3.1 解決策A: Redis永続化（推奨）

**実装イメージ:**

```python
# ai-agent-server/infrastructure/redis_task_store.py

import redis
import json
from typing import Dict, Any, Optional

class RedisTaskStore:
    def __init__(self, redis_url: str):
        self.redis_client = redis.Redis.from_url(
            redis_url,
            decode_responses=True
        )

    def create_task(self, task_id: str, task_data: Dict[str, Any]) -> None:
        """タスクをRedisに保存"""
        key = f"task:{task_id}"
        # ChatHistoryをシリアライズ
        serialized_data = self._serialize_task(task_data)
        self.redis_client.setex(
            key,
            86400,  # TTL: 24時間
            json.dumps(serialized_data)
        )

    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """タスクをRedisから取得"""
        key = f"task:{task_id}"
        data = self.redis_client.get(key)
        if data:
            return self._deserialize_task(json.loads(data))
        return None
```

**メリット:**
- ✅ 高速なRead/Write（メモリベース）
- ✅ TTLによる自動クリーンアップ
- ✅ 永続化オプション（RDB/AOF）
- ✅ スケーラビリティ（Redis Cluster）
- ✅ 既存のDockerインフラに追加しやすい

**デメリット:**
- ❌ 新しいインフラストラクチャが必要
- ❌ メモリコスト
- ❌ Redisの運用知識が必要

**推奨理由:**
- タスクストアには一時的なデータ（チャット履歴、進行中の状態）が多く、Redisの特性に適している
- TTLで古いタスクを自動削除できる
- 永続化が必要な最終結果はPostgreSQLに保存される（既存設計）

### 3.2 解決策B: PostgreSQL永続化

**メリット:**
- ✅ 既存のインフラストラクチャ（PostgreSQL）を利用
- ✅ 新しいミドルウェア不要
- ✅ ACIDトランザクション

**デメリット:**
- ❌ Redisより低速
- ❌ JSONフィールドのパフォーマンス制限
- ❌ TTL自動削除機能がない
- ❌ AI Agent ServerからPostgreSQLへの直接アクセスが必要

### 3.3 解決策C: ハイブリッドアプローチ（Redis + PostgreSQL）

**メリット:**
- ✅ 最高のパフォーマンス（3層キャッシュ）
- ✅ 高い可用性（複数のバックアップ）

**デメリット:**
- ❌ 複雑な実装
- ❌ データ同期の管理が必要
- ❌ インフラコストが高い

---

## 4. 推奨アプローチ: Redis永続化（解決策A）

### 4.1 選定理由

1. **パフォーマンスと永続化のバランス**
   - メモリベースで高速
   - RDB/AOFで永続化可能

2. **運用の容易性**
   - Docker Composeで簡単に追加
   - 既存のインフラ知識で対応可能

3. **コストパフォーマンス**
   - 追加インフラはRedisのみ
   - PostgreSQLへの変更不要

4. **スケーラビリティ**
   - Redis Clusterで水平スケーリング可能
   - 将来的な拡張に対応

### 4.2 Docker Compose設定

```yaml
# docker-compose.yml

services:
  redis:
    image: redis:7-alpine
    container_name: company-redis
    ports:
      - "6379:6379"
    volumes:
      - redis-data:/data
      - ./redis.conf:/usr/local/etc/redis/redis.conf
    command: redis-server /usr/local/etc/redis/redis.conf
    restart: always
    networks:
      - company-network

volumes:
  redis-data:
    driver: local
```

### 4.3 Redis設定ファイル

```conf
# redis.conf

# 永続化設定
save 900 1      # 15分で1回以上の変更があれば保存
save 300 10     # 5分で10回以上の変更があれば保存
save 60 10000   # 1分で10000回以上の変更があれば保存

# AOF有効化（追加の永続性）
appendonly yes
appendfsync everysec

# メモリ管理
maxmemory 512mb
maxmemory-policy allkeys-lru

# セキュリティ
requirepass your_secure_password_here

# ログ
loglevel notice
logfile /data/redis.log
```

---

## 5. 実装手順

### Phase 1: Redis統合準備（優先度: 高）

**タスク:**

- [ ] Redisコンテナの追加（`docker-compose.yml`）
- [ ] Redis設定ファイルの作成（`redis.conf`）
- [ ] 環境変数の追加（`.env`）
  ```env
  REDIS_URL=redis://redis:6379
  REDIS_PASSWORD=your_secure_password
  ```
- [ ] Pythonパッケージの追加（`pyproject.toml`）
  ```toml
  dependencies = [
      "redis>=5.0.0",
  ]
  ```
- [ ] Redis接続テストの作成

**成果物:**
- Docker環境でRedisが起動
- AI Agent ServerからRedis接続可能

**期間:** 1日

---

### Phase 2: タスクストアのRedis化（優先度: 高）

**タスク:**

- [ ] `infrastructure/task_store.py` の実装
  - [ ] `TaskStore` インターフェース定義
  - [ ] `RedisTaskStore` 実装
  - [ ] `MemoryTaskStore` 実装（フォールバック用）
  - [ ] `get_task_store()` ファクトリ関数
- [ ] シリアライゼーション/デシリアライゼーション実装
  - [ ] ChatHistoryの変換
  - [ ] JSON互換データへの変換
- [ ] インデックス管理の実装
- [ ] TTL設定の実装
- [ ] ユニットテストの作成

**成果物:**
- Redisベースのタスクストア実装
- 既存のメモリストアと互換性のあるインターフェース

**期間:** 3日

---

### Phase 3: サービス層の移行（優先度: 高）

**タスク:**

- [ ] `patent_word_search_service.py` の更新
  - [ ] グローバル`_task_store`を`get_task_store()`に置き換え
  - [ ] タスク操作をTaskStoreインターフェース経由に変更
- [ ] Deep Research サービスの更新（同様の変更）
- [ ] エラーハンドリングの強化
  - [ ] Redis接続エラー時のフォールバック
  - [ ] タイムアウト処理
- [ ] ログ出力の追加
- [ ] 統合テストの作成

**成果物:**
- すべてのサービス層がRedisタスクストアを使用
- Redis接続失敗時もメモリストアで動作可能

**期間:** 2日

---

## 6. コスト分析

### 6.1 インフラコスト

| リソース | 現行 | Redis追加後 | 増分 |
|---------|------|------------|------|
| CPU | 4 cores | 4 cores | 0 |
| メモリ | 8 GB | 8.5 GB | +512 MB |
| ストレージ | 50 GB | 52 GB | +2 GB |
| 月額コスト（AWS） | $150 | $160 | +$10 |

### 6.2 開発工数

| フェーズ | 工数（人日） | 担当 |
|---------|-------------|------|
| Phase 1: Redis統合準備 | 1 | インフラエンジニア |
| Phase 2: タスクストア実装 | 3 | バックエンドエンジニア |
| Phase 3: サービス層移行 | 2 | バックエンドエンジニア |
| Phase 4: フォールバック実装 | 2 | バックエンドエンジニア |
| Phase 5: テスト・デプロイ | 3 | QA + DevOps |
| **合計** | **11人日** | |

**コスト（仮定: 1人日 = $500）:**
- 開発コスト: $5,500

### 6.3 ROI評価

**メリット（定量的）:**

1. **ダウンタイム削減**
   - 現行: サーバー再起動時に全タスク消失（月1回、影響ユーザー平均10人）
   - 改善後: タスク継続、ダウンタイム0
   - 節約: 月10人 × 30分/人 × $50/時 = $250/月 = $3,000/年

2. **サポートコスト削減**
   - 現行: タスク消失による問い合わせ（月5件 × 1時間/件）
   - 改善後: 問い合わせゼロ
   - 節約: 月5時間 × $50/時 = $250/月 = $3,000/年

3. **スケーラビリティ向上**
   - 水平スケーリングが可能になり、将来の成長に対応
   - 推定: 年間$5,000の追加インフラコスト削減

**合計ROI:**
- 年間メリット: $11,000
- 初期投資: $5,500
- ROI: ($11,000 - $170) / $5,500 = 197%
- 投資回収期間: 約6ヶ月

---

## 7. まとめ

### 7.1 推奨事項

**短期（今すぐ実施）:**
- ✅ 現在の暫定対処（タスク自動再作成）を維持
- ✅ Redisインフラの準備開始

**中期（3ヶ月以内）:**
- ✅ Redisタスクストアの実装・デプロイ
- ✅ 本番環境での検証

**長期（6ヶ月以降）:**
- ✅ Redis Clusterへの移行（必要に応じて）
- ✅ マルチリージョン対応

### 7.2 成功基準

- ✅ サーバー再起動後もチャット履歴が保持される
- ✅ 複数のAI Agent Serverインスタンスで同じタスクにアクセス可能
- ✅ タスク取得レスポンスタイムが10ms以内
- ✅ Redis接続失敗時も自動的にフォールバック
- ✅ 運用監視体制が整っている

### 7.3 参考資料

- [Redis公式ドキュメント](https://redis.io/documentation)
- [Redis永続化ガイド](https://redis.io/topics/persistence)
- [Redis Cluster チュートリアル](https://redis.io/topics/cluster-tutorial)
- [Semantic Kernel - ChatHistory](https://github.com/microsoft/semantic-kernel)

---

**最終更新日:** 2025年10月15日
**作成者:** AI Development Team
**バージョン:** 1.0
