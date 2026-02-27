#!/bin/bash

# 現在の日時をバージョンとして取得 (YYYYMMDD_HHMMSS形式)
VERSION=novacure-prd

docker build \
 -t "pyupyumaruacr.azurecr.io/ai-agent-server:$VERSION" \
 -f ai-agent-server/Dockerfile \
 ./ai-agent-server

docker build \
 -t "pyupyumaruacr.azurecr.io/system-server:$VERSION" \
 -f system-server/Dockerfile \
 ./system-server

docker build \
 -t "pyupyumaruacr.azurecr.io/frontend:$VERSION" \
 -f frontend/Dockerfile \
 --build-arg VITE_SERVER_URL='https://ca-pimel-backend-prd.wittyfield-a3fa0d70.japaneast.azurecontainerapps.io' \
 ./frontend
#  --build-arg VITE_SERVER_URL='https://authentication-app-prd.wonderfulriver-8ad00e67.japaneast.azurecontainerapps.io' \

docker build \
 -t "pyupyumaruacr.azurecr.io/mcp-server:$VERSION" \
 -f mcp-server/Dockerfile \
 ./mcp-server

docker build \
 -t "pyupyumaruacr.azurecr.io/redis:$VERSION" \
 -f redis/Dockerfile \
 ./redis

echo "Build completed with version: $VERSION"
