# VinS Realized · gestione energetica per la PA (codice)

> **Installazione e avvio sul server Windows con Claude: [INSTALLAZIONE_WINDOWS.md](INSTALLAZIONE_WINDOWS.md)**

Repository **privato**: solo il **codice** e la struttura delle cartelle. Dati dei Comuni, chiavi API, sessioni WhatsApp e archivi iCloud **non** sono qui.

| Cartella | Cosa contiene |
|---|---|
| `guida-tc/` | il programma: `server.py` (porta 9903 · dashboard, bot Telegram, aggiornamenti), `libreria_dashboard.py` (9904 · libreria atti), `radar_gare_server.py` (9905 · radar gare e scadenze), `fatture_server.py` (9003 · fatture energia → modulo EE.xlsx per Comune), i lettori degli albi, gli script dei giri |
| `guida-tc/server-windows/` | kit per il server Windows 11 + WSL2 + Tailscale: guida, `installa_server.sh`, servizi systemd, istruzioni per Claude su Windows (`CLAUDE.md`) |
| `guida-tc/dati/` | (solo README) dati di lavoro, arrivano con `copia-dal-mac.sh` |
| `archivio-energia/`, `companybrain/`, `fonti-locali/`, `layout-realized/`, `second-brain-energia/` | (solo README) documenti e fonti, fuori da git |
| `fonti-ufficiali/`, `studi/` | (solo README) collegamenti a iCloud Drive → Realized |

## Server
Passo passo (anche il messaggio da dare a Claude su Windows): [INSTALLAZIONE_WINDOWS.md](INSTALLAZIONE_WINDOWS.md). Dettagli: `guida-tc/server-windows/GUIDA_server_Windows.md`. Sul server il codice si aggiorna con `git pull` e `sudo systemctl restart vins-9903 vins-9904 vins-9905`.

## Regole
- Le chiavi API stanno solo in `guida-tc/dati/config.json`, che non va mai su git.
- Ogni modifica si registra con `python3 guida-tc/registra_versione.py`.
- I dati si aggiungono, non si sostituiscono.
