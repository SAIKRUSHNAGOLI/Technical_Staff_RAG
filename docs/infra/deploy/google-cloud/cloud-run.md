# Cloud Run Deploy

## Frontend

### [Deploy] CloudRun で Prod Docker Container が正常に起動できるかを local で事前に確認する 📝

- Prod Dockerfile の起動を確認する。

- Cloud Run で Deploy するにあたり大事なのは local で Prod Docker Container をちゃんと立ち上げられるかどうかの確認をすること 📝

```bash
cd frontend

# Prod Docker Imageを作成する。
docker build -t company-ai-agent-frontend:1.0 .

# Prod Docker Container を立ち上げる。
docker run company-ai-agent-frontend:1.0
```

## System Server

### [Deploy] CloudRun で Prod Docker Container が正常に起動できるかを local で事前に確認する 📝

- Prod Dockerfile の起動を確認する。

- Cloud Run で Deploy するにあたり大事なのは local で Prod Docker Container をちゃんと立ち上げられるかどうかの確認をすること 📝

```bash
cd system-server

# Prod Docker Imageを作成する。
docker build -t company-ai-agent-system-server:1.0 .

# Prod Docker Container を立ち上げる。
docker run company-ai-agent-system-server:1.0
```

## AI Agent Server

### [Deploy] CloudRun で Prod Docker Container が正常に起動できるかを local で事前に確認する 📝

- Prod Dockerfile の起動を確認する。

- Cloud Run で Deploy するにあたり大事なのは local で Prod Docker Container をちゃんと立ち上げられるかどうかの確認をすること 📝

```bash
cd ai-agent-server

# Prod Docker Imageを作成する。
docker build -t company-ai-agent-ai-agent-server:1.0 .

# Prod Docker Container を立ち上げる。
docker run company-ai-agent-ai-agent-server:1.0
```

## MCP Server

### [Deploy] CloudRun で Prod Docker Container が正常に起動できるかを local で事前に確認する 📝

- Prod Dockerfile の起動を確認する。

- Cloud Run で Deploy するにあたり大事なのは local で Prod Docker Container をちゃんと立ち上げられるかどうかの確認をすること 📝

```bash
cd mcp-server

# Prod Docker Imageを作成する。
docker build -t company-ai-agent-mcp-server:1.0 .

# Prod Docker Container を立ち上げる。
docker run company-ai-agent-mcp-server:1.0
```
