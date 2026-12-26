"""VinS Realized · ARCHIVIO STORICO della spesa elettrica dei Comuni dal 2020 (v2.70.0, 26/12/2026). Nessun modello di linguaggio.
Fonte: SIOPE, pagamenti di cassa, codice 1.03.02.05.004 «Energia elettrica». I file SIOPE sono nazionali: una lettura vale per tutte le regioni.
Le schede e il 9903 continuano a mostrare gli anni dal 2023: gli anni prima stanno solo qui.
  - zip 2020-2022: <dati>/fonti/siope-storico/ (NON in fonti/siope: analisi_energia.py legge tutto quello che trova lì e li metterebbe in vista);
  - zip dal 2023: quelli già scaricati da scarica_fonti.sh in fonti/siope, solo letti;
  - archivio: dati/storico-energia/<anno>.json {anno, fonte, firma, letto, comuni: {ipa: {mese: euro}}}.
Un anno si rilegge solo se il suo zip è cambiato. Se SIOPE corregge o toglie un importo già archiviato, la copia di prima resta in dati/storico-energia/versioni/.
Un Comune senza importi NON ha speso zero: può pagare con altro codice, tramite unione o dentro un canone.

Uso:
  python3 storico_energia.py aggiorna                 scarica gli anni mancanti e aggiorna l'archivio (lo fa la sentinella, ogni giorno)
  python3 storico_energia.py stato [regione]          Comuni con importi per anno (senza regione: Campania per prima, poi le altre)
  python3 storico_energia.py comune <nome o ipa>      spesa anno per anno di un Comune
"""
import collections, csv, datetime, glob, io, json, os, re, subprocess, sys, time, zipfile
csv.field_size_limit(10**9)
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati'); ARCH = os.path.join(D, 'storico-energia')
C = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Hermes/Realized - VinS/realized-dati'))
URL = 'https://www.siope.it/Siope/documenti/siope2/open/last/'
DAL, VISTA, CODICE = 2020, 2023, '1.03.02.05.004'      # VISTA: primo anno scaricato da scarica_fonti.sh e mostrato nelle schede


def cartella(anno): return os.path.join(C, 'fonti', 'siope' if anno >= VISTA else 'siope-storico')
def zip_anno(anno): return os.path.join(cartella(anno), f'SIOPE_USCITE.{anno}.zip')
def firma(p): s = os.stat(p); return [s.st_size, int(s.st_mtime)]


def leggi(anno):
    p = os.path.join(ARCH, f'{anno}.json')
    if not os.path.exists(p): return None
    with open(p, encoding='utf-8') as f: return json.load(f)     # se è rovinato ci si ferma: mai riscriverlo


def rubrica():
    with open(os.path.join(D, 'rubrica-comuni.json'), encoding='utf-8') as f: return json.load(f)['comuni']


def scarica(anno):
    """un anno passato, una volta sola; il file prende il suo nome solo se è uno zip intero"""
    p = zip_anno(anno)
    if os.path.exists(p): return True
    os.makedirs(os.path.dirname(p), exist_ok=True); t = p + '.nuovo'
    rc = subprocess.run(['curl', '-sfL', '-A', 'Mozilla/5.0', '--max-time', '1800', URL + os.path.basename(p), '-o', t]).returncode
    if rc == 0 and zipfile.is_zipfile(t): os.replace(t, p); return True
    if os.path.exists(t): os.remove(t)
    return False


def enti():
    """codice ente SIOPE → codice IPA, dal codice fiscale"""
    cf = {str(c['cf']).zfill(11): c['ipa'] for c in rubrica() if c.get('cf')}; out = {}
    with zipfile.ZipFile(os.path.join(C, 'fonti', 'siope', 'SIOPE_ANAGRAFICHE.zip')) as z:
        nome = next(n for n in z.namelist() if n.startswith('ANAG_ENTI_SIOPE'))
        for r in csv.reader(io.TextIOWrapper(z.open(nome), 'latin-1')):
            if len(r) > 3 and r[3].strip() and r[3].zfill(11) in cf: out[r[0]] = cf[r[3].zfill(11)]
    return out


def leggi_zip(p, anno, ente):
    """{ipa: {mese: euro}}; si somma in centesimi, le righe di altri anni si ignorano"""
    acc = collections.defaultdict(lambda: collections.defaultdict(int))
    with zipfile.ZipFile(p) as z, z.open(z.namelist()[0]) as f:
        for r in csv.reader(io.TextIOWrapper(f, 'latin-1')):
            if len(r) > 4 and r[3] == CODICE and r[1] == str(anno) and r[0] in ente: acc[ente[r[0]]][r[2].zfill(2)] += int(r[4])
    return {i: {m: v / 100 for m, v in sorted(ms.items())} for i, ms in sorted(acc.items())}


