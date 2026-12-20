# Buổi 4: Sao lưu (Backup) dữ liệu MySQL, MongoDB và Redis từ các container đang chạy
param(
    [string]$BackupDir = ".\database\backups"
)

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$targetDir = Join-Path $BackupDir $timestamp
New-Item -ItemType Directory -Force -Path $targetDir | Out-Null

Write-Host "==> Đang sao lưu MySQL..."
docker exec auth_mysql mysqldump -u root -prootpassword auth_api_db > (Join-Path $targetDir "mysql_auth_api_db.sql")

Write-Host "==> Đang sao lưu MongoDB..."
docker exec auth_mongodb mongodump --username root --password rootpassword --authenticationDatabase admin --archive --gzip > (Join-Path $targetDir "mongodb_backup.archive.gz")

Write-Host "==> Đang sao lưu Redis..."
docker exec auth_redis redis-cli SAVE | Out-Null
docker cp auth_redis:/data/dump.rdb (Join-Path $targetDir "redis_dump.rdb")

Write-Host "Sao lưu hoàn tất tại: $targetDir"
