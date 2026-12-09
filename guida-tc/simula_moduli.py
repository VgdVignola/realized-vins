"""VinS Realized · Simulazione di scrittura su TUTTI i modelli dei fornitori (v1.23.0, 27/11/2026). Solo Python.
Per ogni modello attivo: compila con dati di PROVA (Comune vero + dati tecnici fittizi), poi rilegge il PDF prodotto e controlla:
  · errore di compilazione · campi collegati e campi effettivamente scritti · valori riletti uguali a quelli inviati
  · testo che non entra nel campo (troppo lungo) · campi sovrapposti · modello senza campi.
Esiti: OK / DA CONTROLLARE / KO. Produce: riepilogo .md + .xlsx e un PDF di revisione con la prima pagina di ogni modello compilato.
Uso: python3 simula_moduli.py [Comune]   (predefinito: Volla)"""
import os, sys, json, time, re
import moduli_fornitori as MF

COMUNE = sys.argv[1] if len(sys.argv) > 1 else 'Volla'
OGGI = time.strftime('%Y-%m-%d')
OUT = os.path.join(MF.USCITA, '..', 'simulazioni-moduli', OGGI); OUT = os.path.realpath(OUT); os.makedirs(OUT, exist_ok=True)
PROVA = {  # dati tecnici FITTIZI, solo per la simulazione (mai usati per pratiche vere)
    'pod': 'IT001E00000000', 'pdr': '00000000000000', 'codice_cliente': 'PROVA123', 'forn_indirizzo': 'VIA DI PROVA', 'forn_civico': '1',
    'forn_cap': '80000', 'potenza_impegnata': '15', 'potenza_disponibile': '16,5', 'tensione': 'BT TRIFASE', 'consumo_annuo': '12000',
    'firm_cf': 'PRVPRV80A01F839X', 'firm_nascita_luogo': 'NAPOLI', 'firm_nascita_data': '01/01/1980', 'note': 'SIMULAZIONE VinS - NON VALIDO',
    'ente_tel': '0810000000', 'ente_mail': 'prova@example.it'}


def _norm(x): return re.sub(r'\s+', ' ', str(x or '')).strip().upper()


def verifica(m, r, dati):
    import fitz
    E = {'id': m['id'], 'fornitore': m['fornitore'], 'modello': m.get('titolo', ''), 'versione': m.get('versione', ''),
         'tipo': 'editabile VinS' if m.get('editabileDa') else ('campi originali' if not m.get('senzaCampi') else 'senza campi'), 'problemi': []}
    mappa = {k: v for k, v in (m.get('mappa') or {}).items() if v}
    E['campi'] = len(m.get('campi') or []); E['collegati'] = len(mappa)
    if r.get('errore'):
        E['esito'] = 'KO'; E['problemi'].append(r['errore']); return E
    E['file'] = r['file']; doc = fitz.open(r['file']); scritti, lunghi, rect = 0, [], []
    attesi = {n: _norm(dati.get(k)) for n, k in mappa.items() if dati.get(k)}
    trovati = {}
    for pg in doc:
        for w in pg.widgets() or []:
            v = w.field_value
            if w.field_type == fitz.PDF_WIDGET_TYPE_TEXT and v:
                trovati[w.field_name] = _norm(v)
                fs = w.text_fontsize or 9
                if fitz.get_text_length(str(v), fontname='helv', fontsize=max(fs, 5.5)) > w.rect.width + 2: lunghi.append(w.field_name)
                rect.append((pg.number, w.field_name, w.rect))
    if not trovati and m.get('coordinate'):            # PDF scritto sulle etichette: rileggo il testo
        tutto = _norm(' '.join(p.get_text() for p in doc)); trovati = {n: v for n, v in attesi.items() if v in tutto}
    doc.close()
    scritti = sum(1 for n, v in attesi.items() if trovati.get(n) == v or (v and v in trovati.get(n, '')))
    mancati = [n for n, v in attesi.items() if not (trovati.get(n) == v or (v and v in trovati.get(n, '')))]
    sovr = set()
    for i, (p1, n1, r1) in enumerate(rect):
        for p2, n2, r2 in rect[i + 1:]:
            if p1 != p2: continue
            ix = max(0, min(r1.x1, r2.x1) - max(r1.x0, r2.x0)) * max(0, min(r1.y1, r2.y1) - max(r1.y0, r2.y0))
            if ix > 0.3 * min(r1.width * r1.height, r2.width * r2.height): sovr.update((n1, n2))
    E.update(attesi=len(attesi), scritti=scritti, mancati=mancati, lunghi=lunghi, sovrapposti=sorted(sovr))
    E['corrispondenza'] = corrispondenza(r['file'], mappa)
    dub = [x for x in E['corrispondenza'] if x['esito'] == 'NON CORRISPONDE']
    if dub: E['problemi'].append('%d campi con testo non corrispondente all\'etichetta: %s' % (len(dub), ', '.join('%s→%s (etichetta «%s»)' % (x['campo'], x['dato'], x['etichetta'][:25]) for x in dub[:5])))
    if not attesi: E['problemi'].append('nessun dato collegato ai campi')
    if mancati: E['problemi'].append('%d valori non riletti: %s' % (len(mancati), ', '.join(mancati[:6])))
    if lunghi: E['problemi'].append('%d testi troppo lunghi per il campo: %s' % (len(lunghi), ', '.join(lunghi[:6])))
    if sovr: E['problemi'].append('%d campi sovrapposti: %s' % (len(sovr), ', '.join(sorted(sovr)[:6])))
    if not attesi or (attesi and scritti / len(attesi) < 0.5): E['esito'] = 'KO'
    elif E['problemi'] or not m.get('convalidato'): E['esito'] = 'DA CONTROLLARE'
    else: E['esito'] = 'OK'
    if not m.get('convalidato'): E['problemi'].append('mappatura non ancora convalidata da Vincenzo')
    return E


