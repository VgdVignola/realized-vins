#!/bin/bash
# SUL SERVER (Ubuntu/WSL), UNA VOLTA SOLA: attiva la porta 9003 (fatture energia, fatture_server.py).
#   bash ~/Hermes/"Realized - VinS"/guida-tc/server-windows/attiva_9003.sh
# Cosa fa: installa pdftotext (poppler-utils) e LibreOffice Calc, crea il servizio vins-9003, permette all'aggiornamento automatico di riavviarlo
# (file a parte /etc/sudoers.d/vins-9003, quello esistente non si tocca), apre la 9003 alla tailnet con tailscale serve di Windows
# e copia il guardiano aggiornato in C:\Realized. Si può rilanciare senza danni.
set -u
G="$HOME/Hermes/Realized - VinS/guida-tc"; K="$G/server-windows"
echo "1. pdftotext"; sudo apt-get install -y -qq poppler-utils >/dev/null && echo "   ok: $(pdftotext -v 2>&1 | head -1)"
echo "1b. LibreOffice Calc senza grafica (calcola le formule per vedere l'xlsx nella pagina; ~300 MB, una volta sola)"
(sudo apt-get install -y -qq libreoffice-calc-nogui >/dev/null 2>&1 || sudo apt-get install -y -qq libreoffice-calc >/dev/null) && echo "   ok: $(soffice --version 2>/dev/null | head -1)" || echo "   NON installato: la pagina mostrerà le formule, il file xlsx funziona lo stesso"
echo "2. servizio vins-9003"
sed "s#__UTENTE__#$USER#g; s#__G__#$G#g" "$K/systemd/vins-9003.service" | sudo tee /etc/systemd/system/vins-9003.service >/dev/null
echo "$USER ALL=(root) NOPASSWD: /usr/bin/systemctl restart vins-9003" | sudo tee /etc/sudoers.d/vins-9003 >/dev/null; sudo chmod 440 /etc/sudoers.d/vins-9003
sudo visudo -cf /etc/sudoers.d/vins-9003 >/dev/null || { echo "   !! permesso sudo non valido: lo tolgo"; sudo rm -f /etc/sudoers.d/vins-9003; }
sudo systemctl daemon-reload; sudo systemctl enable --now vins-9003; sudo systemctl restart vins-9003; sleep 4
curl -s -o /dev/null -m 10 -w "   porta 9003: %{http_code}\n" http://127.0.0.1:9003/ || echo "   !! la 9003 non risponde: journalctl -u vins-9003 -n 30"
echo "3. cartella delle fatture"
[ -d /mnt/c/Realized/Libreria/Fatture ] && echo "   ok: C:\\Realized\\Libreria\\Fatture (raw, archivio, uscita vengono create lì)" || echo "   C:\\Realized\\Libreria\\Fatture non c'è: si usa guida-tc/dati/fatture (oppure FATTURE_DIR in ~/vins.env)"
echo "4. Windows: tailscale serve e guardiano"
TS="/mnt/c/Program Files/Tailscale/tailscale.exe"
if [ -x "$TS" ]; then "$TS" serve --bg --tcp 9003 tcp://127.0.0.1:9003 >/dev/null 2>&1 && echo "   ok: 9003 raggiungibile dalla tailnet" || echo "   !! tailscale serve non riuscito: lo rifà il guardiano entro un minuto dopo il prossimo accesso"
else echo "   tailscale.exe non trovato da WSL: ci pensa il guardiano al prossimo accesso"; fi
[ -d /mnt/c/Realized ] && cp "$K/guardiano-vins.ps1" /mnt/c/Realized/guardiano-vins.ps1 && echo "   guardiano aggiornato in C:\\Realized (vale dal prossimo accesso)"
echo "Fatto. Apri http://desktop-1hsp2e0:9003 (o http://localhost:9003 dal PC)."
