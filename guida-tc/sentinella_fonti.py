"""VinS Realized · SENTINELLA DELLE FONTI: giri per fonte 24/7 (v2.12.0, 13/12/2026). Nessun modello di linguaggio.
Al posto della catena unica delle 2:30, ogni fonte ha il suo giro, a qualsiasi ora:
  - controllo LEGGERO e frequente: si chiede al sito solo la data/dimensione dei file (nessuno scaricamento);
  - scaricamento ed elaborazione SOLO se la fonte è cambiata, oppure se è passato il tempo massimo (rete di sicurezza);
  - catena A REAZIONE: quando arrivano dati ANAC/SIOPE nuovi si rifanno subito CIG madri, analisi energia e verifica Consip;
  - un LUCCHETTO PER SITO: giri su siti diversi vanno in parallelo, sullo stesso sito uno alla volta (niente blocchi 403).
I passi eseguiti si scrivono in dati/aggiornamento-notte.json (stessa barra del 9903): il giro delle 2:30 li salta quando la sentinella è accesa.
Configurazione: dati/pianificazione-aggiornamenti.json, voce "sentinella" (attiva, e per fonte: controlloOre, minOre, maxOre).
Stato: dati/sentinella-fonti.json · Registro: dati/log-aggiornamenti/sentinella.log

Uso:
  python3 sentinella_fonti.py tick           dal pianificatore ogni 15 minuti: avvia (staccati) i giri dovuti
  python3 sentinella_fonti.py stato          tabella delle fonti: ultimo controllo, ultimo giro, esito, prossimo
  python3 sentinella_fonti.py esegui <fonte> [--forza]    un giro a mano (con --forza anche se la fonte non è cambiata)
  python3 sentinella_fonti.py attiva         esce con 0 se la sentinella è accesa (usato da aggiorna_notte.sh)
"""
import os, sys, json, time, fcntl, datetime, subprocess, glob, urllib.request
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati'); PY = sys.executable
CONF = os.path.join(D, 'pianificazione-aggiornamenti.json'); ST = os.path.join(D, 'sentinella-fonti.json')
NOTTE = os.path.join(D, 'aggiornamento-notte.json'); LOGD = os.path.join(D, 'log-aggiornamenti'); LOG = os.path.join(LOGD, 'sentinella.log')
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36'
C = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Hermes/Realized - VinS/realized-dati'))   # v2.13.0: dati solo sul server
try: os.makedirs(C, exist_ok=True)
except Exception: pass
ANNO = datetime.date.today().year
ANAC = 'https://dati.anticorruzione.it/opendata/download/dataset/'
REGIONI = 'campania basilicata molise calabria puglia lazio abruzzo umbria marche toscana emilia piemonte valledaosta lombardia trentino veneto friuli liguria sicilia sardegna'
PROVINCE = ('PZ,MT CB,IS CS,CZ,RC,KR,VV BA,BT,BR,FG,LE,TA RM,LT,FR,VT,RI,AQ,TE,PE,CH PG,TR,PU,AN,MC,AP,FM MS,LU,PT,FI,LI,PI,AR,SI,GR,PO '
            'PC,PR,RE,MO,BO,FE,RA,FC,RN TO,VC,NO,CN,AT,AL,BI,VB AO VA,CO,SO,MI,BG,BS,PV,CR,MN,LC,LO,MB BZ,TN VR,VI,BL,TV,VE,PD,RO UD,GO,TS,PN '
            'IM,SV,GE,SP TP,PA,ME,AG,CL,EN,CT,RG,SR SS,OT,NU,OR,OG,VS,CA,CI')


def cartella_ipa():
    """cartella fonti-ufficiali più recente con enti.csv (come aggiorna_notte.sh)"""
    t = sorted(glob.glob(os.path.join(QUI, '..', 'fonti-ufficiali', '20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]', 'enti.csv')))
    return os.path.dirname(t[-1]) if t else ''


