# Nginx ルーティング設定 - 要件定義書

## 1. 目的と背景

### 1.1 目的

本プロジェクトでは、複数のマイクロサービス（Frontend、System Server、AI Agent Server、MCP Server）が独立して稼働しています。現在、各サービスは個別の URL で公開されており、以下の課題があります：

- **エンドポイント管理の複雑さ**: 各サービスが独立した URL を持つため、クライアント側で複数のエンドポイントを管理する必要がある
- **セキュリティリスク**: 各サービスが直接インターネットに公開されており、統一的なセキュリティ制御が困難
- **CORS 設定の煩雑さ**: 複数のオリジン間でCORS設定が必要
- **運用管理の負担**: サービスごとの監視、ログ管理、証明書管理が必要

これらの課題を解決するため、**単一の Nginx リバースプロキシ**を導入し、統一エンドポイントからすべてのサービスを公開します。

さらに、本プロジェクトでは**マルチクラウド戦略**を採用します。Google Cloud（Cloud Run）と Azure（Container Apps）の両方に対応することで、以下のメリットを実現します：

- **ベンダーロックインの回避**: 特定のクラウドベンダーへの依存を低減
- **柔軟なクラウド選択**: プロジェクトの要件やコストに応じて最適なクラウドを選択可能
- **リスク分散**: 一方のクラウドで障害が発生した場合の代替手段を確保
- **統一運用**: 同一の Docker イメージと設定で複数のクラウド環境を運用

### 1.2 背景

**現在の構成**:

| サービス | 開発環境URL | 本番環境URL |
|---------|------------|------------|
| Frontend | http://localhost:3333 | https://company-ai-agent-front-741867225250.asia-northeast1.run.app |
| System Server | http://localhost:3755 | https://company-ai-agent-system-server-741867225250.asia-northeast1.run.app |
| AI Agent Server | http://localhost:8222 | https://company-ai-agent-server-741867225250.asia-northeast1.run.app |
| MCP Server | http://localhost:8030 | https://company-ai-agent-mcp-server-741867225250.asia-northeast1.run.app (内部サービス) |

**目標構成**:

| パス | 転送先サービス | 説明 |
|------|---------------|------|
| `/` | Frontend | React SPA（静的ファイル） |
| `/api/system/*` | System Server | メインAPI（認証、Thread管理等） |
| `/api/ai/*` | AI Agent Server | AI処理API（Deep Research、特許分析等） |
| `/api/mcp/*` | MCP Server | **非公開**（AI Agent Serverからのみアクセス可） |

**統一ドメイン**: `https://company-ai-agent.crowdchem.info`

---

## 2. 機能要件

### 2.1 パスベースルーティング

#### FR-001: Frontend へのルーティング
- **要件**: ルートパス `/` およびサブパス（`/deep-research/*`, `/patent-search/*` 等）へのリクエストを Frontend サービスに転送する
- **詳細**:
  - React Router の SPA ルーティングに対応（すべてのパスを `index.html` にフォールバック）
  - 静的アセット（CSS、JS、画像等）の配信
  - gzip 圧縮による転送量削減
- **優先度**: 高

#### FR-002: System Server へのルーティング
- **要件**: `/api/system/*` へのリクエストを System Server（ポート 3755）に転送する
- **詳細**:
  - パスの書き換え: `/api/system/users/me` → System Server の `/users/me`
  - WebSocket/SSE 接続のサポート（Deep Research 進行状況ストリーム用）
  - プロキシヘッダーの適切な設定（`X-Real-IP`, `X-Forwarded-For`, `X-Forwarded-Proto`）
- **優先度**: 高

#### FR-003: AI Agent Server へのルーティング
- **要件**: `/api/ai/*` へのリクエストを AI Agent Server（ポート 8222）に転送する
- **詳細**:
  - パスの書き換え: `/api/ai/deep-research/execute` → AI Agent Server の `/deep-research/execute`
  - 大容量リクエストのサポート（特許PDF アップロード用、最大 10MB）
  - タイムアウト設定（AI 処理の長時間実行に対応、最大 300 秒）
