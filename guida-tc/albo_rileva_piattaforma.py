"""VinS Realized · Rileva la piattaforma dell'albo pretorio/amministrazione trasparente di ogni Comune (23/11/2026).
Serve a capire, Comune per Comune, cosa si può automatizzare con uno script Python (Halley, VenereWeb, WordPress/CMS
con PDF leggibili) e cosa resta da fare a mano o con Claude Code (jcityGov/OpenWeb che bloccano il dettaglio, siti
irraggiungibili, piattaforme non riconosciute). Vedi la procedura in
second-brain-energia/40_Procedure/estrazione-dati-albi-pretori-archivi-e-fonti.md § 2 per le firme delle piattaforme.

Non chiama nessun modello linguistico: solo richieste HTTP dirette e pattern sull'HTML. Zero crediti Claude.

Uso:
  python3 albo_rileva_piattaforma.py                 # tutta la Campania (NA SA CE AV BN)
  python3 albo_rileva_piattaforma.py CE AV            # solo le province indicate
  python3 albo_rileva_piattaforma.py --tutti          # tutti i Comuni della rubrica (tutte le regioni caricate)

Scrive dati/albo-piattaforme.json (uno per Comune, riprende da dove si era interrotto) e, a fine corsa,
dati/albo-piattaforme_riepilogo.md con i conteggi per piattaforma e provincia."""
import json, os, re, sys, time, datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
OUT = os.path.join(DATI, 'albo-piattaforme.json')
RIEPILOGO = os.path.join(DATI, 'albo-piattaforme_riepilogo.md')
CAMPANIA = ('NA', 'SA', 'CE', 'AV', 'BN')
TIMEOUT = 8
AGENTE = {'User-Agent': 'Mozilla/5.0 (compatible; RealizedVinS-rileva-albo/1.0; +https://www.realizedpa.it)'}

# piattaforma → (firme da cercare nell'HTML/URL, scriptabile in Python?, nota)
PIATTAFORME = [
    ('halley', [r'halley\w*\.(it|com)', r'/de/attachment\.php', r'/zf/index\.php/atti-amministrativi'], True,
     'export CSV per anno + PDF: adattatore pronto in albo_halley.py (famiglia Halley: halleyweb.it/.com, '
     'halleyegov.it, <ente>.halley.it come asmez.halley.it — stesso formato CSV, verificato il 27/11/2026)'),
    ('jcitygov', [r'trasparenza-valutazione-merito\.it', r'/papca-sa/-/papca/'], False,
     'spesso blocca il dettaglio dell\'atto: solo metadati via script, serve lettura manuale/Claude Code per il resto'),
    ('veneres', [r'servizipubblicaamministrazione\.it', r'venere_storico', r'VenereWeb'], True,
     'PDF spesso leggibili (determine, stipule MEPA): scriptabile, adattatore da scrivere sul modello di albo_halley.py'),
    ('openweb', [r'/openweb/albo', r'albo_pretorio_full\.php'], False,
     'ricerca che spesso richiede sessione del browser: da verificare caso per caso'),
    ('wordpress', [r'wp-content', r'wp-json', r'provvedimenti-cms'], True,
     'determine come articoli o PDF in wp-content: scriptabile con richieste dirette'),
    ('asmenet', [r'asmenet\.it'], None,
     'piattaforma ASMENET (albo.asmenet.it o trasparente<comune>.asmenet.it): formato da verificare, nessun adattatore ancora'),
    ('hypersic', [r'hypersicapp\.net', r'hspromila'], None,
     'piattaforma HyperSIC (servizionline.*.hypersicapp.net/cms<comune>/...): formato da verificare, nessun adattatore ancora'),
    ('apkappa', [r'apkappa\.it'], None,
     'piattaforma Apkappa (albo.apkappa.it/<comune>/albo/): formato da verificare, nessun adattatore ancora'),
    ('studiok', [r'studiok\.it'], None,
     'piattaforma StudioK (albo.studiok.it/<comune>/albo/): formato da verificare, nessun adattatore ancora'),
    ('egov-hbl', [r'EGTRRIF\.HBL', r'/EG0/'], None,
     'portale con pagine .HBL (possibile altro prodotto Halley o simile): formato diverso da quello già scriptato, da verificare'),
]
PAROLE_LINK = ('albo pretorio', 'amministrazione trasparente', 'atti amministrativi', 'determine', 'delibere', 'trasparenza')


def _oggi():
    return datetime.date.today().isoformat()


def _get(url):
    r = requests.get(url, headers=AGENTE, timeout=TIMEOUT, allow_redirects=True)
    r.raise_for_status()
    return r.text, r.url


def _classifica(testo):
    for nome, firme, scriptabile, nota in PIATTAFORME:
        for f in firme:
            if re.search(f, testo, re.I):
                return nome, scriptabile, nota
    return None, None, None


def _trova_link_albo(html, base):
    soup = BeautifulSoup(html, 'html.parser')
    cand = []
    for a in soup.find_all('a', href=True):
        t = (a.get_text() or '').strip().lower()
        if any(k in t for k in PAROLE_LINK):
            cand.append(urljoin(base, a['href']))
    # dedup mantenendo l'ordine
    visti = set(); out = []
    for u in cand:
        if u not in visti: visti.add(u); out.append(u)
    return out[:5]


