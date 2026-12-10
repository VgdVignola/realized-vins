#!/bin/bash
# VinS Realized · AGGIORNAMENTO NOTTURNO (solo script, nessun modello di linguaggio). Avviato da launchd ogni notte alle 2:30 e all'accensione del Mac:
# esegue i passi non ancora fatti oggi, uno alla volta, e scrive l'avanzamento in dati/aggiornamento-notte.json (barra in alto a destra del 9903).
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
QUI="$(cd "$(dirname "$0")" && pwd)"; cd "$QUI"; OGGI=$(date +%F)
C="$HOME/Library/Mobile Documents/com~apple~CloudDocs/Realized"; LOG="$QUI/dati/aggiornamento-notte.log"; ST="$QUI/dati/aggiornamento-notte.json"
LOCK="$QUI/dati/.aggiornamento-notte.lock"
[ -e "$QUI/dati/.aggiornamenti-pausa" ] && exit 0   # aggiornamenti in pausa dalla barra
python3 -c "import json,sys;sys.exit(0 if json.load(open('dati/pianificazione-aggiornamenti.json')).get('giri',{}).get('notte',True) else 1)" 2>/dev/null || [ ! -e dati/pianificazione-aggiornamenti.json ] || exit 0   # v2.0.0: notturno spento dalla dashboard
if [ -e "$LOCK" ] && kill -0 "$(cat "$LOCK")" 2>/dev/null; then exit 0; fi; echo $$ > "$LOCK"; trap 'rm -f "$LOCK"' EXIT
exec >> "$LOG" 2>&1; echo "=== $(date) avvio"
passo(){ python3 - "$1" "$2" "$3" <<'P'
import json,sys,datetime,os; p=os.path.join('dati','aggiornamento-notte.json')
try: d=json.load(open(p))
except Exception: d={}
d.setdefault('passi',{})[sys.argv[1]]={'stato':sys.argv[2],'quando':datetime.datetime.now().isoformat(timespec='minutes'),'nota':sys.argv[3]}
d['ultimoAvvio']=d.get('ultimoAvvio') if sys.argv[2]!='avvio' else datetime.datetime.now().isoformat(timespec='minutes')
json.dump(d,open(p,'w'),ensure_ascii=False,indent=1)
P
}
fatto_oggi(){ python3 -c "import json,sys;d=json.load(open('$ST'));p=d.get('passi',{}).get('$1',{});sys.exit(0 if p.get('stato')=='ok' and p.get('quando','')[:10]=='$OGGI' else 1)" 2>/dev/null; }
libero_gb(){ df -Pk "$QUI" | awk 'NR==2{print int($4/1048576)}'; }   # v2.3.0: vale su Mac e Linux
pulisci_temp(){ find "$HOME/Library/Application Support/Google/Chrome-headless" -maxdepth 1 -name 'scoped_dir*' -mmin +120 -exec rm -rf {} + 2>/dev/null; find "${TMPDIR:-/tmp}" -maxdepth 1 -mtime +1 \( -name '*.tmp' -o -name 'tmp*' \) -exec rm -rf {} + 2>/dev/null; }
esegui(){ k="$1"; shift; fatto_oggi "$k" && return 0; pulisci_temp; if [ "$(libero_gb)" -lt 8 ]; then passo "$k" errore "saltato: spazio libero sotto 8 GB"; return 0; fi; passo "$k" "in corso" ""; if "$@"; then passo "$k" ok ""; else passo "$k" errore "vedi dati/aggiornamento-notte.log"; python3 registro_errori.py segna notte "$k" "Passo $k non riuscito: vedi dati/aggiornamento-notte.log" "$*"; fi; }
while pgrep -f "_lavoro-anac-locale/sposta.sh" >/dev/null; do sleep 60; done   # aspetta lo spostamento dei file ANAC sul Mac
passo _ avvio ""
F=$(ls -d "$QUI"/../fonti-ufficiali/20[0-9][0-9]-[0-9][0-9]-[0-9][0-9] 2>/dev/null | tail -1)   # v1.94.0: cartella fonti più recente (Indice PA aggiornato dal giro quindicinale)
esegui fonti   bash scarica_fonti.sh "$C" "$F"                                   # SIOPE + ANAC (ultimi 3 mesi) + divisione Nord/isole
esegui madri   python3 cig_madri.py "$C" 2014 "$(date +%Y)"                         # solo i mesi nuovi
esegui energia bash -c 'python3 analisi_energia.py "$0" && for P in PZ,MT CB,IS CS,CZ,RC,KR,VV BA,BT,BR,FG,LE,TA RM,LT,FR,VT,RI,AQ,TE,PE,CH PG,TR,PU,AN,MC,AP,FM MS,LU,PT,FI,LI,PI,AR,SI,GR,PO PC,PR,RE,MO,BO,FE,RA,FC,RN TO,VC,NO,CN,AT,AL,BI,VB AO VA,CO,SO,MI,BG,BS,PV,CR,MN,LC,LO,MB BZ,TN VR,VI,BL,TV,VE,PD,RO UD,GO,TS,PN IM,SV,GE,SP TP,PA,ME,AG,CL,EN,CT,RG,SR SS,OT,NU,OR,OG,VS,CA,CI; do ENERGIA_PROV=$P python3 analisi_energia.py "$0" || exit 1; done' "$C"
esegui verifica bash -c 'for R in campania basilicata molise calabria puglia lazio abruzzo umbria marche toscana emilia piemonte valledaosta lombardia trentino veneto friuli liguria sicilia sardegna; do for t in 1 2 3; do REGIONE=$R python3 verifica_acquisto.py "$0" | grep -q Comuni && break; sleep 30; done; done' "$C"
esegui pun     python3 aggiorna_pun.py
esegui gare    bash -c 'python3 gare_energia.py 14 && python3 gare_siti_comuni.py Campania'   # agente gare energia: TED + siti dei Comuni della Campania
python3 rotazione.py                                                      # a rotazione, Campania per prima (si riprende al giro dopo)
# v1.84.0: ogni lunedì fotografia degli albi Urbi (pubblicazioni in corso) e ricalcolo del radar scadenze
# v1.93.0: lunedì e giovedì aggiorna albi Urbi, scadenze, Comuni non censiti e salvaguardia (scheda, mappa, lista xlsx)
# v1.94.0: giri delle fonti nazionali con report ed esito (giro_fonti.py): mercoledì e sabato il settimanale, primo e terzo sabato il quindicinale
esegui giri python3 giro_fonti.py auto
esegui brain   python3 brain_indice.py            # indice di ricerca del second brain per il bot
esegui stato   python3 stato_aggiornamenti.py
# riavvio del 9903 solo se stava girando, per caricare i dati nuovi
# v2.4.0: sul server il 9903 è un servizio systemd: kill + nohup creerebbe un secondo processo in lotta per la porta con Restart=always
if command -v systemctl >/dev/null && systemctl is-active --quiet vins-9903 2>/dev/null; then sudo -n systemctl restart vins-9903 || echo "riavvio vins-9903 non riuscito (sudoers)"
elif lsof -ti :9903 >/dev/null; then kill $(lsof -ti :9903); sleep 2; VINS_COPIA=1 GUIDA_TC_RIAVVIO=1 nohup python3 server.py 9903 > dati/server-9903.log 2>&1 & fi
python3 giro_fonti.py notte                       # v1.94.0: report del giro notturno con esito e anomalie
passo _ fine ""; echo "=== $(date) fine"
