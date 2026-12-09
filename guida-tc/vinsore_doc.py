"""VinSore → documenti: M-COM-2 (minimo), M-COM-2,5 (esteso), M-COM-4 (offerta).

Il browser calcola tutto (voci Albert, quantità, prezzi, allestimento una volta, opzioni incluse/opzionali) e manda qui un «payload»;
questo modulo lo trasforma nella bozza dell'offerta M-COM-4 e nei testi dei due moduli. I numeri non si ricalcolano qui: si trascrivono.

payload = {
  sid, richiesta, proposta, note, committente, amministratore, indirizzo, zone, pagamento,
  allestimento: {importo, righe:[{fase, q, um, imp}]},
  opzioni: [{id, nome, testo, stato:'si'|'opz', importo, giorni, interventi:[{k, nome, sistema, livello, misure, fronti:[…]}], righe:[{macrofase, fase, um, q, eu, imp}]}],
  base: {importo, iva, ivaIncl, giorni, mlc}, tutto: {importo, ivaIncl}, iva
}

Log versioni (VgdV_Log)
  1.0.0  2026-10-30  Aggiunto  Prima versione: bozza M-COM-4 con allestimento una volta e opzioni incluse/«in alternativa»; testi per M-COM-2 e M-COM-2,5.
"""
import re

FS = 1          # v3.90.10: gli importi di VinSore sono già senza il 3% di sicurezza; il compilatore dell'M-COM-4 lo aggiunge in fondo sul totale

# intervento (+ sistema o livello) → titolo del ciclo nella libreria (24_LIBRERIA_TECNICA/Cicli) da cui prendere il testo delle fasi
CICLI = {
    ('cornicione', 'MS'): 'CORNICIONE – MESSA IN SICUREZZA CON TRATTAMENTO FERRI E PASSATA DI BOIACCA',
    ('cornicione', 'RF'): 'CORNICIONE – MESSA IN SICUREZZA E RIPRISTINO COMPLETO CON FINITURE PITTATE',
    ('cornicione_imperm', 'Guaina bituminosa a caldo'): 'CORNICIONI – IMPERMEABILIZZAZIONE A CALDO CON GUAINA',
    ('cornicione_imperm', 'Solo pulizia e vernice protettiva sulla guaina esistente'): 'CORNICIONI – TRATTAMENTO DELLE SUPERFICI: PULIZIA E VERNICE PROTETTIVA',
    ('cornicione_imperm', 'Bioscud a freddo'): 'CORNICIONI – IMPERMEABILIZZAZIONE CON BIOSCUD FIBRATO',
    ('cornicione_imperm', 'Sika a freddo'): 'CORNICIONI – IMPERMEABILIZZAZIONE CON SIKA',
    ('balconi', 'MS'): 'BALCONI – MESSA IN SICUREZZA CON TRATTAMENTO FERRI E PASSATA DI BOIACCA',
    ('balconi', 'RF'): 'BALCONI – MESSA IN SICUREZZA E RIPRISTINO COMPLETO CON FINITURE PITTATE',
    ('facciata', 'MS'): 'FACCIATA – SPICCONATURA E MESSA IN SICUREZZA',
    ('facciata', 'RF'): 'FACCIATA – RIPRISTINO TIPO 1',
    ('terrazzo', ''): 'TERRAZZI E BALCONI – IMPERMEABILIZZAZIONE A CALDO CON GUAINA',
    ('lucernaio', ''): 'CICLO OPERATIVO DI SIGILLATURA LUCERNARIO IN VETRO',
    ('pluviali', ''): 'PLUVIALI',
    ('dissuasori', ''): 'DISSUASORI',
}


def _libreria():
    import cicli_lib
    return {c['titolo'].upper(): [f.get('testo') for f in c.get('fasi') or [] if f.get('testo')] for c in cicli_lib.tutti()}


def _compila(testo, q, um, nome):
    """toglie gli spazi ____ da compilare: «per mq ____» prende la quantità, «porzione di ____» il nome dell'intervento"""
    def sost(m):
        pre = m.group(1).lower()
        if pre in ('per mq', 'per ml', 'per m', 'per mq.'):
            return m.group(1) + ' ' + (('%g' % round(q, 2)).replace('.', ',') if q else '—')
        return m.group(1) + ' ' + nome.lower()
    t = re.sub(r'(per mq\.?|per ml|per m|porzione di|porzioni di|di)\s*_{3,}', sost, testo)
    return re.sub(r'_{3,}', nome.lower(), t)