def salva(anno, comuni, fir):
    """scrive l'anno; se cambia o sparisce un importo già archiviato, tiene anche la copia di prima. Torna quanti importi sono cambiati."""
    os.makedirs(ARCH, exist_ok=True); p = os.path.join(ARCH, f'{anno}.json'); prima = leggi(anno); cambiati = 0
    if prima:
        cambiati = sum(1 for i, ms in prima['comuni'].items() for m, v in ms.items() if comuni.get(i, {}).get(m) != v)
        if cambiati:
            os.makedirs(os.path.join(ARCH, 'versioni'), exist_ok=True)
            with open(os.path.join(ARCH, 'versioni', f'{anno}_{datetime.datetime.now():%Y-%m-%d_%H%M%S_%f}.json'), 'x', encoding='utf-8') as f: json.dump(prima, f, ensure_ascii=False)
    t = p + '.nuovo'
    with open(t, 'w', encoding='utf-8') as f:
        json.dump({'anno': anno, 'fonte': f'SIOPE, pagamenti, codice {CODICE}', 'firma': fir, 'letto': datetime.date.today().isoformat(), 'comuni': comuni}, f, ensure_ascii=False)
    os.replace(t, p); return cambiati


def aggiorna():
    t0 = time.time(); ente = None; attesa = []; errori = 0
    for anno in range(DAL, datetime.date.today().year + 1):
        t1 = time.time(); p = zip_anno(anno); prima = leggi(anno)
        if not (scarica(anno) if anno < VISTA else os.path.exists(p)): attesa.append(str(anno)); continue
        fir = firma(p)
        if prima and prima['firma'] == fir: print(anno, '· nessuna novità'); continue
        try:
            if ente is None: ente = enti()
            comuni = leggi_zip(p, anno, ente)
        except (zipfile.BadZipFile, OSError, ValueError) as e: print(anno, '· ERRORE di lettura:', e); errori += 1; continue
        if not comuni or (prima and len(comuni) < len(prima['comuni']) * 0.8):     # file vuoto o a metà: l'archivio buono non si tocca
            print(anno, f'· ERRORE: solo {len(comuni)} Comuni con importi, archivio non toccato'); errori += 1; continue
        n = salva(anno, comuni, fir)
        print(anno, f'· {len(comuni)} Comuni · {n} importi corretti da SIOPE · {time.time() - t1:.0f} s', flush=True)
    if attesa: print('Da riprovare al prossimo giro (file non disponibile):', ', '.join(attesa))
    print(f'Durata totale {time.time() - t0:.0f} s'); return 1 if errori else 0


def archivio(): return {a: x for a in range(DAL, datetime.date.today().year + 1) for x in [leggi(a)] if x}


def stato(regione=''):
    A = archivio(); per = collections.defaultdict(list)
    for c in rubrica(): per[c.get('regione') or 'Regione non indicata'].append(c['ipa'])
    print('Comuni con spesa elettrica in archivio ·', ', '.join(map(str, A)) or 'archivio vuoto')
    for r in sorted(per, key=lambda r: (r.lower() != 'campania', r)):
        if not regione or regione.lower() in r.lower(): print(f'- {r} ({len(per[r])}): ' + ' · '.join(f'{a} {sum(i in x["comuni"] for i in per[r])}' for a, x in A.items()))


def comune(q):
    A = archivio(); tutti = rubrica(); q = q.lower().strip()
    trovati = [c for c in tutti if q in (c['ipa'].lower(), c['nome'].lower())] or [c for c in tutti if q in c['nome'].lower()]
    for c in trovati[:10]:
        print(f'{c["nome"]} ({c["provincia"]}) · pagamenti di cassa, IVA compresa: un anno può contenere arretrati di altri anni')
        for a, x in A.items():
            m = x['comuni'].get(c['ipa'])
            tot = f'{sum(m.values()):,.2f}'.translate({44: 46, 46: 44}) if m else ''      # 1,234.50 → 1.234,50
            print(f'  {a}: ' + (f'{tot} € in {len(m)} mesi' if m else 'nessun importo con questo codice'))
    if not trovati: print('Comune non trovato')


if __name__ == '__main__':
    a = sys.argv[1:] or ['?']
    if a[0] == 'aggiorna': sys.exit(aggiorna())
    elif a[0] == 'stato': stato(' '.join(a[1:]))
    elif a[0] == 'comune' and len(a) > 1: comune(' '.join(a[1:]))
    else: print(__doc__)
