# Dừng CVMatch đã chạy bằng deploy\local\start.ps1
$PidFile = Join-Path (Resolve-Path "$PSScriptRoot\..\..").Path ".local\pids.txt"
if (-not (Test-Path $PidFile)) { Write-Host "CVMatch không chạy."; return }
foreach ($line in Get-Content $PidFile) {
    $name, $id = $line -split " "
    # /T: dừng cả tiến trình con (python.exe trong venv là trình khởi chạy, uvicorn chạy ở tiến trình con)
    # Chạy qua cmd: tiến trình đã tắt (vd sau khi khởi động lại máy) thì taskkill báo lỗi, không làm dừng script
    cmd /c "taskkill /PID $id /T /F >nul 2>&1"
    if ($LASTEXITCODE -eq 0) { Write-Host "Đã dừng $name (PID $id)" } else { Write-Host "$name (PID $id) đã dừng từ trước" }
}
Remove-Item $PidFile
