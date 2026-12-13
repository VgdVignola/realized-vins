#!/bin/bash
# VinS Realized · v2.13.0 · SUL SERVER (Ubuntu/WSL), UNA VOLTA, senza sudo: i dati vivono SOLO sul server e si riestraggono qui.
#   bash ~/Hermes/"Realized - VinS"/guida-tc/server-windows/dati_solo_server.sh
# Cosa fa (non cancella niente):
#   1. crea la cartella locale dei dati pesanti ~/Hermes/Realized - VinS/realized-dati (fonti SIOPE/ANAC, comuni, studi, log)
#   2. fonti-ufficiali e studi: se sono collegamenti a iCloud, il collegamento si rinomina in <nome>.link-icloud-vecchio
#      (i file in iCloud restano dove sono, non si toccano) e al suo posto si crea una cartella vera sul server
#   3. riscarica l'Indice PA (enti.csv) e fa ripartire la sentinella: SIOPE + ANAC dal 2023, poi CIG madri, energia, verifica Consip
#      (la prima volta sono molte ore: se un giro arriva al tempo massimo, riprende da dove era al giro dopo)
set -u
R="$HOME/Hermes/Realized - VinS"; G="$R/guida-tc"
echo "1. cartella dati locale"; mkdir -p "$R/realized-dati" && echo "   ok: $R/realized-dati"
echo "2. fonti-ufficiali e studi sul server"
for L in fonti-ufficiali studi; do
  if [ -L "$R/$L" ]; then mv "$R/$L" "$R/$L.link-icloud-vecchio" && mkdir -p "$R/$L" && echo "   $L: collegamento iCloud messo da parte, cartella locale creata"
  else mkdir -p "$R/$L"; echo "   $L: già cartella locale"; fi
done
grep -q '^VINS_REALIZED=' "$HOME/vins.env" 2>/dev/null || echo "VINS_REALIZED=$R/realized-dati" >> "$HOME/vins.env"
echo "   ~/vins.env: $(grep '^VINS_REALIZED=' "$HOME/vins.env")"
echo "3. Indice PA e riestrazione"
cd "$G" && export VINS_REALIZED="$R/realized-dati"
timeout 15m "$HOME/vins-venv/bin/python" -c 'import giro_fonti as G; print(G.p_ipa())' | tail -2
setsid nohup "$HOME/vins-venv/bin/python" sentinella_fonti.py esegui fonti --forza >/dev/null 2>&1 < /dev/null &
disown; echo "   riestrazione partita (pid $!): segui con  tail -f dati/log-aggiornamenti/sentinella-fonti.log  e  python3 sentinella_fonti.py stato"
