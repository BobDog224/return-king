param(
    [string]$Adb = 'D:\softwares\MuMuPlayer\nx_main\adb.exe',
    [string]$Serial = 'emulator-5554',
    [string]$HostIp = '127.0.0.1',
    [int]$HttpPort = 19282,
    [int]$GamePort = 12101,
    [string]$LocalJson = '',
    [switch]$NoReverse,
    [switch]$NoRestart,
    [switch]$NoRoot,
    [int]$WaitSeconds = 35
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path $Adb)) {
    $cmd = Get-Command adb -ErrorAction SilentlyContinue
    if ($cmd) { $Adb = $cmd.Source } else {
        Write-Host "[错误] 找不到 adb：$Adb。请用 -Adb <adb.exe路径> 指定（MuMu 通常在 MuMuPlayer\nx_main\adb.exe）。" -ForegroundColor Red
        exit 1
    }
}

$isLoopback = $HostIp -in @('127.0.0.1', 'localhost')
$pkg = 'com.chongfn.tmaoe'
$remoteJson = '/sdcard/Android/data/com.chongfn.tmaoe/files/local-server.json'

# adb writes progress/diagnostics to stderr; in Windows PowerShell 5.1 that
# would be treated as a terminating error under $ErrorActionPreference='Stop'.
# This wrapper merges stderr safely and restores the strict preference.
function Invoke-Adb {
    param([string[]]$AdbArgs)
    $old = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $output = & $Adb -s $Serial @AdbArgs 2>&1
        if ($LASTEXITCODE -ne 0) {
            Write-Host ("[adb 退出码 $LASTEXITCODE] " + (($output | Select-Object -First 3) -join ' | ')) -ForegroundColor DarkYellow
        }
        return $output
    } finally {
        $ErrorActionPreference = $old
    }
}

if (-not $NoRoot) {
    Write-Host '尝试 adb root（MuMu 需要开启 root 权限；失败不影响后续步骤）…'
    Invoke-Adb @('root') | Out-Null
    Start-Sleep -Milliseconds 1200
}
Invoke-Adb @('wait-for-device') | Out-Null

if (-not $NoReverse -and $isLoopback) {
    Write-Host "设置 adb reverse：tcp:${HttpPort} -> tcp:${HttpPort}，tcp:${GamePort} -> tcp:${GamePort}"
    Invoke-Adb @('reverse', "tcp:$HttpPort", "tcp:$HttpPort") | Out-Null
    Invoke-Adb @('reverse', "tcp:$GamePort", "tcp:$GamePort") | Out-Null
} elseif (-not $isLoopback) {
    Write-Host "局域网模式：客户端将直连 ${HostIp}（HTTP ${HttpPort} / 游戏 ${GamePort}）。请确认服务端以 -Lan 启动且防火墙已放行。" -ForegroundColor Yellow
}

$jsonPath = $LocalJson
if (-not $jsonPath) {
    $jsonPath = Join-Path $env:TEMP 'cfdg-local-server.json'
    $hostField = if ($isLoopback) { '127.0.0.1' } else { $HostIp }
    $httpBase = if ($isLoopback) { "http://127.0.0.1:$HttpPort" } else { "http://${HostIp}:$HttpPort" }
    $json = '{"host":"' + $hostField + '","port":' + $GamePort + ',"httpBase":"' + $httpBase + '","cdnBase":"' + $httpBase + '/cfdg/"}'
    [System.IO.File]::WriteAllText($jsonPath, $json, (New-Object System.Text.UTF8Encoding($false)))
}

Write-Host "推送 local-server.json -> $remoteJson"
Invoke-Adb @('shell', "mkdir -p /sdcard/Android/data/$pkg/files") | Out-Null
Invoke-Adb @('push', $jsonPath, $remoteJson) | Out-Null
Write-Host (Get-Content $jsonPath -Raw)

if (-not $NoRestart) {
    Write-Host '重启客户端…'
    Invoke-Adb @('logcat', '-c') | Out-Null
    Invoke-Adb @('shell', 'am', 'force-stop', $pkg) | Out-Null
    Start-Sleep -Milliseconds 600
    Invoke-Adb @('shell', 'am', 'start', '-W', '-n', "$pkg/com.localxx.BootActivity") |
        Select-String -Pattern 'Status|TotalTime' | ForEach-Object { $_.Line }
    Write-Host "等待 ${WaitSeconds}s 让客户端完成登录与场景加载…"
    Start-Sleep -Seconds $WaitSeconds
    $log = Join-Path (Split-Path -Parent $PSScriptRoot) 'server\logs\server.log'
    if (Test-Path $log) {
        Write-Host '--- server.log 最近事件 ---' -ForegroundColor Cyan
        Get-Content $log -Encoding UTF8 | Select-String -Pattern 'CSHeader|sent .*S2C type=|disconnected|Login_C2S' |
            Select-Object -Last 12 | ForEach-Object { $_.Line.Substring(0, [Math]::Min(200, $_.Line.Length)) }
    } else {
        Write-Host "[提示] 未找到服务端日志 ${log}，请确认服务端已启动。" -ForegroundColor Yellow
    }
    Write-Host '--- 客户端关键日志 ---' -ForegroundColor Cyan
    Invoke-Adb @('logcat', '-d', '-t', '400', '-v', 'time') |
        Select-String -Pattern 'ORIGINAL_LOGIN109|ORIGINAL_SCENE_POST_ENTERED|already newbie over|LOCAL_LOGIN_FORM_HIDDEN|LOGIN_FAILURE|raid time out|OnErrored' |
        Select-Object -Last 10 | ForEach-Object { $_.Line.Substring(0, [Math]::Min(200, $_.Line.Length)) }
    Write-Host '完成。如果屏幕停在登录框（此前会话已登出），请手动输入账号密码登录。' -ForegroundColor Green
}
