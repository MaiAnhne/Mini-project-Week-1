# Buổi 6: Build và đẩy các Production Image lên Docker Hub
param(
    [Parameter(Mandatory = $true)]
    [string]$DockerHubUsername,
    [string]$Tag = "v1.0.0",
    [string]$NextPublicApiUrl = "/api"
)

$ErrorActionPreference = "Stop"

$beImage = "$DockerHubUsername/auth-api-backend:$Tag"
$feImage = "$DockerHubUsername/auth-api-frontend:$Tag"
$nxImage = "$DockerHubUsername/auth-api-nginx:$Tag"

Write-Host "==> 1. Đang build các production images..."
docker build -f Dockerfile.prod -t $beImage -t "$DockerHubUsername/auth-api-backend:latest" .
docker build -f frontend/Dockerfile.prod --build-arg NEXT_PUBLIC_API_URL=$NextPublicApiUrl -t $feImage -t "$DockerHubUsername/auth-api-frontend:latest" ./frontend
docker build -f nginx/Dockerfile -t $nxImage -t "$DockerHubUsername/auth-api-nginx:latest" ./nginx

Write-Host "==> 2. Kiểm tra dung lượng images (mục tiêu < 400MB)..."
docker images "$DockerHubUsername/auth-api-*"

Write-Host "==> 3. Đang đẩy images lên Docker Hub (cần chạy 'docker login' trước)..."
docker push $beImage
docker push "$DockerHubUsername/auth-api-backend:latest"
docker push $feImage
docker push "$DockerHubUsername/auth-api-frontend:latest"
docker push $nxImage
docker push "$DockerHubUsername/auth-api-nginx:latest"

Write-Host "Đẩy images lên Docker Hub hoàn tất!"
