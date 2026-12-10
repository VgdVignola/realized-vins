#!/bin/bash
# VinS Realized · da lanciare SUL MAC al passaggio definitivo: spegne giri, fonti, libreria e bot del Mac. Il PC diventa l'unico server.
# Non cancella nulla: i .plist vanno in ~/Library/LaunchAgents/spenti-AAAA-MM-GG/ (per tornare indietro basta rimetterli e fare launchctl load).
D="$HOME/Library/LaunchAgents"; S="$D/spenti-$(date +%F)"; mkdir -p "$S"
for f in "$D"/it.vins*.plist; do
  [ -e "$f" ] || continue
  launchctl unload "$f" 2>/dev/null; mv "$f" "$S/"; echo "spento: $(basename "$f")"
done
pkill -f 'aggiorna_notte.sh|aggiorna_tutto.sh|giro_fonti.py|libreria_scarica_pdf.py|pianificatore_aggiornamenti.py|albo_scarica_pdf_halley.py' 2>/dev/null && echo "fermati i giri in corso"
for p in 9903 9904 9905; do lsof -ti :$p >/dev/null 2>&1 && kill $(lsof -ti :$p) && echo "fermata la porta $p"; done
echo "Mac spento come server. Restano in $S i servizi tolti. Da ora: http://desktop-1hsp2e0:9903"
