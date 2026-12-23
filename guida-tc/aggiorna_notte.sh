#!/bin/bash
# VinS Realized · AGGIORNAMENTO NOTTURNO (solo script, nessun modello di linguaggio). Avviato da launchd ogni notte alle 2:30 e all'accensione del Mac:
# esegue i passi non ancora fatti oggi, uno alla volta, e scrive l'avanzamento in dati/aggiornamento-notte.json (barra in alto a destra del 9903).
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
QUI="$(cd "$(dirname "$0")" && pwd)"; cd "$QUI"; OGGI=$(date +%F)
# v2.13.0: dati pesanti SOLO sul server (niente iCloud): ~/Hermes/Realized - VinS/realized-dati, o VINS_REALIZED in ~/vins.env
C="${VINS_REALIZED:-$HOME/Hermes/Realized - VinS/realized-dati}"; mkdir -p "$C" 2>/dev/null; LOG="$QUI/dati/aggiornamento-notte.log"; ST="$QUI/dati/aggiornamento-notte.json"
LOCK="$QUI/dati/.aggiornamento-notte.lock"
[ -e "$QUI/dati/.aggiornamenti-pausa" ] && exit 0   # aggiornamenti in pausa dalla barra
python3 -c "import json,sys;sys.exit(0 if json.load(open('dati/pianificazione-aggiornamenti.json')).get('giri',{}).get('notte',True) else 1)" 2>/dev/null || [ ! -e dati/pianificazione-aggiornamenti.json ] || exit 0   # v2.0.0: notturno spento dalla dashboard
if [ -e "$LOCK" ] && kill -0 "$(cat "$LOCK")" 2>/dev/null; then exit 0; fi; echo $$ > "$LOCK"; trap 'rm -f "$LOCK"' EXIT
# v2.9.0: il timer riparte anche all'accensione (dopo un riavvio di Windows Update): se il giro di oggi è già finito non rifà nulla
python3 -c "import json,sys;p=json.load(open('$ST')).get('passi',{}).get('_',{});sys.exit(0 if p.get('stato')=='fine' and p.get('quando','')[:10]=='$OGGI' else 1)" 2>/dev/null && exit 0
exec >> "$LOG" 2>&1; echo "=== $(date) avvio"
passo(){ python3 - "$1" "$2" "$3" <<'P'
import json,sys,datetime,os; p=os.path.join('dati','aggiornamento-notte.json')
try: d=json.load(open(p))
except Exception: d={}
if sys.argv[2]=='avvio':   # v2.9.0: passi rimasti «in corso» per un riavvio del PC → «interrotto» (si rifanno, perché non sono ok)
    for v in d.get('passi',{}).values():
        if v.get('stato')=='in corso' and not v.get('continuo'): v['stato']='interrotto'; v['nota']='giro interrotto (riavvio o spegnimento): si riprende da qui'
d.setdefault('passi',{})[sys.argv[1]]={'stato':sys.argv[2],'quando':datetime.datetime.now().isoformat(timespec='minutes'),'nota':sys.argv[3]}
d['ultimoAvvio']=d.get('ultimoAvvio') if sys.argv[2]!='avvio' else datetime.datetime.now().isoformat(timespec='minutes')
json.dump(d,open(p,'w'),ensure_ascii=False,indent=1)
P
}
fatto_oggi(){ python3 -c "import json,sys;d=json.load(open('$ST'));p=d.get('passi',{}).get('$1',{});sys.exit(0 if p.get('stato')=='ok' and p.get('quando','')[:10]=='$OGGI' else 1)" 2>/dev/null; }
libero_gb(){ df -Pk "$QUI" | awk 'NR==2{print int($4/1048576)}'; }   # v2.3.0: vale su Mac e Linux
pulisci_temp(){ find "$HOME/Library/Application Support/Google/Chrome-headless" -maxdepth 1 -name 'scoped_dir*' -mmin +120 -exec rm -rf {} + 2>/dev/null; find "${TMPDIR:-/tmp}" -maxdepth 1 -mtime +1 \( -name '*.tmp' -o -name 'tmp*' \) -exec rm -rf {} + 2>/dev/null; }
avvisa(){ python3 avviso_giri.py segna "$1" "$2" >/dev/null 2>&1; }   # v2.9.0: avviso sul telefono (lo manda il bot del 9903)
# v2.9.0: esegui <passo> <tempo massimo> <comando…>. Un passo bloccato si ferma a tempo scaduto (con tutti i suoi sottoprocessi) e il giro va avanti.
# I passi che usano la cartella dei dati pesanti ($C) si saltano con un avviso se la cartella non c'è o non si può scrivere.
USA_C=" fonti madri energia verifica "; ERRORI=0
# v2.12.0: con la sentinella delle fonti accesa (sentinella_fonti.py, giri per fonte 24/7) questi passi li fa lei, a qualsiasi ora: qui si saltano
CONTINUI=" fonti madri energia verifica pun gare "; python3 sentinella_fonti.py attiva 2>/dev/null && SENTINELLA=1 || SENTINELLA=0   # v2.11.1: passi in errore o saltati in questo giro
esegui(){ k="$1"; lim="$2"; shift 2; fatto_oggi "$k" && return 0; [ $SENTINELLA = 1 ] && [[ "$CONTINUI" == *" $k "* ]] && return 0; pulisci_temp
  if [ "$(libero_gb)" -lt 8 ]; then ERRORI=1; passo "$k" errore "saltato: spazio libero sotto 8 GB"; avvisa "notte $k" "Passo «$k» saltato: meno di 8 GB liberi sul disco."; return 0; fi
  if [[ "$USA_C" == *" $k "* ]] && ! { [ -d "$C" ] && [ -w "$C" ]; }; then ERRORI=1; passo "$k" errore "saltato: cartella dati non raggiungibile ($C)"
    avvisa "notte cartella dati" "Passi che usano la cartella dei dati pesanti saltati: $C non c'è o non si può scrivere. Si sposta con VINS_REALIZED in ~/vins.env."; return 0; fi
  passo "$k" "in corso" ""; local t0=$SECONDS rc=0; timeout -k 2m "$lim" "$@" || rc=$?; local min=$(( (SECONDS - t0) / 60 ))
  if [ $rc -eq 0 ]; then passo "$k" ok "${min} min"; return 0; fi
  local nota="non riuscito (codice $rc) dopo ${min} min: vedi dati/aggiornamento-notte.log"
  [ $rc -eq 124 ] || [ $rc -eq 137 ] && nota="fermato: tempo massimo di $lim superato"
  ERRORI=1; passo "$k" errore "$nota"; python3 registro_errori.py segna notte "$k" "Passo $k $nota" "$*"
  avvisa "notte $k" "Passo «$k» del giro notturno: $nota."; }
