# Bộ cài cho Windows. Không cần quyền quản trị, không đụng tới phần mềm khác trên máy.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$Goc = $PSScriptRoot
$CongCu = Join-Path $Goc '.congcu'
$Pixi = Join-Path $CongCu 'pixi.exe'
$Link = 'https://github.com/prefix-dev/pixi/releases/download/v0.87.0/pixi-x86_64-pc-windows-msvc.exe'
$Ma = 'b0d7245399db59479916cf5a0e888e9488a010aaa7dd0eef098021ae89a1b42e'

function Dung($chu) { Write-Host "`nLỖI: $chu" -ForegroundColor Red; exit 1 }
function DungBan { (Test-Path $Pixi) -and ((Get-FileHash $Pixi -Algorithm SHA256).Hash -eq $Ma) }

if (-not [Environment]::Is64BitOperatingSystem) { Dung 'Cần Windows 64-bit.' }
if ($Goc -match '[^\x21-\x7E]|OneDrive') {
    # Giọng đọc không chạy được khi đường dẫn có dấu tiếng Việt, nên tự chép sang chỗ chuẩn (không xoá, không đè bài đã soạn)
    $Dich = 'C:\TroLyToan'
    Write-Host "Thư mục hiện tại có dấu, có khoảng trắng hoặc nằm trong OneDrive. Tự chuyển sang $Dich và cài ở đó."
    New-Item -ItemType Directory -Force $Dich | Out-Null
    Get-ChildItem -LiteralPath $Goc -Force | Where-Object { $_.Name -notin '.git', '.pixi', '.congcu', 'san-pham', 'du-an' } |
        ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $Dich -Recurse -Force }
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Dich 'cai-dat.ps1')
    if ($LASTEXITCODE -eq 0) { Write-Host "Từ nay làm việc trong thư mục $Dich" -ForegroundColor Green }
    exit $LASTEXITCODE
}
$Trong = (Get-PSDrive -Name $Goc.Substring(0, 1)).Free / 1GB
if ($Trong -lt 6) { Dung ("Ổ đĩa chỉ còn {0:N1} GB trống, cần ít nhất 6 GB." -f $Trong) }

New-Item -ItemType Directory -Force $CongCu, (Join-Path $Goc 'san-pham'), (Join-Path $Goc 'du-an') | Out-Null
Write-Host '[1/3] Tải trình cài đặt...'
if (-not (DungBan)) {
    foreach ($lan in 1..3) {
        try { Invoke-WebRequest -UseBasicParsing $Link -OutFile $Pixi; break }
        catch { if ($lan -eq 3) { Dung "Không tải được từ GitHub: $_" }; Start-Sleep 5 }
    }
    if (-not (DungBan)) { Remove-Item $Pixi -Force; Dung 'Tệp tải về không đúng mã kiểm tra, hãy chạy lại.' }
}

Write-Host '[2/3] Cài các phần mềm cần thiết (vài phút, tuỳ tốc độ mạng)...'
foreach ($lan in 1..3) {
    & $Pixi install --frozen --manifest-path (Join-Path $Goc 'pixi.toml')
    if ($LASTEXITCODE -eq 0) { break }
    if ($lan -eq 3) { Dung 'Cài phần mềm không thành công. Kiểm tra mạng rồi chạy lại, phần đã tải được giữ nguyên.' }
    Start-Sleep 5
}

Write-Host '[3/3] Tải giọng đọc tiếng Việt và chạy thử...'
& (Join-Path $Goc 'chay.bat') kiem-tra
if ($LASTEXITCODE -ne 0) { Dung 'Chạy thử chưa đạt, xem thông báo phía trên.' }

$ManHinh = [Environment]::GetFolderPath('Desktop')
$w = New-Object -ComObject WScript.Shell
$l = $w.CreateShortcut((Join-Path $ManHinh 'De thi va video.lnk'))
$l.TargetPath = Join-Path $Goc 'san-pham'
$l.Save()
Write-Host 'Đã tạo lối tắt "De thi va video" trên màn hình.'
Write-Host "`nCÀI ĐẶT XONG." -ForegroundColor Green
exit 0
