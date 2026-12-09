#!/bin/bash
# Da lanciare SUL MAC: copia VinS Realized (codice + dati + fonti locali) sul server via Tailscale. Si può rilanciare: copia solo le differenze.
# Uso: bash copia-dal-mac.sh <nome-pc-tailscale>
H="${1:?indica il nome del PC in Tailscale}"
SRC="/Users/vincenzovignola/Hermes/Realized - VinS/"
rsync -avh --progress -e "ssh -p 2222" --exclude '.DS_Store' --exclude '__pycache__' --exclude '*.pyc' --exclude 'fonti-ufficiali' --exclude 'studi' \
  "$SRC" "vins@$H:~/Hermes/Realized - VinS/"
echo "Copia finita. fonti-ufficiali e studi arrivano da iCloud per Windows (collegamenti creati da installa_server.sh)."
