"""Uniforma le liste di contatti (xlsx o csv) allo standard della dashboard.

Studia il file così com'è (con o senza intestazione), riconosce le colonne anche dal
contenuto (stato CRM, canale, fascia condomini, livello, ruolo) e scrive un nuovo file
«…_standard.xlsx» con:
  - foglio «Contatti»: una riga per contatto, colonne STANDARD, valori ripuliti
    (titolo davanti al nome, maiuscole sistemate, telefoni +39, email minuscole,
    indirizzo diviso in via, CAP e città, «null» tolti);
  - foglio «Controllo»: ogni valore cambiato (prima → dopo) e i dati da verificare.
Il file originale non si tocca mai.

ricarica(): riporta il file standard nella lista Clienti. Le schede che vengono da quel
file (stessa riga d'origine) si aggiornano; delibere, note, seguiti e id restano.
Autore: Vincenzo Arch. Vignola — Scheda VgdV per Realized (v1.101.0)
"""
import datetime, json, os, re, sys

import anagrafica as A
import importa_contatti as I

# le colonne dello standard, nell'ordine del file: (intestazione, campo)
STANDARD = [('Nome', 'nome'), ('Titolo', 'titolo'), ('Studio / società', 'studio'), ('Ruolo', 'ruolo'),
            ('Telefono', 'telefono'), ('Telefono 2', 'telefono2'), ('Email', 'email'), ('PEC', 'pec'),
            ('Indirizzo', 'indirizzo'), ('CAP', 'cap'), ('Città', 'citta'),
            ('Codice cliente', 'codiceCliente'), ('Codice fiscale / P. IVA', 'codiceFiscale'),
            ('Stato CRM', 'statoCrm'), ('Canale', 'canale'), ('Fascia condomini', 'fascia'), ('Livello', 'livello'),
            ('Note', 'note'), ('File origine', 'fileOrigine'), ('Riga origine', 'rigaOrigine'), ('Da verificare', 'verificare')]
INTESTAZIONI = {t: c for t, c in STANDARD}

TITOLI = [(r'dott\.?\s*ssa|dottoressa', 'Dott.ssa'), (r'dott(ore)?\.?', 'Dott.'), (r'avv(ocato)?\.?', 'Avv.'),
          (r'ing(egnere)?\.?', 'Ing.'), (r'arch(itetto)?\.?', 'Arch.'), (r'geom(etra)?\.?', 'Geom.'),
          (r'rag(ioniere)?\.?', 'Rag.'), (r'amm(inistratore)?\.?', 'Amm.'), (r'sig\.?\s*ra|signora', 'Sig.ra'),
          (r'sig(nor)?\.?', 'Sig.'), (r'prof(essore)?\.?', 'Prof.')]
SOCIETA = {'srl': 'S.r.l.', 's.r.l.': 'S.r.l.', 'srls': 'S.r.l.s.', 'sas': 'S.a.s.', 'snc': 'S.n.c.', 'spa': 'S.p.A.', 's.p.a.': 'S.p.A.'}
STATI = {'potenziale', 'attivo', 'inattivo', 'cliente', 'perso', 'fidelizzato', 'prospect'}
CANALI = set(A.FONTI) | {'WEB', 'POINT', 'NEWSLETTER', 'REFERRAL', 'PASSAPAROLA', 'SOCIAL', 'EVENTO', 'TELEMARKETING'}


def _maiuscole(s):
    """«DI SENA MADDALENA» -> «Di Sena Maddalena»; si tocca solo il testo tutto maiuscolo o tutto minuscolo"""
    if not s or not (s.isupper() or s.islower()):
        return s
    out = []
    for i, w in enumerate(s.split()):
        lw = w.lower()
        if lw in SOCIETA:
            out.append(SOCIETA[lw])
        else:
            out.append('-'.join("'".join(p[:1].upper() + p[1:] for p in x.split("'")) for x in lw.split('-')))
    return ' '.join(out)