def fasi_intervento(iv, righe, lib=None):
    """testo delle fasi (come nella libreria dei cicli) per un intervento di un'opzione"""
    lib = lib if lib is not None else _libreria()
    k = iv.get('k', ''); sist = iv.get('sistema') or ''; liv = iv.get('livello') or ''
    liv = 'MS' if 'sicurezza' in liv.lower() else ('RF' if 'ripristin' in liv.lower() or liv.upper() == 'RF' else liv.upper() if liv.upper() in ('MS', 'RF') else '')
    titolo = CICLI.get((k, sist)) or CICLI.get((k, liv)) or CICLI.get((k, ''))
    base = lib.get((titolo or '').upper())
    q = next((r['q'] for r in righe if (r.get('um') or '').upper() in ('MQ', 'ML')), 0)
    if base:
        return [_compila(t.rstrip(' ;.'), q, '', iv.get('nome', '')) for t in base]
    return ['%s (%s %s)' % (r['fase'].capitalize(), ('%g' % round(r['q'], 2)).replace('.', ','), (r.get('um') or '').lower()) for r in righe]


def voci_m4(p):
    """voci dell'offerta: allestimento (una volta), opzioni incluse (nel totale), opzionali (variante «in alternativa»)"""
    lib = _libreria(); voci = []
    al = p.get('allestimento') or {}
    fasi_al = lib.get('ALLESTIMENTO CANTIERE') or ['Allestimento del cantiere in doppia fune']
    voci.append({'titolo': 'ALLESTIMENTO CANTIERE', 'importo': '%.2f' % (al.get('importo', 0) * FS), 'unita': 'cad', 'prezzo': '', 'quantita': '', 'quantitaSopralluogo': '%d cad' % max(1, int(p.get('zone') or 1)),
                 'importoManuale': True, 'prima': True, 'righe': [{'testo': t, 'on': True, 'tipo': True, 'offerte': None, 'lib': True} for t in fasi_al], 'fasi': list(fasi_al),
                 'obbligatoria': True, 'nota': 'Voce obbligatoria, non opzionabile: si paga una sola volta, per qualunque opzione o combinazione di opzioni.'})
    incluse = [o for o in p.get('opzioni') or [] if o.get('stato') == 'si']; opz = [o for o in p.get('opzioni') or [] if o.get('stato') == 'opz']
    for o in incluse + opz:
        fasi = []
        for iv in o.get('interventi') or []:
            rr = [r for r in o.get('righe') or [] if r.get('iv') == iv.get('k')] or (o.get('righe') or [])
            for f in fasi_intervento(iv, rr, lib):
                if re.search(r'allestiment|sgombero|pulizia finale', f, re.I):
                    continue                              # l'allestimento è la voce obbligatoria a sé: mai dentro le opzioni
                if f not in fasi:
                    fasi.append(f)
        ml = sum(r['q'] for r in o.get('righe') or [] if (r.get('um') or '').upper() == 'ML')
        mq = sum(r['q'] for r in o.get('righe') or [] if (r.get('um') or '').upper() == 'MQ')
        un, qt = ('ml', ml) if ml else (('mq', mq) if mq else ('cad', 1))
        omaggi = [r.get('fase', '') for r in o.get('righe') or [] if r.get('omaggio')]
        if omaggi:                                         # voci a prezzo zero: dichiarate nel testo, il prezzo dell'opzione non le comprende
            fasi = fasi + ['IN OMAGGIO (non addebitato): ' + '; '.join(dict.fromkeys(omaggi)) + '.']
        v = {'titolo': o['nome'].upper(),
             'importo': '%.2f' % (o.get('importo', 0) * FS), 'unita': un, 'quantita': ('%g' % round(qt, 2)) if qt else '', 'prezzo': '', 'importoManuale': True,
             'righe': [{'testo': t, 'on': True, 'tipo': True, 'offerte': None, 'lib': True} for t in fasi], 'fasi': fasi}
        if o.get('stato') == 'opz':
            v['variante'] = True
        voci.append(v)
    for t in ('CALO DEI RIFIUTI E TRASPORTO A DISCARICA', 'VERIFICA PRELIMINARE DI FATTIBILITÀ DEI LAVORI E VALUTAZIONE DEI RISCHI'):
        fasi = lib.get(t) or []
        voci.append({'titolo': t, 'importo': '', 'unita': 'mq' if t.startswith('VERIFICA') else 'a corpo', 'prezzo': '', 'quantita': '',
                     'righe': [{'testo': x, 'on': True, 'tipo': True, 'offerte': None, 'lib': True} for x in fasi], 'fasi': fasi})
    # l'M-COM-4 aggiunge da sé gli oneri di sicurezza (3%): gli importi delle voci sono al netto, così il totale coincide con la bozza di VinSore
    base = (p.get('base') or {}).get('importo')
    sc = float((p.get('sconto') or {}).get('euro') or 0)      # lo sconto non entra nelle voci: si riporta in fondo, a parte
    if base:
        parti = [v for v in voci if v.get('importo') and not v.get('variante')]
        somma = round(sum(float(v['importo']) for v in parti) - sc, 2)
        for dc in range(-6, 7):                           # centesimo più vicino tale che (opere - sconto) + 3% = totale della bozza
            x = round(somma + dc / 100.0, 2)
            if abs(round(x + round(x * 0.03, 2), 2) - base) < 0.005:
                if parti:
                    parti[-1]['importo'] = '%.2f' % (float(parti[-1]['importo']) + dc / 100.0)
                break
    return voci


