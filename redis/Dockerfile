FROM redis:7-alpine

# Create entrypoint script that reads REDIS_PASSWORD from environment variable
RUN echo '#!/bin/sh' > /entrypoint.sh && \
    echo 'set -e' >> /entrypoint.sh && \
    echo 'if [ -n "$REDIS_PASSWORD" ]; then' >> /entrypoint.sh && \
    echo '  exec redis-server --requirepass "$REDIS_PASSWORD" --appendonly yes' >> /entrypoint.sh && \
    echo 'else' >> /entrypoint.sh && \
    echo '  exec redis-server --appendonly yes' >> /entrypoint.sh && \
    echo 'fi' >> /entrypoint.sh && \
    chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]