def titolo_e_nome(grezzo):
    s = A.pulisci(grezzo)
    tit = ''
    for rx, bello in TITOLI:
        m = re.match(r'(?i)^(%s)(?=\s|$)\s*' % rx, s)
        if m:
            tit, s = bello, s[m.end():]
            break
    s = _maiuscole(s.strip(' .,-'))
    for k, v in SOCIETA.items():                       # «Mateka srl» -> «Mateka S.r.l.»
        s = re.sub(r'(?i)(?<=\s)%s$' % re.escape(k), v, s)
    return tit, s


def _colonna_da_contenuto(esempi):
    s = [x for x in esempi[:15] if x]
    if not s:
        return ''
    quota = lambda f: sum(1 for x in s if f(x)) >= len(s) * 0.6
    if quota(lambda x: x.lower() in STATI): return 'statoCrm'
    if quota(lambda x: x.upper().replace(' ', '_') in CANALI): return 'canale'
    if quota(lambda x: re.fullmatch(r'\d{1,3}\s*-\s*\d{1,3}', x)): return 'fascia'
    if quota(lambda x: re.fullmatch(r'\d\s*-\s*[A-Za-z]+', x)): return 'livello'
    if quota(lambda x: re.fullmatch(r'(?i)amministrat\w*|condomin\w*|privat\w*|tecnic\w*|impres\w*', x)): return 'ruolo'
    return ''


def _telefoni(*grezzi):
    out, dubbi = [], []
    for g in grezzi:
        for pezzo in re.split(r'\s*[/;,]\s*|\s+-\s+', A.pulisci(g).replace('‭', '').replace('‬', ' ')):
            pezzo = pezzo.strip()
            if not pezzo:
                continue
            if re.fullmatch(r'0\.\d{8,}', pezzo):          # numero salvato da Excel come decimale: 0.81…
                pezzo = '0' + pezzo[2:]
                dubbi.append('telefono %s ricostruito da un numero decimale di Excel' % pezzo)
            num, tp = A.telefono(pezzo)
            if not num:
                continue
            cifre = len(num) - 3
            if tp == 'cellulare' and cifre != 10 or tp == 'fisso' and not 6 <= cifre <= 11:
                dubbi.append('telefono %s: lunghezza insolita' % num)
            if num not in out:
                out.append(num)
    return out, dubbi