# Le fonti. comando: funzione che restituisce la riga da lanciare (così C, cartella IPA e anno si leggono al momento del giro).
# firme: indirizzi di cui si legge solo data e dimensione; se cambiano, la fonte va riscaricata. Senza firme: giro ogni maxOre.
# sito: lucchetto (un giro alla volta per sito). poi: fonti da rifare dopo un giro riuscito. passo: nome nella barra del 9903.
FONTI = {
    'fonti': {'nome': 'SIOPE + ANAC (CIG, smartCIG, aggiudicatari)', 'sito': 'anac', 'usaC': True, 'tempo': '4h',
              'controlloOre': 6, 'minOre': 6, 'maxOre': 7 * 24, 'maxOreSenzaControllo': 24, 'poi': ['madri', 'verifica'],
              'firme': lambda: [f'{ANAC}cig/filesystem/cig_csv_logCsv.csv', f'{ANAC}smartcig/filesystem/smartcig_csv_logCsv.csv',
                                f'{ANAC}aggiudicatari/filesystem/aggiudicatari_csv.zip',
                                f'https://www.siope.it/Siope/documenti/siope2/open/last/SIOPE_USCITE.{ANNO}.zip'],
              'comando': lambda: ['bash', 'scarica_fonti.sh', C, cartella_ipa()]},
    'madri': {'nome': 'CIG madri (mesi nuovi)', 'sito': 'cpu', 'usaC': True, 'tempo': '2h', 'maxOre': 7 * 24, 'poi': ['energia'],
              'comando': lambda: ['python3', 'cig_madri.py', C, '2014', str(ANNO)]},
    'energia': {'nome': 'Analisi energia (Italia e province)', 'sito': 'cpu', 'usaC': True, 'tempo': '4h', 'maxOre': 7 * 24,
                'comando': lambda: ['bash', '-c', 'python3 analisi_energia.py "$0" && for P in ' + PROVINCE +
                                    '; do ENERGIA_PROV=$P python3 analisi_energia.py "$0" || exit 1; done', C]},
    'verifica': {'nome': 'Verifica acquisti Consip per regione', 'sito': 'consip', 'usaC': True, 'tempo': '3h', 'maxOre': 7 * 24,
                 'comando': lambda: ['bash', '-c', 'for R in ' + REGIONI + '; do for t in 1 2 3; do REGIONE=$R timeout -k 1m 20m '
                                     'python3 verifica_acquisto.py "$0" | grep -q Comuni && break; sleep 30; done; done', C]},
    'storico': {'nome': 'Archivio spesa elettrica dei Comuni dal 2020', 'sito': 'anac', 'usaC': True, 'tempo': '3h', 'maxOre': 24,
                'comando': lambda: ['python3', 'storico_energia.py', 'aggiorna']},   # v2.70.0: stesso lucchetto di «fonti», che scrive gli zip SIOPE letti qui
    'pun': {'nome': 'PUN dai report GME', 'sito': 'gme', 'tempo': '30m', 'minOre': 6, 'maxOre': 12,
            'comando': lambda: ['python3', 'aggiorna_pun.py']},
    'tempestivita': {'nome': 'Indicatore di tempestività dei pagamenti (PCC-MEF)', 'sito': 'rgs', 'tempo': '30m', 'minOre': 24, 'maxOre': 24,
                     'comando': lambda: ['python3', 'tempestivita.py', 'aggiorna']},   # v2.28.0: scarica solo i periodi nuovi
    'itp_siti': {'nome': 'Indicatore di tempestività dai siti dei Comuni', 'sito': 'comuni', 'tempo': '3h', 'minOre': 3, 'maxOre': 3,
                 'comando': lambda: ['python3', 'tempestivita.py', 'siti', '--max', '200']},   # v2.29.1: 200 Comuni a giro, Campania prima
    'gare': {'nome': 'Gare energia (TED) e siti dei Comuni della Campania', 'sito': 'gare', 'tempo': '3h', 'minOre': 12, 'maxOre': 24,
             'comando': lambda: ['bash', '-c', 'python3 gare_energia.py 14 && python3 gare_siti_comuni.py Campania && python3 radar_gare.py 240']},   # v2.20.0: radar 9905 ricalcolato
}
ora = lambda: datetime.datetime.now().isoformat(timespec='seconds')


def j(p, d=None):
    try:
        with open(p) as f: return json.load(f)
    except ValueError: return __import__('archivio_sicuro').rovinato(p, d)
    except Exception: return d


def scrivi(p, x):
    t = p + '.tmp%d' % os.getpid(); json.dump(x, open(t, 'w'), ensure_ascii=False, indent=1); os.replace(t, p)


def log(t):
    os.makedirs(LOGD, exist_ok=True)
    with open(LOG, 'a') as f: f.write(f'{datetime.datetime.now():%Y-%m-%d %H:%M:%S} {t}\n')


def conf():
    c = (j(CONF, {}) or {}).get('sentinella') or {}
    return {'attiva': c.get('attiva', True), 'fonti': c.get('fonti', {})}


def par(k, chiave):
    """parametro di una fonte: prima la configurazione della dashboard, poi il valore di base"""
    return (conf()['fonti'].get(k) or {}).get(chiave, FONTI[k].get(chiave))


def ore_da(t):
    try: return (datetime.datetime.now() - datetime.datetime.fromisoformat(t)).total_seconds() / 3600
    except Exception: return 1e9


