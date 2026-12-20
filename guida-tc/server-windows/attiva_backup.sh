#!/bin/bash
# SUL SERVER (Ubuntu-24.04), UNA VOLTA SOLA (si può rilanciare senza danni): accende il backup giornaliero cifrato dei dati (v2.50.0).
#   wsl -d Ubuntu-24.04        (da PowerShell, poi:)
#   bash ~/Hermes/"Realized - VinS"/guida-tc/server-windows/attiva_backup.sh
# Cosa fa:
#   1. installa restic (copie cifrate e incrementali) e rclone (collegamento a Google Drive); chiede la password di sudo
#   2. crea la password del backup in ~/.vins-backup-password e LA MOSTRA UNA VOLTA: va scritta fuori dal PC, senza non si recupera niente
#   3. collega Google Drive: si apre un link da aprire nel browser del PC, entrando con l'account Google scelto per il backup.
#      rclone vede SOLO i file che crea lui (permesso drive.file), non il resto del Drive.
#   4. prepara il deposito cifrato «VinS-backup» su Drive, installa vins-backup.timer (ogni giorno alle 6:30) e fa partire la prima copia
# Se il collegamento o la password sono finiti in una foto o in una chat (v2.51.1):
#   1. togli l'accesso a «rclone» da https://myaccount.google.com/connections (account Google del backup)
#   2. bash ~/Hermes/"Realized - VinS"/guida-tc/server-windows/attiva_backup.sh ricollega
#      ferma la copia in corso, ricollega Drive SENZA mostrare il token, cambia la password del backup (la vecchia smette di
#      funzionare; i dati già copiati restano) e fa ripartire la copia.
# Non cancella e non sposta niente. Per usare un disco esterno al posto di Drive: in ~/vins-backup.env metti
#   RESTIC_REPOSITORY=/mnt/d/VinS-backup   (la lettera del disco) e rilancia questo script.
set -u
G="$HOME/Hermes/Realized - VinS/guida-tc"; K="$G/server-windows"
CONF="$HOME/vins-backup.env"; PW="$HOME/.vins-backup-password"

if [ "${1:-}" = ricollega ]; then
  [ -f "$CONF" ] || { echo "manca $CONF: lancia lo script senza «ricollega»"; exit 2; }
  set -a; . "$CONF"; set +a
  echo "1. fermo la copia in corso"; sudo systemctl stop vins-backup.service 2>/dev/null
  case "$RESTIC_REPOSITORY" in rclone:vinsdrive:*)
    echo "2. nuovo collegamento a Google Drive: apri il link http://127.0.0.1:53682/... nel browser di QUESTO PC (il token non viene mostrato)"
    rclone config delete vinsdrive
    rclone config create vinsdrive drive scope=drive.file >/dev/null || { echo "   !! collegamento non riuscito: rilancia  attiva_backup.sh ricollega"; exit 1; }
    rclone lsd vinsdrive: >/dev/null && echo "   ok: Drive collegato" ;;
  esac
  echo "3. nuova password del backup"
  NUOVA="$PW.nuova"; ( umask 077; head -c 24 /dev/urandom | base64 | tr -d '/+=' > "$NUOVA" )
  VECCHIA=$(restic key list --json | python3 -c 'import json,sys; print([k["id"] for k in json.load(sys.stdin) if k.get("current")][0])') || { echo "   !! non leggo il deposito: controlla il collegamento"; rm -f "$NUOVA"; exit 1; }
  restic key add --new-password-file "$NUOVA" >/dev/null || { echo "   !! password nuova non aggiunta"; rm -f "$NUOVA"; exit 1; }
  mv "$PW" "$PW.vecchia"; mv "$NUOVA" "$PW"; chmod 600 "$PW"
  if restic key remove "$VECCHIA" >/dev/null; then rm -f "$PW.vecchia"; echo "   la vecchia password non apre più il backup"
  else echo "   !! non sono riuscito a togliere la vecchia password (resta valida): ~/.vins-backup-password.vecchia"; fi
  echo "   ================================================================"
  echo "   NUOVA PASSWORD DEL BACKUP (scrivila fuori dal PC; NON fotografare lo schermo):"
  echo "       $(cat "$PW")"
  echo "   ================================================================"
  read -r -p "   Premi Invio quando l'hai scritta... " _; clear 2>/dev/null
  echo "4. riparte la copia"; sudo systemctl start --no-block vins-backup.service
  echo "Fatto. Seguila con:  journalctl -fu vins-backup"
  exit 0