def studia(percorso, foglio=''):
    """-> {'righe': [dict standard], 'controllo': [...], 'colonne': [...], 'intestazione': h}"""
    fogli, nome_foglio, righe = I.leggi(percorso, foglio)
    nome_file = os.path.basename(percorso)
    if I.e_lista_crm(righe):                            # tracciato CRM senza intestazione
        h = -1
        mappa = {i: {'nome': 'nome', 'email': 'email', 'indirizzo': 'indirizzo', 'cap': 'cap', 'telefono1': 'telefono',
                     'telefono2': 'telefono2', 'tipo': 'ruolo', 'statoCrm': 'statoCrm', 'fonte': 'canale',
                     'fasciaCondomini': 'fascia', 'livello': 'livello', 'codiceCliente': 'codiceCliente'}.get(c, '')
                 for i, c in enumerate(A.COLONNE)}
        colonne = [{'i': i, 'titolo': A.COLONNE[i], 'campo': mappa[i]} for i in mappa]
    else:
        h, colonne = I.proposta(righe)
        dati = righe[h + 1:] if h >= 0 else righe
        for c in colonne:                               # quello che l'import non sa: si guarda il contenuto
            if c['campo'] in ('', 'codiceFiscale', 'codiceCliente', 'studio', 'note'):
                altro = _colonna_da_contenuto([A.pulisci(r[c['i']]) for r in dati[:40] if c['i'] < len(r)])
                if altro and altro not in [x['campo'] for x in colonne]:
                    c['campo'] = altro
        mappa = {c['i']: c['campo'] for c in colonne}
    per = {}
    for i, c in mappa.items():
        if c:
            per.setdefault(c, []).append(i)
    val = lambda r, c: ' '.join(A.pulisci(r[i]) for i in per.get(c, []) if i < len(r) and A.pulisci(r[i])).strip()

    out, controllo = [], []
    for n, r in enumerate(righe[h + 1:] if h >= 0 else righe, (h + 2) if h >= 0 else 1):
        if not any(A.pulisci(v) for v in r):
            continue
        dubbi = []
        grezzo_nome = ' '.join(x for x in (val(r, 'nome'), val(r, 'cognome')) if x)
        tit, nome = titolo_e_nome(grezzo_nome)
        studio = _maiuscole(val(r, 'studio'))
        tels, d = _telefoni(val(r, 'telefono'), val(r, 'telefono2'))
        dubbi += d
        mail, pec = A.email(val(r, 'email')), A.email(val(r, 'pec'))
        if val(r, 'email') and not mail['indirizzo']:
            dubbi.append('email non valida: %s' % val(r, 'email'))
        email = mail['indirizzo'] if not mail['pec'] else ''
        pec_ind = pec['indirizzo'] or (mail['indirizzo'] if mail['pec'] else '')
        cap = re.sub(r'\D', '', val(r, 'cap'))[:5]
        via, citta = val(r, 'indirizzo'), _maiuscole(val(r, 'citta'))
        via = re.sub(r'(?i)^(na|napoli)\s+(?=(via|viale|piazza|corso|vico|largo|p\.?zza)\b)', '', via)
        # coda dell'indirizzo: paese, regione, sigla di provincia; il CAP scritto dentro passa nella sua colonna
        via = re.sub(r'(?i)[\s,]+(italia|italy)\s*$', '', via)
        via = re.sub(r'(?i)[\s,]+campania\s*$', '', via)
        via = re.sub(r'(?i)[\s,]+\(?(na|sa|ce|av|bn)\)?\s*$', '', via)
        m = re.search(r'(?:^|[\s,])(\d{5})(?=[\s,]|$)', via)
        if m and not re.match(r'.*\d{5}\s*$', via[:m.start()] or 'x'):
            if not cap:
                cap = m.group(1)
            via = (via[:m.start()] + ' ' + via[m.end():]).strip()
        via = re.sub(r'\s*,\s*', ', ', via).strip(' ,')
        if via and not citta:
            via, citta = A.dividi_indirizzo(via, cap)
        via, citta = via.strip(' ,'), _maiuscole(citta.strip(' ,'))
        via = _maiuscole(via)
        if via and not cap:
            dubbi.append('CAP mancante')
        cf = val(r, 'codiceFiscale').upper().replace(' ', '')
        if cf and not re.fullmatch(r'[A-Z0-9]{16}|\d{11}', cf):
            dubbi.append('codice fiscale non valido: %s' % cf)
            cf = ''
        canale = val(r, 'canale').upper().replace(' ', '_')
        ruolo = I._ruolo(val(r, 'ruolo'), 'amministratore' if tit == 'Amm.' else '') if (val(r, 'ruolo') or tit == 'Amm.') else ''
        if not nome and not studio:
            dubbi.append('nome mancante')
        s = {'nome': ' '.join(x for x in (tit, nome) if x) if tit != 'Amm.' else nome, 'titolo': tit, 'studio': studio,
             'ruolo': ruolo, 'telefono': tels[0] if tels else '', 'telefono2': ', '.join(tels[1:]),
             'email': email, 'pec': pec_ind, 'indirizzo': via, 'cap': cap, 'citta': citta,
             'codiceCliente': val(r, 'codiceCliente'), 'codiceFiscale': cf, 'statoCrm': val(r, 'statoCrm').capitalize(),
             'canale': A.FONTI.get(canale, canale.replace('_', ' ').capitalize()) if canale else '',
             'fascia': val(r, 'fascia').replace(' ', ''), 'livello': val(r, 'livello'), 'note': val(r, 'note'),
             'fileOrigine': nome_file, 'rigaOrigine': n, 'verificare': '; '.join(dubbi)}
        prima = {'nome': grezzo_nome, 'telefono': val(r, 'telefono'), 'telefono2': val(r, 'telefono2'),
                 'email': val(r, 'email'), 'indirizzo': val(r, 'indirizzo'), 'codiceFiscale': val(r, 'codiceFiscale')}
        for k, v in prima.items():
            if v != s.get(k, '') and (v or s.get(k)):
                controllo.append({'riga': n, 'campo': k, 'prima': v, 'dopo': s.get(k, ''), 'nota': ''})
        for x in dubbi:
            controllo.append({'riga': n, 'campo': 'da verificare', 'prima': '', 'dopo': '', 'nota': x})
        out.append(s)
    return {'file': nome_file, 'foglio': nome_foglio, 'intestazione': h, 'colonne': colonne, 'righe': out, 'controllo': controllo}


