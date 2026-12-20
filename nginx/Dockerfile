# Buổi 5: Nginx Reverse Proxy (hỗ trợ HTTP cổng 80 + HTTPS cổng 443)
FROM nginx:1.27-alpine

# Cài OpenSSL để tự tạo chứng chỉ SSL khi chạy thử cục bộ
RUN apk add --no-cache openssl

COPY default.conf /etc/nginx/conf.d/default.conf
COPY snippets/proxy_routes.conf /etc/nginx/snippets/proxy_routes.conf
COPY entrypoint.sh /entrypoint.sh

RUN chmod +x /entrypoint.sh

EXPOSE 80 443

ENTRYPOINT ["/entrypoint.sh"]
