"""VinS Realized · Adattatore per l'albo pretorio Halley (23/11/2026).
Halley è la piattaforma più scriptabile: espone un export CSV delle determine per anno e i PDF degli atti
sono scaricabili direttamente. Zero crediti Claude: solo richieste HTTP e lettura di CSV/PDF.

Uso da riga di comando:
  python3 albo_halley.py elenco <dominio-o-url-halley> <anno> [parola chiave...]
  python3 albo_halley.py testo <url-pdf>

Il CSV di Halley non dà quasi mai un fornitore in colonna separata, ma spesso dà già UFFICIO e DIRIGENTE
(cioè il responsabile): per molti casi questo basta, senza bisogno di aprire il PDF dell'atto. Il link diretto
al PDF di una singola determina non si ricostruisce dal CSV (serve cercarlo a mano sulla pagina o nell'export
HTML del dettaglio): scarica_testo_pdf() resta utile quando quel link lo si è già trovato altrove.

Uso da script:
  from albo_halley import elenco_determine, scarica_testo_pdf
  righe = elenco_determine('casalduni.halleyweb.it', 2026, parole=['energia', 'gas'])
  # righe[0] ha già: numero, data, oggetto, ufficio, responsabile
  testo = scarica_testo_pdf(url_pdf_trovato_a_parte)
"""
import csv, io, re, sys
import requests

AGENTE = {'User-Agent': 'Mozilla/5.0 (compatible; RealizedVinS-albo-halley/1.0; +https://www.realizedpa.it)'}
TIMEOUT = 15
PAROLE_ENERGIA = ('energia elettrica', 'energia', 'gas', 'metano', 'pubblica illuminazione', 'illuminazione',
                   'consip', 'mepa', 'fornitura')


def _dominio(d):
    """accetta un dominio semplice (casalduni.halleyweb.it) o una base con prefisso di percorso
    (www.halleyweb.com/c062069, per i Comuni ospitati su un codice invece che su un sottodominio proprio)."""
    d = d.strip()
    if d.startswith('http'):
        d = re.sub(r'^https?://', '', d)
    if '/zf/' in d: return d.split('/zf/')[0].rstrip('/')          # v1.101.0: prefisso di percorso qualsiasi (es. halleyweb.com/pesche)
    m = re.match(r'^(www\.halleyweb\.com/[A-Za-z0-9_\-]+)', d) or re.match(r'^([^/]+(?:/c\d+)?)', d)
    return (m.group(1) if m else d).rstrip('/')


def elenco_determine(dominio_o_url, anno, parole=None):
    """Scarica l'export CSV delle determine di un anno e filtra per parola chiave nell'oggetto.
    Restituisce una lista di righe: {'numero', 'data', 'oggetto', 'url_pdf' (se ricostruibile), 'riga_grezza'}.
    'parole' di default cerca le parole legate a energia/gas/illuminazione (vedi PAROLE_ENERGIA)."""
    dom = _dominio(dominio_o_url)
    parole = [p.lower() for p in (parole or PAROLE_ENERGIA)]
    url_csv = f'https://{dom}/zf/index.php/atti-amministrativi/determine/csv?anno={anno}'
    r = requests.get(url_csv, headers=AGENTE, timeout=TIMEOUT)
    r.raise_for_status()
    testo = r.content.decode('utf-8-sig', errors='ignore')
    # Halley usa spesso ; come separatore; proviamo a capirlo dal sniffer, con fallback a ;
    try:
        dialect = csv.Sniffer().sniff(testo[:2000], delimiters=';,')
    except Exception:
        dialect = csv.excel; dialect.delimiter = ';'
    lettore = csv.reader(io.StringIO(testo), dialect)
    righe = list(lettore)
    if not righe:
        return []
    intestazione = [c.strip().lower() for c in righe[0]]
    idx_num = _trova_colonna(intestazione, ('registro generale', 'numero', 'n.', 'num'))
    idx_data = _trova_colonna(intestazione, ('data',))
    idx_ogg = _trova_colonna(intestazione, ('oggetto', 'titolo'))
    idx_uff = _trova_colonna(intestazione, ('ufficio', 'unit', 'area'))
    idx_resp = _trova_colonna(intestazione, ('dirigente', 'responsabile'))

    def _campo(riga, idx):
        return riga[idx].strip() if idx is not None and idx < len(riga) else ''

    out = []
    for riga in righe[1:]:
        if not riga or len(riga) <= (idx_ogg or 0):
            continue
        oggetto = _campo(riga, idx_ogg) or ' '.join(riga)
        if parole and not any(p in oggetto.lower() for p in parole):
            continue
        out.append({
            'numero': _campo(riga, idx_num),
            'data': _campo(riga, idx_data),
            'oggetto': oggetto,
            'ufficio': _campo(riga, idx_uff),
            'responsabile': _campo(riga, idx_resp),
            'riga_grezza': riga,
            'fonte_csv': url_csv,
        })
    return out


def _trova_colonna(intestazione, candidati):
    for i, c in enumerate(intestazione):
        if any(cand in c for cand in candidati):
            return i
    return None


def scarica_testo_pdf(url_pdf):
    """Scarica un PDF e ne estrae il testo con pdfplumber. Restituisce stringa vuota se fallisce."""
    import pdfplumber
    r = requests.get(url_pdf, headers=AGENTE, timeout=TIMEOUT)
    r.raise_for_status()
    testo = []
    with pdfplumber.open(io.BytesIO(r.content)) as pdf:
        for pagina in pdf.pages:
            t = pagina.extract_text() or ''
            testo.append(t)
    return '\n'.join(testo).strip()


CIG_RE = re.compile(r'\bCIG[\s:.]*([A-Z0-9]{10})\b', re.I)
PIVA_RE = re.compile(r'\bP\.?\s?IVA[\s:.]*([0-9]{11})\b', re.I)


def estrai_indizi(testo):
    """Estrazione leggera, SENZA modello linguistico: CIG e P.IVA con regex.
    Per fornitore/responsabile/periodo, che non hanno un formato fisso, usare il modello Nemotron già
    disponibile in VinS (vedi testi_realized._chiama) passando questo testo come contesto — resta comunque
    fuori dai crediti Claude Code."""
    return {
        'cig': sorted(set(m.upper() for m in CIG_RE.findall(testo))),
        'piva': sorted(set(PIVA_RE.findall(testo))),
    }


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    comando = sys.argv[1]
    if comando == 'elenco':
        dominio, anno = sys.argv[2], int(sys.argv[3])
        parole = sys.argv[4:] or None
        righe = elenco_determine(dominio, anno, parole)
        print(f'{len(righe)} atti trovati nel {anno} per {dominio}' + (f' (parole: {parole})' if parole else ''))
        for r in righe:
            print(f"  {r['numero']} · {r['data']} · {r.get('responsabile','')} ({r.get('ufficio','')}) · {r['oggetto'][:90]}")
    elif comando == 'testo':
        testo = scarica_testo_pdf(sys.argv[2])
        print(testo)
        print('\n---indizi (regex, nessun modello)---')
        print(estrai_indizi(testo))
    else:
        print(__doc__)
