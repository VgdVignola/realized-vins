"""VinS Realized · Agente gare energia: legge la pagina di ogni gara trovata (dati/gare-energia.json, fonte «sito»)
e ne ricava CIG, importo, scadenza, procedura, allegati, stato (aperta / scaduta / aggiudicata / da verificare), poi scrive il report
(markdown + xlsx) in companybrain/00_Progetto. Si AGGIUNGE ai dati, non si sostituisce. Solo regole Python.
Uso: python3 gare_dettaglio.py [--tutte]   (senza opzione: solo classe «fornitura»; con --tutte anche servizi di illuminazione)"""
import os, re, sys, json, datetime, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from html import unescape
import requests

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
ARCH = os.path.join(DATI, 'gare-energia.json')
OUT = os.path.join(QUI, '..', 'companybrain', '00_Progetto')
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
OGGI = datetime.date.today()
DATA = r'(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})'
CIG = re.compile(r'\bCIG[\s:.nN°-]*([0-9A-Z]{10})\b')
EURO = re.compile(r'(?:€|euro|eur)\s*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]{1,2})?)|([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]{1,2})?)\s*(?:€|euro)', re.I)
SCAD = re.compile(r'(?:scadenz\w*|entro (?:il|le ore)|termine ultimo|termine per la presentazione|presentazione delle (?:offerte|istanze|manifestazioni)[^.]{0,60}?)[^0-9]{0,60}' + DATA, re.I)
PROC = [('RDO MePA', r'\brdo\b|richiesta di offerta'), ('Trattativa diretta', r'trattativa diretta'), ('Procedura negoziata', r'procedura negoziata'),
        ('Manifestazione di interesse', r'manifestazione di interesse'), ('Indagine di mercato', r'indagine di mercato'), ('Procedura aperta', r'procedura aperta'),
        ('Convenzione Consip', r'consip'), ('Affidamento diretto', r'affidamento diretto')]


def d(m):
    try: return datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    except Exception: return None


def pdf_testo(b):
    try:
        import fitz
        with fitz.open(stream=b, filetype='pdf') as doc:
            return ' '.join(pg.get_text() for pg in list(doc)[:8])
    except Exception:
        return ''


def leggi(g):
    try:
        r = requests.get(g['link'], headers=UA, timeout=20)
        if r.status_code != 200: return g, {'errore': f'HTTP {r.status_code}'}
        if 'pdf' in r.headers.get('content-type', '').lower():
            h = ''; testo_pdf = pdf_testo(r.content)
        else:
            r.encoding = r.encoding if r.encoding and r.encoding.lower() != 'iso-8859-1' else r.apparent_encoding
            h = r.text; testo_pdf = ''
        extra = []
        for u in re.findall(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', h, re.I)[:2]:
            try:
                rp = requests.get(urllib.parse.urljoin(g['link'], unescape(u)), headers=UA, timeout=25)
                if rp.status_code == 200: extra.append(pdf_testo(rp.content))
            except Exception: pass
        testo_pdf = ' '.join([testo_pdf] + extra)
    except Exception as e:
        return g, {'errore': str(e)[:60]}
    corpo = re.sub(r'(?is)<(script|style|nav|header|footer)[^>]*>.*?</\1>', ' ', h)
    t = unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', corpo) + ' ' + testo_pdf))
    ins = {'cig': sorted(set(CIG.findall(t)))[:4]}
    imp = []
    for m in EURO.finditer(t):
        v = (m.group(1) or m.group(2)).replace('.', '').replace(',', '.')
        try: imp.append(float(v))
        except Exception: pass
    ins['importi'] = sorted({x for x in imp if x >= 1000})[-4:]
    sc = [d(m) for m in SCAD.finditer(t)]; sc = [x for x in sc if x and datetime.date(2025, 1, 1) <= x <= datetime.date(2028, 12, 31)]
    ins['scadenza'] = max(sc).isoformat() if sc else ''
    dts = [d(m) for m in re.finditer(DATA, t)]; dts = [x for x in dts if x and datetime.date(2024, 1, 1) <= x <= datetime.date(2028, 12, 31)]
    ins['ultima_data_in_pagina'] = max(dts).isoformat() if dts else ''
    tl = (g['titolo'] + ' ' + t[:6000]).lower()
    ins['procedura'] = [n for n, rx in PROC if re.search(rx, tl)][:4]
    ins['allegati'] = [urllib.parse.urljoin(g['link'], u) for u in re.findall(r'href=["\']([^"\']+\.(?:pdf|p7m)[^"\']*)["\']', h, re.I)][:6]
    agg = bool(re.search(r'aggiudicat|esito di gara|avviso di aggiudicazione|affidato a|revoca', tl))
    if ins['scadenza']:
        ins['stato'] = 'aperta' if ins['scadenza'] >= OGGI.isoformat() else ('aggiudicata' if agg else 'scaduta')
    else:
        ins['stato'] = 'aggiudicata/chiusa' if agg else 'da verificare'
    return g, ins


def main():
    tutte = '--tutte' in sys.argv
    A = json.load(open(ARCH))
    G = [x for x in A['gare'].values() if x.get('fonte') == 'sito' and (tutte or x.get('classe') == 'fornitura')]
    with ThreadPoolExecutor(30) as ex:
        for g, ins in ex.map(leggi, G):
            g['dettaglio'] = ins; g['dettaglio_il'] = datetime.date.today().isoformat()
    json.dump(A, open(ARCH, 'w'), ensure_ascii=False, indent=1)
    righe = []
    for x in A['gare'].values():
        if x.get('fonte') == 'sito' and x.get('dettaglio') and (tutte or x.get('classe') == 'fornitura'):
            righe.append(x)
    for x in A['gare'].values():
        if x.get('fonte') == 'TED': righe.append(x)
    def ordina(x):
        s = (x.get('dettaglio') or {}).get('stato') or ('aperta' if (x.get('scadenza_offerte') or '') >= OGGI.isoformat() else 'chiusa')
        return (0 if s == 'aperta' else 1 if s == 'da verificare' else 2, (x.get('dettaglio') or {}).get('scadenza') or x.get('scadenza_offerte') or '9')
    righe.sort(key=ordina)
    print(len(G), 'pagine lette,', len(righe), 'righe')
    return righe


if __name__ == '__main__':
    main()
