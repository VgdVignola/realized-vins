# VinS Realized · GUARDIANO di Windows (v2.6.2). Lo avvia l'attività pianificata «VinS WSL sempre acceso» all'accesso (accesso automatico attivo)
# e resta in esecuzione: ogni minuto controlla che Ubuntu sia acceso e che le porte della tailnet portino a Ubuntu.
#   1. Ubuntu sempre acceso: un «sleep infinity» tiene viva la distribuzione (con vmIdleTimeout=-1 in .wslconfig).
#   2. Con la rete NAT l'indirizzo di Ubuntu cambia a ogni avvio: inoltro (netsh portproxy) dall'IP Tailscale di Windows
#      verso Ubuntu per 9903, 9904, 9905 e 2222 (SSH), rifatto solo quando un indirizzo cambia.
#   3. Con la rete «mirrored» l'inoltro non serve e non si tocca.
# Registro: C:\Realized\avvio_vins.log
param([string]$Distro = 'Ubuntu-24.04')
$Log = 'C:\Realized\avvio_vins.log'
New-Item -ItemType Directory -Force -Path (Split-Path $Log) | Out-Null
function Scrivi($t) { "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $t" | Out-File $Log -Append -Encoding utf8 }
function InWsl($cmd) { (& wsl.exe -d $Distro -u root -e sh -c $cmd 2>$null | Out-String).Trim() }
$ultimo = ''
Scrivi "guardiano avviato ($Distro)"
while ($true) {
  try {
    $vivo = Get-CimInstance Win32_Process -Filter "Name='wsl.exe'" | Where-Object { $_.CommandLine -like "*$Distro*sleep infinity*" }
    if (-not $vivo) {
      Start-Process wsl.exe -ArgumentList "-d $Distro -u root -e sleep infinity" -WindowStyle Hidden
      Scrivi 'Ubuntu avviato'; Start-Sleep 20
    }
    $ipWsl = (InWsl 'hostname -I') -split '\s+' | Where-Object { $_ -match '^\d+\.\d+\.\d+\.\d+$' -and $_ -notlike '100.*' } | Select-Object -First 1
    $ipWin = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Select-Object -ExpandProperty IPAddress
    $ipTs = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object { $_.IPAddress -like '100.*' -and $_.InterfaceAlias -like '*Tailscale*' } | Select-Object -First 1 -ExpandProperty IPAddress
    $ssh = InWsl "sshd -T 2>/dev/null | awk '/^port /{print `$2; exit}'"
    if (-not $ssh) { $ssh = '2222' }
    $chiave = "$ipWsl|$ipTs|$ssh"
    if (-not $ipWsl -or -not $ipTs) {
      if ($chiave -ne $ultimo) { Scrivi "in attesa: IP Ubuntu='$ipWsl' IP Tailscale='$ipTs'"; $ultimo = $chiave }
    } elseif ($ipWin -contains $ipWsl) {
      if ($chiave -ne $ultimo) { Scrivi "rete mirrored: inoltro delle porte non necessario"; $ultimo = $chiave }
    } elseif ($chiave -ne $ultimo) {
      $porte = [ordered]@{ '9903' = '9903'; '9904' = '9904'; '9905' = '9905'; '2222' = $ssh }
      foreach ($p in $porte.Keys) {
        netsh interface portproxy delete v4tov4 listenport=$p listenaddress=$ipTs 2>$null | Out-Null
        netsh interface portproxy add v4tov4 listenport=$p listenaddress=$ipTs connectport=$($porte[$p]) connectaddress=$ipWsl | Out-Null
      }
      Scrivi "inoltro porte $ipTs -> $ipWsl (9903 9904 9905, ssh 2222 -> $ssh)"; $ultimo = $chiave
    }
  } catch { Scrivi "errore: $($_.Exception.Message)" }
  Start-Sleep 60
}
