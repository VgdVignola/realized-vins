"""VinS Realized · Termini di selezione della libreria atti (energia elettrica e gas). Elenco in dati/libreria-termini.json,
modificabile dal cruscotto (porta 9904). Un atto è pertinente se l'OGGETTO contiene almeno un termine (senza maiuscole/accenti;
i termini brevi come pod, pdr, gas, luce valgono solo come parola intera). Con «tutti» attivo si scarica l'intero archivio."""
import os, re, json, unicodedata
QUI = os.path.dirname(os.path.abspath(__file__)); FILE = os.path.join(QUI, 'dati', 'libreria-termini.json')
DEFAULT = ['efficientamento energetico', 'efficientamento', 'energetic', 'energia elettrica', 'energia', 'pubblica illuminazione', 'illuminazione', 'pod', 'pdr',
           'utenze elettriche', 'utenze', 'mepa', 'consip', 'salvaguardia', 'tutela graduale', 'tutele graduali', 'maggior tutela', 'gas', 'gas naturale', 'metano',
           'luce', 'kwh', 'fornitura elettrica', 'fotovoltaic', 'enel', 'edison', 'a2a', 'hera', 'plenitude', 'engie']


def norm(t):
    return unicodedata.normalize('NFKD', (t or '').lower()).encode('ascii', 'ignore').decode()


def carica():
    try: d = json.load(open(FILE))
    except Exception: d = {}
    return {'termini': d.get('termini') or list(DEFAULT), 'tutti': bool(d.get('tutti', False))}


def salva(termini, tutti):
    t = []
    for x in termini:
        x = (x or '').strip()
        if x and norm(x) not in [norm(y) for y in t]: t.append(x)
    json.dump({'termini': t, 'tutti': bool(tutti)}, open(FILE, 'w'), ensure_ascii=False, indent=1)
    return {'termini': t, 'tutti': bool(tutti)}


def trovati(oggetto, termini):
    o = norm(oggetto); out = []
    for t in termini:
        n = norm(t)
        if not n: continue
        if (len(n) <= 4 and re.search(r'\b' + re.escape(n) + r'\b', o)) or (len(n) > 4 and n in o): out.append(t)
    return out


if __name__ == '__main__':
    print(json.dumps(carica(), ensure_ascii=False))
