#!/bin/bash
# Da lanciare SUL MAC: aggiorna il repo privato github.com/VgdVignola/realized-vins con il codice attuale (dati, chiavi e sessioni esclusi).
set -e
R="/Users/vincenzovignola/Hermes/Realized - VinS"; S="$HOME/.vins-github/realized-vins"
[ -d "$S/.git" ] || git clone -q https://github.com/VgdVignola/realized-vins.git "$S"
rsync -a --delete --exclude '.git' --exclude 'dati/*' --include 'dati/README.md' --exclude '_backup/' --exclude '__pycache__/' --exclude '*.pyc' --exclude '*.bak*' \
  --exclude 'node_modules/' --exclude 'sessione*' --exclude '.wwebjs*' --exclude 'output/' --exclude '.DS_Store' --exclude 'config.json' --exclude '*.log' \
  --exclude 'STATO_INSTALLAZIONE.md' --exclude 'RISPOSTE_DAL_MAC.md' "$R/guida-tc/" "$S/guida-tc/"
cd "$S"
if grep -rIl -E "sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,}|ghp_[A-Za-z0-9]{30,}|[0-9]{9,10}:AA[A-Za-z0-9_-]{30,}|nvapi-[A-Za-z0-9_-]{20,}|-----BEGIN" --exclude-dir=.git --exclude=pubblica_github.sh . ; then echo "!! trovate possibili chiavi: niente caricamento"; exit 1; fi
git add -A
git diff --cached --quiet && { echo "nessuna modifica"; exit 0; }
git commit -qm "VinS Realized · aggiornamento del $(date '+%d/%m/%Y %H:%M')" && git push -q && echo "caricato: $(git log --oneline -1)"
