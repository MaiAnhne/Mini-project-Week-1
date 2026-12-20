# Buổi 7: Giám sát trạng thái container, healthcheck, logs và endpoint qua Nginx
param(
    [int]$TailLines = 20
)

Write-Host "==> 1. Trạng thái & Healthcheck các container (docker ps)"
docker ps --format "table {{.Names}}`t{{.Status}}`t{{.Ports}}"

Write-Host "`n==> 2. Kiểm tra Endpoint qua cổng Nginx (port 80)"
try {
    $nginxHealth = Invoke-RestMethod -Uri "http://localhost/nginx-health" -TimeoutSec 5
    Write-Host "Nginx /nginx-health: $nginxHealth"
} catch {
    Write-Warning "Không truy cập được /nginx-health: $_"
}

try {
    $apiPing = Invoke-RestMethod -Uri "http://localhost/api/ping" -TimeoutSec 5
    Write-Host "Backend /api/ping: $($apiPing | ConvertTo-Json -Compress)"
} catch {
    Write-Warning "Không truy cập được /api/ping: $_"
}

try {
    $services = Invoke-RestMethod -Uri "http://localhost/api/health/services" -TimeoutSec 5
    Write-Host "Dịch vụ /api/health/services: $($services | ConvertTo-Json -Compress)"
} catch {
    Write-Warning "Không truy cập được /api/health/services: $_"
}

Write-Host "`n==> 3. Logs gần nhất của Nginx & Backend"
docker logs --tail $TailLines auth_nginx 2>$null
docker logs --tail $TailLines auth_backend 2>$null
