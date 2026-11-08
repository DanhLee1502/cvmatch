# Chụp ảnh các mẫu HTML bằng Edge headless (ảnh rộng 1440px). Chạy: powershell -File render.ps1 [tên-file-không-đuôi ...]
param([string[]]$Only)
$dir = $PSScriptRoot
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$profile = "D:\DevCache\claude-tmp\edge-headless"
$h = @{ "01-workspace"=800; "02-editorial"=960; "03-dashboard"=900; "04-chat-first"=900; "05-mesh-steps"=870;
        "06-neo-brutal"=880; "07-dark-radar"=810; "08-mobile-showcase"=1010; "09-search-simple"=790; "10-before-after"=880 }
foreach ($f in Get-ChildItem "$dir\*.html") {
  if ($Only -and ($Only -notcontains $f.BaseName)) { continue }
  $png = Join-Path $dir ($f.BaseName + ".png")
  Remove-Item $png -ErrorAction SilentlyContinue
  & $edge --headless=new --disable-gpu --hide-scrollbars --user-data-dir="$profile" ("--window-size=1440," + $h[$f.BaseName]) --virtual-time-budget=6000 --screenshot="$png" ("file:///" + ($f.FullName -replace '\\','/')) 2>$null | Out-Null
  Start-Sleep -Milliseconds 300
  "{0} {1}" -f $f.BaseName, (Test-Path $png)
}
