#!/bin/bash
# VinS Realized · AGGIORNAMENTO COMPLETO dei dati dei Comuni di Campania e Basilicata (istruzioni: companybrain/10_Procedure).
# Ordine: copia di sicurezza → scarica fonti → rubrica → energia → studi → novità → stato delle fonti.
# I file grandi stanno su iCloud Drive/Realized (variabile REALIZED_PESANTE per cambiarla); il Crucial X9 non serve più. Uso: bash aggiorna_tutto.sh [--con-opencup] [--con-siti]
set -u
QUI="$(cd "$(dirname "$0")" && pwd)"; cd "$QUI"
# avvio automatico (launchd ogni lunedì 7:00): procede solo il primo lunedì del mese
if [ "${1:-}" = "--auto" ] && [ "$(date +%d)" -gt 7 ]; then exit 0; fi
C="${REALIZED_PESANTE:-${VINS_REALIZED:-$HOME/Library/Mobile Documents/com~apple~CloudDocs/Realized}}"; OGGI=$(date +%F); LOG="$C/log/$OGGI-aggiornamento.log"
if [ ! -d "$C" ]; then echo '{"errore":"cartella iCloud Realized non trovata"}' > dati/realized-aggiornamento-errore.json; osascript -e 'display notification "Cartella iCloud Drive/Realized non trovata: aggiornamento non eseguito" with title "VinS Realized"' 2>/dev/null; exit 1; fi
mkdir -p "$C/log" "$C/storico/$OGGI" "$C/fonti/ipa/$OGGI" "$C/fonti/ammcom/$OGGI" "$C/fonti/istat"
exec >> "$LOG" 2>&1; echo "=== $(date) aggiornamento"
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"
stato(){ python3 - "$1" "$2" "${3:-}" <<'E'
import json,sys,datetime; p='dati/realized-fonti.json'
try: d=json.load(open(p))
except Exception: d={}
d[sys.argv[1]]={'aggiornato':datetime.date.today().isoformat(),'datiAl':sys.argv[2],'errore':sys.argv[3]}; json.dump(d,open(p,'w'),ensure_ascii=False,indent=1)
E
}
# 1. copia di sicurezza dei dati elaborati
cp dati/rubrica-comuni.json dati/energia-comuni.json dati/realized-pipeline.json dati/realized-manuali.json "$C/storico/$OGGI/" 2>/dev/null
# 2. fonti: Indice PA (enti + uffici), Ministero dell'Interno, ISTAT (se c'è un file nuovo), SIOPE e ANAC (anno in corso)
F="$C/fonti/ipa/$OGGI"
curl -sfL --max-time 300 "https://indicepa.gov.it/ipa-dati/datastore/dump/d09adf99-dc10-4349-8c53-27b1e5aa97b6?format=csv" -o "$F/enti.csv" && \
curl -sfL --max-time 600 "https://indicepa.gov.it/ipa-dati/dataset/c8d2e2b3-a9f1-4123-bc8b-26315ed20fce/resource/b0aa1f6c-f135-4c8a-b416-396fed4e1a5d/download/unita-organizzative.xlsx" -o "$F/uo.xlsx" \
  && stato ipa "$OGGI" || stato ipa "" "download Indice PA non riuscito"
curl -sfL -A "$UA" --max-time 300 "https://dait.interno.gov.it/documenti/ammcom.csv" -o "$F/ammcom.csv" \
  && stato ammcom "$(sed -n 2p "$F/ammcom.csv" | tr -dc '0-9/')" || stato ammcom "" "download amministratori non riuscito"
