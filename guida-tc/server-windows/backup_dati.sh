#!/bin/bash
# VinS Realized · backup giornaliero CIFRATO dei dati, fuori dal PC server (v2.50.0, 20/12/2026).
# Lo lancia da solo vins-backup.timer ogni giorno alle 6:30 (e dopo l'accensione se quel giorno è saltato).
# Si attiva UNA volta con server-windows/attiva_backup.sh. Uso a mano, in Ubuntu-24.04:
#   bash ~/Hermes/"Realized - VinS"/guida-tc/server-windows/backup_dati.sh fai        copia adesso
#   bash ~/Hermes/"Realized - VinS"/guida-tc/server-windows/backup_dati.sh stato      ultima copia, tempi, dimensioni
#   bash ~/Hermes/"Realized - VinS"/guida-tc/server-windows/backup_dati.sh elenco     tutte le copie fatte
#   bash ~/Hermes/"Realized - VinS"/guida-tc/server-windows/backup_dati.sh verifica   rilegge un pezzo della copia per vedere che è sana
#   bash ~/Hermes/"Realized - VinS"/guida-tc/server-windows/backup_dati.sh ripristina <cartella-vuota>   rimette l'ultima copia in una cartella NUOVA
# Come funziona: restic fa una copia cifrata e incrementale (ogni giorno manda solo i file nuovi o cambiati) nel deposito scritto in
# ~/vins-backup.env (di base Google Drive tramite rclone, cartella «VinS-backup»). La password sta in ~/.vins-backup-password:
# SENZA QUELLA PASSWORD LA COPIA NON SI APRE, quindi va tenuta anche fuori dal PC (carta o gestore di password).
# Non cancella niente: né i dati né le copie vecchie (regola 4). Tempi e dimensioni in dati/backup.log e dati/backup-stato.json.
set -u
G="$HOME/Hermes/Realized - VinS/guida-tc"
CONF="$HOME/vins-backup.env"
LOG="$G/dati/backup.log"; STATO="$G/dati/backup-stato.json"
PY="$HOME/vins-venv/bin/python"; [ -x "$PY" ] || PY=python3
[ -f "$CONF" ] || { echo "Manca $CONF: lancia prima  bash \"$G/server-windows/attiva_backup.sh\""; exit 2; }
set -a; . "$CONF"; set +a
# VINS_REALIZED: systemd lo passa già; a mano lo leggo da ~/vins.env (non si può fare «source»: il percorso ha spazi senza virgolette)
[ -n "${VINS_REALIZED:-}" ] || VINS_REALIZED=$(sed -n 's/^VINS_REALIZED=//p' "$HOME/vins.env" 2>/dev/null | tail -1 | sed 's/^"//; s/"$//')
command -v restic >/dev/null || { echo "restic non installato: lancia attiva_backup.sh"; exit 2; }

# cartelle da copiare: dati del programma, archivio realized-dati (VINS_REALIZED) e C:\Realized se c'è
CARTELLE=("$G/dati")
[ -n "${VINS_REALIZED:-}" ] && [ -d "$VINS_REALIZED" ] && CARTELLE+=("$VINS_REALIZED")
[ "${BACKUP_C_REALIZED:-1}" = 1 ] && [ -d /mnt/c/Realized ] && CARTELLE+=("/mnt/c/Realized")
ESCLUDI=(--exclude-caches --exclude '__pycache__' --exclude 'node_modules' --exclude '.calcolati' --exclude '*.tmp' --exclude '*.part'
         --exclude '*.lock' --exclude "$G/dati/backup.log")

scrivi() { echo "$(date '+%F %T') $*" | tee -a "$LOG"; }

fai() {
  local t0 t1 out rc
  t0=$(date +%s); out=$(mktemp)
  scrivi "inizio copia di: ${CARTELLE[*]} -> $RESTIC_REPOSITORY"
  restic backup --json --tag vins --host vins-server "${ESCLUDI[@]}" "${CARTELLE[@]}" 2>>"$LOG" | grep '"message_type":"summary"' > "$out"
  rc=${PIPESTATUS[0]}; t1=$(date +%s)
  # rc 0 = tutto copiato; 3 = copia fatta ma alcuni file non leggibili (in uso); altro = copia NON fatta
  "$PY" - "$out" "$STATO" "$rc" "$t0" "$t1" "$RESTIC_REPOSITORY" <<'EOF' | tee -a "$LOG"
import json, sys, datetime
f, stato, rc, t0, t1, dove = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
try: s = json.loads(open(f).read().strip().splitlines()[-1])
except Exception: s = {}
durata = max(1, t1 - t0); agg = s.get('data_added', 0) / 1e6; tot = s.get('total_bytes_processed', 0) / 1e6
r = {'quando': datetime.datetime.fromtimestamp(t1).isoformat(timespec='seconds'), 'esito': {0: 'ok', 3: 'ok, alcuni file in uso saltati'}.get(rc, 'ERRORE %d' % rc),
     'durata_s': durata, 'mb_letti': round(tot, 1), 'mb_inviati': round(agg, 1), 'ritmo_mb_s': round(agg / durata, 2),
     'file_nuovi': s.get('files_new', 0), 'file_cambiati': s.get('files_changed', 0), 'file_totali': s.get('total_files_processed', 0),
     'copia': (s.get('snapshot_id') or '')[:8], 'deposito': dove}
json.dump(r, open(stato, 'w'), ensure_ascii=False, indent=1)
print('fine copia: %(esito)s · durata %(durata_s)s s · letti %(mb_letti)s MB · inviati %(mb_inviati)s MB (%(ritmo_mb_s)s MB/s) · '
      'file nuovi %(file_nuovi)s, cambiati %(file_cambiati)s, totali %(file_totali)s · copia %(copia)s' % r)
EOF
  rm -f "$out"
  if [ "$rc" = 3 ]; then ( cd "$G" && "$PY" avviso_giri.py segna "backup: file saltati" "Backup fatto, ma alcuni file erano in uso e sono stati saltati. Dettagli in dati/backup.log." ) >/dev/null 2>&1; rc=0; fi
  # la domenica rilegge il 5% della copia per controllare che sia sana
  if [ "$rc" = 0 ] && [ "$(date +%u)" = 7 ]; then verifica || rc=1; fi
  return "$rc"
}

verifica() {
  scrivi "verifica: rileggo il 5% della copia"
  if restic check --read-data-subset=5% >>"$LOG" 2>&1; then scrivi "verifica ok"; else scrivi "verifica FALLITA"; return 1; fi
}

case "${1:-fai}" in
  fai) fai ;;
  verifica) verifica ;;
  stato) cat "$STATO" 2>/dev/null || echo "nessuna copia registrata ancora"; echo; restic snapshots --latest 3 ;;
  elenco) restic snapshots ;;
  ripristina)
    D="${2:-}"; [ -n "$D" ] || { echo "Uso: backup_dati.sh ripristina <cartella nuova>"; exit 2; }
    [ -e "$D" ] && [ -n "$(ls -A "$D" 2>/dev/null)" ] && { echo "$D non è vuota: scegli una cartella nuova (non sovrascrivo niente)"; exit 2; }
    mkdir -p "$D" && restic restore latest --target "$D" && echo "Copia rimessa in $D (i percorsi originali sono ricreati lì dentro)" ;;
  *) echo "Uso: backup_dati.sh [fai|stato|elenco|verifica|ripristina <cartella>]"; exit 2 ;;
esac
