"""VinS Realized · Simulazione PUN a consumi invariati.
Domanda: «se i consumi fossero gli stessi, quanto si pagherebbe in più nel 2026 rispetto al 2025 per l'andamento del PUN?».
Modello (trasparente, a RANGE, mai una promessa): Δ€ = Σ_mese spesa2025[mese] × quota_energia × (PUN2026[mese] ÷ PUN2025[mese] − 1).
- spesa = pagamenti SIOPE (lordi IVA, tutto compreso): non sono kWh; la quota energia (parte «materia energia» indicizzata al PUN) è un'ipotesi dichiarata: 40% · 50% · 60%.
- vale SOLO se il contratto è indicizzato al PUN; se è a prezzo fisso l'effetto è nullo fino alla scadenza (il contratto attuale non è noto: si legge sulla bolletta).
- PUN = PUN Index GME baseload, medie mensili da report settimanali (dati/pun-gme.json). Fasce F1/F2/F3 non incluse in questa versione.
- dicembre 2026 = ultimo mese noto (ipotesi). La controprova confronta la variazione reale del SIOPE 2026/2025 con quella attesa."""
import json, os
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
QUOTE = (0.40, 0.50, 0.60)
_PUN = {}

def pun():
    if not _PUN:
        try: _PUN.update(json.load(open(os.path.join(DATI, 'pun-gme.json'))))
        except Exception: _PUN['mensile'] = {}
    return _PUN

def _p(anno, mese): return (pun().get('mensile') or {}).get('%d-%02d' % (anno, mese), {}).get('media')

def medie_annue():
    out = {}
    for a in (2025, 2026):
        v = [m for m in range(1, 13) if _p(a, m)]
        out[a] = {'media': round(sum(_p(a, m) for m in v) / len(v), 1) if v else None, 'mesi': len(v)}
    return out

def simula(E):
    """E = riga energia-comuni del Comune. Restituisce None se mancano i dati"""
    s = (E or {}).get('siope') or {}; s25, s26 = s.get('2025') or {}, s.get('2026') or {}
    tot25 = sum(v for v in s25.values() if v)
    mesi26 = [m for m in range(1, 13) if s26.get('%02d' % m)]
    if not tot25 or not mesi26: return None
    ultimo = max(mesi26); righe = []; base_pm = 0.0; comp = {q: 0.0 for q in QUOTE}
    for m in range(1, ultimo + 1):
        a, b, sp = _p(2025, m), _p(2026, m), s25.get('%02d' % m) or 0
        if not (a and b and sp): continue
        base_pm += sp
        for q in QUOTE: comp[q] += sp * q * (b / a - 1)
    # dicembre (e mesi dopo l'ultimo SIOPE) con l'ultimo PUN noto: ipotesi dichiarata
    ult = next((_p(2026, m) for m in range(12, 0, -1) if _p(2026, m)), None); extra = {q: 0.0 for q in QUOTE}; base_x = 0.0
    for m in range(ultimo + 1, 13):
        a, sp = _p(2025, m), s25.get('%02d' % m) or 0
        if a and ult and sp:
            base_x += sp
            for q in QUOTE: extra[q] += sp * q * (ult / a - 1)
    parz = {q: round(comp[q], 0) for q in QUOTE}; anno = {q: round(comp[q] + extra[q], 0) for q in QUOTE}
    tot26 = sum(s26.get('%02d' % m) or 0 for m in mesi26); same25 = sum(s25.get('%02d' % m) or 0 for m in mesi26)
    real = round((tot26 / same25 - 1) * 100, 1) if same25 else None
    att = {q: round(comp[q] / base_pm * 100, 1) for q in QUOTE} if base_pm else {}
    return {'spesa2025': round(tot25), 'baseGenNov': round(base_pm), 'parziale': parz, 'anno': anno, 'annoPct': {q: round(anno[q] / tot25 * 100, 1) for q in QUOTE},
            'ultimoMese': ultimo, 'realeSiopePct': real, 'attesaPct': att, 'mesiSenzaDati': 12 - len(mesi26)}

def etichetta_contratto(r):
    """verdetto sulla controprova: confronta la variazione reale SIOPE con quella attesa a prezzo indicizzato (quota 50%)"""
    if r.get('realeSiopePct') is None or not r.get('attesaPct'): return ''
    att, real = r['attesaPct'][0.5], r['realeSiopePct']
    if att < 3: return 'Il PUN è rimasto vicino ai livelli 2025: effetto atteso ridotto.'
    if real < att * 0.35: return 'La spesa reale è cresciuta molto meno di quanto indicherebbe il PUN: contratto probabilmente a prezzo fisso o poco indicizzato (da verificare sulla bolletta).'
    if real > att * 1.5: return 'La spesa reale è cresciuta più di quanto indicherebbe il PUN: altri fattori (consumi, nuove utenze, conguagli).'
    return 'La spesa reale è in linea con un contratto indicizzato al PUN.'