def scrivi(studio, destinazione):
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    wb = openpyxl.Workbook()
    ws = wb.active; ws.title = 'Contatti'
    ws.append([t for t, _ in STANDARD])
    for s in studio['righe']:
        ws.append([s.get(c, '') for _, c in STANDARD])
    blu, giallo = PatternFill('solid', fgColor='0E2A63'), PatternFill('solid', fgColor='FFF6C7')
    for c in ws[1]:
        c.font, c.fill = Font(bold=True, color='FFFFFF'), blu
    kv = [c for _, c in STANDARD].index('verificare') + 1
    for riga in ws.iter_rows(min_row=2):
        if riga[kv - 1].value:
            for c in riga: c.fill = giallo
    larghezze = {'nome': 30, 'studio': 22, 'email': 32, 'pec': 26, 'indirizzo': 32, 'verificare': 50, 'note': 30}
    for j, (_, c) in enumerate(STANDARD, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(j)].width = larghezze.get(c, 14)
    ws.freeze_panes = 'B2'
    ws2 = wb.create_sheet('Controllo')
    ws2.append(['Riga origine', 'Campo', 'Prima', 'Dopo', 'Nota'])
    for c in ws2[1]:
        c.font, c.fill = Font(bold=True, color='FFFFFF'), blu
    for x in studio['controllo']:
        ws2.append([x['riga'], x['campo'], x['prima'], x['dopo'], x['nota']])
    for j, w in enumerate((12, 16, 36, 36, 50), 1):
        ws2.column_dimensions[openpyxl.utils.get_column_letter(j)].width = w
    ws3 = wb.create_sheet('Colonne')
    ws3.append(['Colonna del file', 'Esempio', 'Diventa'])
    nomi = {c: t for t, c in STANDARD}
    for c in studio['colonne']:
        ws3.append([c.get('titolo', ''), ', '.join(c.get('esempi') or [])[:60], nomi.get(c['campo'], '— (non usata)')])
    wb.properties.creator = 'Vincenzo Arch. Vignola'
    wb.properties.title = 'Lista uniformata — %s' % studio['file']
    wb.properties.description = 'Scheda VgdV per Realized · uniforma_liste v1.101.0'
    wb.save(destinazione)
    return destinazione


def nome_standard(percorso):
    base = os.path.splitext(os.path.basename(percorso))[0].strip()
    base = re.sub(r'\s+', '-', base)
    return '%s_%s_standard.xlsx' % (datetime.date.today().isoformat(), base)


def leggi_standard(percorso):
    import openpyxl
    ws = openpyxl.load_workbook(percorso, data_only=True)['Contatti']
    righe = list(ws.iter_rows(values_only=True))
    tit = [INTESTAZIONI.get(A.pulisci(x), '') for x in righe[0]]
    return [{tit[i]: A.pulisci(v) for i, v in enumerate(r) if i < len(tit) and tit[i]} for r in righe[1:] if any(r)]


