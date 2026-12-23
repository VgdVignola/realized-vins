"""VinS Realized · GIRI DI AGGIORNAMENTO delle fonti nazionali, con REPORT ed ESITO di ogni giro (v1.94.0, 07/12/2026).
Solo Python, nessun modello di linguaggio. I dati si AGGIUNGONO, non si sostituiscono.

Calendario (deciso da Vincenzo il 07/12/2026), lanciato da aggiorna_notte.sh alle 2:30:
  notte         ogni notte: SIOPE, ANAC, PUN, gare TED, analisi energia (passi di aggiorna_notte.sh) → qui solo il report
  settimanale   mercoledì e sabato: albi Urbi (Italia), albi delle altre piattaforme (a turno per provincia, Campania per prima),
                gare sui siti dei Comuni (a turno per regione), determine nuove (durata dei contratti), scadenze,
                Comuni non censiti, salvaguardia (scheda, mappa, lista xlsx)
  quindicinale  primo e terzo sabato del mese: Indice PA (siti e PEC dei Comuni, variazioni), tabelle L. 190 (a turno per regione),
                sorveglianza delle fonti ufficiali (Acquirente Unico salvaguardia, Consip energia e gas)

Ogni giro scrive:
  dati/giri/AAAA-MM-GG_<giro>.json      passi, durata, esito, metriche prima/dopo, coda dell'output, anomalie
  studi/report-giri/AAAA-MM-GG_<giro>.md report leggibile
  dati/giri/anomalie.jsonl              registro delle anomalie (una riga ciascuna) per migliorare i passi
  registro_errori.py                    per i passi falliti (con il comando per riprovare)
Pagina: http://127.0.0.1:9905/giri

Uso: python3 giro_fonti.py settimanale|quindicinale|notte|auto  [--prova]   (--prova: budget di 2 minuti per passo)"""
import os, sys, json, time, glob, shutil, hashlib, datetime, subprocess, collections, csv, io

QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati')
GIRI = os.path.join(D, 'giri'); REP = os.path.join(os.path.dirname(QUI), 'studi', 'report-giri')
ANOM = os.path.join(GIRI, 'anomalie.jsonl'); CURS = os.path.join(GIRI, 'cursori.json'); SORV = os.path.join(GIRI, 'fonti-sorvegliate.json')
FONTI_UFF = os.path.join(os.path.dirname(QUI), 'fonti-ufficiali')
os.makedirs(GIRI, exist_ok=True); os.makedirs(REP, exist_ok=True)
PROVA = '--prova' in sys.argv
OGGI = datetime.date.today()
PY = sys.executable

REGIONI = ['Campania', 'Basilicata', 'Molise', 'Calabria', 'Puglia', 'Lazio', 'Abruzzo', 'Sicilia', 'Sardegna', 'Umbria', 'Marche',
           'Toscana', 'Emilia-Romagna', 'Liguria', 'Piemonte', "Valle d'Aosta", 'Lombardia', 'Trentino-Alto Adige', 'Veneto', 'Friuli-Venezia Giulia']
CAMPANIA = ['NA', 'SA', 'CE', 'AV', 'BN']

SORVEGLIATE = [   # fonti ufficiali che cambiano di rado: se cambiano, si verifica a mano prima di toccare i dati [VERIFICATO]
    ('Acquirente Unico · servizio di salvaguardia', 'https://www.acquirenteunico.it/attivita/servizio-di-salvaguardia'),
    ('Acquirente Unico · esito salvaguardia 2025-2026', 'https://www.acquirenteunico.it/sites/default/files/documenti/Servizio%20di%20Salvaguardia%202025%20-%202026%20-%20Esito%20della%20procedura%20%2825%20Novembre%202024%29.pdf'),
    ('Acquirente Unico · esito salvaguardia 2027-2028', 'https://www.acquirenteunico.it/sites/default/files/documenti/Servizio%20di%20Salvaguardia%202027%20-%202028%20-%20Esito%20della%20procedura%20%2825%20Novembre%202026%29.pdf'),
    ('Consip · mercato energia', 'https://www.consip.it/comunicazione/approfondimenti/mercati/energia'),
    ('Consip · convenzione gas naturale', 'https://www.consip.it/notizie-e-comunicati/gas-naturale-per-le-pa-attiva-la-nuova-convenzione-consip-da-11-miliardi-di-euro'),
]
IPA_URL = 'https://indicepa.gov.it/ipa-dati/datastore/dump/d09adf99-dc10-4349-8c53-27b1e5aa97b6?bom=True'
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'}