- **優先度**: 高

#### FR-004: MCP Server へのアクセス制御
- **要件**: MCP Server は外部から直接アクセス不可とし、AI Agent Server からのみアクセス可能にする
- **詳細**:
  - Nginx では `/api/mcp/*` へのリクエストを拒否（403 Forbidden）
  - Docker ネットワーク内では AI Agent Server → MCP Server の内部通信を許可
  - 開発環境でも同様の制限を適用
- **優先度**: 高

### 2.2 静的ファイル配信

#### FR-005: 静的アセットのキャッシュ制御
- **要件**: 静的アセット（CSS、JS、画像、フォント）に適切なキャッシュヘッダーを設定する
- **詳細**:
  - バージョン付きアセット（例: `main.abc123.js`）: `Cache-Control: public, max-age=31536000, immutable`（1年）
  - HTML ファイル: `Cache-Control: no-cache`（常に最新を確認）
  - 画像・フォント: `Cache-Control: public, max-age=2592000`（30日）
- **優先度**: 中

#### FR-006: gzip 圧縮
- **要件**: テキストベースのコンテンツ（HTML、CSS、JS、JSON）を gzip 圧縮して配信する
- **詳細**:
  - 圧縮対象: `text/plain`, `text/css`, `application/json`, `application/javascript`, `text/xml`, `application/xml+rss`
  - 最小圧縮サイズ: 256 バイト
  - 圧縮レベル: 6（バランス型）
- **優先度**: 中

### 2.3 CORS 設定

#### FR-007: CORS ヘッダーの集中管理
- **要件**: Nginx で統一的に CORS ヘッダーを設定し、各バックエンドサービスの CORS 設定を簡素化する
- **詳細**:
  - 許可オリジン: `https://company-ai-agent.crowdchem.info`（本番）、`http://localhost`（開発）
  - 許可メソッド: `GET, POST, PUT, PATCH, DELETE, OPTIONS`
  - 許可ヘッダー: `Content-Type, Authorization, X-User-Id, Accept, Cache-Control`
  - クレデンシャル: `true`（Cookie 送信を許可）
  - Preflight リクエストのキャッシュ: 3600 秒
- **優先度**: 高

### 2.4 SSE（Server-Sent Events）対応

#### FR-008: SSE ストリーミングのサポート
- **要件**: Deep Research 進行状況ストリーム（`/api/system/deep-research/:threadId/progress/stream`）で SSE 接続をサポートする
- **詳細**:
  - `proxy_buffering off` でバッファリングを無効化
  - `proxy_cache off` でキャッシュを無効化
  - `proxy_read_timeout 3600s` で長時間接続を許可（最大1時間）
  - `Content-Type: text/event-stream` の適切な処理
- **優先度**: 高

### 2.5 マルチクラウド対応

#### FR-009: クラウドプラットフォームの選択可能性
- **要件**: Google Cloud（Cloud Run）と Azure（Container Apps）の両方で動作する nginx リバースプロキシを提供する
- **詳細**:
  - **環境変数による切り替え**: `CLOUD_PROVIDER` 環境変数で実行環境を指定（`gcp` / `azure` / `local`）
  - **統一Docker イメージ**: 同一の Docker イメージで全環境に対応
  - **クラウド固有設定の自動適用**:
    - GCP モード: Cloud Run の `.run.app` URL、HTTPS プロキシ設定を適用
    - Azure モード: Container Apps の内部FQDN（`.internal.japaneast.azurecontainerapps.io`）、HTTP プロキシ設定を適用
    - Local モード: Docker Compose のサービス名解決、HTTP プロキシ設定を適用
  - **起動時バリデーション**: 各環境に必要な環境変数が設定されているか自動チェック
  - **エラーハンドリング**: 設定エラー時は明確なエラーメッセージを出力し起動を中断
- **優先度**: 高

---

## 3. 非機能要件

### 3.1 パフォーマンス

