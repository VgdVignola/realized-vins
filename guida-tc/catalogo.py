"""Catalogo delle lavorazioni (Tools/calcolatore-preventivi/CATALOGO-LAVORAZIONI.md).

Legge il file Markdown scritto a mano da Vincenzo e lo restituisce come dati:
parametri di calcolo, materiali, macrocategorie -> sottocategorie -> lavorazioni -> fasi.
Il compilatore delle offerte lo usa per l'elenco delle lavorazioni (raggruppate per
macrocategoria) e per la sezione Calcolo, che sostituisce il file xlsx.
Le formule del calcolo stanno in moduli-offerte.js (Calcolo), uguali a quelle dell'xlsx.
"""
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.abspath(os.path.join(BASE, '..', '..', '..', 'Tools', 'calcolatore-preventivi', 'CATALOGO-LAVORAZIONI.md'))

# nome del parametro nel file -> chiave usata dal calcolo
PARAMETRI = {
    'costo giornaliero per operaio': 'costoOperaio',
    'persone per squadra': 'persone',
    'prezzo giornata squadra al cliente': 'prezzoSquadra',
    'cantierizzazione: prezzo per ancoraggio': 'prezzoAncoraggio',
    'cantierizzazione: costo interno per ancoraggio': 'costoAncoraggio',
    'marginalità minima': 'margineMinimo',
}
SEZIONI_FISSE = ('Parametri', 'Materiali', 'Guida difficoltà', 'Consuntivi', 'Regole di calcolo', 'Indice', 'Changelog')
CAMPI = {
    'unità': 'unita', 'come si misura': 'misura', 'calcolo': 'calcolo',
    'prezzo cliente €/unità': 'prezzo', 'costo extra €/unità': 'costoExtra',
    'resa squadra unità/giorno': 'resa', 'fusto': 'fusto', 'materiali': 'materiali',
    'regola': 'regola', 'fonte': 'fonte', 'note': 'note', 'stato': 'stato',
}


def numero(x):
    """'1.250,50' / '0,55' / '12.5' -> float; vuoto o testo -> None"""
    s = str(x or '').strip().replace('€', '').replace(' ', '')
    if not s:
        return None
    if ',' in s:
        s = s.replace('.', '').replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return None


def _celle(riga):
    return [c.strip() for c in riga.strip().strip('|').split('|')]


def _fusto(testo):
    """'copertura 10 · prezzo cliente € 180 · costo € ' -> dict"""
    out = {}
    for chiave, rx in (('copertura', r'copertura\s*([\d.,]*)'), ('prezzo', r'prezzo cliente\s*€?\s*([\d.,]*)'), ('costo', r'(?<!\w)costo\s*€?\s*([\d.,]*)')):
        m = re.search(rx, testo or '')
        out[chiave] = numero(m.group(1)) if m else None
    return out


def _materiali(testo):
    """'Geolite × 0.3; Rasobuild Eco Top × 1' -> [{nome, coefficiente}]"""
    out = []
    for parte in (testo or '').split(';'):
        if not parte.strip():
            continue
        nome, _, coeff = parte.partition('×')
        out.append({'nome': nome.strip(), 'coefficiente': numero(coeff) if coeff.strip() else 1.0})
    return out