def j(p, d=None):
    try: return json.load(open(p))
    except ValueError: return __import__('archivio_sicuro').rovinato(p, d)
    except Exception: return d


def ora(): return datetime.datetime.now().isoformat(timespec='seconds')


# ---------------- metriche: si misurano prima e dopo ogni passo ----------------
def metriche():
    m = {}
    fs = glob.glob(os.path.join(D, 'atti-albo', '*.json'))
    m['albo: Comuni in archivio'] = len(fs)
    m['albo: MB archivio'] = round(sum(os.path.getsize(f) for f in fs) / 1e6, 1)
    g = j(os.path.join(D, 'gare-energia.json'), {}); m['gare energia'] = len(g.get('gare', []))
    c = j(os.path.join(D, 'scadenze-determine.json'), {}); m['determine lette'] = len(c)
    m['determine con durata'] = sum(1 for v in c.values() if v.get('esito') == 'durata trovata')
    r = j(os.path.join(D, 'radar-scadenze.json'), {}); m['contratti nel radar'] = len(r.get('voci', []))
    n = j(os.path.join(D, 'comuni-non-censiti.json'), {}); m['Comuni non censiti'] = len(n.get('comuni', {}))
    s = j(os.path.join(D, 'salvaguardia-comuni.json'), {})
    for k, v in collections.Counter(x.get('gruppo') for x in s.get('comuni', {}).values()).items(): m['salvaguardia ' + str(k)] = v
    u = j(os.path.join(D, 'albo-urbi-settimana.json'), [])
    if u and isinstance(u[-1], dict): m['Urbi: giri registrati'] = len(u)
    l = j(os.path.join(D, 'l190-tabelle.json'), {}); m['L.190: Comuni letti'] = len(l); m['L.190: CIG'] = sum(len(x.get('cig', {})) for x in l.values())
    v = j(os.path.join(GIRI, 'ipa-variazioni.json'), []); m['IPA: variazioni registrate'] = len(v)
    m['albo: Comuni letti (registro letture)'] = len(j(os.path.join(D, 'albo-letture.json'), {}))
    an = j(os.path.join(D, 'anagrafe-comuni.json'), {}).get('riepilogo', {})
    if an:
        m['anagrafe: punteggio medio'] = an.get('punteggioMedio'); m['anagrafe: albo completo'] = an.get('aree', {}).get('albo', {}).get('ok', 0)
        for k in ('completo', 'buono', 'parziale', 'scarso'): m['anagrafe: Comuni ' + k] = an.get('livelli', {}).get(k, 0)
    return m


# ---------------- esecuzione di un passo con budget di tempo ----------------
def lancia(cmd, budget_s, env=None):
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=QUI, capture_output=True, text=True, timeout=budget_s, env={**os.environ, **(env or {})})
        out = (p.stdout or '') + (p.stderr or ''); rc = p.returncode; scad = False
    except subprocess.TimeoutExpired as e:
        out = ((e.stdout or b'').decode(errors='ignore') if isinstance(e.stdout, bytes) else (e.stdout or '')) + \
              ((e.stderr or b'').decode(errors='ignore') if isinstance(e.stderr, bytes) else (e.stderr or '')); rc = None; scad = True
    return {'cmd': ' '.join(cmd), 'rc': rc, 'tempoScaduto': scad, 'secondi': round(time.time() - t0), 'coda': out.strip().splitlines()[-15:]}


