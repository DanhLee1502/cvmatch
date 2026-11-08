# Chụp ảnh bảng logo bằng Edge headless. Chạy: powershell -ExecutionPolicy Bypass -File render.ps1
$dir = $PSScriptRoot
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$profile = "D:\DevCache\claude-tmp\edge-headless"
foreach ($f in Get-ChildItem "$dir\*.html") {
  $size = if ($f.BaseName -eq "overview") { "1500,430" } else { "1320,780" }
  $png = Join-Path $dir ($f.BaseName + ".png")
  Remove-Item $png -ErrorAction SilentlyContinue
  $url = "file:///" + $f.FullName.Replace("\", "/")
  & $edge --headless=new --disable-gpu --hide-scrollbars --user-data-dir="$profile" ("--window-size=" + $size) --virtual-time-budget=6000 --screenshot="$png" $url 2>$null | Out-Null
  Start-Sleep -Milliseconds 300
  "{0} {1}" -f $f.BaseName, (Test-Path $png)
}
