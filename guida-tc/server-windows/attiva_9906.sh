#!/bin/bash
# SUL SERVER (Ubuntu/WSL), UNA VOLTA SOLA: attiva la porta 9906 (Excel dei Comuni con vista tipo xlsx, schede_server.py).
#   bash ~/Hermes/"Realized - VinS"/guida-tc/server-windows/attiva_9906.sh
# Cosa fa: crea il servizio vins-9906, permette all'aggiornamento automatico di riavviarlo (file a parte /etc/sudoers.d/vins-9906,
# quello esistente non si tocca), apre la 9906 alla tailnet con tailscale serve di Windows e copia il guardiano aggiornato in C:\Realized.
# Non tocca dati né chiavi. Si può rilanciare senza danni.
set -u
G="$HOME/Hermes/Realized - VinS/guida-tc"; K="$G/server-windows"
echo "1. servizio vins-9906"
sed "s#__UTENTE__#$USER#g; s#__G__#$G#g" "$K/systemd/vins-9906.service" | sudo tee /etc/systemd/system/vins-9906.service >/dev/null
echo "$USER ALL=(root) NOPASSWD: /usr/bin/systemctl restart vins-9906" | sudo tee /etc/sudoers.d/vins-9906 >/dev/null; sudo chmod 440 /etc/sudoers.d/vins-9906
sudo visudo -cf /etc/sudoers.d/vins-9906 >/dev/null || { echo "   !! permesso sudo non valido: lo tolgo"; sudo rm -f /etc/sudoers.d/vins-9906; }
sudo systemctl daemon-reload; sudo systemctl enable --now vins-9906; sudo systemctl restart vins-9906; sleep 4
curl -s -o /dev/null -m 10 -w "   porta 9906: %{http_code}\n" http://127.0.0.1:9906/ || echo "   !! la 9906 non risponde: journalctl -u vins-9906 -n 30"
echo "2. Windows: tailscale serve e guardiano"
TS="/mnt/c/Program Files/Tailscale/tailscale.exe"
if [ -x "$TS" ]; then "$TS" serve --bg --tcp 9906 tcp://127.0.0.1:9906 >/dev/null 2>&1 && echo "   ok: 9906 raggiungibile dalla tailnet" || echo "   !! tailscale serve non riuscito: lo rifà il guardiano entro un minuto dopo il prossimo accesso"
else echo "   tailscale.exe non trovato da WSL: ci pensa il guardiano al prossimo accesso"; fi
[ -d /mnt/c/Realized ] && cp "$K/guardiano-vins.ps1" /mnt/c/Realized/guardiano-vins.ps1 && echo "   guardiano aggiornato in C:\\Realized (vale dal prossimo accesso)"
echo "3. file settimanali (se non ci sono ancora li crea subito, una volta)"
ls "$G"/dati/schede-xlsx/settimanali/20*/ >/dev/null 2>&1 && echo "   ok: ci sono già" || ( cd "$G" && "$HOME/vins-venv/bin/python" schede_xlsx.py settimana --forza | tail -3 )
echo "Fatto. Apri http://desktop-1hsp2e0:9906 (o http://localhost:9906 dal PC)."