# chiavi «compatibili»: stessa famiglia di dato (es. indirizzo sede/fornitura, comune/città)
FAMIGLIA = {'ente_ragione': 'nome_ente', 'firm_nome': 'persona', 'ente_cf': 'cf', 'ente_piva': 'cf', 'firm_cf': 'cf_pers', 'ente_pec': 'mail', 'ente_mail': 'mail',
            'ente_indirizzo': 'via', 'forn_indirizzo': 'via', 'ente_civico': 'civ', 'forn_civico': 'civ', 'ente_cap': 'cap', 'forn_cap': 'cap',
            'ente_comune': 'citta', 'forn_comune': 'citta', 'ente_prov': 'prov', 'forn_prov': 'prov', 'firm_nascita_luogo': 'citta_n', 'firm_nascita_data': 'data_n',
            'data': 'data', 'pod': 'pod', 'pdr': 'pdr', 'ente_tel': 'tel', 'ente_codice_univoco': 'sdi', 'codice_cliente': 'cli', 'firm_qualita': 'qualita',
            'potenza_impegnata': 'pot', 'potenza_disponibile': 'pot', 'tensione': 'tens', 'consumo_annuo': 'cons', 'note': 'note'}


def corrispondenza(file, mappa):
    """per ogni campo scritto: legge l'etichetta stampata vicino (a sinistra sulla riga, sotto, sopra) e controlla che il dato scritto sia del tipo giusto"""
    import fitz
    out = []; doc = fitz.open(file)
    for pg in doc:
        W = pg.get_text('words')
        for w in pg.widgets() or []:
            k = mappa.get(w.field_name)
            if not k or not w.field_value or w.field_type != fitz.PDF_WIDGET_TYPE_TEXT and False: continue
            if not k: continue
            R = w.rect; cand = []
            sx = [x for x in W if abs((x[1] + x[3]) / 2 - (R.y0 + R.y1) / 2) < 5 and R.x0 - 140 < x[2] <= R.x0 + 3]
            sotto = [x for x in W if R.y1 - 1 < x[1] < R.y1 + 11 and R.x0 - 3 < x[0] < R.x0 + 120]
            sopra = [x for x in W if R.y0 - 12 < x[3] < R.y0 + 1 and R.x0 - 3 < x[0] < R.x0 + 120]
            for gruppo in (sorted(sx, key=lambda x: x[0])[-4:], sorted(sotto, key=lambda x: x[0])[:5], sorted(sopra, key=lambda x: x[0])[:5]):
                t = ' '.join(x[4] for x in gruppo).strip()
                if t: cand.append(t)
            atteso = ''
            for t in cand:
                atteso = MF._chiave_etichetta(t) or ''
                if atteso: lab = t; break
            else: lab = cand[0] if cand else ''
            if not atteso: es = 'ETICHETTA NON RICONOSCIUTA'
            elif atteso == k or FAMIGLIA.get(atteso) == FAMIGLIA.get(k) or {FAMIGLIA.get(atteso), FAMIGLIA.get(k)} <= {'cf', 'cf_pers'} and 'cf_pers' not in (FAMIGLIA.get(atteso), FAMIGLIA.get(k)): es = 'OK'
            else: es = 'NON CORRISPONDE'
            out.append({'pagina': pg.number + 1, 'campo': w.field_name, 'dato': k, 'etichetta': lab, 'atteso': atteso, 'esito': es})
    doc.close(); return out


