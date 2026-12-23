# CLAUDE.md — repository realized-vins (VinS Realized)

Regole per Claude che lavora su questo repository **dal cloud** (claude.ai/code) o da qualsiasi altro posto.

## Cosa c'è e cosa no
- Qui c'è **solo il codice** di `guida-tc/` (server 9903 `server.py`, libreria 9904 `libreria_dashboard.py`, radar 9905 `radar_gare_server.py`, fatture energia 9003 `fatture_server.py`, Excel dei Comuni 9906 `schede_server.py` (file da `schede_xlsx.py`) (con `fatture_estrai.py`, `fatture_archivio.py`, modelli in `fatture_modelli/`), lettori degli albi, giri, pianificatore, dashboard aggiornamenti) e il kit `guida-tc/server-windows/`.
- **Non ci sono**: i dati (`guida-tc/dati/`, 2,5 GB), `config.json` con le chiavi API, la sessione WhatsApp, iCloud. Le cartelle di dati hanno solo un README che spiega cosa contengono.
- Quindi nel cloud i server **non si avviano con i dati veri**: prova quello che si può (sintassi `python -m py_compile`, funzioni pure, pagine HTML) e scrivi nella PR cosa va provato sul server.

## Dove gira davvero
- Server **Windows 11 + WSL2 Ubuntu**, raggiungibile via Tailscale. Il codice vive in `~/Hermes/Realized - VinS/guida-tc`.
- Ogni 10 minuti `vins-aggiorna.timer` prende il ramo **main** da GitHub, lo copia (senza toccare dati e chiavi), riavvia 9903-9905 e, se una porta non risponde, torna da solo alla versione di prima. La 9003 e la 9906 si riavviano anche loro (se attivate con `server-windows/attiva_9003.sh` e `attiva_9906.sh`) ma non fanno tornare indietro il codice. Registro: `dati/aggiornamenti-github.log` sul server.
- Quindi: **ciò che entra in main va in produzione entro 10 minuti.**
- Eccezione (v2.9.0): mentre gira il giro notturno (`dati/.aggiornamento-notte.lock`) l'aggiornamento si rinvia, al massimo 8 ore.
- Le **unit systemd** (`server-windows/systemd/`) non si aggiornano da sole: se le cambi, nella PR scrivi che sul server va lanciato `server-windows/attiva_affidabilita.sh`.
- Giri per fonte 24/7 (v2.12.0): `guida-tc/sentinella_fonti.py` (lanciata dal pianificatore ogni 15 minuti) fa SIOPE/ANAC, CIG madri, energia, verifica Consip, PUN e gare quando la fonte cambia o scade il tempo massimo, con un lucchetto per sito; il giro delle 2:30 li salta. Stato: `python3 sentinella_fonti.py stato`.
- Avvisi dei giri sul telefono: `python3 avviso_giri.py segna "<titolo>" "<testo>"` (li manda il bot del 9903, mai un secondo bot).

## Regole che non si toccano
1. **Mai su main direttamente**: lavora su un ramo `claude/<argomento>` e apri una pull request. **Claude unisce da sé la PR** (decisione di Vincenzo, 11/12/2026), ma solo dopo i controlli di "Prima di aprire la PR" e con la descrizione completa. Dopo il merge scrive a Vincenzo cosa va in produzione e se serve un comando sul server. Non unisce se un controllo fallisce o se la PR contiene un passo che non si può annullare (dati cancellati, messaggi inviati, cambi a chiavi o permessi): in quel caso chiede prima.
2. **Mai leggere o creare `config.json`**, mai scrivere chiavi, token o password nel codice. Le chiavi si leggono solo da `dati/config.json` sul server.
3. **Mai dati di clienti o Comuni nel repository** (nomi, telefoni, mail, PEC, importi). Esempi solo inventati.
4. **I dati si aggiungono, non si sostituiscono**: niente codice che cancella o riscrive archivi esistenti.
5. **Testo scuro su fondo chiaro** in ogni pagina. **Mai promettere cifre di risparmio** nei testi generati.
6. **Messaggi e mail a clienti o Comuni: solo bozze**, si inviano solo con l'ok esplicito di Vincenzo.
7. **Il bot Telegram gira in un posto solo**: non attivarlo in prove o script nuovi.
8. **Ogni modifica si registra** con `python guida-tc/registra_versione.py` (tipo: Aggiunto, Modificato, Corretto, Rimosso) e si scrive nella descrizione della PR.
9. **Report con i tempi**: ogni riepilogo di elaborazioni riporta durata, fasi, ritmo e stime.
10. Lingua: italiano, frasi semplici. Vincenzo non è un programmatore: nella PR spiega **cosa cambia per lui**, non solo per il codice.

## Prima di aprire la PR
- `python -m py_compile` su ogni .py toccato.
- Nessuna chiave: `grep -rE "sk-|AIza|ghp_|nvapi-|BEGIN" .` non deve trovare niente di nuovo.
- Descrizione della PR: cosa cambia, come provarlo sul server (indirizzo della pagina, comando), rischi.
- Prove automatiche: `python3 -m unittest discover -s guida-tc/prove -p 'prova_*.py'` (dati inventati, bot spento; servono openpyxl, pillow e python-docx). Girano anche su GitHub a ogni PR (`.github/workflows/prove.yml`): si unisce solo se sono verdi.
