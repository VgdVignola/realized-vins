#!/bin/bash
cd "$(dirname "$0")"
# avvio unico: chiude la copia del server rimasta accesa sulla stessa porta
for p in $(lsof -tiTCP:9898 -sTCP:LISTEN 2>/dev/null); do kill $p; done; sleep 1
exec python3 server.py 9898
