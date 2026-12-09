"""VinS Realized · Come compra un Comune (dai CIG/SmartCIG ANAC 2023–2025 su energia, gas, illuminazione) e come rivolgersi.
Regole (D.Lgs. 36/2023): art. 50 c.1 lett. b) affidamento diretto di servizi/forniture sotto 140.000 € (lavori < 150.000 €);
art. 62 c.1: sotto 140.000 € (servizi/forniture) e 500.000 € (lavori) ogni stazione appaltante procede da sola anche se NON qualificata;
sopra, serve la qualificazione ANAC oppure una centrale di committenza / soggetto aggregatore (CUC, Unione, So.Re.Sa., Consip).
Energia elettrica e gas: DL 95/2012 art. 1 c. 7 → convenzioni Consip/centrali regionali, deroga solo con prezzi inferiori almeno del 2%.
La qualificazione del singolo Comune NON è nei dati: verificarla sull'elenco ANAC delle stazioni appaltanti qualificate."""
import re
SOGLIA = 140000
CANALI = {
  'diretto':  {'nome': 'Affidamento diretto', 'bordo': 'continuo spesso nero',
               'come': 'Compra da solo con affidamenti diretti: proporre l’incarico sotto 140.000 € (art. 50 c.1 lett. b D.Lgs. 36/2023) al responsabile del settore/RUP; serve determina con CIG.'},
  'consip':   {'nome': 'Consip / convenzione', 'bordo': 'doppio',
               'come': 'Aderisce a convenzioni Consip o accordi quadro: puntare su controllo fatture, verifica prezzi della convenzione e deroga (−2%, DL 95/2012 art. 1 c. 7); servizio di analisi comunque affidabile direttamente sotto 140.000 €.'},
  'gara':     {'nome': 'Gare / CUC', 'bordo': 'tratteggiato',
               'come': 'Usa gare (aperte, negoziate) o una centrale unica di committenza: parlare con il RUP e con la CUC/Unione; sopra 140.000 € serve stazione appaltante qualificata.'},
  'nessuno':  {'nome': 'Nessun CIG energia', 'bordo': 'puntinato grigio',
               'come': 'Nessun CIG su energia 2023–2025: contratto vecchio in proroga, salvaguardia o acquisto tramite altra stazione appaltante. Prima domanda: chi è il fornitore e con quale atto.'},
}
def profilo(e):
    L = (e or {}).get('contratti') or []
    ad = [c for c in L if c['procedura'].startswith('AFFIDAMENTO DIRETTO') and 'ACCORDO QUADRO' not in c['procedura']]
    cv = [c for c in L if c.get('consip') or 'ACCORDO QUADRO' in c['procedura'] or c.get('accordoQuadro')]
    ga = [c for c in L if re.search(r'APERTA|NEGOZIATA|RISTRETTA|GARA|DINAMICO|FASE UNICA', c['procedura'])]
    cuc = [c for c in L if re.search(r'CENTRALE UNICA|\bCUC\b|UNIONE', c.get('centroCosto', ''), re.I)]
    ee = [c for c in L if c['categoria'] == 'Fornitura energia elettrica']
    if not L: k = 'nessuno'
    elif cv and any(c in cv for c in ee): k = 'consip'          # l'energia la prende in convenzione
    elif ga or cuc: k = 'gara' if len(ga) + len(cuc) >= len(ad) / 3 else 'diretto'
    elif ad: k = 'diretto'
    else: k = 'consip' if cv else 'nessuno'
    imp = lambda c: float(c.get('importo') or 0)
    return {'canale': k, 'canaleNome': CANALI[k]['nome'], 'comeRivolgersi': CANALI[k]['come'], 'bordo': CANALI[k]['bordo'],
            'nAffDiretti': len(ad), 'maxAffDiretto': max([imp(c) for c in ad] or [0]), 'nConvenzioni': len(cv), 'nGare': len(ga), 'cuc': bool(cuc),
            'stazioniCUC': sorted({c['centroCosto'] for c in cuc})[:3]}

# ---- Qualificazione ANAC (dati/anac-qualificazione.json, da anac_qualificazione.py)
import json as _json, os as _os
_Q = None
LIM_SF = {'SF1': 'senza limiti di importo', 'SF2': 'fino a 5 milioni €', 'SF3': 'fino a 750.000 €'}
LIM_L = {'L1': 'senza limiti di importo', 'L2': 'fino alla soglia UE', 'L3': 'fino a 1 milione €'}
def qualifica(cf):
    global _Q
    if _Q is None:
        try: _Q = _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'dati', 'anac-qualificazione.json')))['sa']
        except Exception: _Q = {}
    q = _Q.get(str(cf or '').zfill(11))
    if not q:
        return {'qualificato': False, 'livelloSF': '', 'testo': 'NON qualificata (elenco ANAC): da sola solo sotto 140.000 € per servizi/forniture e 500.000 € per lavori; sopra deve passare da CUC/stazione qualificata o soggetto aggregatore'}
    sf = (q.get('affSF') or {}).get('livello') or ''; l = (q.get('affLavori') or {}).get('livello') or ''
    parti = []
    if sf: parti.append(f"{sf} servizi/forniture ({LIM_SF.get(sf, '')})")
    if l: parti.append(f"{l} lavori ({LIM_L.get(l, '')})")
    if not parti and (q.get('esecSF') or q.get('esecLavori')): parti.append('solo ambito esecuzione')
    if q.get('diritto'): parti.append('qualificata di diritto')
    data = (q.get('affSF') or q.get('affLavori') or {}).get('data') or ''
    return {'qualificato': bool(sf or l or q.get('diritto')), 'livelloSF': sf, 'livelloL': l,
            'testo': 'Qualificata ANAC: ' + '; '.join(parti) + (f' · dal {data}' if data else '') + ('' if sf else ' · per servizi/forniture oltre 140.000 € serve CUC/stazione qualificata')}
