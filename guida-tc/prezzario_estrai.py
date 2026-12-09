"""Prezzario delle lavorazioni ricavato dalle pratiche archiviate (v1.0.0, 28/10/2026).

Legge Documenti › Realized S.r.l. archivio › */pratica.json (sola lettura, nessuna chiamata ad Albert) e scrive:
  dati/prezzario/righe.json      una riga per ogni fase di ogni versione di ogni commessa
  dati/prezzario/catalogo.json   per ogni fase: frequenza, pratiche, deliberate, prezzo unitario (mediana e forbice
                                 sulle deliberate degli ultimi 18 mesi), costo, MLC, quantità tipiche, descrizione lunga
  dati/prezzario/pacchetti.json  per ogni macrofase: le fasi che compaiono insieme (% delle commesse)
  dati/prezzario/pagamenti.json  modalità di pagamento usate (paymentMethodId) e quante volte
  Tools/archivio-lavori/AAAA-MM-GG_vins_prezzario-lavorazioni.xlsx
Le pratiche ancora solo su iCloud (segnaposto) si saltano con un tempo massimo e si contano: si rilancia quando sono scaricate.
Decisioni di Vincenzo 28/10: ultimi 18 mesi, solo deliberate, tutta NA, unità dedotta e segnata «da verificare».
"""
import os, json, re, sys, time, statistics, threading, datetime

QUI = os.path.dirname(os.path.abspath(__file__))
DATI = os.path.join(QUI, 'dati')
OUT = os.path.join(DATI, 'prezzario')
ARCHIVIO = os.path.join(os.path.expanduser('~'), 'Documents', 'Realized S.r.l. archivio')
CATALOGO_ALBERT = os.path.join(DATI, 'albert-preventivi', '2026-10-12_albert_catalogo-preventivi.json')
XLSX_DIR = os.path.join(os.path.expanduser('~'), 'Hermes', 'Realized S.r.l.', 'Tools', 'archivio-lavori')
MESI = 18
sp = lambda t: ' '.join(str(t or '').split())             # 1.0.1: «FACCIATA RIPRISTINO  TIPO 1» = «FACCIATA RIPRISTINO TIPO 1»


def leggi(percorso, attesa=8):
    """legge un json; se il file è solo su iCloud e non arriva entro «attesa» secondi, None"""
    try:
        if os.stat(percorso).st_flags & 0x40000000:          # SF_DATALESS: solo su iCloud, si salta subito
            return None
    except OSError:
        return None
    esito = {}
    def lavora():
        try:
            with open(percorso, encoding='utf-8') as f:
                esito['d'] = json.load(f)
        except Exception as e:
            esito['e'] = e
    t = threading.Thread(target=lavora, daemon=True); t.start(); t.join(attesa)
    return esito.get('d')


def unita(fase, descr, albert):
    if albert:
        return albert, ''
    t = (fase + ' ' + (descr or '')).upper()
    for u, pat in (('MQ', r'\bMQ\b|METRI QUADR|SUPERFICIE'), ('ML', r'\bML\b|METRI LINEAR|LINEARE'), ('CAD', r'\bCAD\b|CADAUN|\bN\.\s'),
                   ('A CORPO', r'A CORPO|FORFAIT|ONERI|ALLESTIMENTO|ANCORAGG|DISCARICA')):
        if re.search(pat, t):
            return u, 'da verificare'
    return '', 'da verificare'


