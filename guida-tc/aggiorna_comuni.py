"""VinS Realized · STRUMENTO UNICO di aggiornamento dei dati dei Comuni (v1.27.0, 30/11/2026). Solo Python.
Mese per mese, AGGIUNGE (mai sostituisce) ai dati già presenti, partendo dalle estrazioni del 27–29/11:
  1. atti di albo pretorio (determine, delibere, con ufficio/responsabile/fornitori/CIG/POD/PDR) → archivio unico dati/atti-albo/
     fonti: copie iCloud comuni/<Reg>/<Prov>/<Comune>/02_Energia/albo-pretorio/*_atti-energia.json + dati/atti-energia (righe non SIOPE)
  2. istantanea mensile per Comune (n. atti, ultimo atto, fornitori, POD/PDR, contratti ANAC, CUP, stato acquisto) → dati/storico-comuni/AAAA-MM.json
     così ogni mese si vede cosa è cambiato.
  3. (opzionale --schede) rigenera la scheda modello dei Comuni che hanno novità.
È la voce «atti» della rotazione mensile (rotazione.py), regione per regione.
Uso: python3 aggiorna_comuni.py [--regione campania|Campania] [--schede] [--tutti]"""
import json, os, sys, glob, datetime
import archivio_atti as AA
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati')
C = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Hermes/Realized - VinS/realized-dati'))
MESE = datetime.date.today().strftime('%Y-%m')


def _j(p, d=None):
    try: return json.load(open(p))
    except ValueError: return __import__('archivio_sicuro').rovinato(p, d)
    except Exception: return d


def comuni(regione=''):
    R = _j(os.path.join(D, 'rubrica-comuni.json'), {'comuni': []})['comuni']
    if not regione: return R
    r = regione.lower().replace('-', '').replace(' ', '')
    return [c for c in R if (c.get('regione') or '').lower().replace('-', '').replace(' ', '').startswith(r[:6])]


def unisci_atti(L):
    """porta nell'archivio unico tutto ciò che esiste già (iCloud + atti-energia), senza perdere nulla"""
    tot, toc = 0, set()
    idx_icloud = {}
    for f in glob.glob(os.path.join(C, 'comuni', '*', '*', '*', '02_Energia', 'albo-pretorio', '*_atti-energia.json')):
        d = _j(f, {}) or {}
        if d.get('ipa'): idx_icloud.setdefault(d['ipa'], []).append(f)
    ipa_ok = {c['ipa'] for c in L}
    def uno(ipa):                                          # un Comune = un file: si può fare in parallelo senza conflitti
        n_ = 0
        for f in sorted(idx_icloud.get(ipa, [])): n_ += AA.aggiungi(_j(f, {}) or {}, 'albo-icloud:' + os.path.basename(f)[:10])
        f = os.path.join(D, 'atti-energia', ipa + '.json')
        if os.path.exists(f): n_ += AA.aggiungi(_j(f, {}) or {}, 'atti-energia')
        return ipa, n_
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=int(os.environ.get('VELOCITA', '100'))) as ex:   # v1.28.0: velocità x100 (richiesta di Vincenzo 30/11)
        for ipa, n_ in ex.map(uno, sorted(ipa_ok)):
            tot += n_
            if n_: toc.add(ipa)
    return tot, toc


def istantanea(L):
    E = (_j(os.path.join(D, 'energia-comuni.json'), {}) or {}).get('comuni', {})
    VA = _j(os.path.join(D, 'verifica-acquisto.json'), {}) or {}
    OP = (_j(os.path.join(D, 'opere-comuni.json'), {}) or {}).get('comuni') or {}
    p = os.path.join(D, 'storico-comuni'); os.makedirs(p, exist_ok=True); f = os.path.join(p, MESE + '.json')
    S = _j(f, {}) or {}
    for c in L:
        A = AA.carica(c['ipa']); e = E.get(c['ipa']) or {}
        S[c['ipa']] = {'nome': c['nome'], 'atti': len(A.get('atti') or []), 'ultimoAtto': A.get('ultimoAtto', ''), 'fornitori': sorted(set(list((A.get('fornitori_citati') or {}).keys()) + [x.get('fornitore') for x in e.get('contratti', []) if x.get('fornitore')])),
                       'pod': len(A.get('pod') or []), 'pdr': len(A.get('pdr') or []), 'contrattiANAC': len(e.get('contratti') or []),
                       'cup2025': len({o['id'] for o in OP.get(str(c.get('cf', '')).zfill(11), []) if str(o.get('anno') or '') >= '2025'}),
                       'statoAcquisto': (VA.get(c['ipa']) or {}).get('stato', ''), 'data': datetime.date.today().isoformat()}
    json.dump(S, open(f, 'w'), ensure_ascii=False, indent=1)
    return f


def novita(ipa):
    """cosa è cambiato rispetto al mese precedente (per la scheda)"""
    p = os.path.join(D, 'storico-comuni'); M = sorted(os.path.basename(x)[:7] for x in glob.glob(os.path.join(p, '*.json')))
    if len(M) < 2: return []
    a, b = (_j(os.path.join(p, M[-2] + '.json'), {}) or {}).get(ipa), (_j(os.path.join(p, M[-1] + '.json'), {}) or {}).get(ipa)
    if not a or not b: return []
    out = []
    for k, t in (('atti', 'atti'), ('contrattiANAC', 'contratti ANAC'), ('cup2025', 'interventi CUP'), ('pod', 'POD'), ('pdr', 'PDR')):
        if b.get(k, 0) > a.get(k, 0): out.append('+%d %s' % (b[k] - a[k], t))
    nf = sorted(set(b.get('fornitori', [])) - set(a.get('fornitori', [])))
    if nf: out.append('nuovi fornitori: ' + ', '.join(nf))
    if a.get('statoAcquisto') != b.get('statoAcquisto'): out.append('stato acquisto: %s → %s' % (a.get('statoAcquisto') or '—', b.get('statoAcquisto') or '—'))
    return out


def main():
    reg = sys.argv[sys.argv.index('--regione') + 1] if '--regione' in sys.argv else ''
    L = comuni(reg)
    print('Comuni', len(L), reg or 'tutte le regioni', flush=True)
    n, toc = unisci_atti(L); print('atti nuovi nell’archivio unico:', n, '· Comuni con novità:', len(toc), flush=True)
    print('istantanea:', istantanea(L), flush=True)
    if '--schede' in sys.argv:
        import scheda_modello as SM
        for ipa in sorted(toc): print(SM.pdf(ipa).get('file', ''), flush=True)


if __name__ == '__main__':
    main()
