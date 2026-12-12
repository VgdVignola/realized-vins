"""VinS Realized · Atti dell'albo pretorio arricchiti con UFFICIO, RESPONSABILE e RECAPITI (30/11/2026).
1. Ricostruisce gli atti dell'albo (determine/delibere) in dati/atti-albo/<ipa>.json partendo dalle copie iCloud
   (02_Energia/albo-pretorio/*_atti-energia.json), scegliendo l'ultima copia che contiene atti dell'albo e non righe SIOPE.
   I file di dati/atti-energia/ non vengono toccati.
2. Per ogni atto: ufficio e responsabile (già nell'atto quando la piattaforma li dà), recapiti trovati nel testo
   (telefono, mail, PEC → fonte «atto») e, se mancano, recapiti dall'Indice PA abbinando il responsabile o l'ufficio
   (fonte «Indice PA», da verificare).
3. Nuovo tipo/segnale «in_house»: affidamenti a società partecipate o in house.
Solo Python, nessuna richiesta web, nessun modello linguistico.

Uso: python3 arricchisci_atti_albo.py [PROV ...]
"""
import glob, json, os, re, sys, unicodedata, datetime
import archivio_atti

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
ICLOUD = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Library/Mobile Documents/com~apple~CloudDocs/Realized') + '/comuni')

TEL_RE = re.compile(r'\b(?:tel\.?|telefono|cell\.?|cellulare|fax|recapito telefonico)\s*[:.n°]*\s*((?:\+39[\s.]?)?0\d{1,3}[\s./-]?\d{5,8}|3\d{2}[\s./-]?\d{6,7})', re.I)  # solo con la parola «tel/cell/fax» davanti: altrimenti si prendono numeri di fattura
MAIL_RE = re.compile(r'[\w.\-]+@[\w\-]+(?:\.[\w\-]+)+')
INHOUSE_RE = re.compile(r'in[\s-]?house|societ[aà\'] partecipat|partecipata (dal|del) comune|controllo analogo|societ[aà\'] strumental|'
                        r'affidamento (diretto )?(alla|a) .{0,40}(s\.?p\.?a|s\.?r\.?l).{0,40}(partecipat|in house)', re.I)


def _n(t):
    t = unicodedata.normalize('NFD', (t or '').lower()); t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9 ]', ' ', t)


def _parole(t):
    return {w for w in _n(t).split() if len(w) > 3 and w not in ('settore', 'area', 'ufficio', 'servizio', 'servizi', 'comune', 'della', 'delle', 'dott', 'geom', 'arch')}


def ultima_copia_albo(cartella):
    for f in sorted(glob.glob(os.path.join(cartella, '*_atti-energia.json')), reverse=True):
        try:
            x = json.load(open(f))
        except Exception:
            continue
        fonti = {a.get('fonte', '') for a in x.get('atti', [])[:50]}
        if x.get('atti') and not any(s.startswith('siope') for s in fonti):
            return x, f
    return None, None


def recapiti_testo(t):
    tel = sorted({re.sub(r'[\s./-]', '', m) for m in TEL_RE.findall(t or '') if len(re.sub(r'\D', '', m)) >= 9})
    mail = sorted({m.lower().rstrip('.') for m in MAIL_RE.findall(t or '')})
    return {'telefono': tel, 'mail': [m for m in mail if 'pec' not in m], 'pec': [m for m in mail if 'pec' in m]} if (tel or mail) else None


def recapiti_indicepa(uffici, responsabile, ufficio):
    """abbina prima per cognome/nome del responsabile, poi per parole dell'ufficio"""
    if responsabile:
        pr = _parole(responsabile)
        for u in uffici:
            if u.get('responsabile') and len(pr & _parole(u['responsabile'])) >= 1 and (len(pr) == 1 or len(pr & _parole(u['responsabile'])) >= 2):
                return _rec_u(u, 'responsabile')
    if ufficio:
        pu = _parole(ufficio); best = None
        for u in uffici:
            k = len(pu & _parole(u.get('nome', '')))
            if k >= 1 and (best is None or k > best[0]):
                best = (k, u)
        if best:
            return _rec_u(best[1], 'ufficio')
    return None


