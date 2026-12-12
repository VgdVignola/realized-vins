# VinS Realized · Windows Update senza riavvii a sorpresa (v2.9.0). Da eseguire UNA volta in PowerShell COME AMMINISTRATORE. Si può rilanciare.
# Uso:  powershell -ExecutionPolicy Bypass -File "\\wsl.localhost\Ubuntu-24.04\home\vins\Hermes\Realized - VinS\guida-tc\server-windows\windows-update-orari.ps1"
# Perché: il 12/12/2026 Windows Update ha riavviato il PC alle 02:21 e alle 08:37, nel mezzo dei giri notturni.
# Cosa fa (criteri di gruppo di Windows Update, chiavi documentate da Microsoft «Manage device restarts after updates»):
#   1. orario di attività 01:00-19:00 (massimo 18 ore): in queste ore Windows non riavvia da solo. Fuori orario (19:00-01:00) può riavviare.
#      Il giro notturno parte alle 02:30 e dura qualche ora: cade dentro l'orario protetto.
#   2. «niente riavvio automatico con utente collegato»: con l'accesso automatico attivo l'utente è sempre collegato, quindi Windows
#      installa gli aggiornamenti ma aspetta un riavvio fatto da te (il PC te lo segnala). Vale su Windows 11 Pro; su Home vale solo il punto 1.
#   3. salva i valori di prima in C:\Realized\windows-update-prima.json (per tornare indietro: -Ripristina).
# Anche se Windows riavviasse lo stesso, il giro notturno riparte da solo 15 minuti dopo l'accensione dai passi non ancora fatti.
param([switch]$Ripristina, [int]$Da = 1, [int]$A = 19)
$ErrorActionPreference = 'Stop'
$WU = 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate'; $AU = "$WU\AU"; $UX = 'HKLM:\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings'
$Copia = 'C:\Realized\windows-update-prima.json'
$voci = @(@($WU,'SetActiveHours'), @($WU,'ActiveHoursStart'), @($WU,'ActiveHoursEnd'), @($AU,'NoAutoRebootWithLoggedOnUsers'), @($AU,'AUOptions'), @($UX,'ActiveHoursStart'), @($UX,'ActiveHoursEnd'))
function Leggi($k, $n) { try { (Get-ItemProperty -Path $k -Name $n -ErrorAction Stop).$n } catch { $null } }
function Metti($k, $n, $v) { if (-not (Test-Path $k)) { New-Item -Path $k -Force | Out-Null }; Set-ItemProperty -Path $k -Name $n -Value $v -Type DWord }

if ($Ripristina) {
  if (-not (Test-Path $Copia)) { Write-Host "Non trovo $Copia: niente da ripristinare"; exit 1 }
  foreach ($x in (Get-Content $Copia -Raw | ConvertFrom-Json)) {
    if ($null -eq $x.valore) { Remove-ItemProperty -Path $x.chiave -Name $x.nome -ErrorAction SilentlyContinue } else { Metti $x.chiave $x.nome ([int]$x.valore) }
  }
  Write-Host 'Valori di Windows Update di prima rimessi.'; exit 0
}
if (($A - $Da + 24) % 24 -gt 18) { Write-Host 'L''orario di attività può durare al massimo 18 ore'; exit 1 }
New-Item -ItemType Directory -Force -Path 'C:\Realized' | Out-Null
if (-not (Test-Path $Copia)) {
  $voci | ForEach-Object { [pscustomobject]@{ chiave = $_[0]; nome = $_[1]; valore = (Leggi $_[0] $_[1]) } } | ConvertTo-Json | Set-Content $Copia -Encoding utf8
  Write-Host "1. valori di prima salvati in $Copia"
}
Metti $WU 'SetActiveHours' 1; Metti $WU 'ActiveHoursStart' $Da; Metti $WU 'ActiveHoursEnd' $A
Metti $UX 'ActiveHoursStart' $Da; Metti $UX 'ActiveHoursEnd' $A
Write-Host ("2. orario di attività {0:00}:00-{1:00}:00: niente riavvii automatici in queste ore" -f $Da, $A)
Metti $AU 'NoAutoRebootWithLoggedOnUsers' 1
if ($null -eq (Leggi $AU 'AUOptions')) { Metti $AU 'AUOptions' 4 }   # 4 = scarica e installa da solo (serve perché valga il punto 3)
$ed = (Get-CimInstance Win32_OperatingSystem).Caption
Write-Host "3. niente riavvio automatico con utente collegato ($ed$(if ($ed -match 'Home') { ': su Home Windows può ignorarlo, resta valido l''orario di attività' }))"
try { gpupdate /target:computer /force | Out-Null } catch { }
Write-Host 'Fatto. Ricordati ogni tanto di riavviare tu il PC quando Windows lo chiede (meglio di giorno, dopo le 9).'
