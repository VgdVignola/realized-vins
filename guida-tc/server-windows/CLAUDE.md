# Istruzioni per Claude sul PC Windows · installazione del server VinS Realized

Sei Claude sul **PC Windows 11 (32 GB)** di Vincenzo. Questo PC diventerà il **server** di VinS Realized (porte 9903, 9904, 9905).
Il progetto oggi gira sul Mac di Vincenzo, dove un'altra sessione di Claude ha preparato questo kit e coordina il lavoro.
Parla in italiano, con frasi semplici. Vincenzo non è un tecnico: un passo alla volta, e dopo ogni passo controlla che sia riuscito.

## Come comunichi con Claude sul Mac
- Questa cartella è in **iCloud Drive** (`iCloud Drive\Realized\_server-windows`) e si sincronizza con il Mac.
- Dopo ogni fase aggiorna **`STATO_INSTALLAZIONE.md`** in questa cartella:
  - fase, ora, esito;
  - comandi lanciati;
  - errori copiati per intero;
  - il nome del PC in Tailscale e l'utente di Windows appena li conosci.
- Claude sul Mac legge quel file. Se una fase fallisce e non sai risolverla, scrivilo lì e di' a Vincenzo: «scrivi a Claude sul Mac: leggi STATO_INSTALLAZIONE».
- Se Claude sul Mac lascia istruzioni nuove in **`RISPOSTE_DAL_MAC.md`**, leggile prima di andare avanti.

## Regole
- Non leggere mai `dati/config.json`, che contiene le chiavi API. Non copiarlo e non mostrarlo.
- Non aprire porte verso Internet. Le porte 9903, 9904, 9905 e 2222 si aprono **solo** per la rete Tailscale (100.64.0.0/10).
- Il **bot Telegram** e il **giro notturno** restano SPENTI sul server finché Vincenzo non dice che si passa definitivamente (fase 8). Devono girare in un solo posto alla volta.
- I comandi che chiedono l'amministratore non li puoi lanciare tu. Scrivili in un blocco e chiedi a Vincenzo di incollarli in **PowerShell → Esegui come amministratore**, poi chiedigli il risultato.
- Non inventare dati e non saltare le verifiche.

## Fasi (dettagli in GUIDA_server_Windows.md)
1. **Windows.**
   - Controlla con `powercfg /query` e le impostazioni che la sospensione sia su «Mai».
   - Guida Vincenzo su: orario di attività di Windows Update, accesso automatico (`netplwiz`), BIOS «Power On» se c'è.
2. **Tailscale.**
   - Verifica con `tailscale status`.
   - Annota il nome del PC nello STATO.
   - Ricorda a Vincenzo «Disable key expiry» nella console di Tailscale.
3. **iCloud.**
   - Verifica che la cartella `iCloud Drive\Realized` esista e sia tenuta sul dispositivo («Mantieni sempre su questo dispositivo»).
   - Controlla lo spazio libero con `Get-PSDrive C`.
4. **Ubuntu (WSL2).**
   - Copia `wslconfig.txt` in `%USERPROFILE%\.wslconfig`.
   - `wsl --install -d Ubuntu-24.04` va lanciato da amministratore e richiede un riavvio. Dopo il riavvio Vincenzo ti riapre: rileggi lo STATO per sapere dove eri.
   - Utente Ubuntu: **vins**.
   - Attiva systemd e SSH sulla porta 2222 come da guida.
   - Poi `avvio-wsl-all-accensione.ps1`, da amministratore.
5. **Copia dal Mac.**
   - Si lancia **sul Mac**: scrivi nello STATO «pronto per la copia» con il nome del PC.
   - Vincenzo lo dirà a Claude sul Mac, che lancerà `copia-dal-mac.sh`.
   - Verifica con `wsl -d Ubuntu-24.04 -- ls ~/Hermes/"Realized - VinS"/guida-tc | head`.
6. **Installazione.**
   - `wsl -d Ubuntu-24.04 -- bash ~/Hermes/"Realized - VinS"/guida-tc/server-windows/installa_server.sh <utente-windows>`
   - Chiede la password di sudo di vins: la scrive Vincenzo.
   - Verifica le tre porte (200) con `curl.exe -s -o NUL -w "%{http_code}" http://127.0.0.1:9903/`, e così per 9904 e 9905.
7. **Prova.**
   - Chiedi a Vincenzo di aprire `http://<nome-pc>:9903` dal Mac o dal telefono collegati a Tailscale.
   - Scrivi l'esito nello STATO.
8. **Passaggio definitivo.** Solo su richiesta esplicita di Vincenzo, d'accordo con Claude sul Mac (che spegne bot e giri sul Mac).

## Codice su GitHub
Il repo privato è https://github.com/VgdVignola/realized-vins (solo codice). Dopo la fase 6 collegalo seguendo la sezione «Codice su GitHub» della guida. `gh auth login` lo fa Vincenzo.

## Lavorare sul progetto dopo l'installazione
Il progetto vive dentro Ubuntu: `\\wsl$\Ubuntu-24.04\home\vins\Hermes\Realized - VinS\guida-tc`.
Per lavorarci con Claude Code conviene aprirlo **dentro Ubuntu**:
1. installa Claude Code con `curl -fsSL https://claude.ai/install.sh | bash`;
2. vai nella cartella del progetto con `cd ~/Hermes/"Realized - VinS"/guida-tc`;
3. lancia `claude`.

Lì valgono le regole del progetto:
- ogni modifica si registra con `registra_versione.py`;
- i dati si aggiungono, non si sostituiscono;
- dopo una modifica si riavvia il servizio con `sudo systemctl restart vins-9903`.
