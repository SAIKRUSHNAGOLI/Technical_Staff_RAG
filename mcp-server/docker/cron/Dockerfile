FROM ghcr.io/astral-sh/uv:python3.11-bookworm-slim

WORKDIR /usr/src/app

# supercronic のインストール
ENV SUPERCRONIC_URL=https://github.com/aptible/supercronic/releases/download/v0.2.29/supercronic-linux-amd64 \
    SUPERCRONIC=supercronic-linux-amd64 \
    SUPERCRONIC_SHA1SUM=cd48d45c4b10f3f0bfdd3a57d054cd05ac96812b

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        curl \
        ca-certificates \
        libpq-dev \
        gcc \
        libc-dev \
        python3-dev && \
    curl -fsSLO "$SUPERCRONIC_URL" && \
    echo "${SUPERCRONIC_SHA1SUM}  ${SUPERCRONIC}" | sha1sum -c - && \
    chmod +x "$SUPERCRONIC" && \
    mv "$SUPERCRONIC" /usr/local/bin/supercronic && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# 依存関係のコピーとインストール
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

# アプリケーションコードのコピー
COPY app ./app
COPY scripts ./scripts

# crontabファイルのコピー
COPY scripts/cron/crontab /etc/crontabs/root

# supercronic で cron 実行
CMD ["supercronic", "/etc/crontabs/root"]