def _rec_u(u, per):
    tel = list(dict.fromkeys(t for t in (u.get('telResponsabile'), u.get('telefono')) if t))
    mail = [m for m in (u.get('mailResponsabile'), u.get('mail')) if m]
    if not (tel or mail or u.get('pec')):
        return None
    return {'telefono': tel, 'mail': mail, 'pec': [u['pec']] if u.get('pec') else [], 'ufficio_indicepa': u.get('nome', ''),
            'responsabile_indicepa': u.get('responsabile', ''), 'abbinato_per': per, 'fonte': f"Indice PA ({u.get('aggiornato', '')}) — da verificare"}


def aggiorna_referenti(ipa):
    """campo derivato «referenti_energia» (chi firma gli atti sull'energia, con recapiti) ricalcolato da TUTTI gli atti dell'archivio:
    non tocca gli atti, aggiorna solo questo riepilogo"""
    A = archivio_atti.carica(ipa); ref = {}
    for a in A['atti']:
        k = (a.get('responsabile') or '', a.get('ufficio') or '')
        if not any(k):
            continue
        e = ref.setdefault(k, {'responsabile': k[0], 'ufficio': k[1], 'n_atti': 0, 'ultimo_atto': '', 'recapiti': None})
        e['n_atti'] += 1; e['ultimo_atto'] = max(e['ultimo_atto'], a.get('data_iso') or '')
        if a.get('recapiti') and not e['recapiti']:
            e['recapiti'] = a['recapiti']
    A['referenti_energia'] = sorted(ref.values(), key=lambda e: -e['n_atti'])[:15]
    tmp = os.path.join(archivio_atti.DIR, ipa + '.json.tmp'); json.dump(A, open(tmp, 'w'), ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(archivio_atti.DIR, ipa + '.json'))


def main(prov=None):
    R = {c['ipa']: c for c in json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']}
    n = trovati = ric_atto = ric_ipa = inh = resp = 0
    for ipa, c in R.items():
        if prov and c['provincia'] not in prov:
            continue
        reg = c.get('regione') or 'Campania'
        cart = os.path.join(ICLOUD, reg, c.get('nomeProvincia') or c['provincia'], c['nome'], '02_Energia', 'albo-pretorio')
        x, f = ultima_copia_albo(cart)
        if not x:
            continue
        trovati += 1; uffici = c.get('uffici') or []
        for a in x['atti']:
            testo = a.get('oggetto', '') + ' ' + a.get('contenuto', '')
            r1 = recapiti_testo(testo)
            if r1:
                a['recapiti'] = dict(r1, fonte='atto'); ric_atto += 1
            else:
                r2 = recapiti_indicepa(uffici, a.get('responsabile', ''), a.get('ufficio', ''))
                if r2:
                    a['recapiti'] = r2; ric_ipa += 1
            if INHOUSE_RE.search(testo):
                a['in_house'] = True; inh += 1
            resp += bool(a.get('responsabile'))
            n += 1
        x['segnali'] = dict(x.get('segnali', {}), in_house=any(a.get('in_house') for a in x['atti']))
        x['ipa'] = ipa
        archivio_atti.aggiungi(x, fonte='icloud-albo+recapiti')      # regola 30/11: solo aggiunte, mai sostituzioni
        aggiorna_referenti(ipa)
    print(f'Comuni ricostruiti dall\'albo: {trovati}; atti {n}; con responsabile {resp}; '
          f'recapiti dall\'atto {ric_atto}, dall\'Indice PA {ric_ipa}; affidamenti in house/partecipate {inh}')


if __name__ == '__main__':
    main(tuple(a.upper() for a in sys.argv[1:]) or None)
