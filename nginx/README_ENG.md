# Nginx Reverse Proxy - AI Agent System

## Overview

This Nginx configuration serves as the **API Gateway** and **Reverse Proxy** for the AI Agent system, providing a unified entry point for all client requests with intelligent routing to backend services across multiple cloud environments.

## Architecture

```
Internet/Users → Nginx (Port 80) → Backend Services
                    ↓
    ┌─────────────────┼─────────────────┐
    ↓                 ↓                 ↓
Frontend         System Server    AI Agent Server
(Port 3333)      (Port 3755)     (Port 8222)
                      ↓
                 MCP Server
                 (Port 8000)
```

## Directory Structure

```bash
nginx/
├── Dockerfile              # Nginx container image build definition
├── nginx.dev.conf          # Development environment (Docker Compose)
├── nginx.gcp.conf          # Google Cloud Run production
├── nginx.azure.conf        # Azure Container Apps production
├── scripts/
│   └── entrypoint.sh       # Dynamic configuration selector
├── error-pages/            # Custom error pages
│   ├── 502.html           # Bad Gateway
│   ├── 503.html           # Service Unavailable
│   └── 504.html           # Gateway Timeout
└── README.md              # This documentation
```

## Key Features

### 1. Multi-Cloud Support

Automatically selects the appropriate configuration based on the `CLOUD_PROVIDER` environment variable:

- **`local`** (default): Uses `nginx.dev.conf` for Docker Compose development
- **`gcp`**: Uses `nginx.gcp.conf` for Google Cloud Run production
- **`azure`**: Uses `nginx.azure.conf` for Azure Container Apps production

### 2. Intelligent Routing

| URL Pattern | Destination | Purpose | Path Rewriting |
|-------------|-------------|---------|----------------|
| `/` | Frontend (React) | User interface | None |
| `/api/system/*` | System Server | Authentication, CRUD | `/api/system/users` → `/users` |
| `/api/ai/*` | AI Agent Server | Complex AI workflows | `/api/ai/research` → `/research` |
| `/api/mcp/*` | **BLOCKED** | Security boundary | Returns 403 Forbidden |
| `/health` | Nginx | Health monitoring | Built-in endpoint |

### 3. Security Features

#### Rate Limiting
```nginx
# API endpoints: 10 requests/second + 20 burst
limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;

# Frontend: 1000 requests/second (for Vite dev server)
limit_req_zone $binary_remote_addr zone=frontend_limit:10m rate=1000r/s;
```

#### Security Headers
- **XSS Protection**: `X-XSS-Protection: 1; mode=block`
- **Content Type Protection**: `X-Content-Type-Options: nosniff`
- **Clickjacking Prevention**: `X-Frame-Options: SAMEORIGIN`
- **Referrer Policy**: `Referrer-Policy: strict-origin-when-cross-origin`

#### MCP Server Protection
```nginx
location /api/mcp/ {
    return 403 '{"error":"MCP Server is not accessible from external"}';
}
```

**Security Model:**
- MCP Server accessible only from AI Agent Server
- Prevents direct external access to AI processing layer
- Maintains clear security boundaries

### 4. CORS (Cross-Origin Resource Sharing)

#### Development Environment
```nginx
# Dynamic origin support for development
add_header Access-Control-Allow-Origin $http_origin always;
```

#### Production Environment
```nginx
# Fixed origin for production security
add_header Access-Control-Allow-Origin "https://company-ai-agent.crowdchem.info" always;
```

#### Preflight Handling
- Automatic OPTIONS request processing
- 1-hour preflight cache (`Access-Control-Max-Age: 3600`)
- Credential support for authentication

### 5. Performance Optimizations

#### Compression
```nginx
gzip on;
gzip_comp_level 6;
gzip_types
    text/plain
    text/css
    application/json
    application/javascript;
```

**Benefits:**
- 40-60% size reduction for text content
- Faster page load times
- Reduced bandwidth usage

#### Connection Management
```nginx
upstream frontend {
    server frontend:3333;
    keepalive 32;  # Connection pooling
}
```

#### File Upload Support
- Maximum upload size: 10MB (for patent documents)
- Optimized buffer handling: 128KB
- Multipart form data support

### 6. Long-Running Request Support