# SIOPE (zip nazionali) + ANAC (CIG/SmartCIG/aggiudicatari ridotti ai Comuni delle 4 regioni): scarica_fonti.sh
bash "$QUI/scarica_fonti.sh" "$C" "$F" && stato siope "$OGGI" && stato anac "$OGGI"
# 3. rubrica (usa i file nuovi + ISTAT e SIOPE energia correnti)
B="$QUI/../fonti-ufficiali/2026-11-19"; cp "$B/posas" -R "$F/" 2>/dev/null; REGIONE=campania python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$F/siope_energia.json"
python3 rubrica_comuni.py "$F" || stato ipa "" "ricostruzione rubrica non riuscita: controllare il formato dei file"
# 3b. Basilicata (PZ, MT): stessa rubrica, aggiunta senza toccare la Campania. Spesa energia da SIOPE (zip in iCloud Drive/Realized)
FB="$QUI/../fonti-ufficiali/basilicata-$OGGI"; mkdir -p "$FB"; for f in enti.csv uo.xlsx ammcom.csv; do ln -sf "$F/$f" "$FB/$f"; done; ln -sfn "$B/posas" "$FB/posas"
REGIONE=basilicata python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia.json" && REGIONE=basilicata python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Basilicata non riuscita"
REGIONE=molise python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia_molise.json" && cp "$FB/siope_energia.json" "$FB/siope_bas.json" && cp "$FB/siope_energia_molise.json" "$FB/siope_energia.json" && REGIONE=molise python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Molise non riuscita"
REGIONE=calabria python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia.json" && REGIONE=calabria python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Calabria non riuscita"
REGIONE=puglia python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia.json" && REGIONE=puglia python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Puglia non riuscita"
REGIONE=lazio python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia.json" && REGIONE=lazio python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Lazio non riuscita"
REGIONE=abruzzo python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia.json" && REGIONE=abruzzo python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Abruzzo non riuscita"
REGIONE=umbria python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia.json" && REGIONE=umbria python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Umbria non riuscita"
REGIONE=marche python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia.json" && REGIONE=marche python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Marche non riuscita"
REGIONE=toscana python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia.json" && REGIONE=toscana python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Toscana non riuscita"
REGIONE=emilia python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia.json" && REGIONE=emilia python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Emilia-Romagna non riuscita"
REGIONE=piemonte python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia.json" && REGIONE=piemonte python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Piemonte non riuscita"
REGIONE=valledaosta python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia.json" && REGIONE=valledaosta python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Valle d’Aosta non riuscita"
REGIONE=lombardia python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia.json" && REGIONE=lombardia python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Lombardia non riuscita"
REGIONE=trentino python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia.json" && REGIONE=trentino python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Trentino-Alto Adige non riuscita"
REGIONE=veneto python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia.json" && REGIONE=veneto python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Veneto non riuscita"
REGIONE=friuli python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia.json" && REGIONE=friuli python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Friuli-Venezia Giulia non riuscita"
REGIONE=liguria python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia.json" && REGIONE=liguria python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Liguria non riuscita"
REGIONE=sicilia python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia.json" && REGIONE=sicilia python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Sicilia non riuscita"
REGIONE=sardegna python3 siope_energia_regione.py "$F" "$C/fonti/siope" "$FB/siope_energia.json" && REGIONE=sardegna python3 rubrica_comuni.py "$FB" || stato ipa "" "rubrica Sardegna non riuscita"
# 4. energia (SIOPE mensile + ANAC) e studi per provincia
# 4a. OpenCUP (trimestrale, con --con-opencup): scarica lo zip «Sud» da opencup.gov.it e ne estrae i progetti dei Comuni (dati/opencup-comuni.json)
if [ "${1:-}" = "--con-opencup" ]; then
  mkdir -p "$C/fonti/opencup"; UOC=$(curl -sL -A "$UA" "https://www.opencup.gov.it/portale/web/opencup/dettaglio-opendata-sud" | grep -o 'https://www.opencup.gov.it/portale/documents/21195/299152/OpendataCsvSud.zip/[^"]*' | head -1)
  [ -n "$UOC" ] && curl -sfL -A "$UA" --max-time 3000 "$UOC" -o "$C/fonti/opencup/${OGGI}_OpendataCsvSud.zip" && python3 opencup_estrai.py "$C/fonti/opencup/${OGGI}_OpendataCsvSud.zip" && stato opencup "$OGGI" || stato opencup "" "download OpenCUP non riuscito"
