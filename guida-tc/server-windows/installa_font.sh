#!/bin/bash
# VinS Realized · font dei PDF (v2.23.0). Senza un font emoji Chrome stampa le icone come rettangoli vuoti.
# Installa per l'utente (senza sudo) Noto Sans, Noto Color Emoji e i simboli, presi dall'archivio ufficiale di Ubuntu.
set -e
D="$HOME/.local/share/fonts/vins"; T="$(mktemp -d)"; mkdir -p "$D"
cd "$T" && apt-get download fonts-noto-color-emoji fonts-noto-core >/dev/null
for f in *.deb; do dpkg -x "$f" x; done
find x -name 'NotoColorEmoji.ttf' -exec cp {} "$D/" \;
for f in NotoSans-Regular NotoSans-Bold NotoSans-Italic NotoSans-BoldItalic NotoSansSymbols2-Regular NotoSansSymbols-Regular NotoSansMath-Regular; do find x -name "$f.ttf" -exec cp {} "$D/" \; ; done
fc-cache -f "$D" >/dev/null; rm -rf "$T"; fc-match "Noto Color Emoji"; fc-match "Noto Sans"