#### Extended Timeouts
```nginx
# For AI processing operations (30 minutes)
proxy_connect_timeout 1800s;
proxy_send_timeout 1800s;
proxy_read_timeout 1800s;
```

#### Server-Sent Events (SSE)
```nginx
# For real-time progress updates
proxy_buffering off;
proxy_cache off;
proxy_set_header Cache-Control no-cache;
```

**Use Cases:**
- Patent clearance analysis (up to 30 minutes)
- Whitespace exploration workflows
- Real-time progress streaming
- Bulk data processing operations

### 7. Monitoring & Logging

#### Structured JSON Logging
```nginx
log_format json_combined escape=json '{'
    '"time":"$time_iso8601",'
    '"remote_addr":"$remote_addr",'
    '"request_method":"$request_method",'
    '"status":$status,'
    '"request_time":$request_time,'
    '"upstream_response_time":"$upstream_response_time"'
'}';
```

#### Health Check Endpoint
```bash
curl http://localhost/health
# Response: {"status":"healthy","environment":"development"}
```

## Environment Variables

### Common Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `CLOUD_PROVIDER` | `local` | Cloud provider (`local`/`gcp`/`azure`) |
| `PORT` | `80` | Nginx listening port (usually `8080` for cloud) |

### Google Cloud Platform (`CLOUD_PROVIDER=gcp`)

| Variable | Required | Description |
|----------|----------|-------------|
| `GCP_FRONTEND_URL` | ✅ | Frontend Cloud Run service URL |
| `GCP_SYSTEM_SERVER_URL` | ✅ | System Server Cloud Run service URL |
| `GCP_AI_AGENT_SERVER_URL` | ✅ | AI Agent Server Cloud Run service URL |

### Azure (`CLOUD_PROVIDER=azure`)

| Variable | Required | Description |
|----------|----------|-------------|
| `AZURE_FRONTEND_URL` | ✅ | Frontend Container Apps internal FQDN |
| `AZURE_SYSTEM_SERVER_URL` | ✅ | System Server Container Apps internal FQDN |
| `AZURE_AI_AGENT_SERVER_URL` | ✅ | AI Agent Server Container Apps internal FQDN |

## Usage Examples

### Development Environment (Docker Compose)

```yaml
# docker-compose.yml
services:
  nginx:
    build:
      context: ./nginx
      dockerfile: Dockerfile
    environment:
      - CLOUD_PROVIDER=local
      - PORT=80
    ports:
      - "80:80"
    depends_on:
      - frontend
      - system-server
      - ai-agent-server
```

### Google Cloud Run Deployment

```bash
gcloud run deploy nginx-proxy \
  --set-env-vars CLOUD_PROVIDER=gcp \
  --set-env-vars PORT=8080 \
  --set-env-vars GCP_FRONTEND_URL=https://frontend-xyz-uc.a.run.app \
  --set-env-vars GCP_SYSTEM_SERVER_URL=https://system-server-xyz-uc.a.run.app \
  --set-env-vars GCP_AI_AGENT_SERVER_URL=https://ai-agent-xyz-uc.a.run.app \
  --port=8080 \
  --allow-unauthenticated
```

### Azure Container Apps Deployment

```bash
az containerapp update \
  --name nginx-proxy \
  --resource-group ai-agent-rg \
  --set-env-vars \
    CLOUD_PROVIDER=azure \
    PORT=8080 \
    AZURE_FRONTEND_URL=frontend.internal.domain.azurecontainerapps.io \
    AZURE_SYSTEM_SERVER_URL=system-server.internal.domain.azurecontainerapps.io \
    AZURE_AI_AGENT_SERVER_URL=ai-agent.internal.domain.azurecontainerapps.io
```

## API Usage Examples

### Frontend Integration
```javascript
// React component making API calls
const InquiryComponent = () => {
  const handleSubmit = async (question) => {
    // Routed to System Server via Nginx
    const response = await fetch('/api/system/inquiry', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question })
    });
    
    const result = await response.json();
    return result;
  };
};
```

### Direct API Testing
```bash
# Health check
curl http://localhost/health

# System Server API (authentication, CRUD)
curl -X POST http://localhost/api/system/inquiry \
  -H "Content-Type: application/json" \
  -d '{"question": "Why does my device show error E21?"}'

# AI Agent Server API (complex workflows)
curl -X POST http://localhost/api/ai/deep-research/execute \
  -H "Content-Type: application/json" \
  -d '{"query": "patent analysis for AI technology"}'

# MCP Server (blocked - returns 403)
curl http://localhost/api/mcp/health
# Response: {"error":"MCP Server is not accessible from external"}
```

