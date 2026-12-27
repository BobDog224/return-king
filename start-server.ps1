param(
    [switch]$Lan,
    [switch]$Hidden,
    [int]$HttpPort = 19282,
    [int]$GamePort = 12101,
    [string]$AdvertiseHost = ''
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$serverDir = Join-Path $root 'server'
$logDir = Join-Path $serverDir 'logs'
Set-Location $serverDir

# Make sure the single runtime dependency is present.
python -c "import cryptography" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host '[错误] 缺少 Python 依赖 cryptography。请先执行： python -m pip install -r server\requirements.txt' -ForegroundColor Red
    exit 1
}

$serverArgs = @('cfdg_server.py', '--http-port', "$HttpPort", '--game-port', "$GamePort")
if ($Lan) {
    if (-not $AdvertiseHost) {
        $AdvertiseHost = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
            Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' } |
            Sort-Object InterfaceMetric | Select-Object -First 1 -ExpandProperty IPAddress)
    }
    if (-not $AdvertiseHost) {
        Write-Host '[错误] 未能自动识别局域网 IPv4，请用 -AdvertiseHost <本机IP> 指定。' -ForegroundColor Red
        exit 1
    }
    $serverArgs += @('--host', '0.0.0.0', '--advertise-host', $AdvertiseHost)
    Write-Host "局域网模式：监听 0.0.0.0，下发地址 ${AdvertiseHost}（HTTP ${HttpPort}，游戏 ${GamePort}）" -ForegroundColor Yellow
    Write-Host '提示：账号与游戏流量均为明文/未加固协议，仅用于可信的本地测试网络，切勿暴露到公网。' -ForegroundColor Yellow
} else {
    $serverArgs += @('--host', '127.0.0.1')
    Write-Host "本机模式：监听 127.0.0.1（模拟器请配合 scripts\adb-connect.ps1 做 adb reverse）" -ForegroundColor Cyan
}

if (Test-Path (Join-Path $logDir 'server.pid')) {
    $oldPid = 0
    [void][int]::TryParse((Get-Content (Join-Path $logDir 'server.pid') -ErrorAction SilentlyContinue | Select-Object -First 1), [ref]$oldPid)
    if ($oldPid -gt 0) {
        $oldProc = Get-Process -Id $oldPid -ErrorAction SilentlyContinue
        if ($oldProc -and $oldProc.ProcessName -match 'python') {
            Write-Host "发现已在运行的服务进程 PID=${oldPid}，先停止它…"
            Stop-Process -Id $oldPid -Force -ErrorAction SilentlyContinue
            Start-Sleep -Milliseconds 400
        }
    }
}

if ($Hidden) {
    New-Item -ItemType Directory -Force -Path $logDir | Out-Null
    $proc = Start-Process -FilePath 'python' -ArgumentList $serverArgs -WorkingDirectory $serverDir `
        -RedirectStandardOutput (Join-Path $logDir 'stdout.log') `
        -RedirectStandardError (Join-Path $logDir 'stderr.log') -PassThru -WindowStyle Hidden
    Set-Content -Path (Join-Path $logDir 'server.pid') -Value $proc.Id
    Start-Sleep -Seconds 1
    Write-Host "服务已在后台启动，PID=$($proc.Id)。日志：server\logs\server.log" -ForegroundColor Green
    Write-Host "健康检查：http://127.0.0.1:$HttpPort/healthz"
} else {
    Write-Host '按 Ctrl+C 停止服务。日志同时写入 server\logs\server.log' -ForegroundColor Green
    & python @serverArgs
}
