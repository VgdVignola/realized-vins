#!/usr/bin/env python3
"""Stato finanziario dei Comuni (dissesto / riequilibrio) dalla Relazione della Corte dei conti
(Sez. Autonomie, delibera 15/2026, dati al 31/12/2025, fonte Ca' Foscari e Ministero dell'Interno).
Solo script, nessun modello. Uscita: dati/stato-finanziario-comuni.json {chiave 'REGIONE|nome normalizzato': {...}}"""
import re, json, os, sys, unicodedata
QUI = os.path.dirname(os.path.abspath(__file__))
TXT = os.path.join(QUI, '..', 'fonti-ufficiali', 'dissesto', 'cc.txt')
OUT = os.path.join(QUI, 'dati', 'stato-finanziario-comuni.json')
PREF = {'SIC': 'Sicilia', 'CAL': 'Calabria', 'CAM': 'Campania', 'PUG': 'Puglia', 'ABR': 'Abruzzo', 'MOL': 'Molise', 'BAS': 'Basilicata',
        'LAZ': 'Lazio', 'UMB': 'Umbria', 'MAR': 'Marche', 'TOS': 'Toscana', 'LOM': 'Lombardia', 'PIE': 'Piemonte', 'LIG': 'Liguria',
        'ER': 'Emilia-Romagna', 'VEN': 'Veneto', 'SAR': 'Sardegna', 'FVG': 'Friuli-Venezia Giulia', 'TAA': 'Trentino-Alto Adige', 'VDA': 'Valle d’Aosta'}

EXTRA = [('Toscana', 'Villafranca in Lunigiana', 'dissesto', '2024'),
         ('Veneto', 'Santo Stefano di Cadore', 'riequilibrio', '2021'),
         ('Trentino-Alto Adige', 'Campo Tures', 'riequilibrio', '2017'),
         ('Campania', 'Somma Vesuviana', 'dissesto', '2026')]   # dissesto dichiarato nel 2026 (citato nella relazione)

ALIAS = {'Gioiosa Ionica': 'Gioiosa Jonica', 'Capaccio Paestum': 'Capaccio', 'Berenguardo': 'Bereguardo',
         'Santa Domenica Talao': 'Santa Domenica di Talao'}

def norm(s):
    s = unicodedata.normalize('NFKD', s.replace('’', "'")).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z]', '', s)

def proc(tok):
    t = tok.strip().lower()
    if t in ('d', 'd*') or t.startswith('dissest'): return 'dissesto'
    if t in ('r', 'r*') or t.startswith('riequil') or 'patto' in t: return 'riequilibrio'
    return None

def main():
    L = open(TXT, encoding='utf-8').read().split('\n')
    out, tab = {}, None
    for riga in L:
        m = re.search(r'Tabella ([A-Z]{2,3})/(\w+) – (.*)', riga)
        if m:
            tit = m.group(3).lower()
            attiva = ('attiv' in tit and 'attivato' not in tit and 'attivate' not in tit and 'non attive' not in tit) or 'riepilogo delle crisi' in tit
            tab = (PREF.get(m.group(1)), tit) if attiva and PREF.get(m.group(1)) else None
            continue
        if tab is None: continue
        if riga.strip().startswith('Fonte'): tab = None; continue
        c = re.split(r'\s{2,}', riga.strip())
        if len(c) < 3 or not re.match(r"^[A-ZÀ-Ü][\w’'À-ÿ .\-]+$", c[0]) or c[0].lower() in ('comune', 'totale'): continue
        p = next((proc(x) for x in c[1:] if proc(x)), None)
        anno = next((x for x in c[1:] if re.fullmatch(r'(19|20)\d\d', x)), None)
        if 'riepilogo' in tab[1]:   # Umbria, Marche, Toscana: righe con «Concluso» vanno escluse
            if re.search(r'conclus|chius', riga, re.I): continue
            p = p or ('dissesto' if re.search(r'\bD\b', riga) else 'riequilibrio' if re.search(r'\bR\b', riga) else None)
        if not p: continue
        c[0] = re.sub(r'\s+[A-Z]{2}$', '', c[0])
        if len(c[0]) <= 2: continue
        if not anno:
            ya = re.findall(r'((?:19|20)\d\d) - [DR]', riga); anno = ya[-1] if ya else None
        if 'patto' in riga.lower(): p = 'riequilibrio'
        if c[0] in ('Provincia',): continue
        c[0] = ALIAS.get(c[0], c[0])
        k = tab[0] + '|' + norm(c[0])
        out[k] = {'nome': c[0], 'regione': tab[0], 'stato': p, 'anno': anno, 'patto': 'patto' in riga.lower(),
                  'fonte': 'Corte dei conti, Sez. Autonomie, delib. 15/2026 (dati al 31/12/2025)'}
    # righe a più livelli o citate solo nel testo della relazione (verificate a mano il 26/11/2026)
    for reg, nome, st, an in EXTRA:
        out[reg + '|' + norm(nome)] = {'nome': nome, 'regione': reg, 'stato': st, 'anno': an, 'patto': False,
                                       'fonte': 'Corte dei conti, Sez. Autonomie, delib. 15/2026 (dati al 31/12/2025), testo'}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, 'w'), ensure_ascii=False, indent=1)
    from collections import Counter
    print(len(out), Counter((v['regione'], v['stato']) for v in out.values()))

if __name__ == '__main__': main()
