# Python 3.12をベースイメージとして使用（azure-ai-agents>=1.3系に必要）
FROM python:3.12-slim

# 作業ディレクトリを設定
WORKDIR /app/ai-agent-server

# システムパッケージの更新とuvのインストールに必要な依存関係をインストール
RUN apt-get update && apt-get install -y \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# uvをインストール（全ユーザーで使用可能にする）
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.local/bin:$PATH"

# プロジェクトファイルをコピー
COPY pyproject.toml uv.lock README.md ./

# 依存関係をインストール（本番環境：開発用依存関係を除外）
RUN uv sync --no-dev

# アプリケーションコードをコピー
COPY . .

# 非rootユーザーを作成
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app/ai-agent-server

# uvバイナリをappuserでも使えるようにコピー
RUN cp -r /root/.local /home/appuser/.local && \
    chown -R appuser:appuser /home/appuser/.local

USER appuser

# appuserのPATHにuvを追加
ENV PATH="/home/appuser/.local/bin:$PATH"

# Cloud Run Port（環境変数で上書き可能）
ENV PORT=8222

# Cloud Runのヘルスチェック用にポートを公開
EXPOSE 8222

# 本番サーバーを起動（PORT環境変数を使用）
# NOTE: Cloud Runは、$PORTでポートを注入できるようにしておく必要があります。
CMD sh -c "uv run uvicorn main:app --host 0.0.0.0 --port ${PORT}"
