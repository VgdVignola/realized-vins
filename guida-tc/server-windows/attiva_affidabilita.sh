#!/bin/bash
# SUL SERVER (Ubuntu/WSL), UNA VOLTA (si può rilanciare senza danni): installa le unit systemd aggiornate del kit (v2.9.0).
#   bash ~/Hermes/"Realized - VinS"/guida-tc/server-windows/attiva_affidabilita.sh
# Cosa fa:
#   1. ricopia in /etc/systemd/system tutte le unit di server-windows/systemd (percorso con spazi tra virgolette nel giro notturno,
#      avviso sul telefono quando un servizio si ferma con un errore, giro notturno che riparte dopo un riavvio del PC)
#   2. accende il giro notturno (vins-notte.timer: alle 2:30 e 15 minuti dopo ogni accensione)
#   3. prova l'avviso: scrive una riga di prova in dati/avvisi-giri.jsonl (arriva su Telegram entro un minuto se il bot è attivo)
# NON riavvia i server 9903-9905 e 9003 (le loro unit cambiano solo per l'avviso: vale dal prossimo riavvio) e non tocca dati né chiavi.
set -u
G="$HOME/Hermes/Realized - VinS/guida-tc"; K="$G/server-windows"
echo "1. unit systemd"
for f in "$K"/systemd/*; do
  sed "s#__UTENTE__#$USER#g; s#__G__#$G#g" "$f" | sudo tee "/etc/systemd/system/$(basename "$f")" >/dev/null && echo "   $(basename "$f")"
done
sudo systemctl daemon-reload
echo "2. giro notturno acceso"
sudo systemctl enable --now vins-notte.timer vins-aggiorna.timer vins-pianificatore.timer >/dev/null 2>&1
systemctl list-timers 'vins-*' --no-pager | sed 's/^/   /'
echo "3. prova dell'avviso"
( cd "$G" && "$HOME/vins-venv/bin/python" avviso_giri.py segna "prova avvisi $(date +%F)" "Prova: gli avvisi dei giri automatici del server arrivano qui." )
grep -q '^VINS_NO_TELEGRAM=1' "$HOME/vins.env" 2>/dev/null && echo "   !! in ~/vins.env c'è VINS_NO_TELEGRAM=1: se il bot gira su questo server gli avvisi non partono"
echo "Fatto. Controllo del giro notturno:  systemctl status vins-notte  ·  registro: $G/dati/aggiornamento-notte.log"
echo "Per farlo partire subito (riprende dai passi non fatti oggi):  sudo systemctl start --no-block vins-notte"