def main():
    import fitz
    base = MF.dati_comune(COMUNE)
    if not base: sys.exit('Comune non trovato: ' + COMUNE)
    dati = {**base, **PROVA}
    pratiche_prima = json.load(open(os.path.join(MF.B, 'dati', 'moduli-pratiche.json'))) if os.path.exists(os.path.join(MF.B, 'dati', 'moduli-pratiche.json')) else None
    E = []
    for m in MF.elenco()['modelli']:
        if m.get('stato') == 'fonte': continue
        mm = MF.modello(m['id'])
        try: r = MF.compila(m['id'], dati, OUT)
        except Exception as ex: r = {'errore': 'eccezione: %s' % str(ex)[:150]}
        E.append(verifica(mm, r, dati)); E[-1]['problemi'] += [x for x in (MF.controlla_codice(k, dati.get(k)) for k in ('ente_piva', 'ente_cf', 'firm_cf', 'pod', 'pdr')) if x]
    if pratiche_prima is not None:                        # la simulazione non deve sporcare il registro delle pratiche
        json.dump(pratiche_prima, open(os.path.join(MF.B, 'dati', 'moduli-pratiche.json'), 'w'), ensure_ascii=False, indent=1)
    # PDF di revisione: una pagina per modello (prima pagina compilata con l'esito in testa)
    rev = fitz.open(); col = {'OK': (0, .5, 0), 'DA CONTROLLARE': (.8, .5, 0), 'KO': (.8, 0, 0)}
    for e in E:
        pg = rev.new_page(width=595, height=842)
        pg.insert_text((30, 30), '%s · %s · v%s' % (e['fornitore'], e['modello'], e['versione']), fontsize=11, fontname='helv')
        pg.insert_text((30, 46), 'ESITO: %s  ·  %s  ·  scritti %s/%s' % (e['esito'], e['tipo'], e.get('scritti', 0), e.get('attesi', 0)), fontsize=10, fontname='helv', color=col[e['esito']])
        y = 60
        for p_ in e['problemi'][:4]: pg.insert_text((30, y), '- ' + p_[:110], fontsize=7.5, fontname='helv'); y += 10
        if e.get('file'):
            src = fitz.open(e['file']); pg.show_pdf_page(fitz.Rect(30, y + 4, 565, 830), src, 0); src.close()
    rev_f = os.path.join(OUT, '%s_REVISIONE-simulazione-moduli_%s.pdf' % (OGGI, COMUNE)); rev.save(rev_f); rev.close()
    # riepilogo
    import openpyxl
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Simulazione'
    ws.append(['Fornitore', 'Modello', 'Versione', 'Tipo', 'Esito', 'Campi', 'Collegati', 'Attesi', 'Scritti', 'Problemi'])
    for e in E: ws.append([e['fornitore'], e['modello'], e['versione'], e['tipo'], e['esito'], e['campi'], e['collegati'], e.get('attesi', 0), e.get('scritti', 0), ' | '.join(e['problemi'])])
    ws2 = wb.create_sheet('Corrispondenza campi'); ws2.append(['Fornitore', 'Modello', 'Pagina', 'Campo PDF', 'Dato scritto', 'Etichetta vicina', 'Dato atteso dall\'etichetta', 'Esito'])
    for e in E:
        for x in e.get('corrispondenza', []): ws2.append([e['fornitore'], e['modello'], x['pagina'], x['campo'], x['dato'], x['etichetta'], x['atteso'], x['esito']])
    xls = os.path.join(OUT, '%s_simulazione-moduli_%s.xlsx' % (OGGI, COMUNE)); wb.save(xls)
    from collections import Counter
    c = Counter(e['esito'] for e in E)
    R = ['# Simulazione di scrittura su tutti i modelli · %s · Comune di prova: %s' % (OGGI, COMUNE), '',
         'Dati tecnici FITTIZI (POD IT001E00000000, CF firmatario di prova…). File prodotti: questa cartella. Nessuna pratica registrata.', '',
         '**Totale %d modelli · OK %d · DA CONTROLLARE %d · KO %d**' % (len(E), c['OK'], c['DA CONTROLLARE'], c['KO']), '',
         '| Fornitore | Modello | Versione | Tipo | Esito | Scritti/attesi | Problemi |', '|---|---|---|---|---|---|---|']
    for e in sorted(E, key=lambda e: (['KO', 'DA CONTROLLARE', 'OK'].index(e['esito']), e['fornitore'])):
        R.append('| %s | %s | %s | %s | %s | %s/%s | %s |' % (e['fornitore'], e['modello'], e['versione'], e['tipo'], e['esito'], e.get('scritti', 0), e.get('attesi', 0), '; '.join(e['problemi'])))
    md = os.path.join(OUT, '%s_simulazione-moduli_%s.md' % (OGGI, COMUNE)); open(md, 'w').write('\n'.join(R))
    json.dump(E, open(os.path.join(MF.B, 'dati', 'simulazione-moduli.json'), 'w'), ensure_ascii=False, indent=1, default=str)
    print('totale', len(E), dict(c)); print(md); print(rev_f)


if __name__ == '__main__':
    main()