def cursore(nome, lista, quanti):
    """prende `quanti` elementi a turno da `lista`, riprendendo dal giro precedente; il cursore avanza solo con avanza(n) (elementi fatti davvero)"""
    C = j(CURS, {}); i = C.get(nome, 0) % len(lista)
    presi = [lista[(i + k) % len(lista)] for k in range(min(quanti, len(lista)))]
    def avanza(n):
        if PROVA or not n: return
        C2 = j(CURS, {}); C2[nome] = (i + n) % len(lista); json.dump(C2, open(CURS, 'w'), ensure_ascii=False, indent=1)
    return presi, avanza


def B(s): return 120 if PROVA else s


# ---------------- passi del giro settimanale ----------------
def p_urbi():
    return [lancia([PY, 'albo_urbi_settimana.py', '--italia'], B(3 * 3600))]


def p_albi_altre():
    """albi delle altre piattaforme (Halley, JCityGov, OpenWeb, Veneres, …).
    Ogni giro: prima i Comuni MAI letti (province a turno, tutta Italia); il sabato anche la rilettura completa della Campania.
    Ogni lettura si registra in dati/albo-letture.json (v1.95.0)."""
    P = j(os.path.join(D, 'albo-piattaforme.json'), [])
    tutte = sorted({p['provincia'] for p in P if p.get('provincia')})
    fine = time.time() + B(5 * 3600); out = []
    if OGGI.isoweekday() == 6 or PROVA:
        for pr in CAMPANIA:
            resto = fine - time.time() - 3 * 3600          # la rilettura della Campania lascia almeno 3 ore ai mai letti
            if resto < 120 and not PROVA: out.append({'cmd': 'Campania ' + pr, 'rc': None, 'saltato': True, 'secondi': 0, 'coda': ['saltata: tempo finito']}); continue
            out.append(lancia([PY, 'estrai_atti_energia.py', pr, '--rifai'], max(60, resto) if not PROVA else B(60)))
    prov, avanza = cursore('albi-province', tutte, len(tutte)); fatte = 0
    for pr in prov:
        resto = fine - time.time()
        if resto < 120: out.append({'cmd': f'mai letti: {len(prov) - fatte} province rimaste', 'rc': None, 'saltato': True, 'secondi': 0, 'coda': ['riprende al prossimo giro dalla provincia ' + pr]}); break
        r = lancia([PY, 'estrai_atti_energia.py', pr, '--mai-letti'], resto); r['cmd'] = 'mai letti ' + pr; out.append(r)
        if not r.get('tempoScaduto'): fatte += 1
    avanza(fatte)
    return out


def p_gare_siti():
    fine = time.time() + B(2 * 3600); out = []
    regs, avanza = cursore('gare-regioni', REGIONI[1:], 3); fatte = 0
    for reg in ['Campania'] + regs:
        resto = fine - time.time()
        if resto < 120: out.append({'cmd': 'gare ' + reg, 'rc': None, 'saltato': True, 'secondi': 0, 'coda': ['saltata: tempo finito']}); continue
        r = lancia([PY, 'gare_siti_comuni.py', reg], resto); out.append(r)
        if reg != 'Campania' and not r.get('tempoScaduto'): fatte += 1
    avanza(fatte)
    return out


def p_scadenze():
    out = [lancia([PY, 'radar_scadenze.py'], B(1800))]
    fine = time.time() + B(2 * 3600)
    for reg in REGIONI:                                  # solo CIG nuovi: la cache non si rilegge
        resto = fine - time.time()
        if resto < 60: out.append({'cmd': 'determine ' + reg, 'rc': None, 'saltato': True, 'secondi': 0, 'coda': ['saltata: tempo finito']}); continue
        out.append(lancia([PY, 'determine_scadenze.py', reg], resto))
    out.append(lancia([PY, 'radar_scadenze.py'], B(1800)))
    return out


def p_salvaguardia():
    return [lancia([PY, 'comuni_non_censiti.py'], B(1800)), lancia([PY, 'lista_salvaguardia_xlsx.py'], B(900))]


