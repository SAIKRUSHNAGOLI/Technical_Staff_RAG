
#!/bin/bash
version_name="novacure-prd"

echo "Pushing images with version: $version_name"

docker push pyupyumaruacr.azurecr.io/ai-agent-server:$version_name
docker push pyupyumaruacr.azurecr.io/system-server:$version_name
docker push pyupyumaruacr.azurecr.io/frontend:$version_name
docker push pyupyumaruacr.azurecr.io/mcp-server:$version_name
docker push pyupyumaruacr.azurecr.io/redis:$version_name

echo "Push completed with version: $version_name"
