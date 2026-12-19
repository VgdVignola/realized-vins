# Installare e avviare VinS Realized sul server Windows (con Claude)

Guida completa, dal PC Windows vuoto a VinS che risponde su `http://<nome-pc>:9903`.
Dettagli tecnici di ogni fase: [`guida-tc/server-windows/GUIDA_server_Windows.md`](guida-tc/server-windows/GUIDA_server_Windows.md).
Regole per Claude: [`guida-tc/server-windows/CLAUDE.md`](guida-tc/server-windows/CLAUDE.md) (sul server) e [`CLAUDE.md`](CLAUDE.md) (nel cloud).

---

## 0. Cosa serve e da dove arriva

| Parte | Peso | Dove sta | Come arriva sul server |
|---|---:|---|---|
| **Codice** (9903 dashboard, 9904 libreria, 9905 radar, script) | ~7 MB | questo repository | `installa_server.sh` lo clona; poi si aggiorna da solo ogni 10 minuti dal ramo `main` |
| **Dati di VinS** (`guida-tc/dati`: Comuni, agenda, contatti, pipeline, analisi) | ~2,5 GB | solo sul Mac | `copia-dal-mac.sh` dal Mac via Tailscale |
| **Chiavi API** (`guida-tc/dati/config.json`) | — | solo sul Mac | con la copia dal Mac — **mai su GitHub** |
| **Sessione WhatsApp** | ~30 MB | solo sul Mac | con la copia dal Mac (può servire rifare il QR). Prima, una volta: `bash server-windows/attiva_whatsapp.sh` (Node.js e librerie del ponte, v2.44.0) |
| **Fonti ufficiali, studi, storico, recap** | ~1,3 GB | iCloud `Realized` | archivi ZIP in Google Drive (vgdvignola) › `Realized` |
| **Libreria atti** | ~1,7 GB | iCloud `Realized/libreria-atti` | ZIP in Drive › `C:\Realized\library` |
| **Cartella `comuni`** (schede, energia, contatti per Comune) | ~12,4 GB, 176.000 file | iCloud `Realized/comuni` | si **rigenera sul server** con l'aggiornamento mensile, oppure iCloud per Windows in background |

**Spazio sul disco C:** almeno 25 GB liberi (meglio 40).

---

## 1. Preparare Windows (tu, 15 minuti)
1. Windows Update completo; **Sospensione: Mai**; orario di attività 07:00–01:00; accesso automatico (`netplwiz`).
2. **Tailscale** con lo stesso account del Mac; su login.tailscale.com › Machines › il PC › **Disable key expiry**. Nome attuale del PC: **`desktop-1hsp2e0`**.
3. **Google Drive** (drive.google.com, account vgdvignola) › cartella **Realized** › Scarica: arriva uno ZIP con dentro gli archivi `Realized_*.zip` e `LEGGIMI.txt`. Estrailo in `C:\Users\<utente>\Downloads\Realized`.
4. Installa l'app **Claude** per Windows (claude.ai/download) ed entra con il tuo account.

## 2. Far fare l'installazione a Claude
1. Apri Claude › scheda **Code** › cartella di lavoro: la cartella `server-windows` (da iCloud Drive `Realized\_server-windows`, oppure clona questo repository e usa `guida-tc\server-windows`).
2. Incolla questo messaggio:

