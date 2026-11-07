# Chạy CVMatch trên máy này và mở ra internet bằng Cloudflare Tunnel (miễn phí, không cần tên miền).
#   powershell -ExecutionPolicy Bypass -File deploy\local\start.ps1          # chạy (build frontend nếu chưa có)
#   powershell -ExecutionPolicy Bypass -File deploy\local\start.ps1 -Build   # build lại frontend sau khi sửa code
# Dừng: deploy\local\stop.ps1. Máy phải luôn bật; link *.trycloudflare.com đổi mỗi lần chạy lại.
param([switch]$Build, [string]$ContactEmail = "")
$ErrorActionPreference = "Stop"

$Root    = (Resolve-Path "$PSScriptRoot\..\..").Path
$Local   = Join-Path $Root ".local"
$Bin     = Join-Path $Local "bin"
$Logs    = Join-Path $Local "logs"
$Data    = Join-Path $Local "data"
$PidFile = Join-Path $Local "pids.txt"
$Backend = Join-Path $Root "backend"
$Front   = Join-Path $Root "frontend"
New-Item -ItemType Directory -Force $Logs, $Data | Out-Null

if (Test-Path $PidFile) { & "$PSScriptRoot\stop.ps1" }

foreach ($exe in "cloudflared.exe", "caddy.exe") {
    if (-not (Test-Path (Join-Path $Bin $exe))) { throw "Thiếu $Bin\$exe — xem docs/DEPLOY.md, mục Máy cá nhân." }
}

# Salt băm IP: tạo một lần, giữ nguyên giữa các lần chạy (đổi salt = giới hạn lượt bị đếm lại từ đầu)
$SaltFile = Join-Path $Local "usage-ip-salt.txt"
if (-not (Test-Path $SaltFile)) {
    $bytes = New-Object byte[] 32
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    ([BitConverter]::ToString($bytes) -replace "-", "").ToLower() | Set-Content -NoNewline -Encoding ascii $SaltFile
}

# Cấu hình chạy thật — API key lấy từ backend\.env (LLM_PROVIDER, GROQ_API_KEY, GEMINI_API_KEY)
$env:APP_ENV = "production"
$env:USAGE_IP_SALT = (Get-Content $SaltFile -Raw).Trim()
$env:TRUST_PROXY_HEADERS = "true"
$env:PROXY_HOPS = "2"                 # Cloudflare ghi IP người dùng, rồi Caddy thêm IP của cloudflared
$env:SESSION_COOKIE_SECURE = "true"   # người dùng truy cập qua HTTPS của Cloudflare
$env:CORS_ORIGINS = "[]"              # cùng tên miền, không cần CORS
$env:LLM_FALLBACK_PROVIDERS = '["gemini"]'
$env:RATE_LIMIT_PER_MINUTE = "6"
$env:RATE_LIMIT_PER_DAY = "20"
$env:RATE_LIMIT_PER_DAY_USER = "40"
$env:USAGE_DB_PATH = Join-Path $Data "usage.db"
$env:APP_DB_PATH = Join-Path $Data "app.db"

$Standalone = Join-Path $Front ".next\standalone\server.js"
if ($Build -or -not (Test-Path $Standalone)) {
    Write-Host "==> Build frontend (khoảng 1 phút)"
    if ($ContactEmail) { $env:NEXT_PUBLIC_CONTACT_EMAIL = $ContactEmail }
    Push-Location $Front
    try {
        npm run build
        if ($LASTEXITCODE -ne 0) { throw "Build frontend lỗi." }
        Copy-Item -Recurse -Force public ".next\standalone\"
        New-Item -ItemType Directory -Force ".next\standalone\.next" | Out-Null
        Copy-Item -Recurse -Force ".next\static" ".next\standalone\.next\"
    } finally { Pop-Location }
}

function Start-Svc($name, $file, $argList, $dir) {
    $p = Start-Process -FilePath $file -ArgumentList $argList -WorkingDirectory $dir -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $Logs "$name.out.log") -RedirectStandardError (Join-Path $Logs "$name.err.log")
    Add-Content $PidFile "$name $($p.Id)"
    Write-Host "==> $name (PID $($p.Id))"
}

Remove-Item -ErrorAction SilentlyContinue (Join-Path $Logs "*.log")
Start-Svc "backend" (Join-Path $Backend ".venv\Scripts\python.exe") `
    "-m uvicorn app.main:app --host 127.0.0.1 --port 8100 --workers 1 --no-proxy-headers --no-server-header" $Backend
$env:PORT = "3100"; $env:HOSTNAME = "127.0.0.1"; $env:NODE_ENV = "production"
Start-Svc "frontend" "node" "server.js" (Join-Path $Front ".next\standalone")
Start-Svc "caddy" (Join-Path $Bin "caddy.exe") "run --config `"$PSScriptRoot\Caddyfile`" --adapter caddyfile" $Root
Start-Svc "cloudflared" (Join-Path $Bin "cloudflared.exe") "tunnel --no-autoupdate --url http://127.0.0.1:8180" $Root

Write-Host "==> Chờ backend và đường hầm Cloudflare..."
$url = $null
for ($i = 0; $i -lt 60 -and -not $url; $i++) {
    Start-Sleep -Seconds 1
    $log = Get-Content -Raw -ErrorAction SilentlyContinue (Join-Path $Logs "cloudflared.err.log")
    if ($log -match "https://[a-z0-9-]+\.trycloudflare\.com") { $url = $Matches[0] }
}
$ok = $false
for ($i = 0; $i -lt 60 -and -not $ok; $i++) {   # lần đầu backend nạp thư viện có thể mất 10–30 giây
    try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 "http://127.0.0.1:8180/health" | Out-Null; $ok = $true }
    catch { Start-Sleep -Seconds 1 }
}

Write-Host ""
if (-not $ok) { Write-Host "Backend chưa chạy được — xem $Logs\backend.err.log" -ForegroundColor Red }
if ($url) {
    Write-Host "CVMatch đang chạy tại: $url" -ForegroundColor Green
    $url | Set-Content -Encoding ascii (Join-Path $Local "url.txt")
} else {
    Write-Host "Chưa lấy được link Cloudflare — xem $Logs\cloudflared.err.log" -ForegroundColor Red
}
Write-Host "Dừng: powershell -ExecutionPolicy Bypass -File deploy\local\stop.ps1"