def _vecchio_centesimi(p, voci):
    # i centesimi: la somma di allestimento e opzioni incluse deve essere uguale al totale base (il «venduto» di Albert è il totale M-COM-4 al centesimo)
    base = (p.get('base') or {}).get('importo')
    if base:
        parti = [v for v in voci if v.get('importo') and not v.get('variante')]
        diff = round(base - sum(float(v['importo']) for v in parti), 2)
        if parti and abs(diff) < 1:
            parti[-1]['importo'] = '%.2f' % (float(parti[-1]['importo']) + diff)
    return voci


def oggetto_offerta(p):
    """oggetto dell'offerta: i lavori (non il nome della prima opzione), con le opzioni in alternativa"""
    inc = [o for o in p.get('opzioni') or [] if o.get('stato') == 'si']; opz = [o for o in p.get('opzioni') or [] if o.get('stato') == 'opz']
    breve = lambda o: re.sub(r'^Opzione\s*\w+\s*[—–-]\s*', '', o.get('nome', ''), flags=re.I).strip().lower()
    nomi = list(dict.fromkeys(iv.get('nome', '').split(' — ')[0].strip() for o in inc + opz for iv in o.get('interventi') or [] if iv.get('nome')))
    ml = sum(r.get('q', 0) for o in inc for r in o.get('righe') or [] if (r.get('um') or '').upper() == 'ML')
    t = 'Lavori in doppia fune — ' + (', '.join(n.lower() for n in nomi) or 'lavori')
    t += (': ' + ' + '.join(breve(o) for o in inc)) if inc else ''
    if opz:
        t += ' · opzioni in alternativa: ' + '; '.join(breve(o) for o in opz)
    return t


def bozza_m4(p, sp, cliente, esistente=None, commerciale=None, oggi=''):
    """bozza M-COM-4: si parte dall'ultima bozza della stessa pratica (cliente, destinatario, pagamento, clausole) e si sostituiscono le voci"""
    b = dict(esistente or {})
    b.setdefault('cliente', {'nome': cliente.get('nome', ''), 'indirizzo': p.get('indirizzo') or cliente.get('indirizzo', ''), 'tipo': 'condominio',
                             'amministratore': p.get('amministratore', ''), 'contatti': cliente.get('telefono', '')})
    b.setdefault('destinatario', {'nome': cliente.get('nome', ''), 'co': p.get('amministratore', '')})
    b.setdefault('commerciale', commerciale or {})
    b.setdefault('luogo', 'NAPOLI'); b.setdefault('inizio', 'Da concordarsi'); b.setdefault('durata', '60 giorni dalla sua emissione;')
    b.setdefault('modello', 'vins1'); b.setdefault('escludiClausole', []); b.setdefault('praticaId', ''); b.setdefault('protocollo', '')
    b['data'] = oggi or b.get('data', ''); b['sopralluogoId'] = p.get('sid', '')
    b['pagamento'] = p.get('pagamento') or b.get('pagamento') or '50% ACCONTO PRE INIZIO LAVORI + 50% FINE LAVORI'
    b['oggetto'] = (p.get('oggetto') or oggetto_offerta(p))[:300]
    sc = float((p.get('sconto') or {}).get('euro') or 0)
    b['sconto'] = {'attivo': True, 'modo': 'euro', 'valore': '%.2f' % sc, 'pctEtichetta': (p.get('sconto') or {}).get('perc') or 0} if sc > 0.004 else {'attivo': False}   # importi regolari nelle voci; sconto evidenziato in fondo dal compilatore
    b['parti'] = []                                     # le voci sono per opzione, non per parte del fabbricato: niente «PARTI COMUNI» né numerazione sfasata
    b['voci'] = voci_m4(p); b['quantitaSopralluogo'] = {'ALLESTIMENTO CANTIERE': '%d cad' % max(1, int(p.get('zone') or 1)), 'CALO DEI RIFIUTI E TRASPORTO A DISCARICA': 'a corpo'}
    b['id'] = 'of-vinsore-' + re.sub(r'[^A-Za-z0-9]', '', p.get('sid', 'x')).lower()
    b.pop('ultimoDocx', None)
    return b