#### NFR-001: レスポンスタイム
- **要件**: Nginx 経由のリクエストは、直接アクセスと比較して 10ms 以内の遅延に抑える
- **測定方法**: 開発環境でベンチマークツール（Apache Bench、wrk）を使用して測定
- **優先度**: 中

#### NFR-002: スループット
- **要件**: 最低 1000 req/sec の同時リクエストを処理できる
- **詳細**:
  - Worker プロセス数: CPU コア数に応じて自動設定（`worker_processes auto`）
  - Worker 接続数: 1024
  - Keepalive タイムアウト: 65 秒
- **優先度**: 中

#### NFR-003: 転送量の最適化
- **要件**: gzip 圧縮により転送量を 50% 以上削減する
- **測定方法**: ブラウザの Network タブで圧縮前後のサイズを比較
- **優先度**: 低

### 3.2 セキュリティ

#### NFR-004: SSL/TLS 暗号化
- **要件**: すべての通信を HTTPS で暗号化する
- **詳細**:
  - 開発環境: 自己署名証明書（HTTP でも可）
  - 本番環境: Google Cloud Run の管理証明書を使用
  - TLS バージョン: TLS 1.2 以上
  - 暗号スイート: Modern 互換（ECDHE + AES-GCM 優先）
- **優先度**: 高

