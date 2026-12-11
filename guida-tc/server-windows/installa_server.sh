#!/bin/bash
# VinS Realized · installazione del server dentro Ubuntu (WSL2 su Windows 11). Da lanciare DENTRO Ubuntu, utente vins,
# dopo aver copiato il progetto con copia-dal-mac.sh.   Uso: bash installa_server.sh <utente-windows>
set -e
WU="${1:?indica il nome utente di Windows (quello di C:\\Users\\...)}"
R="$HOME/Hermes/Realized - VinS"; G="$R/guida-tc"; K="$G/server-windows"
echo "== 1. pacchetti di sistema"
sudo apt update
sudo apt install -y python3-venv python3-pip python3-dev git rsync lsof curl wget unzip ffmpeg pandoc exiftool fonts-dejavu fonts-liberation \
  libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b libffi-dev libxml2-dev libxslt1-dev build-essential sqlite3 xdg-utils openssh-server poppler-utils libreoffice-calc-nogui
if ! command -v google-chrome-stable >/dev/null; then
  wget -q -O /tmp/chrome.deb https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb && sudo apt install -y /tmp/chrome.deb
fi
echo "== 2. SSH sulla porta 2222 (per Remote-SSH e rsync dal Mac)"
sudo sed -i 's/^#\?Port .*/Port 2222/' /etc/ssh/sshd_config; sudo systemctl enable --now ssh; sudo systemctl restart ssh
echo "== 3. iCloud Drive di Windows nello stesso percorso del Mac"
ICW="/mnt/c/Users/$WU/iCloudDrive"
[ -d "$ICW" ] || { echo "!! Non trovo $ICW: installa iCloud per Windows e attiva iCloud Drive"; exit 1; }
mkdir -p "$HOME/Library/Mobile Documents"
[ -e "$HOME/Library/Mobile Documents/com~apple~CloudDocs" ] || ln -s "$ICW" "$HOME/Library/Mobile Documents/com~apple~CloudDocs"
cd "$R"
for L in fonti-ufficiali studi; do [ -e "$L" ] || ln -s "$HOME/Library/Mobile Documents/com~apple~CloudDocs/Realized/$L" "$L"; done
echo "== 3b. Libreria atti in C:\\Realized\\library (creata se manca, copiata da iCloud)"
bash "$(dirname "$0")/sposta_libreria.sh" || echo "!! libreria non ancora completa: rilancia più tardi server-windows/sposta_libreria.sh"
echo "== 4. comandi solo-Mac sostituiti (brctl, osascript, open, percorsi Homebrew)"
mkdir -p "$HOME/bin"
printf '#!/bin/sh\n# su Linux non serve liberare la copia locale di iCloud\nexit 1\n' > "$HOME/bin/brctl"
printf '#!/bin/sh\nexit 0\n' > "$HOME/bin/osascript"
printf '#!/bin/sh\n[ "$1" = "-R" ] && shift\nexit 0\n' > "$HOME/bin/open"
chmod +x "$HOME/bin/brctl" "$HOME/bin/osascript" "$HOME/bin/open"
sudo mkdir -p /opt/homebrew/bin
for x in pandoc ffmpeg exiftool weasyprint; do [ -e /opt/homebrew/bin/$x ] || sudo ln -sf "$(command -v $x || echo /usr/bin/$x)" /opt/homebrew/bin/$x; done
echo "== 5. ambiente Python"
python3 -m venv "$HOME/vins-venv"
"$HOME/vins-venv/bin/pip" install --upgrade pip
"$HOME/vins-venv/bin/pip" install -r "$K/requirements.txt"
sudo ln -sf "$HOME/vins-venv/bin/weasyprint" /opt/homebrew/bin/weasyprint
echo "== 6. impostazioni del server"
IPTS=$(ip -4 addr | awk '/inet 100\./{print $2}' | cut -d/ -f1 | head -1)
# v2.6.2: con la rete NAT di WSL l'IP Tailscale è solo in Windows: lo si chiede a tailscale.exe
[ -n "$IPTS" ] || IPTS=$("/mnt/c/Program Files/Tailscale/tailscale.exe" ip -4 2>/dev/null | tr -d '\r' | head -1)
cat > "$HOME/vins.env" <<ENV
PATH=$HOME/bin:$HOME/vins-venv/bin:/usr/local/bin:/usr/bin:/bin
VINS_BIND=0.0.0.0
VINS_HOST=${IPTS:-127.0.0.1}
VINS_CHROME=/usr/bin/google-chrome-stable
GUIDA_TC_RIAVVIO=1
VINS_COPIA=1
# Telegram spento finché il bot gira sul Mac: al passaggio definitivo metti # davanti alla riga sotto e riavvia vins-9903
VINS_NO_TELEGRAM=1
ENV
echo "== 7. servizi systemd"
for f in "$K"/systemd/*; do sed "s#__UTENTE__#$USER#g; s#__G__#$G#g" "$f" | sudo tee "/etc/systemd/system/$(basename "$f")" >/dev/null; done
sudo systemctl daemon-reload
sudo systemctl enable --now vins-9903 vins-9904 vins-9905 vins-9003 vins-pianificatore.timer vins-aggiorna.timer
printf "%s\n" "$USER ALL=(root) NOPASSWD: /usr/bin/systemctl restart vins-9903 vins-9904 vins-9905" "$USER ALL=(root) NOPASSWD: /usr/bin/systemctl restart vins-9003" | sudo tee /etc/sudoers.d/vins-aggiorna >/dev/null; sudo chmod 440 /etc/sudoers.d/vins-aggiorna
echo "   aggiornamento da GitHub ogni 10 minuti acceso (vins-aggiorna.timer) · registro: dati/aggiornamenti-github.log"
echo "   il giro notturno (vins-notte.timer) NON è acceso: si accende al passaggio definitivo:  sudo systemctl enable --now vins-notte.timer"
sleep 5
for p in 9903 9904 9905 9003; do printf "porta $p: "; curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:$p/ || echo "non risponde"; done
echo "Fatto. Dal Mac: http://${IPTS:-<nome-pc>}:9903  ·  log: journalctl -u vins-9903 -f"