def main():
    os.makedirs(OUT, exist_ok=True)
    cat_albert = {}
    try:
        for m in json.load(open(CATALOGO_ALBERT, encoding='utf-8'))['catalogo']:
            for f in m['fasi']:
                cat_albert[(sp(m['macrofase']).upper(), sp(f['fase']).upper())] = f
    except Exception:
        pass
    oggi = datetime.date.today()
    soglia = (oggi - datetime.timedelta(days=int(MESI * 30.44))).isoformat()
    righe, pagamenti, saltate, lette = [], {}, [], 0
    cartelle = sorted(x for x in os.listdir(ARCHIVIO) if os.path.isdir(os.path.join(ARCHIVIO, x)))
    for i, cart in enumerate(cartelle):
        d = leggi(os.path.join(ARCHIVIO, cart, 'pratica.json'))
        if not d:
            saltate.append(cart); continue
        lette += 1
        det = d.get('dettagli') or {}
        comm = d.get('commesse') or []
        comm = comm if isinstance(comm, list) else [comm]
        for o in comm:
            if not isinstance(o, dict):
                continue
            delib = bool(o.get('isDeliberato') or o.get('dateDelibera') or (o.get('valoreDeliberato') or 0) > 0)
            data = str(o.get('dateDelibera') or det.get('createdAt') or '')[:10]
            if o.get('isLast') and o.get('paymentMethodId'):
                pagamenti[str(o['paymentMethodId'])] = pagamenti.get(str(o['paymentMethodId']), 0) + 1
            for r in o.get('OrdersOrderRowsRel') or []:
                for ph in r.get('OrderRowsOrderPhasesRel') or []:
                    righe.append({
                        'pratica': cart.replace('vv_', ''), 'vv': cart.startswith('vv_'), 'commessa': o.get('code'), 'versione': o.get('version'),
                        'ultima': bool(o.get('isLast')), 'deliberata': delib, 'data': data, 'resp': o.get('who'),
                        'edificio': o.get('nameBuilding'), 'idEdificio': o.get('idBuilding'), 'soggetto': o.get('nameSubject'),
                        'categoria': sp(ph.get('descCategory')), 'macrofase': sp(ph.get('descMacrophase')),
                        'fase': sp(ph.get('descPhase')), 'idFase': ph.get('idPhase'), 'idMacrofase': ph.get('idMacroPhase'),
                        'descrizione': (ph.get('desLPhase') or '').strip(), 'libera': (ph.get('freeDescription') or '').strip(),
                        'qta': ph.get('qtToProduct'), 'difficolta': ph.get('percAmmaloramento'), 'resa': ph.get('qProdOrariaRif'),
                        'materiale': ph.get('cMaterRif'), 'ore': ph.get('qtOreManodopera'), 'prezzo': ph.get('priceNet') or ph.get('price'),
                        'costo': ph.get('totalCost'), 'posizione': (r.get('position') or 0) * 1000 + (ph.get('position') or 0),
                        'notturno': r.get('isNotturno'), 'trasferta': r.get('isTrasferta'), 'festivo': r.get('isFestivo')})
        if i % 50 == 0:
            print('%d/%d pratiche · %d righe · %d saltate' % (i, len(cartelle), len(righe), len(saltate)), flush=True)
    json.dump(righe, open(os.path.join(OUT, 'righe.json'), 'w', encoding='utf-8'), ensure_ascii=False)

    # catalogo per fase
    gruppi = {}
    for r in righe:
        gruppi.setdefault((r['categoria'], r['macrofase'], r['fase']), []).append(r)
    catalogo = []
    for (c, m, f), rr in gruppi.items():
        buone = [r for r in rr if r['ultima'] and r['deliberata'] and r['data'] >= soglia and (r['qta'] or 0) > 0 and (r['prezzo'] or 0) > 0]
        pu = sorted(r['prezzo'] / r['qta'] for r in buone)
        cu = sorted(r['costo'] / r['qta'] for r in buone if r['costo'])
        q = sorted(r['qta'] for r in rr if r['ultima'] and (r['qta'] or 0) > 0)
        alb = cat_albert.get((m.upper(), f.upper())) or {}
        desc = statistics.mode([r['descrizione'] for r in rr if r['descrizione']]) if any(r['descrizione'] for r in rr) else ''
        um, nota_um = unita(f, desc, alb.get('um'))
        perc = lambda v, p: v[min(len(v) - 1, int(round(p * (len(v) - 1))))] if v else None
        catalogo.append({
            'categoria': c, 'macrofase': m, 'fase': f, 'idFase': rr[0]['idFase'], 'um': um, 'notaUm': nota_um,
            'volte': len(rr), 'pratiche': len({r['pratica'] for r in rr}), 'deliberate': len({r['pratica'] for r in rr if r['deliberata']}),
            'campione': len(buone), 'prezzoMediana': round(statistics.median(pu), 2) if pu else None,
            'prezzoP25': round(perc(pu, .25), 2) if pu else None, 'prezzoP75': round(perc(pu, .75), 2) if pu else None,
            'costoMediana': round(statistics.median(cu), 2) if cu else None,
            'mlc': round(1 - statistics.median(cu) / statistics.median(pu), 3) if pu and cu else None,
            'qtaMediana': statistics.median(q) if q else None, 'qtaP25': perc(q, .25), 'qtaP75': perc(q, .75),
            'resaAlbert': alb.get('prodOraria'), 'materialeAlbert': alb.get('costoMateriale'),
            'resaUsata': statistics.median([r['resa'] for r in rr if r['resa']]) if any(r['resa'] for r in rr) else None,
            'descrizione': desc})
    catalogo.sort(key=lambda x: (x['categoria'], x['macrofase'], -x['volte']))
    json.dump({'creato': time.strftime('%Y-%m-%dT%H:%M:%S'), 'dal': soglia, 'pratiche': lette, 'saltate': len(saltate), 'fasi': catalogo},
              open(os.path.join(OUT, 'catalogo.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    # pacchetti: per macrofase, quanto spesso compare ogni fase (sulle ultime versioni)
    per_mf = {}
    for r in righe:
        if r['ultima']:
            per_mf.setdefault(r['macrofase'], {}).setdefault(r['commessa'], set()).add(r['fase'])
    pacchetti = []
    for mf, comm in per_mf.items():
        n = len(comm); cont = {}
        for fasi in comm.values():
            for f in fasi:
                cont[f] = cont.get(f, 0) + 1
        pacchetti.append({'macrofase': mf, 'commesse': n, 'fasi': sorted(({'fase': f, 'perc': round(v / n, 2)} for f, v in cont.items()), key=lambda x: -x['perc'])})
    pacchetti.sort(key=lambda x: -x['commesse'])
    json.dump(pacchetti, open(os.path.join(OUT, 'pacchetti.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(pagamenti, open(os.path.join(OUT, 'pagamenti.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(saltate, open(os.path.join(OUT, 'saltate.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    xlsx(catalogo, pacchetti, pagamenti, lette, saltate, soglia)
    print('FATTO: %d pratiche lette, %d saltate (solo su iCloud), %d righe, %d fasi, %d macrofasi' % (lette, len(saltate), len(righe), len(catalogo), len(pacchetti)))


def xlsx(catalogo, pacchetti, pagamenti, lette, saltate, soglia):
    import openpyxl
    from openpyxl.styles import Font, PatternFill
    wb = openpyxl.Workbook()
    def foglio(nome, testa, righe, larg):
        ws = wb.create_sheet(nome); ws.append(testa)
        for c in ws[1]:
            c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='1F3B73')
        for r in righe:
            ws.append(r)
        for i, w in enumerate(larg, 1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w
        ws.freeze_panes = 'A2'; ws.auto_filter.ref = ws.dimensions
        return ws
    wb.remove(wb.active)
    info = wb.create_sheet('Info')
    for r in [['Prezzario delle lavorazioni (VinS) — strumento di lavoro, la fonte ufficiale resta Albert'],
              ['Creato', time.strftime('%d/%m/%Y %H:%M')], ['Pratiche lette', lette], ['Pratiche saltate (solo su iCloud)', len(saltate)],
              ['Prezzi', 'mediana e forbice 25°–75° percentile del prezzo unitario (prezzo netto ÷ quantità), solo ultime versioni DELIBERATE dal %s (18 mesi)' % soglia],
              ['Unità', 'dal catalogo di Albert; se manca è dedotta dalla descrizione e segnata «da verificare»']]:
        info.append(r)
    foglio('Catalogo', ['Categoria', 'Macrofase', 'Fase', 'Unità', 'Nota unità', 'Volte', 'Pratiche', 'Deliberate', 'Campione prezzo',
                        'Prezzo €/u mediana', 'Prezzo P25', 'Prezzo P75', 'Costo €/u mediana', 'MLC', 'Q.tà mediana', 'Q.tà P25', 'Q.tà P75',
                        'Resa Albert', 'Materiale Albert €/u', 'Descrizione lunga (più usata)'],
           [[x['categoria'], x['macrofase'], x['fase'], x['um'], x['notaUm'], x['volte'], x['pratiche'], x['deliberate'], x['campione'],
             x['prezzoMediana'], x['prezzoP25'], x['prezzoP75'], x['costoMediana'], x['mlc'], x['qtaMediana'], x['qtaP25'], x['qtaP75'],
             x['resaAlbert'], x['materialeAlbert'], x['descrizione'][:500]] for x in catalogo],
           [22, 34, 48, 8, 12, 7, 8, 9, 9, 11, 10, 10, 11, 7, 9, 8, 8, 9, 10, 80])
    foglio('Pacchetti', ['Macrofase', 'Commesse', 'Fase', '% delle commesse'],
           [[p['macrofase'], p['commesse'], f['fase'], f['perc']] for p in pacchetti for f in p['fasi']], [40, 10, 60, 14])
    foglio('Pagamenti', ['paymentMethodId', 'Commesse'], sorted(([k, v] for k, v in pagamenti.items()), key=lambda x: -x[1]), [16, 12])
    os.makedirs(XLSX_DIR, exist_ok=True)
    p = os.path.join(XLSX_DIR, time.strftime('%Y-%m-%d') + '_vins_prezzario-lavorazioni.xlsx')
    wb.save(p); print('xlsx:', p)


if __name__ == '__main__':
    main()
