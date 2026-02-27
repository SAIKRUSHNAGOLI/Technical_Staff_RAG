# AI Agent Server Tests

## 概要

AI Agent ServerのユニットテストとSystem Serverの統合テストを管理します。
特にPatent Word Search機能の包括的なテストカバレッジを提供しています。

## テスト構造

```
tests/
├── conftest.py                                    # 共通fixtureと設定
├── prompts/
│   └── patent_word_search/
│       ├── __init__.py
│       └── test_hearing_agent.py                  # Hearing agent promptテスト (41テスト)
└── services/
    ├── __init__.py
    └── test_patent_word_search_service.py        # Serviceレイヤーテスト (包括的カバレッジ)
```

## テストカバレッジ

### Prompt層テスト (`test_hearing_agent.py`)
**41テスト** - すべてのhearing agent prompt関数をカバー
- `hearing_agent_system_prompt()` - システムプロンプト生成
- `extract_keywords_from_message()` - キーワード抽出プロンプト生成
- `check_hearing_complete()` - ヒアリング完了判定 (14パラメータ化テスト)
- `format_search_parameters()` - 検索パラメータフォーマット
- `generate_search_start_message()` - 検索開始メッセージ生成

### Service層テスト (`test_patent_word_search_service.py`)
**包括的ユニットテスト** - すべてのservice関数をカバー
- `create_task()` - タスク作成
- `get_task()` - タスク取得
- `update_task_status()` - ステータス更新
- `notify_progress_to_system_server()` - SSE進捗通知
- `send_ai_message_to_system_server()` - AIメッセージ送信
- `hearing_agent_dialogue()` - 対話フロー管理
- `extract_keywords_from_response()` - キーワードパース
- `execute_search_in_background()` - バックグラウンド検索実行
- `execute_initial_hearing()` - 初回ヒアリング処理

すべてのテストは外部依存 (Azure OpenAI, BigQuery, HTTPリクエスト) をモック化しています。

## テスト実行方法

### 方法1: Docker使用 (推奨)

```bash
# プロジェクトルートから
docker-compose run ai-agent-server uv run pytest tests/ -v

# 特定のテストファイルを実行
docker-compose run ai-agent-server uv run pytest tests/prompts/patent_word_search/test_hearing_agent.py -v

# カバレッジ付きで実行
docker-compose run ai-agent-server uv run pytest tests/ --cov
```

### 方法2: uv使用 (ローカル開発)

**前提条件:**
- Python 3.11 or 3.12
- uv package managerがインストール済み

```bash
# 依存関係をインストール
uv sync --dev

# すべてのテストを実行
uv run pytest tests/ -v --no-cov

# Promptテストのみ実行
uv run pytest tests/prompts/ -v --no-cov

# Serviceテストのみ実行
uv run pytest tests/services/ -v --no-cov

# カバレッジ付きで実行
uv run pytest tests/ --cov=prompts/patent_word_search --cov=services/patent_word_search_service
```

### 方法3: pytest直接実行 (設定済みの場合)

```bash
# ai-agent-serverディレクトリにいることを確認
cd /path/to/ai-agent-server

# PYTHONPATHを設定して実行
PYTHONPATH=. pytest tests/prompts/patent_word_search/test_hearing_agent.py -v --no-cov
```

## 設定

### pytest.ini
プロジェクトは以下の主要設定で`pytest.ini`を使用:
- `--import-mode=importlib` - モダンなimportモード
- `pythonpath = .` - プロジェクトルートをPythonパスに追加
- カバレッジ対象: `prompts/patent_word_search`, `services/patent_word_search_service`
- カバレッジ閾値: 80%

### conftest.py
共有fixtureには以下が含まれます:
- `mock_env_vars` - Azure環境変数のモック
- `mock_azure_chat_completion` - Azure Chat Completionサービスのモック
- `mock_kernel` - Semantic Kernelのモック
- `sample_task_data` - テスト用サンプルタスクデータ
- `sample_search_results` - サンプルBigQuery結果

## トラブルシューティング

### Importエラー
`prompts`や`services`の`ModuleNotFoundError`が発生する場合:
1. `prompts/`と`services/`ディレクトリに`__init__.py`ファイルが存在することを確認
2. `ai-agent-server`ディレクトリから(`tests/`からではなく)テストを実行
3. `PYTHONPATH=. pytest ...`を使用してPythonパスを明示的に設定

### 依存関係の欠落
`semantic_kernel`、`pytest`などのパッケージエラーが表示される場合:
```bash
# 依存関係を再インストール
uv sync --dev

# または特定のパッケージをインストール
uv pip install pytest pytest-asyncio pytest-cov semantic-kernel
```

### 環境変数の警告
`VIRTUAL_ENV`の不一致に関する警告が表示される場合:
```bash
# 変数をunset
unset VIRTUAL_ENV

# またはこれを自動的に処理するDockerを使用
docker-compose run ai-agent-server uv run pytest tests/ -v
```

## テストのベストプラクティス

1. **外部依存のモック化**: すべてのテストは外部サービス (Azure OpenAI, BigQuery, HTTPリクエスト) をモック化し、高速で信頼性の高い独立したテストを確保

2. **非同期テスト**: 非同期関数は`@pytest.mark.asyncio`デコレータとpytest-asyncioプラグインを使用してテスト

3. **パラメータ化テスト**: 複数の入力シナリオを`@pytest.mark.parametrize`を使用して効率的にテスト

4. **Fixture**: 共有テストデータとモックは再利用のために`conftest.py`で定義

5. **テスト命名**: テストは`test_<テスト対象>`パターンに従い、説明的な名前を使用

## CI/CD統合

CI/CDパイプラインでは、Dockerベースのテスト実行を使用:

```yaml
# GitHub Actions workflowの例
- name: テスト実行
  run: |
    docker-compose run ai-agent-server uv run pytest tests/ -v --cov --cov-report=xml

- name: カバレッジアップロード
  uses: codecov/codecov-action@v3
  with:
    files: ./coverage.xml
```

## 貢献

新しいテストを追加する場合:
1. 既存のテスト構造と命名規則に従う
2. 可能な限り`conftest.py`のfixtureを使用
3. すべての外部依存をモック化
4. テストは高速に (理想的には1テストあたり< 1秒)
5. 新しいコードに対して少なくとも80%のコードカバレッジを達成
6. コミット前にすべてのテストを実行: `uv run pytest tests/ -v`