## Configuration Details

### Development Configuration (`nginx.dev.conf`)
- Uses Docker Compose service names (`frontend:3333`, `system-server:3755`)
- Dynamic CORS origin support (`$http_origin`)
- Relaxed rate limiting for Vite development server
- Debug logging enabled

### Production Configuration (`nginx.gcp.conf` / `nginx.azure.conf`)
- Uses environment variable substitution for service URLs
- Fixed CORS origin for security
- HTTPS/HTTP based on cloud provider requirements
- Production-optimized logging levels
- HSTS headers for security

## Build and Deployment

### Local Build
```bash
cd nginx
docker build -t ai-agent-nginx .
```

### Configuration Testing
```bash
# Test configuration syntax
docker run --rm ai-agent-nginx nginx -t

# Verify environment variable substitution
docker run --rm \
  -e CLOUD_PROVIDER=gcp \
  -e GCP_FRONTEND_URL=https://example.com \
  ai-agent-nginx cat /etc/nginx/nginx.conf
```

## Troubleshooting

### Common Issues

#### 502 Bad Gateway
- **Cause**: Backend service not running or unreachable
- **Solution**: Check service health and network connectivity
- **Debug**: `docker logs <nginx-container>` and verify upstream URLs

#### 504 Gateway Timeout
- **Cause**: Long-running AI operation exceeding timeout
- **Solution**: Increase timeout values or implement async processing
- **Debug**: Check `upstream_response_time` in logs

#### CORS Errors
- **Cause**: Missing or incorrect CORS headers
- **Solution**: Verify origin configuration and preflight handling
- **Debug**: Check browser developer tools and response headers

### Debug Commands
```bash
# Test configuration
nginx -t

# Check active configuration
nginx -T

# Reload configuration without restart
nginx -s reload

# View logs
docker logs nginx-container --follow

# Check upstream health
curl -I http://localhost/health
```

## Performance Tuning

### High-Traffic Optimization
```nginx
worker_processes auto;
worker_connections 2048;
keepalive_requests 1000;
keepalive_timeout 75s;
```

### Memory Optimization
```nginx
client_body_buffer_size 256k;
client_header_buffer_size 64k;
large_client_header_buffers 4 64k;
```

### Cache Configuration
```nginx
# Static asset caching
location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg)$ {
    expires 1y;
    add_header Cache-Control "public, immutable";
}
```

## Security Best Practices

1. **Regular Updates**: Keep Nginx version updated for security patches
2. **SSL/TLS**: Enable HTTPS in production with proper certificates
3. **Rate Limiting**: Adjust limits based on actual usage patterns
4. **Access Logs**: Monitor for suspicious activity and attack patterns
5. **Firewall Rules**: Restrict access to necessary ports only
6. **Security Headers**: Implement comprehensive security header policies

## Monitoring and Alerting

### Key Metrics to Monitor
- Request rate and response times
- Error rates (4xx, 5xx status codes)
- Upstream response times
- Connection counts and keepalive usage

### Log Analysis
```bash
# Parse JSON logs for analysis
docker logs nginx-container | jq '.status, .request_time, .upstream_response_time'

# Monitor error rates
docker logs nginx-container | jq 'select(.status >= 400)'

# Track slow requests
docker logs nginx-container | jq 'select(.request_time > 5)'
```

## Benefits Summary

| Feature | Benefit | Impact |
|---------|---------|---------|
| **Reverse Proxy** | Single entry point | Simplified client configuration |
| **Multi-Cloud** | Environment flexibility | Easy deployment across clouds |
| **Rate Limiting** | DDoS protection | System stability and reliability |
| **CORS Handling** | Frontend integration | Seamless cross-origin requests |
| **Compression** | Performance | 40-60% bandwidth reduction |
| **Long Timeouts** | AI processing support | Handle complex operations |
| **Health Checks** | Monitoring | Automated failure detection |
| **Security Headers** | Protection | Defense against common attacks |

This Nginx configuration provides a **production-ready**, **scalable**, and **secure** foundation for the AI Agent system, supporting everything from development workflows to complex production deployments across multiple cloud platforms.