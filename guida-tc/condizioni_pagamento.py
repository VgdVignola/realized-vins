"""v3.11.0 — Condizioni di pagamento ammesse per M-COM-4 e M-COM-5: SOLO la tabella aziendale (REGOLE.json
→ condizioni_pagamento: fasce per importo deliberato, condizioni A/B/C) oppure il finanziamento a tasso zero.
Funzioni pure; la tabella si passa da chi chiama (server/offerte leggono REGOLE.json).
Autore: Vincenzo Arch. Vignola — Scheda VgdV per Realized
"""
import json
import os
import re

QUI = os.path.dirname(os.path.abspath(__file__))


def tabella():
    try:
        with open(os.path.join(QUI, 'REGOLE.json'), encoding='utf-8') as f:
            return json.load(f).get('condizioni_pagamento') or {}
    except Exception:
        return {}


def fascia(importo, tab=None):
    tab = tab or tabella()
    i = float(importo or 0)
    for f in tab.get('fasce') or []:
        if i >= float(f['da']) - 0.005 and (f['a'] is None or i <= float(f['a']) + 0.005):
            return f
    return None


def opzioni(importo, iva=0.10, tab=None):
    """[{codice, testo, rate}] ammesse per quell'importo (IVA esclusa); il finanziamento solo nei limiti della banca"""
    tab = tab or tabella()
    f = fascia(importo, tab)
    out = []
    if f:
        for k in ('A', 'B', 'C'):
            if f.get(k):
                out.append({'codice': k, 'testo': f[k], 'rate': rate(f[k])})
    fin = tab.get('finanziamento') or {}
    lordo = float(importo or 0) * (1 + iva)
    if fin and float(fin.get('minIvaCompresa', 0)) <= lordo <= float(fin.get('maxIvaCompresa', 1e12)):
        out.append({'codice': 'FIN', 'testo': fin['testo'], 'rate': rate(fin['testo'])})
    return out


def rate(testo):
    """'30% ACCONTO … + 40% AL 50% DEL SAL + …' → [(30, 'ACCONTO …'), (40, 'AL 50% DEL SAL'), …].
    Una nuova rata comincia a ogni percentuale che NON segue «AL»/«A» (es. «10% A 30GG 5% A 60GG» = due rate)."""
    out = []
    for p in re.split(r'\s*\+\s*', (testo or '').strip().rstrip(';')):
        pos = [m for m in re.finditer(r'(\d+(?:[.,]\d+)?)\s*%', p)
               if not re.search(r'\b(AL|A)\s*$', p[:m.start()], re.I)]
        if not pos:
            if p.strip():
                out.append((None, p.strip(' .;:')))
            continue
        for k, m in enumerate(pos):
            fine = pos[k + 1].start() if k + 1 < len(pos) else len(p)
            out.append((float(m.group(1).replace(',', '.')), re.sub(r'\s+E$', '', p[m.end():fine].strip(' .;:'))))
    return out


def ammessa(testo, importo, iva=0.10, tab=None):
    t = re.sub(r'\s+', ' ', (testo or '').strip().rstrip(';').upper())
    return any(re.sub(r'\s+', ' ', o['testo'].upper()) == t for o in opzioni(importo, iva, tab))
