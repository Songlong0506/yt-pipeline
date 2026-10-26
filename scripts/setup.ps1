# Cài môi trường cho Xưởng video trên Windows: Python 3.10+, ffmpeg, .venv, thư viện, Chromium.
# Xuong-video.bat gọi file này khi máy chưa có môi trường. Chạy tay cũng được:
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
# Chạy lại nhiều lần không sao: bước nào xong rồi thì bỏ qua.
# Lời nhắn để không dấu để hiện đúng trên mọi cửa sổ cmd/PowerShell.

# tự kiểm tra $LASTEXITCODE; "Stop" làm PowerShell 5.1 báo lỗi khi lệnh ngoài ghi ra stderr
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Step($msg) { Write-Host ""; Write-Host "== $msg" -ForegroundColor Cyan }
function Ok($msg) { Write-Host "   OK  $msg" -ForegroundColor Green }
function Warn($msg) { Write-Host "   !   $msg" -ForegroundColor Yellow }
function Fail($msg) { Write-Host ""; Write-Host "LOI: $msg" -ForegroundColor Red; exit 1 }

function Update-PathFromRegistry {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}

# trả về đường dẫn python.exe nếu lệnh chạy được và là Python >= 3.10
function Get-PyExe([string]$exe, [string[]]$pre = @()) {
    try {
        $out = & $exe @pre -c "import sys; print(sys.executable if sys.version_info >= (3, 10) else '')" 2>$null
        if ($LASTEXITCODE -eq 0 -and "$out".Trim()) { return "$out".Trim() }
    } catch {}
    return $null
}

function Find-Python {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        $p = Get-PyExe "py" @("-3"); if ($p) { return $p }
    }
    # bỏ qua python.exe "giả" của Microsoft Store trong WindowsApps
    foreach ($c in @(Get-Command python -CommandType Application -All -ErrorAction SilentlyContinue)) {
        if ($c.Source -like "*\WindowsApps\*") { continue }
        $p = Get-PyExe $c.Source; if ($p) { return $p }
    }
    $dirs = @("$env:LOCALAPPDATA\Programs\Python", $env:ProgramFiles)
    foreach ($d in Get-ChildItem -Path $dirs -Filter "Python3*" -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending) {
        $exe = Join-Path $d.FullName "python.exe"
        if (Test-Path $exe) { $p = Get-PyExe $exe; if ($p) { return $p } }
    }
    return $null
}

$hasWinget = [bool](Get-Command winget -ErrorAction SilentlyContinue)
function Install-Winget([string]$id, [string]$name) {
    if (-not $hasWinget) { return $false }
    Write-Host "   Dang cai $name qua winget..."
    & winget install -e --id $id --accept-package-agreements --accept-source-agreements
    Update-PathFromRegistry
    return $true
}

$venvPy = Join-Path $root ".venv\Scripts\python.exe"

# 1. Python (chỉ cần khi chưa có .venv dùng được)
Step "Python 3.10+"
$venvOk = (Test-Path $venvPy) -and (Get-PyExe $venvPy)
if ($venvOk) {
    Ok "Da co .venv"
} else {
    $py = Find-Python
    if (-not $py) {
        if (-not (Install-Winget "Python.Python.3.12" "Python 3.12")) {
            Fail "Khong thay Python 3.10+ va may khong co winget. Cai Python tai https://www.python.org/downloads/ (tick 'Add to PATH') roi chay lai."
        }
        $py = Find-Python
        if (-not $py) { Fail "Cai Python xong nhung chua tim thay. Dong cua so nay, mo lai Xuong-video.bat." }
    }
    Ok $py
}

# 2. ffmpeg (thiếu thì vẫn mở được giao diện, chỉ chưa render được)
Step "ffmpeg"
if (Get-Command ffmpeg -ErrorAction SilentlyContinue) {
    Ok (Get-Command ffmpeg).Source
} else {
    [void](Install-Winget "Gyan.FFmpeg" "ffmpeg")
    if (Get-Command ffmpeg -ErrorAction SilentlyContinue) { Ok (Get-Command ffmpeg).Source }
    else { Warn "Chua cai duoc ffmpeg - can de render video. Cai tay: winget install Gyan.FFmpeg (hoac https://ffmpeg.org), roi mo lai cua so." }
}

# 3. .venv
Step "Moi truong ao .venv"
if (-not $venvOk) {
    if (Test-Path ".venv") {
        Warn ".venv cu bi hong (vd. Python da bi go/doi cho) - tao lai"
        Remove-Item -Recurse -Force ".venv" -ErrorAction Stop
    }
    & $py -m venv .venv
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $venvPy)) { Fail "Khong tao duoc .venv" }
}
Ok ".venv"

# 4. thư viện
Step "Thu vien Python (requirements.txt)"
& $venvPy -m pip install --upgrade pip --disable-pip-version-check -q
if ($LASTEXITCODE -ne 0) { Warn "Khong nang cap duoc pip - van tiep tuc" }
& $venvPy -m pip install -r requirements.txt --disable-pip-version-check
if ($LASTEXITCODE -ne 0) { Fail "pip install -r requirements.txt that bai (xem loi o tren; thuong do mat mang)" }
Ok "Da cai thu vien"

# 5. Chromium cho Playwright
Step "Trinh duyet Chromium (Playwright)"
& $venvPy -m playwright install chromium
if ($LASTEXITCODE -ne 0) { Fail "Khong tai duoc Chromium (python -m playwright install chromium)" }
Ok "Chromium"

# 6. Claude Code CLI - không tự cài, chỉ nhắc
Step "Claude Code CLI"
if (Get-Command claude -ErrorAction SilentlyContinue) { Ok (Get-Command claude).Source }
else { Warn "Chua thay lenh 'claude'. Cac nut 'Claude viet nhap / dung video' trong giao dien can no. Cai theo https://docs.claude.com/en/docs/claude-code roi dang nhap mot lan." }

# 7. tổng kiểm tra - chỉ để xem, không chặn (vd. giọng đọc tuỳ chọn chưa cài)
Step "Kiem tra tong the (tools/doctor.py)"
& $venvPy tools\doctor.py
if ($LASTEXITCODE -ne 0) { Warn "Con muc can xu ly o tren (giao dien van mo duoc)." }

Write-Host ""
Write-Host "Cai dat xong." -ForegroundColor Green
exit 0