def p_atti_cig():
    # v1.97.1: link agli atti per CIG delle righe arancio non ancora cercate (report con i tempi in studi/report-giri)
    return [lancia([PY, 'cerca_atti_cig.py'], B(3600))]


def p_anagrafe():
    return [lancia([PY, 'anagrafe_comuni.py'], B(1200))]


# ---------------- passi del giro quindicinale ----------------
def p_ipa():
    """scarica l'Indice PA (enti) in fonti-ufficiali/<oggi>/ e registra le variazioni di sito e PEC dei Comuni. Non tocca la rubrica."""
    import requests
    t0 = time.time(); coda = []
    try:
        r = requests.get(IPA_URL, headers=UA, timeout=180); r.raise_for_status()
        if b'Codice_IPA' not in r.content[:400]: raise ValueError('il file IPA non ha più la colonna Codice_IPA: formato cambiato')
    except Exception as e:
        return [{'cmd': 'scarica Indice PA', 'rc': 1, 'secondi': round(time.time() - t0), 'coda': [str(e)[:300]]}]
    prec = sorted(d for d in glob.glob(os.path.join(FONTI_UFF, '20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]')) if os.path.exists(os.path.join(d, 'enti.csv')))
    nuova = os.path.join(FONTI_UFF, OGGI.isoformat()); os.makedirs(nuova, exist_ok=True)
    open(os.path.join(nuova, 'enti.csv'), 'wb').write(r.content)
    if prec and prec[-1] != nuova:                    # gli altri file della cartella fonti si copiano dalla precedente
        for f in os.listdir(prec[-1]):
            s = os.path.join(prec[-1], f); t = os.path.join(nuova, f)
            if f != 'enti.csv' and not os.path.exists(t): (shutil.copytree if os.path.isdir(s) else shutil.copy2)(s, t)

    def comuni(p):
        out = {}
        for x in csv.DictReader(io.StringIO(open(p, encoding='utf-8-sig', errors='ignore').read())):
            if x.get('Codice_Categoria') == 'L6': out[x['Codice_IPA']] = {'nome': x.get('Denominazione_ente'), 'sito': x.get('Sito_istituzionale', ''), 'pec': x.get('Mail1', '')}
        return out
    var = []
    if prec and prec[-1] != nuova:
        a, b = comuni(os.path.join(prec[-1], 'enti.csv')), comuni(os.path.join(nuova, 'enti.csv'))
        for k in b:
            if k not in a: var.append({'ipa': k, 'nome': b[k]['nome'], 'campo': 'nuovo ente', 'prima': '', 'dopo': ''})
            else:
                for c in ('sito', 'pec'):
                    if a[k][c] != b[k][c]: var.append({'ipa': k, 'nome': b[k]['nome'], 'campo': c, 'prima': a[k][c], 'dopo': b[k][c]})
        for k in a:
            if k not in b: var.append({'ipa': k, 'nome': a[k]['nome'], 'campo': 'ente non più presente', 'prima': '', 'dopo': ''})
        coda.append(f'{len(b)} Comuni nell\'Indice PA; confronto con {os.path.basename(prec[-1])}: {len(var)} variazioni')
    tutte = j(os.path.join(GIRI, 'ipa-variazioni.json'), [])
    tutte += [dict(v, quando=OGGI.isoformat()) for v in var]
    json.dump(tutte, open(os.path.join(GIRI, 'ipa-variazioni.json'), 'w'), ensure_ascii=False, indent=1)
    coda.append('file salvato in ' + nuova)
    return [{'cmd': 'scarica Indice PA e confronta', 'rc': 0, 'secondi': round(time.time() - t0), 'coda': coda, 'variazioni': len(var)}]


