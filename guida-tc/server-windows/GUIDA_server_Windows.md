# VinS Realized sul PC Windows usato come server (v2.3.0, 09/12/2026)

PC: Windows 11, 32 GB di RAM. VinS gira dentro **Ubuntu (WSL2)**; si raggiunge solo dalla rete **Tailscale**.
Tempo stimato: circa 1 ora e mezza, più la copia dei dati (circa 5 GB) e lo scarico di iCloud.

---

## Fase 1 · Windows (10 minuti)
1. Impostazioni → Windows Update → installa tutto e riavvia.
2. Impostazioni → Sistema → Alimentazione → **Sospensione: Mai** (schermo spento dopo 10 minuti va bene).
3. Windows Update → Opzioni avanzate → **Orario di attività manuale 07:00–01:00**: i riavvii automatici avvengono solo tra l'1 e le 7.
4. Accesso automatico: tasto Windows + R → `netplwiz` → togli la spunta a «Gli utenti devono immettere un nome utente e una password».
5. Se il BIOS lo permette: «Restore on AC power loss» = **Power On**.

## Fase 2 · Tailscale (5 minuti)
1. Scarica Tailscale da tailscale.com/download/windows ed entra con **lo stesso account** del Mac.
2. Su login.tailscale.com → Machines → il nuovo PC → menu «…» → **Disable key expiry**.
3. Annota il **nome del PC** in Tailscale (es. `pc-server`): serve nei passi dopo.

## Fase 3 · iCloud per Windows (10 minuti + lo scarico)
1. Microsoft Store → **iCloud** → entra con il tuo Apple ID → attiva **iCloud Drive**.
2. Esplora file → iCloud Drive → tasto destro sulla cartella **Realized** → **Mantieni sempre su questo dispositivo**.
   Lascia scaricare: le fonti ufficiali e la libreria degli atti sono grandi.

## Fase 4 · Ubuntu dentro Windows (15 minuti)
1. Copia sul PC la cartella `server-windows` (questa) — per esempio da iCloud Drive o con una chiavetta.
2. Copia il file `wslconfig.txt` in `C:\Users\<tuo-utente>\` e **rinominalo `.wslconfig`**.
3. Start → **PowerShell** → tasto destro → **Esegui come amministratore**:
   ```
   wsl --install -d Ubuntu-24.04
   ```
   Riavvia quando lo chiede. Al primo avvio di Ubuntu crea l'utente **vins** con una password.
4. Dentro Ubuntu:
   ```
   sudo tee /etc/wsl.conf <<< $'[boot]\nsystemd=true'
   sudo apt update && sudo apt install -y openssh-server rsync
   sudo sed -i 's/^#\?Port .*/Port 2222/' /etc/ssh/sshd_config && sudo systemctl enable --now ssh
   ```
5. In PowerShell **come amministratore**, con Ubuntu acceso:
   ```
   powershell -ExecutionPolicy Bypass -File "\\wsl.localhost\Ubuntu-24.04\home\vins\Hermes\Realized - VinS\guida-tc\server-windows\avvio-wsl-all-accensione.ps1"
   ```
   Fa tutto da solo (v2.6.2): scrive `.wslconfig` con rete **NAT** e Ubuntu mai spento per inattività, copia il **guardiano** in `C:\Realized\guardiano-vins.ps1`, registra l'attività «VinS WSL sempre acceso» **all'accesso** (l'accesso automatico di Windows deve essere attivo), apre il firewall solo per Tailscale e riavvia WSL.
   Le porte 9903, 9904, 9905 passano da **tailscale serve** verso 127.0.0.1, come già l'SSH (2222 → 2223): in rete NAT Windows inoltra 127.0.0.1 a Ubuntu da solo. Il guardiano resta acceso: ogni minuto controlla che Ubuntu giri e che le voci di tailscale serve ci siano. Registro: `C:\Realized\avvio_vins.log`.
   Per tornare alla rete di prima: rilancia lo script con `-Mirrored`.
6. Riapri Ubuntu (menu Start → Ubuntu).

## Fase 5 · Copia del progetto dal Mac (10–30 minuti)
Sul **Mac**, nel Terminale:
```
bash "/Users/vincenzovignola/Hermes/Realized - VinS/guida-tc/server-windows/copia-dal-mac.sh" pc-server
```
(al posto di `pc-server` il nome della Fase 2; chiede la password dell'utente vins di Ubuntu).
La copia si può rilanciare quando vuoi: trasferisce solo le differenze.

## Fase 6 · Installazione automatica (20–30 minuti)
Dentro **Ubuntu**:
```
bash ~/Hermes/"Realized - VinS"/guida-tc/server-windows/installa_server.sh <utente-windows>
```
Lo script:
- installa i programmi (Python, Chrome, pandoc, ffmpeg…) e le librerie;
- collega iCloud Drive di Windows nello stesso percorso del Mac;
- crea i servizi **vins-9903, vins-9904, vins-9905** e il **pianificatore** ogni 15 minuti.
Alla fine mostra le tre porte con il codice **200**.

Prova dal Mac: `http://pc-server:9903`, `:9904`, `:9905`.

