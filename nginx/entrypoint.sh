#!/bin/sh
set -e

CERT_DIR="/etc/nginx/certs"
mkdir -p "$CERT_DIR"

# Tự tạo chứng chỉ SSL self-signed cho localhost nếu chưa mount cert thật (Let's Encrypt)
if [ ! -f "$CERT_DIR/server.crt" ] || [ ! -f "$CERT_DIR/server.key" ]; then
    echo "Đang tạo chứng chỉ SSL self-signed cho HTTPS (cổng 443)..."
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
        -keyout "$CERT_DIR/server.key" \
        -out "$CERT_DIR/server.crt" \
        -subj "/C=VN/ST=HCM/L=HCM/O=AuthAPIDemo/CN=localhost"
fi

exec nginx -g "daemon off;"
