# Cài job gửi mức dùng Claude 10 phút/lần trên mini PC chạy Windows (Task Scheduler).
# Chạy trong PowerShell:  powershell -ExecutionPolicy Bypass -File "$HOME\kindle-dashboard-pc\install_windows.ps1"
$ErrorActionPreference = "Stop"
$Dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Script = Join-Path $Dir "claude_usage.py"

$Py = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $Py) { $Py = (Get-Command python.exe -ErrorAction SilentlyContinue).Source }
if (-not $Py -or $Py -like "*WindowsApps*") {
  Write-Host "Chua co Python. Cai Python 3 tu https://www.python.org/downloads/ (tick 'Add python.exe to PATH') roi chay lai."
  exit 1
}
if (-not (Test-Path "$HOME\.kindle-dashboard-url")) {
  Write-Host "Thieu file $HOME\.kindle-dashboard-url (xem README, Phan 5, buoc 3)"
  exit 1
}

if (-not (Test-Path "$HOME\.claude\.credentials.json")) {
  Write-Host "Chua dang nhap Claude Code. Mo PowerShell moi, go 'claude', dang nhap, go /exit roi chay lai file nay."
  exit 1
}

$Action  = New-ScheduledTaskAction -Execute $Py -Argument "`"$Script`"" -WorkingDirectory $Dir
# Chạy ngay khi đăng nhập Windows, rồi 10 phút/lần trong lúc máy bật
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$Trigger.Repetition = (New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 10)).Repetition
$Trigger2 = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 10)
$Set     = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 5)
Register-ScheduledTask -TaskName "KindleClaudeUsage" -Action $Action -Trigger @($Trigger, $Trigger2) -Settings $Set -Force | Out-Null
Write-Host "Da cai task 'KindleClaudeUsage' chay 10 phut/lan. Chay thu lan dau:"
& $Py $Script
Write-Host "Xem ket qua trong $Dir\claude_usage.log"