#### NFR-005: セキュリティヘッダー
- **要件**: 主要なセキュリティヘッダーを設定する
- **詳細**:
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: SAMEORIGIN`
  - `X-XSS-Protection: 1; mode=block`
  - `Referrer-Policy: strict-origin-when-cross-origin`
  - `Content-Security-Policy`: Frontend の Swagger UI に対応した設定
  - `Strict-Transport-Security: max-age=31536000; includeSubDomains`（本番のみ）
- **優先度**: 高

#### NFR-006: レート制限
- **要件**: DDoS 攻撃を防ぐため、IP アドレスごとにリクエストレート制限を設定する
- **詳細**:
  - API エンドポイント（`/api/*`）: 10 req/sec per IP
  - Frontend（`/`）: 50 req/sec per IP
  - バースト許容: 各制限の 2 倍まで
  - 超過時のレスポンス: `429 Too Many Requests`
- **優先度**: 中

#### NFR-007: MCP Server のアクセス制御
- **要件**: MCP Server は AI Agent Server からのみアクセス可能にする
- **詳細**:
  - Nginx で `/api/mcp/*` へのリクエストを拒否
  - Docker ネットワーク内での内部通信のみ許可
  - MCP Server の認証方式: IP 制限（`ALLOWED_IPS_STR` に AI Agent Server の IP を追加）
- **優先度**: 高

### 3.3 可用性

#### NFR-008: ヘルスチェック
- **要件**: Nginx 自体のヘルスチェックエンドポイントを提供する
- **詳細**:
  - エンドポイント: `/health`（nginx 固有）
  - レスポンス: `200 OK` + `{"status": "healthy"}`
  - Cloud Run のヘルスチェックで使用
- **優先度**: 高

#### NFR-009: エラーハンドリング
- **要件**: バックエンドサービスがダウンした場合、適切なエラーページを表示する
- **詳細**:
  - 502 Bad Gateway: カスタムエラーページ（`/usr/share/nginx/html/502.html`）
  - 503 Service Unavailable: カスタムエラーページ（`/usr/share/nginx/html/503.html`）
  - 504 Gateway Timeout: カスタムエラーページ（`/usr/share/nginx/html/504.html`）
- **優先度**: 中

#### NFR-010: ログ管理
- **要件**: アクセスログとエラーログを適切に記録する
- **詳細**:
  - アクセスログ形式: JSON 形式（`$remote_addr`, `$request`, `$status`, `$request_time`, `$upstream_response_time` を含む）
  - エラーログレベル: `warn`（開発環境は `debug`）
  - ログ出力先: `stdout`/`stderr`（Cloud Run のログと統合）
- **優先度**: 中

### 3.4 スケーラビリティ

#### NFR-011: 水平スケーリング
- **要件**: Cloud Run の自動スケーリングに対応する
- **詳細**:
  - ステートレスな設計（Nginx 自体に状態を持たない）
  - セッション管理は System Server で実施（JWT トークン）
  - 最小インスタンス数: 1
  - 最大インスタンス数: 10
- **優先度**: 中

---

## 4. 対象環境

### 4.1 開発環境

**プラットフォーム**: Docker Compose

**構成**:
- Nginx サービスを `docker-compose.yml` に追加
- ポート: `80:80`（HTTP のみ）
- ネットワーク: `app-network`（既存）
- 依存サービス: `frontend`, `system-server`, `ai-agent-server`

**設定ファイル**:
- `nginx/nginx.conf`: Nginx のメイン設定
- `nginx/Dockerfile`: Nginx コンテナのビルド設定

**アクセス URL**:
- `http://localhost/` → Frontend
- `http://localhost/api/system/*` → System Server
- `http://localhost/api/ai/*` → AI Agent Server

### 4.2 本番環境（Google Cloud）

**プラットフォーム**: Google Cloud Run

**構成**:
- Nginx を独立した Cloud Run サービスとしてデプロイ
- リージョン: `asia-northeast1`
- CPU: 1000m（1 vCPU）
- メモリ: 512Mi
- 最小インスタンス数: 1
- 最大インスタンス数: 10
- リクエストタイムアウト: 300 秒

**ドメイン設定**:
- カスタムドメイン: `https://company-ai-agent.crowdchem.info`
- SSL/TLS 証明書: Google 管理証明書（自動更新）

**Cloud Build**:
- トリガー: `master` ブランチへの push（`nginx/*` パス変更時）
- ビルドファイル: `infra/cloud-build/cloudbuild-nginx.yaml`
- Artifact Registry: `asia-northeast1-docker.pkg.dev/aiproduct-crowdchem/cloud-run-source-deploy/nginx`

**環境変数**:
```bash
CLOUD_PROVIDER=gcp
PORT=8080
GCP_FRONTEND_URL=https://company-ai-agent-front-741867225250.asia-northeast1.run.app
GCP_SYSTEM_SERVER_URL=https://company-ai-agent-system-server-741867225250.asia-northeast1.run.app
GCP_AI_AGENT_SERVER_URL=https://company-ai-agent-server-741867225250.asia-northeast1.run.app
```

**特徴**:
- Cloud Run サービス間の通信は公開 URL（`*.run.app`）経由で HTTPS 接続
- Google 管理証明書による自動 SSL/TLS 対応

### 4.3 本番環境（Azure）

**プラットフォーム**: Azure Container Apps

**構成**:
- Nginx を独立した Container App としてデプロイ
- リージョン: `japaneast`
- CPU: 1.0 コア
- メモリ: 512Mi
- 最小レプリカ数: 1
- 最大レプリカ数: 10

**Container Apps Environment**:
- 環境名: `company-env`
- Container App 名: `company-nginx`
- Ingress: External（外部公開）
- ターゲットポート: 8080

**Azure Container Registry**:
- レジストリ名: `companyregistry`
- ログインサーバー: `companyregistry.azurecr.io`

**Azure Pipelines**:
- トリガー: `master` ブランチへの push（`nginx/*` パス変更時）
- パイプラインファイル: `infra/azure-pipelines/build-and-deploy-nginx.yml`

**環境変数**:
```bash
CLOUD_PROVIDER=azure
PORT=8080
AZURE_FRONTEND_URL=company-frontend.internal.japaneast.azurecontainerapps.io:3333
AZURE_SYSTEM_SERVER_URL=company-system-server.internal.japaneast.azurecontainerapps.io:3755
AZURE_AI_AGENT_SERVER_URL=company-ai-agent-server.internal.japaneast.azurecontainerapps.io:8222
```

**特徴**:
- Container Apps 内部通信は内部 FQDN（`*.internal.japaneast.azurecontainerapps.io`）経由で HTTP 接続
- Azure DNS リゾルバー（168.63.129.16）を使用

---

## 5. 制約事項

### 5.1 技術的制約

#### C-001: コンテナポート制限（共通）
- Google Cloud Run / Azure Container Apps では、コンテナは `PORT` 環境変数で指定されたポートをリッスンする必要がある
- 通常、`PORT=8080` が設定される
- Nginx の設定では、`listen ${PORT}` または `listen 8080` を使用

#### C-002: サービス間通信の違い（クラウド依存）
- **Google Cloud Run**: サービス間の通信は公開 URL（`*.run.app`）を経由し、HTTPS 接続を使用
  - 内部プライベートネットワークは使用できない
  - Nginx から各サービスへのプロキシは、公開 URL を使用
- **Azure Container Apps**: サービス間の通信は内部 FQDN（`*.internal.japaneast.azurecontainerapps.io`）を経由し、HTTP 接続を使用
  - Container Apps Environment 内の内部通信
  - Azure DNS リゾルバー（168.63.129.16）を使用

#### C-003: SSE 接続の制限（共通）
- Google Cloud Run / Azure Container Apps では、リクエストタイムアウトは最大 3600 秒（1時間）
- SSE ストリーミングは、この時間内に完了する必要がある
- 長時間の接続が必要な場合は、クライアント側で再接続処理を実装

#### C-004: ファイルサイズ制限（共通）
- Google Cloud Run / Azure Container Apps のリクエストサイズ上限: 32MB
- 特許 PDF アップロードは最大 10MB に制限（`client_max_body_size 10M`）

#### C-008: マルチクラウド構成の違い
- クラウドプロバイダーによって Nginx 設定ファイルが異なる
  - 開発環境: `nginx.dev.conf`（Docker Compose）
  - Google Cloud: `nginx.gcp.conf`（HTTPS プロキシ、公開 URL）
  - Azure: `nginx.azure.conf`（HTTP プロキシ、内部 FQDN）
- 環境変数 `CLOUD_PROVIDER` による自動切り替え（`local` / `gcp` / `azure`）
- entrypoint.sh スクリプトが起動時に適切な設定を選択

### 5.2 運用上の制約

#### C-005: カスタムドメインの DNS 設定（Google Cloud）
- カスタムドメイン（`company-ai-agent.crowdchem.info`）の DNS レコードを、Cloud Run サービスの IP アドレスに向ける必要がある
- Google Cloud の Load Balancer を使用する場合は、A レコードまたは AAAA レコードを設定

#### C-006: 証明書の管理（クラウド依存）
- **Google Cloud Run**: Google 管理証明書は、DNS レコードが正しく設定されていることを前提に自動発行される
  - 証明書の発行には数分〜数時間かかる場合がある
- **Azure Container Apps**: Azure 管理証明書またはカスタム証明書を使用
  - カスタムドメイン設定時に証明書を関連付ける

#### C-007: CORS 設定の二重化（共通）
- Nginx で CORS ヘッダーを設定する場合、各バックエンドサービスの CORS 設定と競合しないように注意が必要
- 推奨: Nginx で統一的に CORS を設定し、バックエンドサービスの CORS 設定は無効化

---

## 6. 除外事項

以下の項目は本要件の対象外とします：

### EX-001: 認証・認可
- Nginx レベルでの認証（Basic 認証、OAuth 等）は実装しない
- 認証・認可は System Server で実施

### EX-002: WAF（Web Application Firewall）
- SQL インジェクション、XSS 等の高度な攻撃検知は実装しない
- 必要に応じて Cloud Armor 等の外部 WAF サービスを検討

### EX-003: キャッシュサーバー
- Redis、Memcached 等のキャッシュレイヤーは実装しない
- 必要に応じて別途検討

### EX-004: モニタリング・アラート
- Prometheus、Grafana 等の高度なモニタリングは実装しない
- Cloud Run のデフォルトモニタリング（Cloud Logging、Cloud Monitoring）を使用

### EX-005: CDN 統合
- Cloud CDN、Cloudflare 等の CDN サービスとの統合は実装しない
- 必要に応じて別途検討

---

## 7. 成功基準

本要件が満たされたと判断する基準：

### SC-001: 機能面
- [ ] 統一ドメイン（`https://company-ai-agent.crowdchem.info`）からすべてのサービスにアクセスできる
- [ ] `/` で Frontend が表示される
- [ ] `/api/system/*` で System Server の API が動作する
- [ ] `/api/ai/*` で AI Agent Server の API が動作する
- [ ] `/api/mcp/*` へのアクセスが拒否される（403 Forbidden）
- [ ] Deep Research の SSE ストリーミングが正常に動作する
- [ ] 特許 PDF アップロードが正常に動作する

### SC-002: パフォーマンス面
- [ ] 静的アセットが gzip 圧縮されている
- [ ] 静的アセットに適切なキャッシュヘッダーが設定されている
- [ ] Nginx 経由のレスポンスタイムが 10ms 以内の遅延に抑えられている

### SC-003: セキュリティ面
- [ ] すべての通信が HTTPS で暗号化されている（本番環境）
- [ ] セキュリティヘッダー（`X-Content-Type-Options`, `X-Frame-Options` 等）が設定されている
- [ ] レート制限が機能している（429 エラーが返される）
- [ ] MCP Server が外部から直接アクセスできない

### SC-004: 運用面
- [ ] 開発環境（Docker Compose）で Nginx が正常に動作する
- [ ] 本番環境（Google Cloud Run）で Nginx が正常にデプロイされる
- [ ] 本番環境（Azure Container Apps）で Nginx が正常にデプロイされる
- [ ] 環境変数 `CLOUD_PROVIDER` による自動切り替えが機能する（local / gcp / azure）
- [ ] ヘルスチェックエンドポイント（`/health`）が正常に応答する
- [ ] アクセスログとエラーログが適切に記録されている
- [ ] バックエンドサービスがダウンした場合、適切なエラーページが表示される

---

## 8. 参考資料

### 8.1 関連ドキュメント
- [CLAUDE.md](/CLAUDE.md) - プロジェクト概要
- [docker-compose.yml](/docker-compose.yml) - 開発環境構成
- [nginx/Dockerfile](/nginx/Dockerfile) - Nginx コンテナイメージ定義
- [nginx/scripts/entrypoint.sh](/nginx/scripts/entrypoint.sh) - マルチクラウド切り替えスクリプト
- [docs/infra/deploy/google-cloud/](/docs/infra/deploy/google-cloud/) - Google Cloud デプロイ設定
- [infra/cloud-build/cloudbuild-nginx.yaml](/infra/cloud-build/cloudbuild-nginx.yaml) - GCP デプロイパイプライン
- [infra/azure-pipelines/build-and-deploy-nginx.yml](/infra/azure-pipelines/build-and-deploy-nginx.yml) - Azure デプロイパイプライン

### 8.2 外部リンク

**Nginx**:
- [Nginx Documentation](https://nginx.org/en/docs/)
- [Nginx Reverse Proxy Guide](https://docs.nginx.com/nginx/admin-guide/web-server/reverse-proxy/)

**Google Cloud**:
- [Google Cloud Run Documentation](https://cloud.google.com/run/docs)
- [Cloud Run Custom Domains](https://cloud.google.com/run/docs/mapping-custom-domains)
- [Cloud Build Documentation](https://cloud.google.com/build/docs)

**Azure**:
- [Azure Container Apps Documentation](https://learn.microsoft.com/ja-jp/azure/container-apps/)
- [Azure Container Registry Documentation](https://learn.microsoft.com/ja-jp/azure/container-registry/)
- [Azure Pipelines Documentation](https://learn.microsoft.com/ja-jp/azure/devops/pipelines/)

---

## 9. 変更履歴

| 日付 | バージョン | 変更内容 | 作成者 |
|------|-----------|---------|--------|
| 2025-12-02 | 1.0 | 初版作成 | Claude Code |
| 2025-12-02 | 1.1 | マルチクラウド対応（Google Cloud + Azure）の追記 | Claude Code |