def leggi(percorso=FILE):
    if not os.path.exists(percorso):
        return {'errore': 'Catalogo non trovato: ' + percorso, 'lavorazioni': [], 'macro': []}
    righe = open(percorso, encoding='utf-8').read().split('\n')
    versione = next((r.split(':', 1)[1].strip() for r in righe[:12] if r.startswith('versione:')), '')
    parametri, materiali, macro, difficolta, consuntivi, regole = {}, [], [], [], [], []
    sezione, m_cor, s_cor, l_cor, in_fasi = '', None, None, None, False
    for r in righe:
        if r.startswith('## '):
            sezione = r[3:].strip()
            m_cor = s_cor = l_cor = None
            in_fasi = False
            if sezione not in SEZIONI_FISSE:
                m_cor = {'nome': sezione, 'sotto': []}
                macro.append(m_cor)
            continue
        if sezione == 'Parametri' and r.startswith('|') and not r.startswith('|---'):
            c = _celle(r)
            k = PARAMETRI.get(c[0].lower())
            if k:
                parametri[k] = numero(c[1])
            continue
        if sezione == 'Materiali' and r.startswith('|') and not r.startswith('|---'):
            c = _celle(r) + [''] * 8
            if c[0] == 'Materiale':
                continue
            consumo, q, costo = numero(c[3]), numero(c[5]), numero(c[6])
            materiali.append({'nome': c[0], 'marca': c[1], 'unita': c[2], 'consumo': consumo, 'unitaConsumo': c[4],
                              'confQuantita': q, 'confCosto': costo, 'note': c[7],
                              'costoUnita': (consumo * costo / q) if consumo and costo and q else None})
            continue
        if sezione == 'Guida difficoltà' and r.startswith('|') and not r.startswith('|---'):
            c = _celle(r)
            if c[0] != 'Valore':
                difficolta.append({'valore': numero(c[0]), 'quando': c[1] if len(c) > 1 else ''})
            continue
        if sezione == 'Consuntivi' and r.startswith('|') and not r.startswith('|---'):
            c = _celle(r) + [''] * 8
            if c[0] != 'Data fine' and c[2]:
                q, d, gp, gr = numero(c[3]), numero(c[4]) or 1, numero(c[5]), numero(c[6])
                consuntivi.append({'data': c[0], 'cantiere': c[1], 'lavorazione': c[2], 'quantita': q, 'difficolta': d,
                                   'giorniPrevisti': gp, 'giorniReali': gr, 'note': c[7],
                                   'resaReale': (q / gr * d) if q and gr else None,
                                   'scarto': ((gr - gp) / gp) if gp and gr else None})
            continue
        if sezione == 'Regole di calcolo' and r.startswith('- '):
            regole.append(r[2:].strip())
            continue
        if not m_cor:
            continue
        if r.startswith('### '):
            s_cor = {'nome': r[4:].strip(), 'sito': [], 'lavorazioni': []}
            m_cor['sotto'].append(s_cor)
            l_cor, in_fasi = None, False
        elif r.startswith('#### ') and s_cor is not None:
            l_cor = {'titolo': r[5:].strip(), 'macro': m_cor['nome'], 'sotto': s_cor['nome'], 'fasi': []}
            s_cor['lavorazioni'].append(l_cor)
            in_fasi = False
        elif r.strip() == 'Fasi:' and l_cor:
            in_fasi = True
        elif in_fasi and l_cor and re.match(r'^- \[[ xX]\]', r):
            t = r[6:].strip()
            m = re.search(r'\s*\[(\d+)\]\s*$', t)
            offerte = int(m.group(1)) if m else None
            t = t[:m.start()].strip() if m else t
            bozza = t.endswith('(bozza)')
            t = re.sub(r'\s*\((bozza|da scrivere)\)\s*$', '', t)
            if t.replace('_', '').strip():
                l_cor['fasi'].append({'testo': t, 'tipo': r[3] in 'xX', 'offerte': offerte, 'bozza': bozza})
        elif r.startswith('- sito:') and s_cor is not None and not l_cor:
            m = re.match(r'- sito:\s*\[([^\]]+)\]\(([^)]+)\)', r)
            if m:
                s_cor['sito'].append({'titolo': m.group(1), 'url': m.group(2)})
        elif l_cor and not in_fasi and r.startswith('- ') and ':' in r:
            k, _, val = r[2:].partition(':')
            k = CAMPI.get(k.strip().lower())
            if k:
                l_cor[k] = val.strip()
    lav = []
    for m in macro:
        for s in m['sotto']:
            for x in s['lavorazioni']:
                x['unita'] = (x.get('unita') or '').lower()
                x['prezzo'] = numero(x.get('prezzo'))
                x['costoExtra'] = numero(x.get('costoExtra'))
                x['resaStimata'] = numero(x.get('resa'))
                reali = [c['resaReale'] for c in consuntivi if c['lavorazione'].upper() == x['titolo'].upper() and c['resaReale']]
                x['consuntivi'] = len(reali)
                x['resaReale'] = sum(reali) / len(reali) if reali else None
                x['resa'] = x['resaReale'] if len(reali) >= 3 else x['resaStimata']      # come RESA USATA dell'xlsx
                x['fusto'] = _fusto(x.get('fusto'))
                x['materiali'] = _materiali(x.get('materiali'))
                lav.append(x)
    return {'versione': versione, 'file': percorso, 'parametri': parametri, 'materiali': materiali,
            'difficolta': difficolta, 'consuntivi': consuntivi, 'regole': regole,
            'registro': _registro(righe),
            'macro': [{'nome': m['nome'], 'sotto': [{'nome': s['nome'], 'sito': s['sito'],
                       'lavorazioni': [x['titolo'] for x in s['lavorazioni']]} for s in m['sotto']]} for m in macro],
            'lavorazioni': lav}