def ricarica(percorso_standard, clienti, luoghi, adesso=None):
    """aggiorna le schede nate dal file d'origine (stessa riga) e aggiunge quelle che mancano.
    -> (clienti, luoghi_nuovi, conti)"""
    adesso = adesso or datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S')
    std = leggi_standard(percorso_standard)
    conti = {'aggiornati': 0, 'nuovi': 0, 'invariati': 0}
    luoghi_nuovi = {}
    per_riga = {((c.get('origine') or {}).get('base'), (c.get('origine') or {}).get('riga')): c for c in clienti}
    nuovi = []
    for s in std:
        tels = [t.strip() for t in [s.get('telefono', '')] + s.get('telefono2', '').split(',') if t.strip()]
        telefoni = [{'numero': t, 'tipo': A.telefono(t)[1]} for t in tels]
        principale = next((t['numero'] for t in telefoni if t['tipo'] == 'cellulare'), tels[0] if tels else '')
        campi = {'nome': s.get('nome') or s.get('studio') or s.get('email') or principale,
                 'titolo': s.get('titolo', ''), 'studio': s.get('studio', ''),
                 'telefono': principale, 'telefoni': telefoni, 'email': s.get('email') or s.get('pec', ''),
                 'pec': s.get('pec', ''), 'emailPec': bool(s.get('pec') and not s.get('email')),
                 'cap': s.get('cap', ''), 'citta': s.get('citta', ''), 'codiceFiscale': s.get('codiceFiscale', ''),
                 'statoCrm': s.get('statoCrm', '').lower(), 'canaleCrm': s.get('canale', ''),
                 'fasciaCondomini': s.get('fascia', ''), 'livello': s.get('livello', '')}
        if s.get('codiceCliente'):
            campi['codiceCliente'] = s['codiceCliente']
        if s.get('ruolo'):
            campi['ruolo'] = s['ruolo']
        riga = int(float(s.get('rigaOrigine') or 0)) or None
        c = per_riga.get((s.get('fileOrigine'), riga))
        luogo = None
        if s.get('indirizzo'):
            ruolo = campi.get('ruolo') or (c or {}).get('ruolo') or 'amministratore'
            tipo = 'condominio' if ruolo == 'condominio' else 'studio'
            luogo = A.nuovo_luogo(s['indirizzo'], s.get('cap', ''), s.get('citta', ''), tipo,
                                  ('Condominio ' + s['indirizzo']) if tipo == 'condominio' else 'Studio ' + campi['nome'])
        if c:
            prima = json.dumps({k: c.get(k) for k in campi}, sort_keys=True, ensure_ascii=False)
            c.update(campi)
            if luogo:
                l = luoghi_nuovi.setdefault(luogo['id'], luogo)
                if c['id'] not in l['collegati']: l['collegati'].append(c['id'])
                c['luogoId'], c['indirizzo'] = l['id'], l['indirizzo']
            c.setdefault('origine', {})['standard'] = os.path.basename(percorso_standard)
            c['origine']['uniformatoIl'] = adesso
            c['avvisi'] = [x for x in (s.get('verificare') or '').split('; ') if x]
            dopo = json.dumps({k: c.get(k) for k in campi}, sort_keys=True, ensure_ascii=False)
            conti['aggiornati' if prima != dopo else 'invariati'] += 1
        else:
            cid = 'cl-std' + __import__('hashlib').sha1(('%s|%s|%s' % (s.get('fileOrigine'), riga, campi['nome'])).encode()).hexdigest()[:10]
            n = dict(campi, id=cid, ruolo=campi.get('ruolo') or 'amministratore', amministratoreId='', sito='', note=s.get('note', ''),
                     delibere=[], seguiti=[], avvisi=[x for x in (s.get('verificare') or '').split('; ') if x],
                     fonte='Import ' + (s.get('fileOrigine') or ''), creato=adesso[:10], indirizzo='', luogoId='',
                     origine={'base': s.get('fileOrigine'), 'riga': riga, 'importatoIl': adesso,
                              'standard': os.path.basename(percorso_standard)})
            if luogo:
                l = luoghi_nuovi.setdefault(luogo['id'], luogo)
                l['collegati'].append(cid)
                n['luogoId'], n['indirizzo'] = l['id'], l['indirizzo']
            nuovi.append(n)
    clienti, c2, _, mappa_id = I.unisci(clienti, nuovi)    # i nuovi gia' presenti per telefono/email non si doppiano
    conti['nuovi'] = c2['nuovi']
    conti['completatiDoppioni'] = c2['aggiornati']
    for l in luoghi_nuovi.values():
        l['collegati'] = sorted({mappa_id.get(x, x) for x in l['collegati']})
    return clienti, list(luoghi_nuovi.values()), conti


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit('Uso: python3 uniforma_liste.py <lista.xlsx> [cartella di uscita]')
    st = studia(sys.argv[1])
    dest = os.path.join(sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(sys.argv[1])), nome_standard(sys.argv[1]))
    scrivi(st, dest)
    print(json.dumps({'file': dest, 'contatti': len(st['righe']), 'controlli': len(st['controllo']),
                      'colonne': [(c.get('titolo'), c['campo']) for c in st['colonne']]}, ensure_ascii=False, indent=1))
