#!/bin/bash
# SUL SERVER (Ubuntu/WSL): prende il codice nuovo da GitHub (ramo main) e lo mette in guida-tc, poi riavvia 9903-9905.
# Dati, chiavi, sessioni: mai toccati. Se dopo il riavvio una porta non risponde, torna da solo alla versione di prima.
# Avviato ogni 10 minuti da vins-aggiorna.timer. A mano:  bash aggiorna_da_github.sh
set -u
G="$HOME/Hermes/Realized - VinS/guida-tc"; C="$HOME/realized-vins-git"; L="$G/dati/aggiornamenti-github.log"
log(){ echo "$(date '+%Y-%m-%d %H:%M:%S') $*" | tee -a "$L"; }
[ -d "$C/.git" ] || git clone -q https://github.com/VgdVignola/realized-vins.git "$C" || { log "clone non riuscito"; exit 1; }
cd "$C"; PRIMA=$(git rev-parse HEAD)
git fetch -q origin main || { log "GitHub non raggiungibile"; exit 0; }
DOPO=$(git rev-parse origin/main); [ "$PRIMA" = "$DOPO" ] && [ -f "$G/.versione-github" ] && [ "$(cat "$G/.versione-github")" = "$DOPO" ] && exit 0
copia(){ rsync -a --exclude 'dati/' --exclude 'config.json' --exclude 'sessione*' --exclude '.wwebjs*' --exclude 'node_modules/' --exclude 'output/' "$C/guida-tc/" "$G/"; }
riavvia(){ sudo systemctl restart vins-9903 vins-9904 vins-9905; sleep 20; for p in 9903 9904 9905; do curl -s -o /dev/null -m 15 http://127.0.0.1:$p/ || return 1; done; }
# 9003 (fatture energia): si riavvia solo se è già stata attivata con server-windows/attiva_9003.sh; se non risponde lo scrive nel registro
# ma NON fa tornare indietro il resto del codice (è uno strumento a parte).
fatture(){ systemctl cat vins-9003 >/dev/null 2>&1 || return 0; sudo -n systemctl restart vins-9003 2>/dev/null || { log "9003: riavvio non permesso (lanciare attiva_9003.sh)"; return 0; }
  sleep 5; curl -s -o /dev/null -m 15 http://127.0.0.1:9003/ && log "ok, 9003 risponde" || log "!! 9003 non risponde: guardare journalctl -u vins-9003"; }
git reset -q --hard "$DOPO"; copia
log "codice $PRIMA -> $DOPO: $(git log --oneline "$PRIMA..$DOPO" 2>/dev/null | wc -l) modifiche"; git log --oneline "$PRIMA..$DOPO" 2>/dev/null | sed 's/^/    /' >> "$L"
if riavvia; then echo "$DOPO" > "$G/.versione-github"; log "ok, 9903-9905 rispondono"; fatture
else log "!! una porta non risponde: torno a $PRIMA"; git reset -q --hard "$PRIMA"; copia; riavvia && log "ripristinato $PRIMA" || log "!! anche dopo il ripristino una porta non risponde: guardare journalctl -u vins-9903"; echo "$DOPO" > "$G/.versione-scartata"; fi
