# VinS Realized · avvio SENZA accesso a Windows (v2.53.1). Da eseguire UNA volta in PowerShell COME AMMINISTRATORE. Si può rilanciare.
# Perché: il 22/12/2026 il PC si è riavviato, l'accesso automatico non è avvenuto e VinS è rimasto fermo fino al primo accesso a mano.
# Cosa fa: aggiunge l'attività «VinS avvio senza accesso», che all'accensione del PC lancia lo stesso guardiano di sempre.
# L'attività «VinS WSL sempre acceso» (all'accesso) NON si tocca: resta come seconda strada.
# La password di Windows la scrivi tu nella finestra di Windows: qui non si salva e non si stampa (la conserva Windows con l'attività). Serve la password, non il PIN.
# Uso:       powershell -ExecutionPolicy Bypass -File C:\Realized\avvio-senza-accesso.ps1
# Annullare: powershell -ExecutionPolicy Bypass -File C:\Realized\avvio-senza-accesso.ps1 -Annulla
param([string]$Distro = 'Ubuntu-24.04', [switch]$Annulla)
$ErrorActionPreference = 'Stop'
$Nome = 'VinS avvio senza accesso'
$Dest = 'C:\Realized\guardiano-vins.ps1'
$io = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
if (-not $io.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Apri PowerShell come amministratore e rilancia.' }
if ($Annulla) {
  Unregister-ScheduledTask -TaskName $Nome -Confirm:$false
  Write-Host "Attività «$Nome» tolta. Resta quella all'accesso."; return
}
if (-not (Test-Path $Dest)) { throw "Manca ${Dest}: lancia prima avvio-wsl-all-accensione.ps1" }
$Utente = "$env:USERDOMAIN\$env:USERNAME"     # WSL è dell'utente: con un altro utente Ubuntu non si troverebbe
$cred = Get-Credential -UserName $Utente -Message 'Password di Windows (non il PIN), per avviare VinS senza accesso'
if (-not $cred) { throw 'Nessuna password: non ho cambiato niente.' }
$azione = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$Dest`" -Distro $Distro"
$quando = New-ScheduledTaskTrigger -AtStartup
$quando.Delay = 'PT30S'
$regole = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew -StartWhenAvailable
Register-ScheduledTask -TaskName $Nome -Action $azione -Trigger $quando -Settings $regole -User $Utente -Password $cred.GetNetworkCredential().Password -RunLevel Highest -Force | Out-Null
Remove-Variable cred
Write-Host "Attività «$Nome» registrata: parte 30 secondi dopo l'accensione."
Write-Host 'Prova vera: riavvia il PC, NON entrare in Windows, e dopo 3 minuti apri dal Mac http://desktop-1hsp2e0:9903'