class Stato:
    """dati/sentinella-fonti.json, letto e scritto sotto lucchetto (tick e giri girano insieme)"""
    def __enter__(self):
        os.makedirs(D, exist_ok=True); self.f = open(ST + '.lock', 'w'); fcntl.flock(self.f, fcntl.LOCK_EX)
        self.d = j(ST, {}) or {}; return self.d
    def __exit__(self, *a):
        scrivi(ST, self.d); fcntl.flock(self.f, fcntl.LOCK_UN); self.f.close()


def segna_barra(k, stato, nota):
    """stesso registro della barra del 9903 (aggiornamento-notte.json): così il giro delle 2:30 sa che il passo è già fatto"""
    with open(NOTTE + '.lock', 'w') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        d = j(NOTTE, {}) or {}
        d.setdefault('passi', {})[k] = {'stato': stato, 'quando': datetime.datetime.now().isoformat(timespec='minutes'), 'nota': nota,
                                        'continuo': True, 'maxOre': par(k, 'maxOre')}
        scrivi(NOTTE, d)


def firma(urls):
    """data e dimensione dei file (solo intestazioni: GET del primo byte, che ANAC accetta anche quando rifiuta HEAD)"""
    out = []
    for u in urls:
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA, 'Range': 'bytes=0-0'}), timeout=60)
            h = r.headers; out.append('|'.join([u.rsplit('/', 1)[-1], h.get('Last-Modified', ''), h.get('ETag', ''),
                                                (h.get('Content-Range', '') or '').split('/')[-1] or h.get('Content-Length', '')]))
            r.close()
        except Exception as e:
            out.append(u.rsplit('/', 1)[-1] + '|errore ' + str(getattr(e, 'code', '') or type(e).__name__))
    return out


def ultimo_giro(k, s):
    """ultimo giro riuscito: della sentinella o, la prima volta, del giro delle 2:30 (così all'avvio non si rifà tutto insieme)"""
    if s.get('ultimoGiro'): return s['ultimoGiro']
    n = ((j(NOTTE, {}) or {}).get('passi') or {}).get(k) or {}
    return n.get('quando', '') if n.get('stato') == 'ok' else ''


def dovuta(k, s):
    """(sì/no, motivo) se la fonte va controllata o rifatta"""
    if s.get('esito', 'ok') != 'ok' and ore_da(s.get('ultimoTentativo', '')) < 2: return False, ''   # dopo un errore si riprova tra 2 ore
    if s.get('daRifare'): return True, 'dati nuovi a monte: ' + s['daRifare']
    giro = ore_da(ultimo_giro(k, s))
    if s.get('controlloFallito') and par(k, 'maxOreSenzaControllo') and giro >= par(k, 'maxOreSenzaControllo'):   # v2.12.1
        return True, f'controllo delle novità non riuscito: giro di sicurezza ogni {par(k, "maxOreSenzaControllo")} ore'
    if giro >= par(k, 'maxOre'): return True, f'ultimo giro {"mai" if giro > 1e8 else "%.0f ore fa" % giro} (massimo {par(k, "maxOre")} ore)'
    if FONTI[k].get('firme') and ore_da(s.get('ultimoControllo', '')) >= par(k, 'controlloOre') and giro >= (par(k, 'minOre') or 0):
        return True, 'controllo delle novità'
    return False, ''


def attivo(s):
    p = s.get('pid')
    if not p: return False
    try: os.kill(p, 0); return True
    except Exception: return False


def avvisa(titolo, testo):
    subprocess.run([PY, os.path.join(QUI, 'avviso_giri.py'), 'segna', titolo, testo], capture_output=True)


