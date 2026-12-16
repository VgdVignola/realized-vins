# VinS Realized · GUARDIANO di Windows (v2.6.2). Lo avvia l'attività pianificata «VinS WSL sempre acceso» all'accesso (accesso automatico attivo)
# e resta in esecuzione: ogni minuto controlla che Ubuntu sia acceso e che le porte di VinS siano raggiungibili dalla tailnet.
#   1. Ubuntu sempre acceso: un «sleep infinity» tiene viva la distribuzione (con vmIdleTimeout=-1 in .wslconfig).
#   2. Dalla tailnet a Ubuntu: «tailscale serve» TCP su 9903, 9904, 9905, 9003, 9906 verso 127.0.0.1 (come già 2222 -> 127.0.0.1:2223 per SSH).
#      Con la rete NAT Windows inoltra 127.0.0.1 a Ubuntu da solo: nessun indirizzo da inseguire, nessuna contesa di porte.
#      Se una voce manca (es. dopo un aggiornamento di Tailscale) la rimette.
# Registro: C:\Realized\avvio_vins.log
param([string]$Distro = 'Ubuntu-24.04')
$Log = 'C:\Realized\avvio_vins.log'
New-Item -ItemType Directory -Force -Path (Split-Path $Log) | Out-Null
function Scrivi($t) { "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $t" | Out-File $Log -Append -Encoding utf8 }
$TS = (Get-Command tailscale.exe -ErrorAction SilentlyContinue).Source
if (-not $TS) { $TS = 'C:\Program Files\Tailscale\tailscale.exe' }
$Porte = 9903, 9904, 9905, 9003, 9906     # 9003: fatture energia (fatture_server.py) · 9906: Excel dei Comuni (schede_server.py, v2.33.0)
$ultimo = ''
Scrivi "guardiano avviato ($Distro)"
while ($true) {
  try {
    $vivo = Get-CimInstance Win32_Process -Filter "Name='wsl.exe'" | Where-Object { $_.CommandLine -like "*$Distro*sleep infinity*" }
    if (-not $vivo) {
      Start-Process wsl.exe -ArgumentList "-d $Distro -u root -e sleep infinity" -WindowStyle Hidden
      Scrivi 'Ubuntu avviato'; Start-Sleep 20
    }
    $serve = (& $TS serve status 2>&1 | Out-String)
    foreach ($p in $Porte) {
      if ($serve -notmatch "127\.0\.0\.1:$p\b") {
        & $TS serve --bg --tcp $p "tcp://127.0.0.1:$p" 2>&1 | Out-Null
        Scrivi "tailscale serve: porta $p rimessa verso 127.0.0.1:$p"
      }
    }
    $stato = ($Porte | ForEach-Object { "$_=" + [bool](Test-NetConnection 127.0.0.1 -Port $_ -InformationLevel Quiet -WarningAction SilentlyContinue) }) -join ' '
    if ($stato -ne $ultimo) { Scrivi "porte: $stato"; $ultimo = $stato }
  } catch { Scrivi "errore: $($_.Exception.Message)" }
  Start-Sleep 60
}
