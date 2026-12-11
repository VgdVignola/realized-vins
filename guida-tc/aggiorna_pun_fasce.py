#!/usr/bin/env python3
"""
Aggiorna il PUN mensile per fascia (F1, F2, F3) dal sito del GME.
Legge la pagina "Prezzo medio di acquisto per fasce orarie", scarica i PDF dei mesi che mancano,
ne legge i valori in €/MWh e li aggiunge a <cartella fatture>/pun_fasce.json in €/kWh.
I mesi già presenti non si toccano (i dati si aggiungono, non si sostituiscono).

Uso: python3 aggiorna_pun_fasce.py        (oppure dal pulsante nella pagina Offerte della 9003)
"""
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
import fatture_estrai as FE

PAGINA = 'https://gme.mercatoelettrico.org/it-it/Home/Pubblicazioni/PrezzoMedioFasce'
BASE = 'https://gme.mercatoelettrico.org'
MESI = {'gennaio': 1, 'febbraio': 2, 'marzo': 3, 'aprile': 4, 'maggio': 5, 'giugno': 6, 'luglio': 7, 'agosto': 8,
        'settembre': 9, 'ottobre': 10, 'novembre': 11, 'dicembre': 12}


def _scarica(url, timeout=40):
    r = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Realized)'})
    with urllib.request.urlopen(r, timeout=timeout) as f: return f.read()


def leggi_pdf(dati):
    """valori F1, F2, F3 in €/MWh dal PDF del GME (prime tre cifre dopo le etichette F1/F2/F3)"""
    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f: f.write(dati); p = f.name
    try:
        if shutil.which('pdftotext'):
            t = subprocess.run(['pdftotext', '-layout', p, '-'], capture_output=True, text=True, timeout=60).stdout
        else:
            import fitz
            with fitz.open(p) as d: t = '\n'.join(x.get_text() for x in d)
    finally:
        os.unlink(p)
    R = {}
    for f in ('F1', 'F2', 'F3'):
        g = re.search(rf'\b{f}\b[^\d\n]{{0,40}}(\d{{2,3}}[,.]\d{{1,3}})', t)
        if g: R[f] = float(g.group(1).replace(',', '.'))
    return R if len(R) == 3 else None


def aggiorna(cart=None):
    """ritorna (mesi aggiunti, errori)"""
    cart = cart or FE.cartella_fatture(); dest = os.path.join(cart, 'pun_fasce.json')
    D = FE.leggi_json(dest, {}) or {}; D.setdefault('mesi', {})
    noti = set(D['mesi']) | set((FE.leggi_json(os.path.join(FE.MODELLI_BASE, 'pun_fasce.json'), {}) or {}).get('mesi', {}))
    nuovi, err = [], []
    try:
        html = _scarica(PAGINA).decode('utf-8', 'replace')
    except Exception as e:
        return [], [f'pagina del GME non raggiungibile: {e}. Puoi inserire i valori a mano nella pagina Offerte.']
    link = re.findall(r'href="([^"]*Prezzomedioperfasce([A-Za-z]+)(\d{4})\.pdf)"', html, re.I)
    if not link: err.append('nessun PDF trovato nella pagina del GME (forse il sito è cambiato)')
    for url, mese, anno in link:
        m = MESI.get(mese.lower())
        if not m: continue
        k = f'{anno}-{m:02d}'
        if k in noti: continue
        try:
            v = leggi_pdf(_scarica(url if url.startswith('http') else BASE + url))
            if not v: err.append(f'{k}: valori non letti nel PDF'); continue
            if not all(20 < x < 1000 for x in v.values()): err.append(f'{k}: valori fuori scala {v}'); continue
            D['mesi'][k] = {f: round(x / 1000, 5) for f, x in v.items()} | {'fonte': 'GME (automatico)', 'letto': time.strftime('%Y-%m-%d')}
            nuovi.append(k); noti.add(k)
        except Exception as e:
            err.append(f'{k}: {e}')
    if nuovi: FE.scrivi_json(dest, D)
    return sorted(nuovi), err


def aggiungi_a_mano(cart, mese, f1, f2, f3):
    """valori in €/MWh come li pubblica il GME; un mese già presente nel file dati viene sostituito solo se inserito a mano di nuovo"""
    if not re.fullmatch(r'20\d\d-(0[1-9]|1[0-2])', mese or ''): raise ValueError('mese non valido: scrivi AAAA-MM, es. 2026-11')
    v = [FE.num(x) if isinstance(x, str) else x for x in (f1, f2, f3)]
    if any(x is None or not 20 < x < 1000 for x in v): raise ValueError('valori in €/MWh tra 20 e 1000 (es. 115,26)')
    dest = os.path.join(cart, 'pun_fasce.json'); D = FE.leggi_json(dest, {}) or {}; D.setdefault('mesi', {})
    if mese in D['mesi']: D.setdefault('storico', []).append({'mese': mese, **D['mesi'][mese], 'sostituito': time.strftime('%Y-%m-%d %H:%M')})
    D['mesi'][mese] = {'F1': round(v[0] / 1000, 5), 'F2': round(v[1] / 1000, 5), 'F3': round(v[2] / 1000, 5), 'fonte': 'inserito a mano', 'letto': time.strftime('%Y-%m-%d')}
    FE.scrivi_json(dest, D)


if __name__ == '__main__':
    t0 = time.time(); n, e = aggiorna()
    print(f'mesi aggiunti: {", ".join(n) or "nessuno"} · {time.time() - t0:.1f} s')
    for x in e: print('  -', x)
    sys.exit(0)