## Libreria atti in C:\Realized\library
La libreria atti (9904) sul server sta in **C:\Realized\library** (in Ubuntu: `/mnt/c/Realized/library`). L’installazione la crea e ci copia tutto da iCloud `Realized/libreria-atti`; se iCloud non aveva ancora finito di scaricare, rilancia dentro Ubuntu: `bash server-windows/sposta_libreria.sh`. La copia in iCloud resta come scorta. Sul Mac VinS continua a usare iCloud.

## Fase 7 · Periodo di prova (una settimana)
- Sul server: pagine accese, **bot Telegram spento**, **giro notturno spento**. Il Mac continua a lavorare come oggi.
- Ogni tanto aggiorna i dati del server rilanciando la copia della Fase 5.

## Fase 8 · Passaggio definitivo
1. **Mac**: spegni il bot e i giri automatici.
   - Si scaricano i servizi `it.vins.realized-notte` e `it.vins.aggiornamenti`.
   - Il 9903 si riavvia con `VINS_NO_TELEGRAM=1`.

   Lo faccio io, quando me lo dici.
2. Ultima copia dei dati dal Mac (Fase 5).
3. **Server**: in `~/vins.env` metti `#` davanti a `VINS_NO_TELEGRAM=1`, poi:
   ```
   sudo systemctl restart vins-9903
   sudo systemctl enable --now vins-notte.timer
   ```
4. Da quel momento il lavoro gira sul server. Dal Mac, dal telefono o dagli altri dispositivi collegati a Tailscale si apre `http://pc-server:9903`.

## Codice su GitHub e Claude nel cloud
Il giro è questo: **Claude nel cloud scrive il codice → tu approvi su GitHub → il server Windows si aggiorna da solo.**

- Repository **privato**: https://github.com/VgdVignola/realized-vins (accesso: VgdVignola e Vincio84n). Contiene solo il codice e la struttura delle cartelle; dati, chiavi API e sessioni restano fuori. Il file `CLAUDE.md` in cima al repository dà le regole a Claude.

**1 · Collegare GitHub al server (una volta, dopo la Fase 6, dentro Ubuntu)**
```
sudo apt install -y gh
gh auth login            # GitHub.com → HTTPS → Login with a web browser, con l'account VgdVignola
gh auth setup-git
bash ~/Hermes/"Realized - VinS"/guida-tc/server-windows/aggiorna_da_github.sh
```
L'ultima riga fa il primo aggiornamento. Da lì in poi ci pensa `vins-aggiorna.timer` **ogni 10 minuti**: prende il ramo `main`, copia il codice senza toccare dati e chiavi, riavvia 9903-9905 e, se una porta non risponde, **torna da solo alla versione di prima**. Registro: `dati/aggiornamenti-github.log`.

**2 · Collegare Claude nel cloud (una volta)**
1. Su https://claude.ai/code entra e scegli «Connect GitHub».
2. Installa l'app **Claude** sull'account **VgdVignola** (il proprietario del repository), con «Only select repositories» → `realized-vins`. Non basta averla su Vincio84n.

**3 · Ogni volta che vuoi migliorare VinS (da telefono o PC)**
1. claude.ai/code → nuova sessione sul repository `realized-vins` → scrivi cosa vuoi.
2. Claude lavora su un ramo e apre una **pull request** con la spiegazione.
3. Leggi la PR su GitHub; se va bene premi **«Merge pull request»**.
4. Entro 10 minuti il server è aggiornato. Controlla da http://<nome-pc>:9903.

**Attenzione:** dopo il passaggio a Windows il Mac **non carica più** su GitHub: cancellerebbe le modifiche fatte dal cloud. `pubblica_github.sh` se ne accorge e si ferma da solo.

## Lavorare sul server dal Mac
- **VS Code / Cursor** → estensione Remote-SSH → `ssh vins@pc-server -p 2222` → cartella `~/Hermes/Realized - VinS/guida-tc`.
- **Claude Code** sul server: `ssh vins@pc-server -p 2222`, poi `claude` nella cartella (si installa una volta con `curl -fsSL https://claude.ai/install.sh | bash`).

## Comandi utili (dentro Ubuntu)
| Cosa | Comando |
|---|---|
| Stato dei servizi | `systemctl status vins-9903 vins-9904 vins-9905` |
| Riavviare il 9903 dopo una modifica | `sudo systemctl restart vins-9903` |
| Log in diretta | `journalctl -u vins-9903 -f` |
| Prossimi giri programmati | `systemctl list-timers 'vins-*'` |
| Spazio libero | `df -h ~` |

## Da sapere
- **https** (serve al GPS dell'agente): `sudo tailscale serve` non è disponibile dentro WSL. Si attiva da Windows: in PowerShell, `tailscale serve --bg --https=443 http://127.0.0.1:9903`.
- I servizi `VINS_COPIA=1` e `GUIDA_TC_RIAVVIO=1` sono gli stessi con cui gira oggi il 9903 sul Mac.
- Le chiavi API (`dati/config.json`) arrivano con la copia della Fase 5. Viaggiano dentro Tailscale, che è cifrato, e non vanno mai su git.