def _registro(righe):
    out, dentro = [], False
    for r in righe:
        if r.startswith('## '):
            dentro = r[3:].strip() == 'Changelog'
        elif dentro and r.startswith('|') and not r.startswith('|---'):
            c = _celle(r)
            if c[0] != 'Versione' and len(c) >= 3:
                out.append({'versione': c[0], 'data': c[1], 'modifica': c[2]})
    return out


# ------------------------------------------------------------------ scrittura
# Ogni modifica dalla dashboard riscrive solo la parte toccata, alza la versione
# (terza cifra) e aggiunge una riga al Changelog. Il resto del file resta com'e'.
import threading
import time
_LOCK = threading.Lock()
PARAMETRI_NOMI = {v: k for k, v in PARAMETRI.items()}


def _num_testo(x):
    """numero -> testo con la virgola ('0,55', '1300'); vuoto resta vuoto"""
    if x is None or str(x).strip() == '':
        return ''
    n = numero(x)
    if n is None:
        return str(x).strip()
    return ('%g' % n).replace('.', ',')


def _pulito(x, n=2000):
    return re.sub(r'[\r\n|]+', ' ', str(x or '')).strip()[:n]


def _salva(righe, cosa):
    testo = '\n'.join(righe)
    m = re.search(r'^versione:\s*(\d+)\.(\d+)\.(\d+)', testo, re.M)
    nuova = '%s.%s.%d' % (m.group(1), m.group(2), int(m.group(3)) + 1) if m else '0.3.1'
    oggi = time.strftime('%Y-%m-%d')
    testo = re.sub(r'^versione:.*$', 'versione: ' + nuova, testo, count=1, flags=re.M)
    testo = re.sub(r'^data:.*$', 'data: ' + oggi, testo, count=1, flags=re.M)
    testo = testo.rstrip('\n') + '\n| %s | %s | %s (dalla dashboard) |\n' % (nuova, oggi, _pulito(cosa, 300))
    tmp = FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        fh.write(testo)
    os.replace(tmp, FILE)
    return nuova


def _righe():
    return open(FILE, encoding='utf-8').read().rstrip('\n').split('\n')


def _sezione(righe, nome):
    """(inizio, fine) delle righe della sezione '## nome' (fine esclusa)"""
    i = next((k for k, r in enumerate(righe) if r.strip() == '## ' + nome), None)
    if i is None:
        return None, None
    j = next((k for k in range(i + 1, len(righe)) if righe[k].startswith('## ')), len(righe))
    return i, j


