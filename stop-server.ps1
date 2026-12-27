$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$pidFile = Join-Path $root 'server\logs\server.pid'
$stopped = $false
if (Test-Path $pidFile) {
    $procId = 0
    [void][int]::TryParse((Get-Content $pidFile -ErrorAction SilentlyContinue | Select-Object -First 1), [ref]$procId)
    if ($procId -gt 0) {
        $proc = Get-Process -Id $procId -ErrorAction SilentlyContinue
        if ($proc -and $proc.ProcessName -match 'python') {
            Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
            Write-Host "已停止服务进程 PID=$procId"
            $stopped = $true
        }
    }
}
Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -match 'cfdg_server\.py' } |
    ForEach-Object {
        Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
        Write-Host "已停止残留服务进程 PID=$($_.ProcessId)"
        $stopped = $true
    }
if (-not $stopped) { Write-Host '没有发现运行中的 cfdg_server.py 进程。' }