while pgrep -f "_lavoro-anac-locale/sposta.sh" >/dev/null; do sleep 60; done   # aspetta lo spostamento dei file ANAC sul Mac
passo _ avvio ""
# v2.11.0: cartella fonti più recente CHE CONTIENE enti.csv; se non ce n'è nessuna (o la più recente ha più di 20 giorni) l'Indice PA si riscarica
# da indicepa.gov.it (stesso passo del giro quindicinale): niente più file da copiare a mano dal Mac
cerca_F(){ ls -d "$QUI"/../fonti-ufficiali/20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]/enti.csv 2>/dev/null | tail -1 | xargs -r -d '\n' dirname; }
F=$(cerca_F)
if [ -z "$F" ] || [ -n "$(find "$F/enti.csv" -mtime +20 2>/dev/null)" ]; then echo "enti.csv assente o vecchio: riscarico l'Indice PA"
  timeout -k 1m 15m python3 -c 'import giro_fonti as G; print(G.p_ipa())' || avvisa "notte indice PA" "Non sono riuscito a riscaricare l'Indice PA (enti.csv) da indicepa.gov.it: il passo fonti userà l'ultimo disponibile."
  F=$(cerca_F); fi   # v1.94.0: cartella fonti più recente (Indice PA aggiornato dal giro quindicinale)
