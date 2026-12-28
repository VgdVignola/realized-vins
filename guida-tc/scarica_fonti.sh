#!/bin/bash
# VinS Realized · scarica le fonti pesanti in <base>/fonti: SIOPE (zip nazionali) e ANAC (ridotti ai Comuni di Campania, Basilicata, Molise, Calabria).
# Uso: bash scarica_fonti.sh <base-iCloud-Realized> <cartella-fonti-ipa con enti.csv>
set -u; QUI="$(cd "$(dirname "$0")" && pwd)"; C="$1"; F="$2"; ANNO=$(date +%Y)
mkdir -p "$C/fonti/siope" "$C/fonti/anac"; U="https://www.siope.it/Siope/documenti/siope2/open/last"
# v2.70.0: il file nuovo prende il posto del vecchio solo se è arrivato intero (prima si cancellava subito: con siope.it in manutenzione si perdeva l'anno in corso)
for f in SIOPE_ANAGRAFICHE.zip $(for a in $(seq 2023 $ANNO); do echo SIOPE_USCITE.$a.zip; done); do
  P="$C/fonti/siope/$f"
  case "$f" in SIOPE_ANAGRAFICHE.zip|SIOPE_USCITE.$ANNO.zip) ;; *) [ -s "$P" ] && continue ;; esac
  if curl -sfL -A Mozilla/5.0 --max-time 900 "$U/$f" -o "$P.nuovo" && python3 -c 'import sys,zipfile; sys.exit(not zipfile.is_zipfile(sys.argv[1]))' "$P.nuovo"; then mv -f "$P.nuovo" "$P"
  else rm -f "$P.nuovo"; echo "SIOPE: $f non scaricato, resta la copia di prima se c'è"; fi
done
# ANAC: i file mensili si completano nel tempo → si rifanno gli ultimi 3 mesi
# mese di M mesi fa: date -v su Mac, date -d su Linux/WSL (dal giorno 15, così non salta i mesi corti)
mese_fa(){ date -v-"$1"m +"$2" 2>/dev/null || date -d "$(date +%Y-%m-15) -$1 month" +"$2"; }
for M in 1 2 3; do A=$(mese_fa $M %Y); MM=$(mese_fa $M %m); for R in campania basilicata molise calabria puglia lazio abruzzo umbria marche toscana emilia piemonte valledaosta lombardia trentino veneto friuli liguria sicilia sardegna; do rm -f "$C/fonti/anac/$R/cig_csv_${A}_${MM}.zip" "$C/fonti/anac/$R/smartcig_csv_${A}_${MM}.zip"; done; done
for R in campania basilicata molise calabria puglia lazio abruzzo umbria marche toscana emilia piemonte valledaosta lombardia trentino veneto friuli liguria sicilia sardegna; do rm -f "$C/fonti/anac/$R/aggiudicatari_csv.zip"; done
for R in campania basilicata molise calabria puglia lazio abruzzo umbria marche toscana emilia; do REGIONE=$R python3 "$QUI/scarica_anac_regione.py" "$F" "$C/fonti/anac/$R" 2023 "$ANNO"; done
# Nord e isole: un solo download nazionale in una cartella di appoggio fuori da anac/, poi divisione per regione (dividi_anac_regioni.py)
T="$C/fonti/_anac_nordisole"; mkdir -p "$T"; for M in 1 2 3; do A=$(mese_fa $M %Y); MM=$(mese_fa $M %m); rm -f "$T/cig_csv_${A}_${MM}.zip" "$T/smartcig_csv_${A}_${MM}.zip"; done; rm -f "$T/aggiudicatari_csv.zip"
REGIONE=nordisole python3 "$QUI/scarica_anac_regione.py" "$F" "$T" 2023 "$ANNO" && python3 "$QUI/dividi_anac_regioni.py" "$C/fonti/anac" "$T"
