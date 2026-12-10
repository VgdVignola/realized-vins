#!/bin/bash
# VinS Realized · da lanciare SUL SERVER (Ubuntu in WSL2): crea C:\Realized\library se manca e ci copia tutta la libreria atti
# che arriva da iCloud per Windows (Realized/libreria-atti). Non cancella nulla: la copia in iCloud resta come scorta.
set -e
DEST=/mnt/c/Realized/library
SRC="$HOME/Library/Mobile Documents/com~apple~CloudDocs/Realized/libreria-atti"
mkdir -p "$DEST"
[ -d "$SRC" ] || { echo "!! Non trovo $SRC: iCloud per Windows deve aver scaricato Realized/libreria-atti (Mantieni sempre su questo dispositivo)"; exit 1; }
echo "Copio $SRC → $DEST (solo i file nuovi o cambiati)…"
rsync -a --info=progress2 "$SRC/" "$DEST/"
A=$(find "$SRC" -type f | wc -l); B=$(find "$DEST" -type f | wc -l)
echo "File in iCloud: $A · file in C:\\Realized\\library: $B"
[ "$B" -ge "$A" ] && echo "OK: libreria spostata. Da ora VinS (9904) usa C:\\Realized\\library." || { echo "!! mancano file: rilancia lo script"; exit 1; }