def p_l190():
    fine = time.time() + B(2 * 3600); out = []
    regs, avanza = cursore('l190-regioni', REGIONI, 2); fatte = 0
    for reg in regs:
        resto = fine - time.time()
        if resto < 120: out.append({'cmd': 'L.190 ' + reg, 'rc': None, 'saltato': True, 'secondi': 0, 'coda': ['saltata: tempo finito']}); continue
        r = lancia([PY, 'l190_tabelle.py', reg, '--solo-energia'], resto); out.append(r); fatte += 0 if r.get('tempoScaduto') else 1
    avanza(fatte)
    return out


def p_sorveglianza():
    """scarica le pagine ufficiali e confronta l'impronta con il giro precedente: se cambia, è un'anomalia «da verificare a mano»"""
    import requests
    S = j(SORV, {}); out = []
    for nome, u in SORVEGLIATE:
        t0 = time.time()
        try:
            r = requests.get(u, headers=UA, timeout=90); rc = 0 if r.status_code == 200 else 1
            corpo = r.content
            if b'<html' in corpo[:2000].lower():           # nelle pagine si confronta solo il testo, non gli script
                import re; corpo = re.sub(rb'(?is)<(script|style).*?</\1>|<[^>]+>|\s+', b' ', corpo)
            h = hashlib.sha256(corpo).hexdigest()[:16]
        except Exception as e:
            rc, h = 1, None; r = None
        prima = S.get(u, {}).get('impronta')
        stato = 'non raggiungibile' if rc else ('prima lettura' if not prima else ('CAMBIATA: verificare' if h != prima else 'invariata'))
        if not rc: S[u] = {'nome': nome, 'impronta': h, 'quando': ora(), **({'cambiata': ora()} if prima and h != prima else {k: v for k, v in S.get(u, {}).items() if k == 'cambiata'})}
        out.append({'cmd': nome, 'rc': rc, 'secondi': round(time.time() - t0), 'coda': [stato, u], 'sorveglianza': stato})
    json.dump(S, open(SORV, 'w'), ensure_ascii=False, indent=1)
    return out


GIRO = {
    'settimanale': [('urbi', 'Albi Urbi · pubblicazioni in corso (Italia)', p_urbi),
                    ('albi', 'Albi delle altre piattaforme (Campania + province a turno)', p_albi_altre),
                    ('gare', 'Gare sui siti dei Comuni (Campania + regioni a turno)', p_gare_siti),
                    ('scadenze', 'Determine nuove e radar scadenze (Italia)', p_scadenze),
                    ('atti_cig', 'Atti per CIG delle scadenze entro 6 mesi (albo, trasparenza, sito)', p_atti_cig),
                    ('salvaguardia', 'Comuni non censiti e salvaguardia (scheda, mappa, lista)', p_salvaguardia),
                    ('anagrafe', 'Anagrafe unica dei Comuni (completezza dei dati, coda a mano)', p_anagrafe)],
    'quindicinale': [('ipa', 'Indice PA: siti e PEC dei Comuni', p_ipa),
                     ('l190', 'Tabelle L. 190 (regioni a turno)', p_l190),
                     ('sorveglianza', 'Fonti ufficiali sorvegliate (Acquirente Unico, Consip)', p_sorveglianza),
                     ('anagrafe', 'Anagrafe unica dei Comuni (completezza dei dati, coda a mano)', p_anagrafe)],
}


