#!/bin/bash
# VinS v2 — copia di sviluppo sulla porta 9900, senza processi automatici (niente doppioni con la VinS in uso)
cd "$(dirname "$0")"
# avvio unico: chiude la copia del server rimasta accesa sulla stessa porta
for p in $(lsof -tiTCP:9900 -sTCP:LISTEN 2>/dev/null); do kill $p; done; sleep 1
VINS_COPIA=1 GUIDA_TC_RIAVVIO=1 exec python3 server.py 9900
