#!/bin/bash
# VinS Realized · PASSAGGIO DEFINITIVO AL PC (Fase 8). Da lanciare DENTRO Ubuntu sul PC, DOPO spegni_mac.sh e dopo l'ultima copia dal Mac.
# Accende sul PC: giro notturno delle fonti (2:30), pianificatore (ogni 15 min), libreria atti (12:15 e 19:15), aggiornamento da GitHub.
set -e
G="$(cd "$(dirname "$0")/.." && pwd)"; K="$G/server-windows"; E="$HOME/vins.env"
echo "== 1. impostazioni ($E)"
cp "$E" "$E.bak-$(date +%F-%H%M)"
# VINS_HOST: l'IP Tailscale del PC (100.x) va bene, non cambia; si corregge solo se manca o è 127.0.0.1 (nei PDF i link non funzionerebbero)
if ! grep -qE '^VINS_HOST=100\.' "$E"; then sed -i '/^VINS_HOST=/d' "$E"; echo 'VINS_HOST=desktop-1hsp2e0' >> "$E"; fi
grep '^VINS_HOST=' "$E"
# Il bot Telegram NON si tocca qui (regola 7 di CLAUDE.md): si accende o spegne a mano in ~/vins.env, un posto solo
# VINS_COPIA=1 resta: anche sul Mac il 9903 girava così (mail, solleciti e report automatici restano dove sono oggi)
echo "== 2. servizi e timer"
for f in "$K"/systemd/*; do sed "s#__UTENTE__#$USER#g; s#__G__#$G#g" "$f" | sudo tee "/etc/systemd/system/$(basename "$f")" >/dev/null; done
echo "$USER ALL=(root) NOPASSWD: /usr/bin/systemctl restart vins-9903, /usr/bin/systemctl restart vins-9903 vins-9904 vins-9905" | sudo tee /etc/sudoers.d/vins-aggiorna >/dev/null
sudo chmod 440 /etc/sudoers.d/vins-aggiorna; sudo visudo -cf /etc/sudoers.d/vins-aggiorna
sudo systemctl daemon-reload
sudo systemctl enable --now vins-9903 vins-9904 vins-9905 vins-aggiorna.timer vins-pianificatore.timer vins-notte.timer vins-libreria.timer
sudo systemctl restart vins-9903 vins-9904 vins-9905
echo "== 3. controllo"
sleep 8
for p in 9903 9904 9905; do printf "porta %s: " $p; curl -s -o /dev/null -w "%{http_code}\n" --max-time 10 http://127.0.0.1:$p/ || echo "non risponde"; done
systemctl list-timers 'vins-*' --no-pager
cd "$G"; python3 -c "import json;c=json.load(open('dati/pianificazione-aggiornamenti.json'));print('aggiornamento completo programmato:',c.get('completo'),'· giri:',c.get('giri'))" 2>/dev/null || echo "pianificazione-aggiornamenti.json assente: valori predefiniti (giri accesi, completo spento)"
echo "Fatto. Primo giro delle fonti stanotte alle 2:30; per lanciarlo subito: sudo systemctl start --no-block vins-notte.service"
echo "Avanzamento: tail -f \"$G/dati/aggiornamento-notte.log\""