# ---------------- anomalie ----------------
def anomalie_passo(k, sub, prima, dopo, storico):
    a = []
    for s in sub:
        if s.get('saltato'): a.append(('avviso', f'{s["cmd"]}: saltato per tempo finito (riprende al prossimo giro)'))
        elif s.get('tempoScaduto'): a.append(('avviso', f'{s["cmd"]}: tempo scaduto dopo {s["secondi"]} s (i dati salvati restano; aumentare il budget o dividere il passo)'))
        elif s.get('rc') not in (0, None): a.append(('errore', f'{s["cmd"]}: uscito con codice {s["rc"]} · {" | ".join(s["coda"][-2:])[:200]}'))
        a += [('causa', d) for d in diagnosi(s.get('coda', []))]
        if s.get('sorveglianza', '').startswith('CAMBIATA'): a.append(('verifica', f'fonte cambiata: {s["cmd"]} → rileggere e aggiornare a mano i dati collegati'))
        if s.get('sorveglianza') == 'non raggiungibile': a.append(('avviso', f'fonte non raggiungibile: {s["cmd"]}'))
        if any('Traceback' in l for l in s.get('coda', [])): a.append(('errore', f'{s["cmd"]}: errore Python nel passo'))
    for m in dopo:                                    # i dati si aggiungono: un calo è sempre un'anomalia
        if m in prima and isinstance(dopo[m], (int, float)) and dopo[m] < prima[m] and not m.startswith('salvaguardia') and 'ultimo giro' not in m and not m.startswith('anagrafe: Comuni'):
            a.append(('errore', f'«{m}» è sceso da {prima[m]} a {dopo[m]}: i dati non dovrebbero mai diminuire'))
    nuovi = {m: dopo[m] - prima.get(m, 0) for m in dopo if isinstance(dopo[m], (int, float)) and dopo[m] != prima.get(m)}
    if k == 'anagrafe' and nuovi.get('anagrafe: punteggio medio', 0) < 0:
        a.append(('errore', f'il punteggio medio di completezza è sceso ({nuovi["anagrafe: punteggio medio"]:+g}): controllare quali dati sono spariti'))
    if k in ('urbi', 'albi', 'gare', 'scadenze') and not nuovi and storico.get(k):
        a.append(('avviso', 'nessun dato nuovo in questo passo, mentre nei giri precedenti ne arrivavano: controllare che le fonti non abbiano cambiato forma'))
    return a, nuovi


def scrivi(rep):
    base = f'{rep["data"]}_{rep["giro"]}' + ('_prova' if PROVA else '')
    gia = set()
    try: gia = {(x['quando'][:10], x['giro'], x['testo']) for x in map(json.loads, open(ANOM))}
    except Exception: pass
    json.dump(rep, open(os.path.join(GIRI, base + '.json'), 'w'), ensure_ascii=False, indent=1)
    with open(ANOM if not PROVA else os.devnull, 'a') as f:      # le prove non sporcano il registro
        for p in rep['passi']:
            for liv, t in p['anomalie']:
                if (rep['fine'][:10], rep['giro'], t) in gia: continue
                f.write(json.dumps({'quando': rep['fine'], 'giro': rep['giro'], 'passo': p['chiave'], 'livello': liv, 'testo': t, 'stato': 'aperta'}, ensure_ascii=False) + '\n')
    col = {'verde': '🟢', 'giallo': '🟡', 'rosso': '🔴'}
    L = [f'# Report giro {rep["giro"]} · {rep["data"]}', '',
         f'**Esito: {col[rep["esito"]]} {rep["esito"].upper()}** · dalle {rep["inizio"][11:16]} alle {rep["fine"][11:16]} · {len(rep["anomalieTot"])} anomalie', '',
         '| Passo | Esito | Durata | Dati nuovi |', '|---|---|---:|---|']
    for p in rep['passi']:
        L.append(f'| {p["nome"]} | {col[p["esito"]]} {p["esito"]} | {p["secondi"] // 60} min | ' + (', '.join(f'{k} {v:+g}' for k, v in p['nuovi'].items()) or '—') + ' |')
    L += ['', '## Anomalie da guardare', '']
    L += [f'- **{liv}** · {p["nome"]}: {t}' for p in rep['passi'] for liv, t in p['anomalie']] or ['- nessuna']
    L += ['', '## Dettaglio dei comandi', '']
    for p in rep['passi']:
        L.append(f'### {p["nome"]}')
        for s in p['sotto']:
            st = 'saltato' if s.get('saltato') else ('tempo scaduto' if s.get('tempoScaduto') else ('ok' if s.get('rc') == 0 else f'codice {s.get("rc")}'))
            L.append(f'- `{s["cmd"][:120]}` · {st} · {s["secondi"]} s' + (f' · ultima riga: {s["coda"][-1][:160]}' if s.get('coda') else ''))
        L.append('')
    L += ['## Metriche prima → dopo', '', '| Dato | Prima | Dopo |', '|---|---:|---:|']
    L += [f'| {m} | {rep["metrichePrima"].get(m, "—")} | {v} |' for m, v in rep['metricheDopo'].items()]
    L += ['', f'_Registro completo delle anomalie: dati/giri/anomalie.jsonl · pagina http://127.0.0.1:9905/giri_']
    open(os.path.join(REP, base + '.md'), 'w').write('\n'.join(L) + '\n')
    return os.path.join(REP, base + '.md')


