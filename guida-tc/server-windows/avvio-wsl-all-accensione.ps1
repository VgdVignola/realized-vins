# VinS Realized · da eseguire UNA volta in PowerShell COME AMMINISTRATORE (v2.6.2). Si può rilanciare.
# Ubuntu parte all'accensione e resta acceso; le porte di VinS arrivano a Ubuntu con «tailscale serve» (rete NAT).
# Uso (con Ubuntu acceso):  powershell -ExecutionPolicy Bypass -File "\\wsl.localhost\Ubuntu-24.04\home\vins\Hermes\Realized - VinS\guida-tc\server-windows\avvio-wsl-all-accensione.ps1"
param([string]$Distro = 'Ubuntu-24.04', [switch]$Mirrored)
$ErrorActionPreference = 'Stop'
$Qui = Split-Path -Parent $MyInvocation.MyCommand.Path
$Dest = 'C:\Realized\guardiano-vins.ps1'
New-Item -ItemType Directory -Force -Path 'C:\Realized' | Out-Null
Copy-Item (Join-Path $Qui 'guardiano-vins.ps1') $Dest -Force     # su C:\ perché all'accesso Ubuntu (e quindi \\wsl.localhost) non c'è ancora
Write-Host "1. guardiano copiato in $Dest"

# 2. .wslconfig: rete NAT (niente più contese di porte con Tailscale) e Ubuntu mai spento per inattività
$Cfg = Join-Path $env:USERPROFILE '.wslconfig'
if (Test-Path $Cfg) { Copy-Item $Cfg "$Cfg.bak-$(Get-Date -Format 'yyyyMMdd-HHmm')" }
$rete = if ($Mirrored) { 'mirrored' } else { 'nat' }
@"
[wsl2]
networkingMode=$rete
vmIdleTimeout=-1
memory=24GB
processors=8
"@ | Set-Content -Path $Cfg -Encoding ascii
Write-Host "2. $Cfg scritto (rete $rete, copia del vecchio file accanto)"

# 3. attività pianificata: ALL'ACCESSO (l'accesso automatico è attivo). «All'avvio» con l'utente senza password salvata non parte mai.
$azione = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$Dest`" -Distro $Distro"
$quando = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$regole = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew -StartWhenAvailable
$chi = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Highest
Register-ScheduledTask -TaskName 'VinS WSL sempre acceso' -Action $azione -Trigger $quando -Settings $regole -Principal $chi -Force | Out-Null
Write-Host '3. attività «VinS WSL sempre acceso» registrata (all''accesso, riparte da sola se si ferma)'

# 4. dalla tailnet a Ubuntu con «tailscale serve» (come già per SSH 2222 -> 127.0.0.1:2223), e firewall solo per la tailnet
$TS = (Get-Command tailscale.exe -ErrorAction SilentlyContinue).Source
if (-not $TS) { $TS = 'C:\Program Files\Tailscale\tailscale.exe' }
foreach ($p in 9903, 9904, 9905) { & $TS serve --bg --tcp $p "tcp://127.0.0.1:$p" | Out-Null }
& $TS serve status
foreach ($r in @(@{n='VinS 9903-9905 da Tailscale'; p=@(9903,9904,9905)}, @{n='VinS SSH 2222 da Tailscale'; p=@(2222)})) {
  if (-not (Get-NetFirewallRule -DisplayName $r.n -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -DisplayName $r.n -Direction Inbound -Protocol TCP -LocalPort $r.p -RemoteAddress 100.64.0.0/10 -Action Allow | Out-Null
  }
}
Write-Host '4. tailscale serve per 9903-9905 e firewall pronti'

# 5. ripartenza pulita: WSL si spegne (anche Docker e l'altra Ubuntu, per pochi secondi) e il guardiano lo riaccende
wsl.exe --shutdown
Start-Sleep 5
Start-ScheduledTask -TaskName 'VinS WSL sempre acceso'
Write-Host '5. WSL riavviato con la nuova rete. Tra 1-2 minuti:  Get-Content C:\Realized\avvio_vins.log -Tail 5'
Write-Host '   Prova vera: riavvia il PC e senza toccare nulla apri dal Mac http://desktop-1hsp2e0:9903'
