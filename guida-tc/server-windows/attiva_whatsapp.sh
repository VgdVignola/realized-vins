#!/bin/bash
# SUL SERVER (Ubuntu/WSL), UNA VOLTA SOLA: prepara il ponte WhatsApp (v2.44.0).
#   bash ~/Hermes/"Realized - VinS"/guida-tc/server-windows/attiva_whatsapp.sh
# Perché serve: il ponte WhatsApp è un programma Node.js (wa-bridge/bridge.js). L'installazione del server
# (installa_server.sh) non metteva né Node né le sue librerie, e l'aggiornamento da GitHub non copia node_modules:
# per questo in «Canali collegati» il ponte restava «spento» e né il QR né il codice funzionavano.
# Cosa fa: installa Node.js 22 (se manca o è più vecchio della 20), installa le librerie del ponte, riavvia la 9903.
# Non tocca dati, chiavi né la sessione WhatsApp. Si può rilanciare senza danni.
set -u
G="$HOME/Hermes/Realized - VinS/guida-tc"; W="$G/wa-bridge"
echo "1. Node.js"
V=$(node --version 2>/dev/null | sed 's/^v//; s/\..*//')
if [ -z "$V" ] || [ "$V" -lt 20 ]; then
  echo "   Node ${V:-assente}: installo la versione 22 (chiede la password di Ubuntu)"
  curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash - && sudo apt install -y nodejs || { echo "   !! installazione di Node non riuscita"; exit 1; }
fi
echo "   ok: Node $(node --version)"
echo "2. librerie del ponte (wa-bridge/node_modules)"
cd "$W" && npm ci --omit=dev --no-audit --no-fund && sha1sum package-lock.json > node_modules/.vins-lock || { echo "   !! npm ci non riuscito"; exit 1; }
echo "3. riavvio della 9903 (riaccende il ponte dei numeri con «Aggiornamenti» acceso)"
sudo systemctl restart vins-9903; sleep 15
curl -s -o /dev/null -m 15 -w "   porta 9903: %{http_code}\n" http://127.0.0.1:9903/ || echo "   !! la 9903 non risponde: journalctl -u vins-9903 -n 30"
echo "   ultime righe del ponte:"; tail -n 5 "$G/dati/wa_bridge.log" 2>/dev/null | sed 's/^/     /'
echo "Fatto. Apri 9903 → Canali collegati: se il numero non è collegato premi «Ricollega con nuovo QR»"
echo "e inquadralo da WhatsApp Business → Dispositivi collegati → Collega un dispositivo."
