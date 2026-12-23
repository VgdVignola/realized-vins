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
# v2.62.0: una versione che non partiva veniva riprovata ogni 10 minuti (riavvii continui e server fermo a tratti). Ora si riprova dopo 6 ore, o subito se ne arriva una nuova.
SCARTATA="$G/.versione-scartata"
[ "$(cat "$SCARTATA" 2>/dev/null)" = "$DOPO" ] && [ $(( $(date +%s) - $(stat -c %Y "$SCARTATA") )) -lt 21600 ] && exit 0
# v2.9.0: mentre gira il giro notturno il codice non si cambia (un giro non deve partire con una versione e finire con un'altra).
# Si rimanda al controllo successivo, al massimo per 8 ore; dopo si aggiorna comunque e lo si scrive nel registro.
LOCKN="$G/dati/.aggiornamento-notte.lock"; RINVIO="$G/dati/.aggiornamento-github-rinviato"
avvisa(){ ( cd "$G" && "$HOME/vins-venv/bin/python" avviso_giri.py segna "$1" "$2" >/dev/null 2>&1 ); }
if [ -e "$LOCKN" ] && kill -0 "$(cat "$LOCKN" 2>/dev/null)" 2>/dev/null; then
  [ -e "$RINVIO" ] || { date +%s > "$RINVIO"; log "codice nuovo su GitHub: rinviato, è in corso il giro notturno"; }
  [ $(( $(date +%s) - $(cat "$RINVIO") )) -lt 28800 ] && exit 0
  log "giro notturno ancora in corso dopo 8 ore: aggiorno comunque"
fi
rm -f "$RINVIO"
copia(){ rsync -a --exclude 'dati/' --exclude 'config.json' --exclude 'sessione*' --exclude '.wwebjs*' --exclude 'node_modules/' --exclude 'output/' "$C/guida-tc/" "$G/"; }
riavvia(){ sudo systemctl restart vins-9903 vins-9904 vins-9905; sleep 20
  for p in 9903 9904 9905; do ok=; for t in 1 2 3 4 5; do curl -s -o /dev/null -m 15 http://127.0.0.1:$p/ && { ok=1; break; }; sleep 10; done; [ -n "$ok" ] || return 1; done; }   # v2.62.0: fino a un minuto in più se il PC è carico
# 9003 (fatture energia): si riavvia solo se è già stata attivata con server-windows/attiva_9003.sh; se non risponde lo scrive nel registro
# ma NON fa tornare indietro il resto del codice (è uno strumento a parte).
fatture(){ systemctl cat vins-9003 >/dev/null 2>&1 || return 0; sudo -n systemctl restart vins-9003 2>/dev/null || { log "9003: riavvio non permesso (lanciare attiva_9003.sh)"; return 0; }
  sleep 5; curl -s -o /dev/null -m 15 http://127.0.0.1:9003/ && log "ok, 9003 risponde" || log "!! 9003 non risponde: guardare journalctl -u vins-9003"; }
# v2.33.0: 9906 (Excel dei Comuni, schede_server.py): come la 9003, solo se attivata con server-windows/attiva_9906.sh e senza far tornare indietro il resto
excel(){ systemctl cat vins-9906 >/dev/null 2>&1 || return 0; sudo -n systemctl restart vins-9906 2>/dev/null || { log "9906: riavvio non permesso (lanciare attiva_9906.sh)"; return 0; }
  sleep 4; curl -s -o /dev/null -m 15 http://127.0.0.1:9906/ && log "ok, 9906 risponde" || log "!! 9906 non risponde: guardare journalctl -u vins-9906"; }
# v2.44.0: ponte WhatsApp (Node): se sono cambiate le sue librerie le reinstalla (solo se attiva_whatsapp.sh ha già messo Node)
ponte_wa(){ W="$G/wa-bridge"; command -v npm >/dev/null || return 0; [ -d "$W/node_modules" ] || return 0
  ( cd "$W" && sha1sum package-lock.json | cmp -s - node_modules/.vins-lock ) && return 0
  ( cd "$W" && npm ci --omit=dev --no-audit --no-fund >/dev/null 2>&1 && sha1sum package-lock.json > node_modules/.vins-lock ) \
    && log "ok, librerie del ponte WhatsApp aggiornate" || log "!! librerie del ponte WhatsApp non aggiornate: lanciare attiva_whatsapp.sh"; }
git reset -q --hard "$DOPO"; copia; ponte_wa
log "codice $PRIMA -> $DOPO: $(git log --oneline "$PRIMA..$DOPO" 2>/dev/null | wc -l) modifiche"; git log --oneline "$PRIMA..$DOPO" 2>/dev/null | sed 's/^/    /' >> "$L"
if riavvia; then echo "$DOPO" > "$G/.versione-github"; rm -f "$SCARTATA"; log "ok, 9903-9905 rispondono"; fatture; excel
else log "!! una porta non risponde: torno a $PRIMA"; avvisa "aggiornamento codice" "Il codice nuovo da GitHub non partiva (una porta tra 9903 e 9905 non rispondeva): il server è tornato da solo alla versione di prima. Registro: dati/aggiornamenti-github.log"; git reset -q --hard "$PRIMA"; copia; riavvia && log "ripristinato $PRIMA" || { log "!! anche dopo il ripristino una porta non risponde: guardare journalctl -u vins-9903"; avvisa "server fermo" "Anche dopo il ritorno alla versione di prima una porta tra 9903 e 9905 non risponde: guardare journalctl -u vins-9903"; }; echo "$DOPO" > "$SCARTATA"; fi
# v2.9.0: se le unit systemd nel repository sono cambiate rispetto a quelle installate, lo dice (installarle richiede sudo: attiva_affidabilita.sh)
for f in "$G"/server-windows/systemd/*; do i="/etc/systemd/system/$(basename "$f")"
  if [ -e "$i" ] && ! sed "s#__UTENTE__#$USER#g; s#__G__#$G#g" "$f" | cmp -s - "$i"; then
    log "unit systemd da aggiornare ($(basename "$f")): lanciare una volta  bash \"$G/server-windows/attiva_affidabilita.sh\""
    avvisa "unit da aggiornare" "Sono cambiate le regole dei servizi del server: in Ubuntu lancia una volta  bash ~/Hermes/\"Realized - VinS\"/guida-tc/server-windows/attiva_affidabilita.sh"; break; fi
done
