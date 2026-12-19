#!/bin/sh
set -eu

CONF_FILE="${NGINX_CONF_FILE:-/etc/nginx/conf.d/default.conf}"
SERVER_NAME="${NGINX_SERVER_NAME:-${DOMAIN:-_}}"
CLIENT_MAX_BODY_SIZE="${NGINX_CLIENT_MAX_BODY_SIZE:-50M}"
PROXY_READ_TIMEOUT="${NGINX_PROXY_READ_TIMEOUT:-120s}"
TLS_DEV_MODE="${TLS_DEV_MODE:-true}"
SSL_CIPHERS="${NGINX_SSL_CIPHERS:-ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305:DHE-RSA-AES128-GCM-SHA256:DHE-RSA-AES256-GCM-SHA384}"
SSL_SESSION_TIMEOUT="${NGINX_SSL_SESSION_TIMEOUT:-1d}"
SSL_CERTIFICATE="${SSL_CERTIFICATE:-/etc/letsencrypt/live/${DOMAIN}/fullchain.pem}"
SSL_CERTIFICATE_KEY="${SSL_CERTIFICATE_KEY:-/etc/letsencrypt/live/${DOMAIN}/privkey.pem}"

mkdir -p "$(dirname "$CONF_FILE")"

if [ "$TLS_DEV_MODE" = "True" ] || [ "$TLS_DEV_MODE" = "true" ] || [ "$TLS_DEV_MODE" = "1" ]; then
    cat > "$CONF_FILE" <<EOF
server {
    listen 80;
    server_name ${SERVER_NAME};

    client_max_body_size ${CLIENT_MAX_BODY_SIZE};

    location ^~ /.well-known/acme-challenge/ {
        root /var/www/certbot;
        try_files \$uri =404;
    }

    location /static/ {
        alias /app/staticfiles/;
        expires 30d;
    }

    # Issue #63 (63.1): midia so pela view autenticada /ieb/midia/...
    location ^~ /media/ {
        return 404;
    }

    location / {
        proxy_pass http://django:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_set_header X-Forwarded-Host \$host;
        proxy_read_timeout ${PROXY_READ_TIMEOUT};
    }
}
EOF
else
    : "${DOMAIN:?DOMAIN is required when TLS_DEV_MODE=false}"

    if [ -f "$SSL_CERTIFICATE" ] && [ -f "$SSL_CERTIFICATE_KEY" ]; then
        cat > "$CONF_FILE" <<EOF
server {
    listen 80;
    server_name ${SERVER_NAME};

    location ^~ /.well-known/acme-challenge/ {
        root /var/www/certbot;
        try_files \$uri =404;
    }

    location / {
        return 301 https://\$host\$request_uri;
    }
}

server {
    listen 443 ssl;
    server_name ${SERVER_NAME};

    client_max_body_size ${CLIENT_MAX_BODY_SIZE};

    ssl_certificate ${SSL_CERTIFICATE};
    ssl_certificate_key ${SSL_CERTIFICATE_KEY};
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ${SSL_CIPHERS};
    ssl_prefer_server_ciphers on;
    ssl_session_timeout ${SSL_SESSION_TIMEOUT};
    ssl_session_cache shared:SSL:10m;
    ssl_session_tickets off;

    location /static/ {
        alias /app/staticfiles/;
        expires 30d;
    }

    # Issue #63 (63.1): midia so pela view autenticada /ieb/midia/...
    location ^~ /media/ {
        return 404;
    }

    location / {
        proxy_pass http://django:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;
        proxy_set_header X-Forwarded-Host \$host;
        proxy_read_timeout ${PROXY_READ_TIMEOUT};
    }
}
EOF
    else
        cat > "$CONF_FILE" <<EOF
server {
    listen 80;
    server_name ${SERVER_NAME};

    client_max_body_size ${CLIENT_MAX_BODY_SIZE};

    location ^~ /.well-known/acme-challenge/ {
        root /var/www/certbot;
        try_files \$uri =404;
    }

    location /static/ {
        alias /app/staticfiles/;
        expires 30d;
    }

    # Issue #63 (63.1): midia so pela view autenticada /ieb/midia/...
    location ^~ /media/ {
        return 404;
    }

    location / {
        proxy_pass http://django:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_set_header X-Forwarded-Host \$host;
        proxy_read_timeout ${PROXY_READ_TIMEOUT};
    }
}
EOF
    fi
fi