def salva_parametro(chiave, valore):
    nome = PARAMETRI_NOMI.get(chiave)
    if not nome:
        return {'errore': 'Parametro sconosciuto'}
    with _LOCK:
        righe = _righe()
        i, j = _sezione(righe, 'Parametri')
        for k in range(i, j):
            c = _celle(righe[k]) if righe[k].startswith('|') else []
            if c and c[0].lower() == nome:
                c[1] = _num_testo(valore)
                righe[k] = '| ' + ' | '.join(c) + ' |'
                v = _salva(righe, 'Parametro «%s» = %s' % (c[0], c[1] or 'vuoto'))
                return {'ok': True, 'versione': v}
    return {'errore': 'Parametro non trovato nel file'}


def salva_materiale(d, originale=''):
    """d: nome, marca, unita, consumo, unitaConsumo, confQuantita, confCosto, note"""
    nome = _pulito(d.get('nome'), 120)
    if not nome:
        return {'errore': 'Serve il nome del materiale'}
    riga = '| ' + ' | '.join([nome, _pulito(d.get('marca'), 60), _pulito(d.get('unita'), 20), _num_testo(d.get('consumo')),
                              _pulito(d.get('unitaConsumo'), 20), _num_testo(d.get('confQuantita')), _num_testo(d.get('confCosto')),
                              _pulito(d.get('note'), 300)]) + ' |'
    with _LOCK:
        righe = _righe()
        i, j = _sezione(righe, 'Materiali')
        cerca = (originale or nome).lower()
        k = next((k for k in range(i, j) if righe[k].startswith('|') and _celle(righe[k])[0].lower() == cerca), None)
        if k is None:
            ultima = max(k for k in range(i, j) if righe[k].startswith('|'))
            righe.insert(ultima + 1, riga)
            cosa = 'Nuovo materiale «%s»' % nome
        else:
            righe[k] = riga
            cosa = 'Materiale «%s» aggiornato' % nome
        return {'ok': True, 'versione': _salva(righe, cosa)}


def aggiungi_consuntivo(d):
    lav = _pulito(d.get('lavorazione'), 160)
    if not lav or not numero(d.get('quantita')) or not numero(d.get('giorniReali')):
        return {'errore': 'Servono lavorazione, quantità e giorni reali'}
    riga = '| ' + ' | '.join([_pulito(d.get('data'), 10) or time.strftime('%Y-%m-%d'), _pulito(d.get('cantiere'), 120), lav,
                              _num_testo(d.get('quantita')), _num_testo(d.get('difficolta')) or '1', _num_testo(d.get('giorniPrevisti')),
                              _num_testo(d.get('giorniReali')), _pulito(d.get('note'), 300)]) + ' |'
    with _LOCK:
        righe = _righe()
        i, j = _sezione(righe, 'Consuntivi')
        ultima = max(k for k in range(i, j) if righe[k].startswith('|'))
        righe.insert(ultima + 1, riga)
        return {'ok': True, 'versione': _salva(righe, 'Consuntivo «%s» %s' % (lav, _pulito(d.get('cantiere'), 60)))}


def _blocco(d):
    """testo del blocco '#### TITOLO' di una lavorazione"""
    f = d.get('fusto') or {}
    out = ['#### ' + _pulito(d['titolo'], 160).upper(), '',
           '- unità: ' + _pulito(d.get('unita'), 20),
           '- come si misura: ' + _pulito(d.get('misura'), 400),
           '- calcolo: ' + (_pulito(d.get('calcolo'), 40) or 'a misura'),
           '- prezzo cliente €/unità: ' + _num_testo(d.get('prezzo')),
           '- costo extra €/unità: ' + _num_testo(d.get('costoExtra')),
           '- resa squadra unità/giorno: ' + _num_testo(d.get('resaStimata', d.get('resa')))]
    if any(str(f.get(k) or '').strip() for k in ('copertura', 'prezzo', 'costo')):
        out.append('- fusto: copertura %s · prezzo cliente € %s · costo € %s' % (_num_testo(f.get('copertura')), _num_testo(f.get('prezzo')), _num_testo(f.get('costo'))))
    mats = d.get('materiali') or []
    out.append('- materiali: ' + '; '.join('%s × %s' % (_pulito(m.get('nome'), 120), _num_testo(m.get('coefficiente')) or '1') for m in mats if str(m.get('nome') or '').strip()))
    for k, etich in (('regola', 'regola'), ('fonte', 'fonte'), ('note', 'note')):
        if str(d.get(k) or '').strip():
            out.append('- %s: %s' % (etich, _pulito(d.get(k), 400)))
    fasi = [x for x in d.get('fasi') or [] if str(x.get('testo') or '').strip()]
    out.append('- stato: ' + (_pulito(d.get('stato'), 20) or ('attiva' if fasi else 'da definire')))
    out += ['', 'Fasi:', '']
    for x in fasi:
        out.append('- [%s] %s%s%s' % ('x' if x.get('tipo') else ' ', _pulito(x['testo'], 2000),
                                      ' (bozza)' if x.get('bozza') else '', ' [%d]' % x['offerte'] if x.get('offerte') else ''))
    if not fasi:
        out.append('- [ ] ____ (da scrivere)')
    return out + ['']


