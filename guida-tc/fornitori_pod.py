"""VinS Realized · Fornitori di energia elettrica e POD di un Comune, con tutte le informazioni disponibili.
Fonti: contratti ANAC (CIG/SmartCIG) e atti dell'albo pretorio letti (pilota-fornitori). Un Comune può avere PIÙ fornitori (più POD, lotti, salvaguardia).
POD = codice IT###E########; le LETTURE (consumi, potenze) non sono in nessuna fonte pubblica: compaiono solo se citate nell'oggetto di un atto (es. «da 13 kw a 80 kw»).
Dato letto per regex dall'oggetto = [DA VERIFICARE] sull'atto o sulla bolletta."""
import json, os, re
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati', 'pilota-fornitori')
_POD = re.compile(r'\bIT\s?(\d{3})\s?E\s?(\d{8})\b', re.I)
_KW = re.compile(r'(\d+(?:[.,]\d+)?)\s*kw', re.I)
_GAS = re.compile(r'\bgas\b|metano|\bPDR\b|punto di riconsegna', re.I)
_PDR = re.compile(r'\bPDR\W{0,8}(\d{14})\b', re.I)
_SALV = re.compile(r'salvaguardia|ultima istanza', re.I)
_IDX = {}

def pilota(ipa):
    if not _IDX:
        try: _IDX.update({f.lower(): f for f in os.listdir(DATI)})
        except Exception: pass
    f = _IDX.get(str(ipa).lower() + '.json')
    try: return json.load(open(os.path.join(DATI, f))) if f else None
    except Exception: return None

def _chiave(n):
    n = re.sub(r'[^a-z0-9 ]', ' ', str(n or '').lower())
    n = re.sub(r'\b(spa|s p a|srl|s r l|ditta|societa|energia|energie)\b', ' ', n)
    return ' '.join(n.split()) or str(n or '').strip().lower()

def fornitori(E, P, tipo='elettrica'):
    """tipo: elettrica | gas"""
    F = {}
    def f(nome):
        k = _chiave(nome) or 'non indicato'
        return F.setdefault(k, {'nome': str(nome or '').strip() or 'Non indicato', 'anac': [], 'albo': [], 'ambiti': set()})
    for c in (E or {}).get('contratti') or []:
        if tipo == 'gas':
            if not _GAS.search(str(c.get('oggetto', '')) + ' ' + str(c.get('cpv', ''))): continue
        elif c.get('categoria') != 'Fornitura energia elettrica' or _GAS.search(str(c.get('oggetto', ''))) and not re.search(r'elettric', str(c.get('oggetto', '')), re.I): continue
        r = f(c.get('fornitore'))
        if any(a['cig'] == c.get('cig') and a['importo'] == c.get('importo') and a['data'] == c.get('data') for a in r['anac']): continue      # CIG ripetuto
        r['anac'].append({k: c.get(k, '') for k in ('cig', 'data', 'importo', 'procedura', 'oggetto', 'stato', 'esito', 'centroCosto', 'durataGiorni', 'scadenzaStimata', 'consip', 'accordoQuadro', 'tipo')})
        if c.get('consip') or c.get('accordoQuadro'): r['ambiti'].add('Consip / accordo quadro')
        if _SALV.search(json.dumps(c, ensure_ascii=False)): r['ambiti'].add('Salvaguardia')
    for x in ((P or {}).get('fornitori') or {}).get('gas' if tipo == 'gas' else 'energia_elettrica') or []:
        if x.get('fonte') == 'anac': continue                       # già sopra
        r = f(x.get('fornitore')); r['albo'].append({'data': (x.get('atto') or {}).get('data') or x.get('dal') or '', 'oggetto': (x.get('atto') or {}).get('oggetto', ''), 'numero': (x.get('atto') or {}).get('numero', ''),
                                                       'responsabile': x.get('responsabile') or '', 'ufficio': x.get('ufficio') or '', 'stato': x.get('stato') or '', 'ambito': x.get('ambito') or ''})
        if x.get('ambito'): r['ambiti'].add(str(x['ambito']))
        if _SALV.search(json.dumps(x, ensure_ascii=False)): r['ambiti'].add('Salvaguardia')
    out = []
    for r in F.values():
        date = sorted([d for d in [a['data'] for a in r['anac']] + [re.sub(r'(\d\d)/(\d\d)/(\d{4})', r'\3-\2-\1', a['data']) for a in r['albo']] if d])
        tot = 0.0
        for a in r['anac']:
            try: tot += float(a['importo'] or 0)
            except ValueError: pass
        out.append({**r, 'ambiti': sorted(r['ambiti']), 'primo': date[0] if date else '', 'ultimo': date[-1] if date else '', 'importoAnac': round(tot, 2), 'nAtti': len(r['anac']) + len(r['albo'])})
    out.sort(key=lambda r: r['ultimo'], reverse=True)
    return out

def pod(E, P):
    """POD citati negli atti: {codice: [riferimenti]} + potenze"""
    P_ = {}
    def agg(testo, fonte, data, forn, rif):
        for m in _POD.finditer(testo or ''):
            cod = 'IT%sE%s' % (m.group(1), m.group(2)); kw = _KW.findall(testo or '')
            P_.setdefault(cod, []).append({'fonte': fonte, 'data': data, 'fornitore': forn, 'rif': rif, 'kw': kw, 'oggetto': (testo or '')[:220]})
    for c in (E or {}).get('contratti') or []:
        agg(c.get('oggetto'), 'ANAC', c.get('data', ''), c.get('fornitore', ''), 'CIG ' + str(c.get('cig', '')))
    for cat, lista in ((P or {}).get('fornitori') or {}).items():
        for x in lista or []:
            a = x.get('atto') or {}
            if x.get('fonte') != 'anac': agg(a.get('oggetto'), 'Albo pretorio', a.get('data', ''), x.get('fornitore', ''), 'atto n. %s' % a.get('numero', '') if a.get('numero') else 'atto albo')
    return P_


def pdr(E, P):
    """PDR (gas, 14 cifre) citati negli atti"""
    R = {}
    def agg(testo, fonte, data, forn, rif):
        for m in _PDR.finditer(testo or ''):
            R.setdefault(m.group(1), []).append({'fonte': fonte, 'data': data, 'fornitore': forn, 'rif': rif, 'oggetto': (testo or '')[:220]})
    for c in (E or {}).get('contratti') or []:
        agg(c.get('oggetto'), 'ANAC', c.get('data', ''), c.get('fornitore', ''), 'CIG ' + str(c.get('cig', '')))
    for x in ((P or {}).get('fornitori') or {}).get('gas') or []:
        a = x.get('atto') or {}
        if x.get('fonte') != 'anac': agg(a.get('oggetto'), 'Albo pretorio', a.get('data', ''), x.get('fornitore', ''), 'atto albo')
    return R