```text
Devi installare VinS Realized su questo PC Windows 11, che diventa il server. Lavora in modo autonomo, una fase alla volta.

1. Leggi tutto CLAUDE.md, GUIDA_server_Windows.md e RISPOSTE_DAL_MAC.md in questa cartella, e INSTALLAZIONE_WINDOWS.md del repository github.com/VgdVignola/realized-vins.
2. Il PC è già in Tailscale con il nome desktop-1hsp2e0 (fasi 1 e 2 fatte). Segui la guida dalla Fase 3 alla Fase 6 compresa:
   - Ubuntu in WSL2 (.wslconfig da wslconfig.txt);
   - installa_server.sh (clona il codice da GitHub, servizi 9903/9904/9905, aggiornamento automatico ogni 10 minuti);
   - quando è pronto l'SSH sulla porta 2222, dimmi di lanciare dal Mac copia-dal-mac.sh;
   - estrai gli archivi scaricati da Google Drive con: bash server-windows/estrai_da_drive.sh "/mnt/c/Users/<utente>/Downloads/Realized"
     (crea C:\Realized e mette la libreria atti in C:\Realized\library).
3. Prima di ogni comando che chiede password, riavvio o permessi di amministratore, fermati e dimmi esattamente cosa devo fare io.
4. Dopo ogni fase aggiorna STATO_INSTALLAZIONE.md (fase, ora, esito, note, errori; nome PC in Tailscale e utente Windows).
5. Non leggere e non mostrare mai config.json (chiavi). Non cancellare nulla da iCloud o da Drive.
6. Alla fine verifica che rispondano http://localhost:9903, 9904 e 9905 e che C:\Realized\library abbia gli stessi file dell'archivio Realized_libreria-atti.zip. Scrivi il risultato in STATO_INSTALLAZIONE.md.
7. Lascia il bot Telegram spento (VINS_NO_TELEGRAM=1): il passaggio definitivo lo decido io dopo una settimana di prova.
```

3. Durante il lavoro Claude ti chiederà di: aprire **PowerShell come amministratore**, scegliere la **password di Ubuntu**, eventualmente **riavviare** (poi riapri la stessa sessione e scrivi «continua»).

## 3. Copia dal Mac (tu, sul Mac, 10–30 minuti)
Quando Claude su Windows te lo dice (SSH pronto sulla porta 2222):
```bash
cd ~/Hermes/"Realized - VinS/guida-tc/server-windows" && bash copia-dal-mac.sh desktop-1hsp2e0
```
Il Mac deve restare acceso e in Tailscale. Si può rilanciare: copia solo le differenze.

## 4. Avvio e controllo
- I servizi partono da soli all'accensione (`vins-9903`, `vins-9904`, `vins-9905`, avvio di WSL con `avvio-wsl-all-accensione.ps1`).
- Da qualsiasi dispositivo in Tailscale: **http://desktop-1hsp2e0:9903** (dashboard), **:9904** (libreria atti), **:9905** (radar gare).
- Comandi utili dentro Ubuntu:
```bash
systemctl status vins-9903 vins-9904 vins-9905
sudo systemctl restart vins-9903 vins-9904 vins-9905
journalctl -u vins-9903 -n 50
tail -n 30 ~/Hermes/"Realized - VinS"/guida-tc/dati/aggiornamenti-github.log
```
- Libreria atti: `C:\Realized\library` (in Ubuntu `/mnt/c/Realized/library`). Se mancano file: `bash server-windows/sposta_libreria.sh` o rilancia `estrai_da_drive.sh`.
- Cartella `comuni`: si ricostruisce con l'aggiornamento mensile (`aggiorna_tutto.sh`), da lanciare solo quando lo decide Vincenzo.

## 5. Settimana di prova e passaggio definitivo
1. Una settimana in parallelo: il Mac resta il sistema principale, il server si usa in lettura.
2. Passaggio: sul Mac si spengono bot Telegram e giri notturni; ultima `copia-dal-mac.sh`; sul server in `~/vins.env` si mette `#` davanti a `VINS_NO_TELEGRAM=1` e si riavviano i servizi.

## 6. Modificare il programma dal cloud
1. claude.ai/code › **Connect GitHub** › installa l'app Claude sull'account **VgdVignola** con accesso al solo repository `realized-vins`.
2. Nuova sessione sul repository › scrivi cosa vuoi cambiare.
3. Claude lavora su un ramo `claude/…` e apre una **pull request**: la leggi e premi **Merge pull request**.
4. Entro 10 minuti il server prende `main`, riavvia i servizi e, se una porta non risponde, torna da solo alla versione precedente.
   **Tutto ciò che entra in `main` va in produzione**: mai lavorare direttamente su `main`.

## 7. Regole che non si toccano
- Mai chiavi, password o `config.json` nel repository; mai dati di Comuni o persone (nomi, telefoni, PEC, importi).
- I dati si aggiungono, non si sostituiscono; nessuno script cancella archivi.
- Ogni modifica al codice si registra con `python3 guida-tc/registra_versione.py`.
- Nessuna cifra di risparmio promessa nei testi generati.