def rileva_comune(c):
    ipa, nome, prov, sito = c['ipa'], c['nome'], c['provincia'], (c.get('sito') or '').strip()
    base = {'ipa': ipa, 'nome': nome, 'provincia': prov, 'controllato': _oggi()}
    if not sito:
        return dict(base, sito=None, piattaforma=None, scriptabile=None, esito='senza sito in rubrica')

    tentativi = [sito if sito.startswith('http') else 'https://' + sito]
    tentativi.append(tentativi[0].replace('https://', 'http://', 1) if tentativi[0].startswith('https://') else tentativi[0].replace('http://', 'https://', 1))

    html = usato = None
    for u in tentativi:
        try:
            html, usato = _get(u)
            break
        except Exception:
            continue
    if html is None:
        return dict(base, sito=sito, piattaforma=None, scriptabile=None, esito='sito irraggiungibile')

    piatt, script, nota = _classifica(html)
    link_albo = _trova_link_albo(html, usato)

    if not piatt and link_albo:
        for href in link_albo:
            try:
                html2, u2 = _get(href)
                piatt, script, nota = _classifica(html2 + ' ' + u2)
                if piatt:
                    usato = u2
                    break
            except Exception:
                continue

    if piatt:
        esito = 'piattaforma riconosciuta'
    elif link_albo:
        esito = 'link di albo/trasparenza trovato, piattaforma non riconosciuta'
    else:
        esito = 'nessun link di albo pretorio trovato in home'

    return dict(base, sito=usato, piattaforma=piatt, scriptabile=script, nota=nota,
                link_albo=link_albo[:3], esito=esito)


def main(province):
    R = json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']
    C = R if province == 'TUTTE' else [c for c in R if c['provincia'] in province]

    precedenti = {}
    if os.path.exists(OUT):
        try:
            precedenti = {x['ipa']: x for x in json.load(open(OUT))}
        except Exception:
            pass

    da_fare = [c for c in C if c['ipa'] not in precedenti]
    print(f'{len(C)} Comuni nel perimetro, {len(precedenti)} già controllati, {len(da_fare)} da controllare...')

    risultati = dict(precedenti)
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(rileva_comune, c): c for c in da_fare}
        fatti = 0
        for f in as_completed(futs):
            try:
                r = f.result()
            except Exception as ex2:
                c = futs[f]; r = {'ipa': c['ipa'], 'nome': c['nome'], 'provincia': c['provincia'], 'sito': c.get('sito'),
                                   'piattaforma': None, 'scriptabile': None, 'esito': f'errore: {str(ex2)[:80]}', 'controllato': _oggi()}
            risultati[r['ipa']] = r
            fatti += 1
            if fatti % 20 == 0 or fatti == len(da_fare):
                json.dump(sorted(risultati.values(), key=lambda x: (x['provincia'], x['nome'])), open(OUT, 'w'), ensure_ascii=False, indent=1)
                print(f'{fatti}/{len(da_fare)} ({round(time.time() - t0)}s)...')

    json.dump(sorted(risultati.values(), key=lambda x: (x['provincia'], x['nome'])), open(OUT, 'w'), ensure_ascii=False, indent=1)
    scrivi_riepilogo(risultati.values())
    print('Fatto. Risultati in', OUT, 'e', RIEPILOGO)


def scrivi_riepilogo(righe):
    righe = list(righe)
    tot = len(righe)
    per_piatt = {}
    for r in righe:
        k = r.get('piattaforma') or ('irraggiungibile' if r.get('esito') == 'sito irraggiungibile' else
                                      'senza sito' if r.get('esito') == 'senza sito in rubrica' else 'non riconosciuta')
        per_piatt.setdefault(k, []).append(r)

    script_si = sum(len(v) for k, v in per_piatt.items() for nome, firme, s, n in PIATTAFORME if nome == k and s)
    script_no = tot - script_si

    L = [f'# Mappatura piattaforme albo pretorio — {_oggi()}', '',
         f'**{tot} Comuni controllati.** Scriptabile oggi (Python, senza Claude Code): **{script_si}** · da gestire a mano / Claude Code: **{script_no}**.', '',
         '## Per piattaforma', '', '| Piattaforma | Comuni | Scriptabile oggi | Nota |', '|---|---:|---|---|']
    note_piatt = {nome: (s, n) for nome, firme, s, n in PIATTAFORME}
    for k in sorted(per_piatt, key=lambda x: -len(per_piatt[x])):
        s, n = note_piatt.get(k, (False, 'da valutare caso per caso'))
        L.append(f'| **{k}** | {len(per_piatt[k])} | {"✅ sì" if s else ("❌ no" if s is False and k in note_piatt else "—")} | {n} |')

    L += ['', '## Per provincia', '', '| Provincia | Totale | Scriptabile | Da gestire a mano/Claude Code |', '|---|---:|---:|---:|']
    per_prov = {}
    for r in righe:
        per_prov.setdefault(r['provincia'], []).append(r)
    for prov in sorted(per_prov):
        rp = per_prov[prov]
        si = sum(1 for r in rp if r.get('scriptabile'))
        L.append(f'| {prov} | {len(rp)} | {si} | {len(rp) - si} |')

    L += ['', '## Comuni da gestire a mano / con Claude Code', '',
          '(piattaforma non scriptabile, non riconosciuta, sito irraggiungibile o assente)', '',
          '| Comune | Provincia | Esito | Sito |', '|---|---|---|---|']
    for r in sorted(righe, key=lambda x: (x['provincia'], x['nome'])):
        if not r.get('scriptabile'):
            L.append(f'| {r["nome"]} | {r["provincia"]} | {r.get("esito","")} | {r.get("sito") or "—"} |')

    open(RIEPILOGO, 'w', encoding='utf-8').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    args = sys.argv[1:]
    if '--tutti' in args:
        province = 'TUTTE'
    elif args:
        province = tuple(a.upper() for a in args)
    else:
        province = CAMPANIA
    main(province)