fi

echo "1. programmi restic e rclone"
if ! command -v restic >/dev/null || ! command -v rclone >/dev/null; then sudo apt-get update -qq && sudo apt-get install -y -qq restic rclone; fi
restic version | sed 's/^/   /'; rclone version | head -1 | sed 's/^/   /'

echo "2. password del backup"
if [ ! -s "$PW" ]; then
  ( umask 077; head -c 24 /dev/urandom | base64 | tr -d '/+=' > "$PW" )
  echo "   ================================================================"
  echo "   PASSWORD DEL BACKUP (scrivila SUBITO fuori dal PC, su carta o nel gestore di password; NON fotografare lo schermo):"
  echo "       $(cat "$PW")"
  echo "   Senza questa password la copia su Drive NON si apre. Non la rivedrai più qui:"
  echo "   se serve di nuovo: cat ~/.vins-backup-password"
  echo "   ================================================================"
  read -r -p "   Premi Invio quando l'hai scritta... " _; clear 2>/dev/null
else echo "   c'è già (~/.vins-backup-password): non la cambio"; fi
chmod 600 "$PW"

[ -f "$CONF" ] || cat > "$CONF" <<EOF
# VinS Realized · impostazioni del backup (fuori da git). Dopo una modifica rilancia attiva_backup.sh.
RESTIC_REPOSITORY=rclone:vinsdrive:VinS-backup
RESTIC_PASSWORD_FILE=$PW
# 1 = copia anche C:\\Realized (Libreria, elenchi); 0 = no
BACKUP_C_REALIZED=1
EOF
chmod 600 "$CONF"
set -a; . "$CONF"; set +a

echo "3. collegamento al deposito: $RESTIC_REPOSITORY"
case "$RESTIC_REPOSITORY" in
  rclone:vinsdrive:*)
    if rclone listremotes | grep -qx 'vinsdrive:'; then echo "   Google Drive già collegato"
    else
      echo "   Ora rclone mostra un link http://127.0.0.1:53682/... : aprilo nel browser di QUESTO PC,"
      echo "   entra con l'account Google per il backup e premi «Consenti». Poi torna qui."
      # >/dev/null: rclone alla fine stampa il token in chiaro; il link per il browser arriva comunque (va su stderr)
      rclone config create vinsdrive drive scope=drive.file >/dev/null || { echo "   !! collegamento a Drive non riuscito: rilancia lo script"; exit 1; }
    fi
    rclone about vinsdrive: 2>/dev/null | sed 's/^/   spazio Drive · /' ;;
  *) echo "   deposito su disco/cartella: $RESTIC_REPOSITORY" ;;
esac

if restic cat config >/dev/null 2>&1; then echo "   deposito cifrato già pronto"
else restic init | sed 's/^/   /' || { echo "   !! deposito non creato"; exit 1; }; fi

echo "4. quanto c'è da copiare (la prima copia manda tutto, le altre solo i file cambiati)"
VINS_REALIZED=$(sed -n 's/^VINS_REALIZED=//p' "$HOME/vins.env" 2>/dev/null | tail -1 | sed 's/^"//; s/"$//')
du -sh "$G/dati" ${VINS_REALIZED:+"$VINS_REALIZED"} $( [ "${BACKUP_C_REALIZED:-1}" = 1 ] && [ -d /mnt/c/Realized ] && echo /mnt/c/Realized ) 2>/dev/null | sed 's/^/   /'
echo "   (Google Drive gratuito = 15 GB in tutto, condivisi con Gmail e Foto)"

echo "5. timer giornaliero e prima copia"
for f in vins-backup.service vins-backup.timer vins-avviso@.service; do
  sed "s#__UTENTE__#$USER#g; s#__G__#$G#g" "$K/systemd/$f" | sudo tee "/etc/systemd/system/$f" >/dev/null && echo "   $f"
done
sudo systemctl daemon-reload
sudo systemctl enable --now vins-backup.timer >/dev/null 2>&1
sudo systemctl start --no-block vins-backup.service
systemctl list-timers vins-backup.timer --no-pager | sed 's/^/   /'
echo "Fatto. La prima copia sta partendo (può durare ore: dipende dalla connessione)."
echo "Seguirla:  journalctl -fu vins-backup     ·  a copia finita:  bash \"$K/backup_dati.sh\" stato"
