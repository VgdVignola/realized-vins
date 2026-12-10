#!/bin/bash
# VinS Realized · SUL SERVER (Ubuntu in WSL2): estrae gli ZIP scaricati da Google Drive (cartella «Realized») in C:\Realized
# e mette la libreria atti in C:\Realized\library. Uso: bash estrai_da_drive.sh "/mnt/c/Users/<utente>/Downloads/Realized"
set -e
Z="${1:?indica la cartella con gli ZIP scaricati da Drive}"; DEST=/mnt/c/Realized
command -v unzip >/dev/null || sudo apt-get install -y unzip
mkdir -p "$DEST"
for f in "$Z"/Realized_*.zip; do echo "estraggo $(basename "$f")…"; unzip -q -o "$f" -d "$DEST"; done
if [ -d "$DEST/libreria-atti" ]; then mkdir -p "$DEST/library"; cp -an "$DEST/libreria-atti/." "$DEST/library/"; fi
echo "Fatto: $(find "$DEST" -type f | wc -l) file in C:\\Realized (libreria in C:\\Realized\\library)"
