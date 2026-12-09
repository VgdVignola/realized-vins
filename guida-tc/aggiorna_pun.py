"""VinS Realized · Aggiornamento automatico del PUN dai report settimanali GME (Mercato del Giorno Prima). Nessun modello di linguaggio.
Scarica i report delle settimane mancanti, legge Baseload e Picco con pdftotext e ricalcola le medie mensili in dati/pun-gme.json.
URL: .../AAAAMMGGMGPreportsettimanaleNN.pdf (AAAAMMGG = lunedì; NN di solito = settimana ISO − 1: si provano anche le varianti).
Uso: python3 aggiorna_pun.py"""
import json, os, re, datetime, subprocess, tempfile
QUI = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(QUI, 'dati', 'pun-gme.json')
BASE = 'https://www.mercatoelettrico.org/Portals/0/Documents/it-IT/'
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36'
P = json.load(open(F)); S = {s['lunedi']: s for s in P.get('settimane', [])}
num = lambda t: float(t.replace('.', '').replace(',', '.'))
def leggi(lun):
    iso = lun.isocalendar()[1]
    for nn in (iso - 1, iso, iso - 2, iso + 1):
        if nn <= 0: continue
        url = f'{BASE}{lun.strftime("%Y%m%d")}MGPreportsettimanale{nn:02d}.pdf'
        with tempfile.NamedTemporaryFile(suffix='.pdf') as t:
            if subprocess.run(['curl', '-sfL', '-A', UA, '--max-time', '60', url, '-o', t.name]).returncode != 0: continue
            if not open(t.name, 'rb').read(5).startswith(b'%PDF'): continue
            tx = subprocess.run(['pdftotext', '-layout', t.name, '-'], capture_output=True, text=True).stdout
        b = re.search(r'^\s*Baseload\s+([\d.]+,\d+)', tx, re.M); p = re.search(r'^\s*Picco\s+([\d.]+,\d+)', tx, re.M)
        if b: return {'lunedi': lun.isoformat(), 'baseload': num(b.group(1)), 'picco': num(p.group(1)) if p else None, 'url': url}
    return None
oggi = datetime.date.today()
lun = max((datetime.date.fromisoformat(k) for k in S), default=datetime.date(2025, 1, 6)) + datetime.timedelta(days=7)
nuove = 0
while lun + datetime.timedelta(days=7) <= oggi:           # il report esce a settimana conclusa
    r = leggi(lun)
    if r: S[r['lunedi']] = r; nuove += 1; print('settimana', r['lunedi'], r['baseload'])
    else: print('report non trovato', lun)
    lun += datetime.timedelta(days=7)
# medie mensili pesate sui giorni coperti
M = {}
for s in S.values():
    d0 = datetime.date.fromisoformat(s['lunedi'])
    for i in range(7):
        g = d0 + datetime.timedelta(days=i); k = g.strftime('%Y-%m'); M.setdefault(k, []).append(s['baseload'])
import calendar
P['mensile'] = {k: {'media': round(sum(v) / len(v), 2), 'giorni': len(v), 'giorniMese': calendar.monthrange(int(k[:4]), int(k[5:]))[1]} for k, v in sorted(M.items())}
P['settimane'] = [S[k] for k in sorted(S)]; P['letto'] = oggi.isoformat()
json.dump(P, open(F, 'w'), ensure_ascii=False, indent=1)
print('fatto', nuove, 'settimane nuove · ultima', P['settimane'][-1]['lunedi'])
