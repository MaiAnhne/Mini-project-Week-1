# Buổi 4: Phục hồi (Restore) dữ liệu MySQL, MongoDB và Redis vào container
param(
    [Parameter(Mandatory = $true)]
    [string]$BackupFolder
)

$mysqlFile = Join-Path $BackupFolder "mysql_auth_api_db.sql"
$mongoFile = Join-Path $BackupFolder "mongodb_backup.archive.gz"
$redisFile = Join-Path $BackupFolder "redis_dump.rdb"

if (Test-Path $mysqlFile) {
    Write-Host "==> Đang phục hồi MySQL..."
    Get-Content $mysqlFile -Raw | docker exec -i auth_mysql mysql -u root -prootpassword auth_api_db
}

if (Test-Path $mongoFile) {
    Write-Host "==> Đang phục hồi MongoDB..."
    Get-Content $mongoFile -Encoding Byte | docker exec -i auth_mongodb mongorestore --username root --password rootpassword --authenticationDatabase admin --archive --gzip --drop
}

if (Test-Path $redisFile) {
    Write-Host "==> Đang phục hồi Redis..."
    docker cp $redisFile auth_redis:/data/dump.rdb
    docker restart auth_redis | Out-Null
}

Write-Host "Phục hồi dữ liệu hoàn tất từ: $BackupFolder"
