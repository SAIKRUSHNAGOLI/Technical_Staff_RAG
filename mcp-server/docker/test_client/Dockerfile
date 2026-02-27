# テスト用クライアントコンテナ
FROM python:3.11-slim

# メタデータ
LABEL maintainer="FastAPI-MCP Team" \
      description="FastAPI-MCP テストクライアント" \
      version="1.0.0"

WORKDIR /app

# システムパッケージの更新とクリーンアップ
# 日本語フォントもインストール (TTF形式のIPAフォント)
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        curl \
        netcat-openbsd \
        make \
        fonts-ipafont-gothic \
        fonts-ipafont-mincho && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# 必要なPythonパッケージをインストール
RUN pip install --no-cache-dir \
    httpx \
    typer[all] \
    rich \
    reportlab>=4.0.0 \
    sqlalchemy \
    psycopg2-binary \
    python-dotenv \
    pydantic>=2.4.0 \
    pydantic-settings>=2.0.0 \
    pymupdf>=1.24.0 \
    google-cloud-storage>=2.10.0 \
    azure-search-documents>=11.4.0 \
    azure-core>=1.29.0 \
    openai>=1.0.0

# tty: true で待機するため、デフォルトコマンドは不要
CMD ["sleep", "infinity"]