def esegui(k, forza=False):
    f = FONTI[k]
    lk = open(os.path.join(D, f'.sentinella-sito-{f["sito"]}.lock'), 'w')
    try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: log(f'{k}: sito {f["sito"]} occupato da un altro giro, riprovo al prossimo controllo'); return
    with Stato() as S: s = S.setdefault(k, {}); s['pid'] = os.getpid()
    try:
        cambiata = forza or bool(s.get('daRifare'))
        if f.get('firme') and not cambiata:
            nuova = firma(f['firme']())
            with Stato() as S: S[k]['ultimoControllo'] = ora()
            vecchia = s.get('firma')
            fallito = all('|errore' in x for x in nuova)
            with Stato() as S: S[k]['controlloFallito'] = fallito
            # v2.12.1: se il controllo leggero non riesce, la fonte si riscarica comunque ogni maxOreSenzaControllo (24 ore), come faceva la notte
            if fallito and par(k, 'maxOreSenzaControllo') and ore_da(ultimo_giro(k, s)) >= par(k, 'maxOreSenzaControllo'):
                cambiata = True; log(f'{k}: controllo non riuscito, giro di sicurezza ({par(k, "maxOreSenzaControllo")} ore dall\'ultimo)')
            elif fallito: log(f'{k}: siti non raggiungibili per il controllo ({"; ".join(nuova)[:200]})')
            elif vecchia is None and ore_da(ultimo_giro(k, s)) < par(k, 'maxOre'): log(f'{k}: primo controllo, firma di partenza salvata')
            elif nuova != vecchia: cambiata = True; log(f'{k}: fonte cambiata · {"; ".join(nuova)[:300]}')
            with Stato() as S:
                if not all('|errore' in x for x in nuova): S[k]['firma'] = nuova
        if not cambiata and ore_da(ultimo_giro(k, s)) < par(k, 'maxOre'):
            log(f'{k}: nessuna novità'); return
        if f.get('usaC') and not (os.path.isdir(C) and os.access(C, os.W_OK)):
            segna_barra(k, 'errore', f'saltato: cartella dati non raggiungibile ({C})'); avvisa('sentinella cartella dati', f'Giri sospesi: {C} non c\'è o non si può scrivere.'); return
        cmd = f['comando'](); log(f'{k}: AVVIO {f["nome"]}'); segna_barra(k, 'in corso', 'giro continuo')
        t0 = time.time()
        with open(os.path.join(LOGD, f'sentinella-{k}.log'), 'a') as out:
            out.write(f'=== {ora()} avvio {k}\n'); out.flush()
            rc = subprocess.run(['timeout', '-k', '2m', par(k, 'tempo')] + cmd, cwd=QUI, stdout=out, stderr=subprocess.STDOUT).returncode
        mn = round((time.time() - t0) / 60)
        with Stato() as S:
            s = S[k]; s.update(ultimoTentativo=ora(), durataMin=mn, esito='ok' if rc == 0 else f'errore {rc}')
            if rc == 0:
                s['ultimoGiro'] = s['ultimoTentativo']; s.pop('daRifare', None)
                for p in f.get('poi', []): S.setdefault(p, {})['daRifare'] = f'{k} {ora()[:16]}'
        if rc == 0: segna_barra(k, 'ok', f'{mn} min (giro continuo)'); log(f'{k}: ok in {mn} min' + (f' · poi: {", ".join(f["poi"])}' if f.get('poi') else ''))
        else:
            nota = f'fermato: tempo massimo di {par(k, "tempo")} superato' if rc in (124, 137) else f'non riuscito (codice {rc}) dopo {mn} min'
            segna_barra(k, 'errore', nota + f': vedi dati/log-aggiornamenti/sentinella-{k}.log'); log(f'{k}: {nota}')
            subprocess.run([PY, 'registro_errori.py', 'segna', 'sentinella', k, f'Giro {k} {nota}', f'python3 sentinella_fonti.py esegui {k} --forza'], cwd=QUI, capture_output=True)
            avvisa(f'sentinella {k}', f'Giro «{f["nome"]}»: {nota}. Registro: dati/log-aggiornamenti/sentinella-{k}.log')
    finally:
        with Stato() as S: S.setdefault(k, {}).pop('pid', None)
        lk.close()


def tick():
    if not conf()['attiva'] or os.path.exists(os.path.join(D, '.aggiornamenti-pausa')): return
    with Stato() as S: stati = {k: dict(S.get(k) or {}) for k in FONTI}
    for k in FONTI:
        if (conf()['fonti'].get(k) or {}).get('attiva') is False or attivo(stati[k]): continue
        si, motivo = dovuta(k, stati[k])
        if si:
            log(f'{k}: tocca ({motivo})')
            subprocess.Popen([PY, os.path.abspath(__file__), 'esegui', k], cwd=QUI, start_new_session=True,
                             stdout=open(LOG, 'a'), stderr=subprocess.STDOUT)


def stato():
    S = j(ST, {}) or {}
    print(f'sentinella {"ACCESA" if conf()["attiva"] else "SPENTA"} · {ora()}')
    for k, f in FONTI.items():
        s = S.get(k) or {}; si, m = dovuta(k, s)
        print(f'- {k:9} {"in corso" if attivo(s) else (s.get("esito") or "-"):10} ultimo giro {ultimo_giro(k, s)[:16] or "mai":16} '
              f'({s.get("durataMin", "-")} min) · controllo {s.get("ultimoControllo", "-")[:16]:16} · sito {f["sito"]:6} · '
              + (f'TOCCA: {m}' if si else f'prossimo entro {par(k, "maxOre")} ore dall\'ultimo giro'))


if __name__ == '__main__':
    a = sys.argv[1:] or ['?']
    if a[0] == 'tick': tick()
    elif a[0] == 'stato': stato()
    elif a[0] == 'attiva': sys.exit(0 if conf()['attiva'] else 1)
    elif a[0] == 'esegui' and len(a) > 1 and a[1] in FONTI: esegui(a[1], '--forza' in a)
    else: print(__doc__)