esegui fonti   4h bash scarica_fonti.sh "$C" "$F"                                   # SIOPE + ANAC (ultimi 3 mesi) + divisione Nord/isole
esegui madri   2h python3 cig_madri.py "$C" 2014 "$(date +%Y)"                         # solo i mesi nuovi
esegui energia 4h bash -c 'python3 analisi_energia.py "$0" && for P in PZ,MT CB,IS CS,CZ,RC,KR,VV BA,BT,BR,FG,LE,TA RM,LT,FR,VT,RI,AQ,TE,PE,CH PG,TR,PU,AN,MC,AP,FM MS,LU,PT,FI,LI,PI,AR,SI,GR,PO PC,PR,RE,MO,BO,FE,RA,FC,RN TO,VC,NO,CN,AT,AL,BI,VB AO VA,CO,SO,MI,BG,BS,PV,CR,MN,LC,LO,MB BZ,TN VR,VI,BL,TV,VE,PD,RO UD,GO,TS,PN IM,SV,GE,SP TP,PA,ME,AG,CL,EN,CT,RG,SR SS,OT,NU,OR,OG,VS,CA,CI; do ENERGIA_PROV=$P python3 analisi_energia.py "$0" || exit 1; done' "$C"
esegui verifica 3h bash -c 'for R in campania basilicata molise calabria puglia lazio abruzzo umbria marche toscana emilia piemonte valledaosta lombardia trentino veneto friuli liguria sicilia sardegna; do for t in 1 2 3; do REGIONE=$R timeout -k 1m 20m python3 verifica_acquisto.py "$0" | grep -q Comuni && break; sleep 30; done; done' "$C"
esegui pun     30m python3 aggiorna_pun.py
esegui gare    3h bash -c 'python3 gare_energia.py 14 && python3 gare_siti_comuni.py Campania'   # agente gare energia: TED + siti dei Comuni della Campania
# v2.20.0: ricalcolo del Radar avvisi (9905) ogni notte, anche quando le gare le fa la sentinella: prima la lista veniva rifatta solo dal pulsante della pagina
esegui radar   2h bash -c 'python3 radar_gare.py 240 && python3 radar_atti.py verifica && python3 radar_atti.py termini 120 && python3 radar_gare.py 240'
timeout -k 1m 3h python3 rotazione.py                                                # a rotazione, Campania per prima (si riprende al giro dopo)
# v1.84.0: ogni lunedì fotografia degli albi Urbi (pubblicazioni in corso) e ricalcolo del radar scadenze
# v1.93.0: lunedì e giovedì aggiorna albi Urbi, scadenze, Comuni non censiti e salvaguardia (scheda, mappa, lista xlsx)
# v1.94.0: giri delle fonti nazionali con report ed esito (giro_fonti.py): mercoledì e sabato il settimanale, primo e terzo sabato il quindicinale
esegui giri 5h python3 giro_fonti.py auto
esegui ricette 150m python3 ricette_comuni.py        # v2.17.0: ricette per i Comuni senza scadenza (rete lenta max 2 ore, poi atti già in archivio)
esegui quadro  30m python3 quadro_comuni.py           # v2.16.0: aggregatori, abitanti ISTAT, €/abitante, contratti e convenzioni con le date (scheda, mappa, elenco scadenze)
esegui novita  15m python3 novita_fonti.py            # v2.59.0: cambi di sindaco, responsabili, fornitore e scadenze nella Storia del Comune
esegui schede  40m python3 schede_xlsx.py salva       # v2.30.0: Excel unico delle schede dei Comuni (dati/schede-xlsx/, uno al giorno + ULTIMO)
esegui settimana 60m python3 schede_xlsx.py settimana  # v2.32.0: la domenica un Excel per regione (dati/schede-xlsx/settimanali/), Novità rispetto alla settimana prima
esegui wiki    1h python3 wiki_acquisti_in_rete.py    # v2.41.0: pagine del wiki Consip Acquisti in rete (MePA) nel second brain; una volta a settimana, una richiesta ogni 3 s
esegui brain   1h python3 brain_indice.py            # indice di ricerca del second brain per il bot
esegui stato   20m python3 stato_aggiornamenti.py
# riavvio del 9903 solo se stava girando, per caricare i dati nuovi
# v2.4.0: sul server il 9903 è un servizio systemd: kill + nohup creerebbe un secondo processo in lotta per la porta con Restart=always
if command -v systemctl >/dev/null && systemctl is-active --quiet vins-9903 2>/dev/null; then sudo -n systemctl restart vins-9903 || echo "riavvio vins-9903 non riuscito (sudoers)"
elif lsof -ti :9903 >/dev/null; then kill $(lsof -ti :9903); sleep 2; VINS_COPIA=1 GUIDA_TC_RIAVVIO=1 nohup python3 server.py 9903 > dati/server-9903.log 2>&1 & fi
timeout -k 1m 30m python3 giro_fonti.py notte                   # v1.94.0: report del giro notturno con esito e anomalie
# v2.11.1: «fine» solo se tutti i passi sono ok; con errori il giro si può rilanciare (e riparte all'accensione) e rifà solo i passi non ok
if [ $ERRORI -eq 0 ]; then passo _ fine ""; else passo _ "fine con errori" "rilancio: rifà solo i passi non ok"; fi; echo "=== $(date) fine"
