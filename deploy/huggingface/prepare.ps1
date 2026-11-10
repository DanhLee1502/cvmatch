# Chép đúng những file cần cho Hugging Face Space vào một thư mục riêng (mặc định D:\DevCache\cvmatch-hf-space)
# và tạo commit git, sẵn sàng đẩy lên Space. KHÔNG chép: backend\.env (API key), dữ liệu, test, thư viện.
#   powershell -ExecutionPolicy Bypass -File deploy\huggingface\prepare.ps1
#   powershell -ExecutionPolicy Bypass -File deploy\huggingface\prepare.ps1 -Out D:\thu-muc-khac
param([string]$Out = "D:\DevCache\cvmatch-hf-space")
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$Root = (Resolve-Path "$PSScriptRoot\..\..").Path

New-Item -ItemType Directory -Force $Out | Out-Null
# Xoá bản cũ (giữ .git để đẩy tiếp lên cùng Space)
Get-ChildItem -Force $Out | Where-Object Name -ne ".git" | Remove-Item -Recurse -Force

function Copy-Tree($src, $dst, [string[]]$excludeDirs, [string[]]$excludeFiles) {
    $args = @("$Root\$src", "$Out\$dst", "/E", "/NFL", "/NDL", "/NJH", "/NJS", "/NP")
    if ($excludeDirs)  { $args += "/XD"; $args += $excludeDirs }
    if ($excludeFiles) { $args += "/XF"; $args += $excludeFiles }
    robocopy @args | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "Chép $src lỗi (robocopy $LASTEXITCODE)" }
}

Copy-Tree "backend\app" "backend\app" @("__pycache__")
Copy-Tree "backend\knowledge_base" "backend\knowledge_base"
Copy-Item "$Root\backend\requirements.txt" "$Out\backend\"
Copy-Item "$Root\backend\constraints.txt" "$Out\backend\"
Copy-Tree "frontend" "frontend" @("node_modules", ".next") @(".env*", "tsconfig.tsbuildinfo", "Dockerfile", ".dockerignore")
foreach ($f in "Dockerfile", "start.sh", "Caddyfile", "README.md", ".gitattributes") {
    Copy-Item "$PSScriptRoot\$f" "$Out\"
}

# Kiểm tra an toàn: không được có file .env hay chuỗi giống API key
$leak = Get-ChildItem -Recurse -Force -File $Out | Where-Object { $_.FullName -notmatch "\\.git\\" } |
    Select-String -Pattern "gsk_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,}|sk-ant-[A-Za-z0-9_-]{20,}|xkeysib-[A-Za-z0-9-]{20,}|eyJ[A-Za-z0-9_-]{20,}\.eyJ[A-Za-z0-9_-]{20,}" -List
if ($leak -or (Get-ChildItem -Recurse -Force -File $Out -Filter ".env*" | Where-Object Name -ne ".env.example")) {
    throw "Phát hiện file .env hoặc API key trong $Out — dừng lại, không đẩy lên."
}

Push-Location $Out
try {
    if (-not (Test-Path ".git")) { git init -q -b main; git config core.autocrlf false; git lfs install --local | Out-Null }
    git add -A
    git -c user.name="CVMatch" -c user.email="cvmatch@localhost" commit -q -m "Cập nhật CVMatch" 2>$null
    Write-Host "Đã chuẩn bị: $Out" -ForegroundColor Green
    git log --oneline -1
    if (-not (git remote)) {
        Write-Host "Tiếp theo (một lần): git -C `"$Out`" remote add origin https://huggingface.co/spaces/<ten-ban>/cvmatch"
    }
    Write-Host "Đẩy lên:  git -C `"$Out`" push -u origin main --force"
} finally { Pop-Location }