fi
python3 analisi_energia.py "$C" && ENERGIA_PROV=PZ,MT python3 analisi_energia.py "$C" && ENERGIA_PROV=CB,IS python3 analisi_energia.py "$C" && ENERGIA_PROV=CS,CZ,RC,KR,VV python3 analisi_energia.py "$C" && ENERGIA_PROV=BA,BT,BR,FG,LE,TA python3 analisi_energia.py "$C" && ENERGIA_PROV=RM,LT,FR,VT,RI,AQ,TE,PE,CH python3 analisi_energia.py "$C" && ENERGIA_PROV=PG,TR,PU,AN,MC,AP,FM python3 analisi_energia.py "$C" && ENERGIA_PROV=MS,LU,PT,FI,LI,PI,AR,SI,GR,PO python3 analisi_energia.py "$C" && ENERGIA_PROV=PC,PR,RE,MO,BO,FE,RA,FC,RN python3 analisi_energia.py "$C" && ENERGIA_PROV=TO,VC,NO,CN,AT,AL,BI,VB python3 analisi_energia.py "$C" && ENERGIA_PROV=AO python3 analisi_energia.py "$C" && ENERGIA_PROV=VA,CO,SO,MI,BG,BS,PV,CR,MN,LC,LO,MB python3 analisi_energia.py "$C" && ENERGIA_PROV=BZ,TN python3 analisi_energia.py "$C" && ENERGIA_PROV=VR,VI,BL,TV,VE,PD,RO python3 analisi_energia.py "$C" && ENERGIA_PROV=UD,GO,TS,PN python3 analisi_energia.py "$C" && ENERGIA_PROV=IM,SV,GE,SP python3 analisi_energia.py "$C" && ENERGIA_PROV=TP,PA,ME,AG,CL,EN,CT,RG,SR python3 analisi_energia.py "$C" && ENERGIA_PROV=SS,OT,NU,OR,OG,VS,CA,CI python3 analisi_energia.py "$C" && for P in NA SA CE AV BN PZ MT CB IS CS CZ RC KR VV BA BT BR FG LE TA RM LT FR VT RI AQ TE PE CH PG TR PU AN MC AP FM MS LU PT FI LI PI AR SI GR PO PC PR RE MO BO FE RA FC RN TO VC NO CN AT AL BI VB AO VA CO SO MI BG BS PV CR MN LC LO MB BZ TN VR VI BL TV VE PD RO UD GO TS PN IM SV GE SP TP PA ME AG CL EN CT RG SR SS OT NU OR OG VS CA CI; do python3 studio_provincia.py $P "$C"; done && stato studi "$OGGI"
[ "${*:-}" != "${*/--con-siti/}" ] && for P in NA SA CE AV BN PZ MT CB IS CS CZ RC KR VV BA BT BR FG LE TA RM LT FR VT RI AQ TE PE CH; do python3 arricchisci_siti_comuni.py --provincia $P; done && stato siti "$OGGI"
# 4b. Archivio dei Comuni su iCloud (un fascicolo per Comune, file datati; i mesi precedenti vanno in 99_Storico) + schede PDF
for RG in campania basilicata molise calabria puglia lazio abruzzo umbria marche toscana emilia piemonte valledaosta lombardia trentino veneto friuli liguria sicilia sardegna; do REGIONE=$RG python3 archivio_comuni.py; done
# 4b2. spesa per natura (SIOPE, ultimi 2 anni) e opere dei Comuni (OpenCUP + ANAC lavori, oltre 50.000 € e tutte quelle su energia)
python3 spese_siope_comuni.py
python3 opere_comuni.py
# 4c. registro delle date di estrazione (per Comune e fonte) e Recap XLSX di tutti i Comuni su iCloud
python3 - <<'PY'
import registro_date as RD, json, datetime
ids = [c['ipa'] for c in json.load(open('dati/rubrica-comuni.json'))['comuni']]; oggi = datetime.date.today().isoformat()
E = json.load(open('dati/energia-comuni.json')); prec = (datetime.date.today().replace(day=1) - datetime.timedelta(days=1)).strftime('%Y-%m')
RD.imposta(ids, 'ipa', None, oggi); RD.imposta(ids, 'ammcom', None, oggi); RD.imposta(ids, 'siope', E.get('siopeFinoA'), oggi); RD.imposta(ids, 'anac', prec, oggi); RD.imposta(ids, 'punteggio', None, oggi)
PY
python3 recap_xlsx.py
# 5. novità rispetto alla copia di sicurezza
python3 novita_realized.py "$C/storico/$OGGI/rubrica-comuni.json" "$C/storico/$OGGI/energia-comuni.json"
python3 - <<'E'
import json,datetime; p='dati/realized-registro-aggiornamenti.json'
try: r=json.load(open(p))
except Exception: r=[]
r.append({'data':datetime.date.today().isoformat(),'cosa':'Aggiornamento completo eseguito (log in iCloud Drive/Realized/log)'}); json.dump(r,open(p,'w'),ensure_ascii=False,indent=1)
E
# 6. Pagamenti dalla trasparenza (tutti i Comuni, ogni mese: richiede ore; si può interrompere e riprendere il mese dopo)
for RG in Campania Basilicata Molise Calabria Puglia Lazio Abruzzo Umbria Marche Toscana Emilia-Romagna Piemonte ValledAosta Lombardia Trentino-AltoAdige Veneto Friuli-VeneziaGiulia Liguria Sicilia Sardegna; do python3 trasparenza_pagamenti.py --regione $RG "$C"; done
echo "=== fine $(date)"; osascript -e 'display notification "Dati Realized aggiornati: vedi Monitoraggio dati" with title "VinS Realized"' 2>/dev/null