def salva_lavorazione(d, originale=''):
    """nuova lavorazione (processo produttivo) o modifica di una esistente; macro e sottocategoria
    si creano se mancano. d: titolo, macro, sotto, unita, misura, calcolo, prezzo, costoExtra, resa,
    fusto{copertura,prezzo,costo}, materiali[{nome,coefficiente}], regola, fonte, note, stato, fasi[{testo,tipo,bozza,offerte}]"""
    titolo = _pulito(d.get('titolo'), 160).upper()
    if not titolo:
        return {'errore': 'Serve il titolo della lavorazione'}
    macro, sotto = _pulito(d.get('macro'), 80), _pulito(d.get('sotto'), 80)
    with _LOCK:
        righe = _righe()
        vecchio = (originale or '').strip().upper()
        esiste = next((k for k, r in enumerate(righe) if r.startswith('#### ') and r[5:].strip().upper() == (vecchio or titolo)), None)
        if vecchio and esiste is None:
            return {'errore': 'Lavorazione «%s» non trovata nel catalogo' % originale}
        if not vecchio and esiste is not None:
            return {'errore': 'Esiste già una lavorazione «%s»' % titolo}
        blocco = _blocco(dict(d, titolo=titolo))
        if esiste is not None:
            fine = next((k for k in range(esiste + 1, len(righe)) if righe[k].startswith(('#### ', '### ', '## '))), len(righe))
            righe[esiste:fine] = blocco
            return {'ok': True, 'versione': _salva(righe, 'Lavorazione «%s» aggiornata' % titolo)}
        if not macro or not sotto:
            return {'errore': 'Scegli macrocategoria e sottocategoria'}
        mi, mj = _sezione(righe, macro)
        if mi is None:                                   # macrocategoria nuova: prima del Changelog
            ci = next((k for k, r in enumerate(righe) if r.strip() == '## Changelog'), len(righe))
            righe[ci:ci] = ['## ' + macro, '']
            mi, mj = _sezione(righe, macro)
        si = next((k for k in range(mi, mj) if righe[k].strip() == '### ' + sotto), None)
        if si is None:
            righe[mj:mj] = ['### ' + sotto, '']
            mi, mj = _sezione(righe, macro)
            si = next(k for k in range(mi, mj) if righe[k].strip() == '### ' + sotto)
        sj = next((k for k in range(si + 1, mj) if righe[k].startswith('### ')), mj)
        # via il segnaposto «Nessuna lavorazione ancora»
        righe[si:sj] = [r for r in righe[si:sj] if not r.startswith('_Nessuna lavorazione ancora')]
        mi, mj = _sezione(righe, macro)
        sj = next((k for k in range(si + 1, mj) if righe[k].startswith('### ')), mj)
        righe[sj:sj] = blocco
        return {'ok': True, 'versione': _salva(righe, 'Nuova lavorazione «%s» in %s › %s' % (titolo, macro, sotto))}