def esito(anom):
    anom = [a for a in anom if a[0] != 'causa']
    return 'rosso' if any(l == 'errore' for l, _ in anom) else ('giallo' if anom else 'verde')


def segna_errori(rep):
    for p in rep['passi']:
        for liv, t in p['anomalie']:
            if liv == 'errore':
                subprocess.run([PY, 'registro_errori.py', 'segna', 'giro-' + rep['giro'], p['chiave'], t[:300], f'python3 giro_fonti.py {rep["giro"]}'], cwd=QUI)


def giro(nome):
    storico = collections.Counter()
    for f in sorted(glob.glob(os.path.join(GIRI, f'*_{nome}.json')))[-3:]:
        for p in j(f, {}).get('passi', []):
            if p.get('nuovi'): storico[p['chiave']] += 1
    rep = {'giro': nome, 'data': OGGI.isoformat(), 'inizio': ora(), 'passi': [], 'prova': PROVA}
    rep['metrichePrima'] = prima = metriche()
    for k, titolo, f in GIRO[nome]:
        print(f'[{ora()}] {titolo}', flush=True)
        a0 = metriche(); t0 = time.time()
        try: sub = f()
        except Exception as e: sub = [{'cmd': titolo, 'rc': 1, 'secondi': round(time.time() - t0), 'coda': ['errore Python nel giro: ' + repr(e)[:300]]}]
        a1 = metriche(); an, nuovi = anomalie_passo(k, sub, a0, a1, storico)
        rep['passi'].append({'chiave': k, 'nome': titolo, 'secondi': round(time.time() - t0), 'esito': esito(an), 'anomalie': an, 'nuovi': nuovi, 'sotto': sub})
        json.dump(rep, open(os.path.join(GIRI, f'{OGGI}_{nome}' + ('_prova' if PROVA else '') + '.json'), 'w'), ensure_ascii=False, indent=1)   # avanzamento
    rep['metricheDopo'] = metriche(); rep['fine'] = ora()
    rep['anomalieTot'] = [a for p in rep['passi'] for a in p['anomalie']]; rep['esito'] = esito(rep['anomalieTot'])
    md = scrivi(rep)
    if not PROVA: segna_errori(rep)
    print(f'FINE giro {nome}: esito {rep["esito"]}, {len(rep["anomalieTot"])} anomalie · report {md}', flush=True)


DIAGNOSI = [   # errori ricorrenti → causa probabile e rimedio (si arricchisce a ogni anomalia nuova capita)
    ('Resource deadlock avoided', 'file su iCloud non scaricato sul Mac (solo in cloud): in Finder, tasto destro sulla cartella Realized/fonti → «Mantieni scaricato»'),
    ('No space left', 'disco pieno: liberare spazio (servono almeno 8 GB)'),
    ('Max retries exceeded', 'sito non raggiungibile in quel momento: si riprova al giro dopo; se ricapita, controllare l\'indirizzo'),
    ('Read timed out', 'sito lento: si riprova al giro dopo'),
    ('HTTP Error 403', 'il sito blocca le letture automatiche: rallentare o cambiare fonte'),
    ('HTTP Error 404', 'pagina spostata: aggiornare il link della fonte'),
    ('JSONDecodeError', 'file di dati rovinato o vuoto: ripristinare dalla copia .bak'),
]


def diagnosi(righe):
    return sorted({d for r in righe for k, d in DIAGNOSI if k in r})


