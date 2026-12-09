# Da eseguire UNA volta in PowerShell come amministratore: Ubuntu parte all'accensione del PC e resta acceso.
$a = New-ScheduledTaskAction -Execute "wsl.exe" -Argument "-d Ubuntu-24.04 -u root -e sleep infinity"
$t = New-ScheduledTaskTrigger -AtStartup
$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit 0 -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName "VinS WSL sempre acceso" -Action $a -Trigger $t -Settings $s -User "$env:USERNAME" -RunLevel Highest -Force
# Porte di VinS aperte solo per la rete Tailscale
New-NetFirewallRule -DisplayName "VinS 9903-9905 da Tailscale" -Direction Inbound -Protocol TCP -LocalPort 9903,9904,9905 -RemoteAddress 100.64.0.0/10 -Action Allow
New-NetFirewallRule -DisplayName "VinS SSH 2222 da Tailscale" -Direction Inbound -Protocol TCP -LocalPort 2222 -RemoteAddress 100.64.0.0/10 -Action Allow
Write-Host "Fatto. Al prossimo avvio Ubuntu parte da solo."