def errori_log(oggi):
    """righe di errore del log di oggi (aggiornamento-notte.log), con il passo in cui sono capitate"""
    out = collections.defaultdict(list); passo = '?'
    try: righe = open(os.path.join(D, 'aggiornamento-notte.log'), errors='ignore').read().splitlines()[-6000:]
    except Exception: return out
    import re
    for r in righe:
        m = re.search(r"'oggetto': '([^']+)'", r)
        if re.match(r'^\w*(Error|Exception)\b|^\w+Error:', r): out['_ultimi'].append(r[:300])
        if m and "'fonte': 'notte'" in r: out[m.group(1)] += out.pop('_ultimi', [])
    return out


def notte():
    """report del giro notturno: legge lo stato dei passi di aggiorna_notte.sh"""
    st = j(os.path.join(D, 'aggiornamento-notte.json'), {}); oggi = OGGI.isoformat()
    rep = {'giro': 'notte', 'data': oggi, 'inizio': st.get('ultimoAvvio') or ora(), 'passi': [], 'metrichePrima': {}, 'metricheDopo': metriche()}
    EL = errori_log(oggi)
    attesi = ['fonti', 'madri', 'energia', 'verifica', 'pun', 'gare', 'brain', 'stato']
    for k, v in st.get('passi', {}).items():
        if k == '_': continue
        an = []
        if v.get('continuo'):   # v2.12.0: passo della sentinella (giri per fonte 24/7): conta il suo tempo massimo, non «oggi»
            try: eta = (datetime.datetime.now() - datetime.datetime.fromisoformat(v.get('quando', ''))).total_seconds() / 3600
            except Exception: eta = 1e9
            if v.get('stato') == 'errore': an.append(('errore', v.get('nota') or 'errore'))
            elif eta > (v.get('maxOre') or 168) * 1.5: an.append(('avviso', f'giro continuo fermo da {eta:.0f} ore (massimo {v.get("maxOre")})'))
        elif v.get('quando', '')[:10] != oggi: an.append(('avviso', f'passo non eseguito oggi (ultimo: {v.get("quando", "mai")})')) if k in attesi else None
        elif v.get('stato') == 'errore': an.append(('errore', v.get('nota') or 'errore'))
        elif v.get('stato') == 'in corso': an.append(('errore', 'rimasto «in corso»: il passo si è interrotto'))
        el = EL.get(k, [])
        if el and an:
            an = [(an[0][0], an[0][1] + ' · ' + el[-1][:200])] + [('causa', d) for d in diagnosi(el)]
        rep['passi'].append({'chiave': k, 'nome': k, 'secondi': 0, 'esito': esito(an), 'anomalie': an, 'nuovi': {}, 'sotto': [{'cmd': k, 'rc': 0 if v.get('stato') == 'ok' else 1, 'secondi': 0, 'coda': [f'{v.get("stato")} · {v.get("quando")} · {v.get("nota", "")}']}]})
    rep['fine'] = ora(); rep['anomalieTot'] = [a for p in rep['passi'] for a in p['anomalie']]; rep['esito'] = esito(rep['anomalieTot'])
    print('report notte:', scrivi(rep), rep['esito'])


def oggi_tocca():
    g = []
    if OGGI.isoweekday() in (3, 6): g.append('settimanale')
    if OGGI.isoweekday() == 6 and (1 <= OGGI.day <= 7 or 15 <= OGGI.day <= 21): g.append('quindicinale')
    return g


if __name__ == '__main__':
    a = next((x for x in sys.argv[1:] if not x.startswith('--')), 'auto')
    if a == 'notte': notte()
    elif a == 'auto':
        try: GA = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dati', 'pianificazione-aggiornamenti.json'))).get('giri', {})
        except Exception: GA = {}
        for g in oggi_tocca():
            if GA.get(g, True): giro(g)   # v2.0.0: si spengono dalla dashboard /aggiornamenti
            else: print('giro', g, 'spento dalla dashboard')
    elif a in GIRO: giro(a)
    else: print(__doc__)
