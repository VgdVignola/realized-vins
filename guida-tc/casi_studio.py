"""VinS · base dei casi studio per dimensionare gli interventi (v1.0.0, 29/10/2026) — SOLA LETTURA di Albert.
Ogni caso è una «ricetta» di fasi del catalogo di Albert (al netto dell'allestimento cantiere), con:
  - quantità calcolata dalle misure (ml, mq, % di degrado) — espressioni in `q`;
  - livello: MS = sola messa in sicurezza (sempre incluse), RF = in più per il ripristino finito;
  - prezzo €/u «come Albert»: ore = 1/resa × squadra 2 × difficoltà/100; listino = (ore × 30 + materiale) / (1 − 0,55);
  - prezzo €/u reale: mediana delle pratiche lette (righe.json), scartati i valori fuori 3–600 €/u;
  - pratiche di riferimento (le più grandi, deliberate per prime).
Scrive dati/prezzario/casi-studio.json e l'xlsx di controllo in Tools/archivio-lavori."""
import json, os, statistics as S, datetime
QUI = os.path.dirname(os.path.abspath(__file__))
CAT = os.path.join(QUI, 'dati/albert-preventivi/2026-10-12_albert_catalogo-preventivi.json')
RIGHE = os.path.join(QUI, 'dati/prezzario/righe.json')
OUT = os.path.join(QUI, 'dati/prezzario/casi-studio.json')
XLSX = os.path.expanduser('~/Hermes/Realized S.r.l./Tools/archivio-lavori/2026-10-29_vins_casi-studio-interventi.xlsx')
SQUADRA, ORA, MLC = 2, 30, 0.55

# misure: ml = ml di frontalino/cornicione/gronda/pluviale; mqs = mq di sotto (cornicione/balcone); mqf = mq facciata;
# mqc = mq copertura; n = pezzi; deg = % di degrado (0–1); h = altezza frontalino (m)
MISURE = {
  'ml': 'Metri lineari (frontalino, gronda, pluviale…)', 'mqs': 'Mq di sotto (cornicione o sottobalcone)',
  'mqf': 'Mq di facciata', 'mqc': 'Mq di copertura', 'n': 'Numero di pezzi', 'deg': '% di degrado (parti da ricostruire)',
}
CR, CR2 = 'CORNICIONE RIPRISTINO H 0.30', 'CORNICIONE RIPRISTINO H 0.30-0.60'
ICF, IPF, IPC = 'IMPERMEABILIZZAZIONE CORNICIONE A FREDDO', 'IMPERMEABILIZZAZIONE COPERTURA PIANA A FREDDO', 'IMPERMEABILIZZAZIONE COPERTURA PIANA A CALDO'
MSB, RBC, FR1 = 'MESSA IN SICUREZZA BALCONI', 'RISANAMENTO BALCONI COMPLETO', 'FACCIATA RIPRISTINO TIPO 1'

def cornicione(mf, h):
    return [
      (mf, 'BATTITURA MANUALE INTONACO CON TRATTAMENTO FERRI (Front + S.Corn.)', f'ml*{h}+mqs', 'MS'),
      (mf, 'FRONTALINO RICOSTRUZIONI C.A DIFF. 1', 'ml*deg', 'RF'),
      (mf, 'SOTTO CORNICIONE RICOSTRUZIONI dif 1', 'mqs*deg', 'RF'),
      (mf, 'FRONTALINO RASATURA DELLE SOLE PARTI RIPRISTINATE', 'ml*deg', 'RF'),
      (mf, 'SOTTO CORNICIONE RASATURA DELLE SOLE PARTI RIPRISTINATE', 'mqs*deg', 'RF'),
      (mf, 'FRONTALINO APPLICAZIONE FISSATIVO', 'ml', 'RF'),
      (mf, 'SOTTO CORNICIONE APPLICAZIONE FISSATIVO', 'mqs', 'RF'),
      (mf, 'FRONTALINO APPLICAZIONE DI UNA MANO DI FONDO UNIFORMANTE ED UNA DI TINTA', 'ml', 'RF'),
      (mf, 'SOTTO APPLICAZIONE DI UNA MANO DI FONDO UNIFORMANTE ED UNA DI TINTA' if mf == CR else
           'SOTTO CORNICIONE APPLICAZIONE DI UNA MANO DI FONDO UNIFORMANTE ED UNA DI TINTA', 'mqs', 'RF'),
      (ICF, 'PULIZIA E SPAZZOLATURA DEL PIANO DI POSA OGGETTO DI INTERVENTO', 'ml', 'BIO'),
      (ICF, 'FORNITURA E POSA 1 STRATO BIOSCUD BT', 'ml', 'BIO'),
    ]

CASI = [
  {'id': 'cornicione', 'nome': 'Cornicione H ≤ 0,30 — messa in sicurezza / ricostruzione e pittura (+ Bioscud)', 'misure': ['ml', 'mqs', 'deg'],
   'esempio': {'ml': 40, 'mqs': 20, 'deg': 0.3}, 'unitaSintesi': 'ml', 'bioscud': True, 'macro': [CR, ICF], 'righe': cornicione(CR, 0.30)},
  {'id': 'cornicione-alto', 'nome': 'Cornicione H 0,30–0,60 — messa in sicurezza / ricostruzione e pittura (+ Bioscud)', 'misure': ['ml', 'mqs', 'deg'],
   'esempio': {'ml': 40, 'mqs': 30, 'deg': 0.3}, 'unitaSintesi': 'ml', 'bioscud': True, 'macro': [CR2, ICF], 'righe': cornicione(CR2, 0.45)},
  {'id': 'balcone', 'nome': 'Balconi — messa in sicurezza / ricostruzione e pittura', 'misure': ['ml', 'mqs', 'deg'],
   'esempio': {'ml': 30, 'mqs': 25, 'deg': 0.3}, 'unitaSintesi': 'mq', 'macro': [MSB, RBC], 'righe': [
      (MSB, 'FRONTALINO E SOTTOBALCONE MESSA IN SICUREZZA 10/30%', 'deg<=0.3 ? ml*0.2+mqs : 0', 'MSO'),
      (MSB, 'FRONTALINO E SOTTOBALCONE MESSA IN SICUREZZA 30/50%', 'deg>0.3&&deg<=0.5 ? ml*0.2+mqs : 0', 'MSO'),
      (MSB, 'FRONTALINO E SOTTOBALCONE MESSA IN SICUREZZA 50/80%', 'deg>0.5 ? ml*0.2+mqs : 0', 'MSO'),
      (MSB, 'ONERI DI DISCARICA', '(ml*0.2+mqs)*deg', 'MSO'),
      (RBC, 'FRONTALINO E SOTTOBALCONE MESSA IN SICUREZZA CON TRATTAMENTO FERRI', 'ml*0.2+mqs', 'RFO'),
      (RBC, 'FRONTALINO RIPRISTINO DIFFICOLTA lv 1', 'ml*deg', 'RF'),
      (RBC, 'SOTTOBALCONE RIPRISTINO DIFFICOLTA lv 1', 'mqs*deg', 'RF'),
      (RBC, 'FRONTALINO RASATURA: APPLICAZIONE DI RASANTE CEMENTIZIO SOLO PORZIONI RIPRISTINATE', 'ml*deg', 'RF'),
      (RBC, 'SOTTOBALCONE RASATURA: APPLICAZIONE DI RASANTE CEMENTIZIO SOLO PORZIONI RIPRISTINATE', 'mqs*deg', 'RF'),
      (RBC, 'FRONTALINO APPLICAZIONE DI UNA MANO DI FONDO UNIFORMANTE ED UNA DI TINTA', 'ml', 'RF'),
      (RBC, 'SOTTOBALCONE APPLICAZIONE DI UNA MANO DI FONDO UNIFORMANTE ED UNA DI TINTA', 'mqs', 'RF'),
   ]},
  {'id': 'facciata', 'nome': 'Facciata — messa in sicurezza / ricostruzione e pittura', 'misure': ['mqf', 'deg'],
   'esempio': {'mqf': 300, 'deg': 0.2}, 'unitaSintesi': 'mq', 'macro': [FR1], 'righe': [
      (FR1, 'VERIFICA ISPETTIVA FACCIATA/KLINKER/MOSAICI', 'mqf', 'MS'),
      (FR1, 'BATTITURA MANUALE INTONACO CON TRATTAMENTO FERRI', 'mqf*deg', 'MS'),
      (FR1, 'IDROLAVAGGIO PER PULIZIA SUPPORTO', 'mqf', 'RF'),
      (FR1, 'RICOSTRUZIONI PARTI DEMOLITE CON ADEGUATA MALTA CEMENTIZIA', 'mqf*deg', 'RF'),
      (FR1, 'RASATURA: APPLICAZIONE DI RASANTE CEMENTIZIO SOLO PORZIONI RIPRISTINATE', 'mqf*deg', 'RF'),
      (FR1, 'APPLICAZIONE DI UNA MANO DI FONDO FISSATIVO PER TINTEGGIATURA', 'mqf', 'RF'),
      (FR1, 'APPLICAZIONE DI UNA MANO DI FONDO UNIFORMANTE ED UNA DI TINTA', 'mqf', 'RF'),
   ]},
  {'id': 'copertura-freddo', 'nome': 'Copertura piana — impermeabilizzazione a freddo (Bioscud)', 'misure': ['mqc', 'deg'],
   'esempio': {'mqc': 150, 'deg': 0.2}, 'unitaSintesi': 'mq', 'macro': [IPF], 'righe': [
      (IPF, 'PULIZIA E SPAZZOLATURA DEL PIANO DI POSA OGGETTO DI INTERVENTO', 'mqc', 'MS'),
      (IPF, 'RIGENERAZIONE VECCHIO MANTO', 'mqc*deg', 'MS'),
      (IPF, 'RISANAMENTO MASSETTO', 'mqc*0.1', 'RF'),
      (IPF, 'FORNITURA E POSA 1 STRATO BIOSQUD BT', 'mqc', 'RF'),
   ]},
  {'id': 'copertura-caldo', 'nome': 'Copertura piana — impermeabilizzazione a caldo (guaina ardesiata)', 'misure': ['mqc', 'deg'],
   'esempio': {'mqc': 150, 'deg': 0.2}, 'unitaSintesi': 'mq', 'macro': [IPC], 'righe': [
      (IPC, 'PULIZIA DEL PIANO DI POSA OGGETTO DI INTERVENTO', 'mqc', 'MS'),
      (IPC, 'RIGENERAZIONE VECCHIO MANTO', 'mqc*deg', 'MS'),
      (IPC, 'FORNITURA E POSA PRIMER BITUMINOSO DI ADESIONE', 'mqc', 'RF'),
      (IPC, 'FORNITURA E POSA 1 STRATO GUAINA ARDESIATA', 'mqc', 'RF'),
   ]},
  {'id': 'pluviali', 'nome': 'Pluviali — sostituzione', 'misure': ['ml'], 'esempio': {'ml': 60}, 'unitaSintesi': 'ml', 'macro': ['PLUVIALI'], 'righe': [
      ('PLUVIALI', 'RIMOZIONE COLLARININI E POSA DI NUOVICOLLARINI', 'ml', 'MS'),
      ('PLUVIALI', 'RIMOZIONE PLUVIALE', 'ml', 'RF'),
      ('PLUVIALI', 'FORNITURA E POSA PLUVIALE TDM', 'ml', 'RF'),
   ]},
  {'id': 'gronde', 'nome': 'Gronde — pulizia e sigillatura / sostituzione canale', 'misure': ['ml'], 'esempio': {'ml': 40}, 'unitaSintesi': 'ml', 'macro': ['GRONDE'], 'righe': [
      ('GRONDE', 'PULIZIA DI GRONDA', 'ml', 'MS'),
      ('GRONDE', 'SIGILLATURA CON ADEGUATO SILICONE DI GRONDA METALLICA', 'ml', 'MSO'),
      ('GRONDE', 'RIMOZIONE CANALE DI GRONDA E SMALTIMENTO', 'ml', 'RF'),
      ('GRONDE', 'FORNITURA E POSA NUOVE CICOGNE', 'ml', 'RF'),
      ('GRONDE', 'FORNITURA E POSA NUOVO CANALE DI GRONDA IN ALLUMINIO PREVERNICIATO', 'ml', 'RF'),
      ('GRONDE', "VERIFICA CORRETTA TENUTA STAGNA CON GETTI D'ACQUA", 'ml', 'RF'),
   ]},
  {'id': 'falde', 'nome': 'Copertura a falde — ripasso manto (tegole)', 'misure': ['mqc', 'deg'], 'esempio': {'mqc': 120, 'deg': 0.15}, 'unitaSintesi': 'mq',
   'macro': ['RIPASSO MANUTENZIONE MANTO COPERTURA', 'COPERTURA A FALDE'], 'righe': [
      ('RIPASSO MANUTENZIONE MANTO COPERTURA', 'RIPOSIZIONAMENTO TEGOLE', 'mqc', 'MS'),
      ('RIPASSO MANUTENZIONE MANTO COPERTURA', 'SOSTITUZIONE TEGOLE', 'mqc*deg', 'MS'),
      ('RIPASSO MANUTENZIONE MANTO COPERTURA', 'FISSAGGIO TEGOLE/COPPI CON SCHIUMA OGNI 3 FILE', 'mqc', 'RF'),
      ('RIPASSO MANUTENZIONE MANTO COPERTURA', 'FORNITURA E POSA UNO STRATO GUAINA ARDESIATA', 'mqc*deg', 'RF'),
   ]},
  {'id': 'dissuasori', 'nome': 'Dissuasori antipiccione su cornicioni e muretti', 'misure': ['ml'], 'esempio': {'ml': 50}, 'unitaSintesi': 'ml', 'macro': ['DISSUASORI'], 'righe': [
      ('DISSUASORI', 'PULIZIA GUANO', 'ml', 'MS'),
      ('DISSUASORI', 'POSA DISSUASORI SUPERFICI CONTINUE', 'ml', 'MS'),
   ]},
  {'id': 'ispezione', 'nome': 'Ispezione / verifica in copertura', 'misure': ['n'], 'esempio': {'n': 1}, 'unitaSintesi': 'n', 'macro': ['ISPEZIONE_VERIFICA IN COPERTURA'], 'righe': [
      ('ISPEZIONE_VERIFICA IN COPERTURA', 'ISEPZIONE_VERIFICA 2 ORE MAX', 'n', 'MSO'),
      ('ISPEZIONE_VERIFICA IN COPERTURA', 'ISEPZIONE_VERIFICA MEZZA GIORNATA', 'n', 'RFO'),
   ]},
  {'id': 'lucernai', 'nome': 'Lucernai — sigillatura (a corpo, come Fiorelli 12)', 'misure': ['n'], 'esempio': {'n': 1}, 'unitaSintesi': 'n', 'macro': ['COSTI'], 'righe': [
      ('COSTI', '*SIGILLATURA LUCERNAIO (voce libera a corpo)', 'n', 'MS'),
   ], 'aCorpo': {'*SIGILLATURA LUCERNAIO (voce libera a corpo)': 2700}},
  {'id': 'pulizia-vetri', 'nome': 'Pulizia vetri / facciate continue', 'misure': ['mqf'], 'esempio': {'mqf': 500}, 'unitaSintesi': 'mq', 'macro': ['PULIZIA VETRI'], 'righe': [
      ('PULIZIA VETRI', 'ORDINARE', 'mqf', 'MSO'),
      ('PULIZIA VETRI', 'STRAORDINARIA', 'mqf', 'RFO'),
   ]},
]
# Livelli: MS = in tutti e due; RF = solo nel ripristino finito; MSO = solo nella messa in sicurezza; RFO = solo RF (alternativa a MSO); BIO = opzione Bioscud.

def norm(s): return ' '.join((s or '').upper().replace('BIOSQUD', 'BIOSCUD').split())

def main():
    cat = json.load(open(CAT))['catalogo']
    fasi = {}
    for m in cat:
        for f in m['fasi']: fasi[(norm(m['macrofase']), norm(f['fase']))] = f
    righe = [r for r in json.load(open(RIGHE)) if r.get('ultima')]
    reali = {}
    for r in righe:
        if r.get('qta') and r.get('prezzo'):
            eu = r['prezzo'] / r['qta']
            if 3 <= eu <= 600: reali.setdefault((norm(r['macrofase']), norm(r['fase'])), []).append(eu)
    def trova(mf, fase):
        k = (norm(mf), norm(fase))
        if k in fasi: return k[1], fasi[k]
        for (m2, f2), f in fasi.items():
            if m2 == k[0] and f2.startswith(k[1]): return f2, f
        return None, None
    out, avvisi = [], []
    for c in CASI:
        rr = []
        for mf, fase, q, liv in c['righe']:
            if fase.startswith('*'):
                rr.append({'macrofase': mf, 'fase': fase[1:], 'um': 'A CORPO', 'q': q, 'livello': liv, 'resa': None, 'materiale': None,
                           'albertEu': None, 'realeEu': c['aCorpo'][fase], 'realeN': 1, 'nota': 'voce libera a corpo: prezzo dal caso Fiorelli 12'})
                continue
            nome, f = trova(mf, fase)
            if not f:
                avvisi.append(f'{c["id"]}: fase non trovata nel catalogo: {mf} › {fase}'); continue
            prod, mat = f.get('prodOraria') or 0, f.get('costoMateriale') or 0
            ore = (1 / prod) * SQUADRA if prod else 0
            alb = round((ore * ORA + mat) / (1 - MLC), 2)
            v = reali.get((norm(mf), nome)) or []
            if not v and c['id'] == 'cornicione-alto': v = reali.get((norm(CR), nome.replace('H 0.30-0.60', 'H 0.30'))) or []
            rr.append({'macrofase': mf, 'fase': f['fase'], 'um': f.get('um') or '', 'q': q, 'livello': liv, 'resa': prod, 'materiale': mat,
                       'albertEu': alb, 'realeEu': round(S.median(v), 2) if v else None, 'realeN': len(v),
                       'realeP25': round(S.quantiles(v, n=4)[0], 2) if len(v) >= 4 else None,
                       'realeP75': round(S.quantiles(v, n=4)[2], 2) if len(v) >= 4 else None})
        # pratiche di riferimento: totale delle righe nelle macrofasi del caso, almeno 10 k€, deliberate prima
        tot = {}
        for r in righe:
            if norm(r['macrofase']) in {norm(m) for m in c['macro']}:
                k = r['pratica']; t = tot.setdefault(k, {'pratica': k, 'edificio': r['edificio'], 'data': r['data'], 'deliberata': r['deliberata'], 'importo': 0, 'resp': r['resp']})
                t['importo'] += r.get('prezzo') or 0
        rif = sorted(tot.values(), key=lambda t: (not t['deliberata'], -(t['importo'] >= 10000), -t['importo']))[:5]
        for t in rif: t['importo'] = round(t['importo']); t['link'] = 'https://albert.non-usato.invalid/practices/' + t['pratica']
        out.append({k: v for k, v in c.items() if k not in ('righe', 'aCorpo')} | {'righe': rr, 'riferimenti': rif, 'pratiche': len(tot)})
    dati = {'creato': datetime.datetime.now().isoformat(timespec='seconds'), 'versione': '1.0.0',
            'formula': {'squadra': SQUADRA, 'costoOra': ORA, 'mlc': MLC, 'oneri': 9.18},
            'misure': MISURE, 'casi': out, 'avvisi': avvisi,
            'fonti': 'catalogo Albert 12/10/2026 (resa, materiale, unità); dati/prezzario/righe.json (prezzi reali, ultima versione delle commesse)'}
    json.dump(dati, open(OUT, 'w'), ensure_ascii=False, indent=2)
    xlsx(dati)
    print(len(out), 'casi;', 'avvisi:', avvisi or 'nessuno')

def xlsx(d):
    import openpyxl
    from openpyxl.styles import Font, PatternFill
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Casi studio'
    ws.append(['Caso', 'Livello', 'Macrofase', 'Fase', 'U.M.', 'Quantità (formula)', 'Resa/h', 'Materiale €/u', '€/u come Albert', '€/u reale (mediana)', 'P25', 'P75', 'N. righe reali'])
    for c in ws[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='002D72')
    for c in d['casi']:
        for r in c['righe']:
            ws.append([c['nome'], r['livello'], r['macrofase'], r['fase'], r['um'], r['q'], r['resa'], r['materiale'], r['albertEu'], r['realeEu'], r.get('realeP25'), r.get('realeP75'), r['realeN']])
    ws2 = wb.create_sheet('Riferimenti')
    ws2.append(['Caso', 'Pratica', 'Edificio', 'Data', 'Deliberata', 'Importo nelle macrofasi del caso €', 'Link'])
    for c in d['casi']:
        for t in c['riferimenti']: ws2.append([c['nome'], t['pratica'], t['edificio'], t['data'], 'sì' if t['deliberata'] else 'no', t['importo'], t['link']])
    ws3 = wb.create_sheet('Legenda')
    for riga in [['Livello MS', 'compresa sia nella messa in sicurezza sia nel ripristino finito'], ['MSO', 'solo messa in sicurezza'],
                 ['RF', 'aggiunta nel ripristino finito'], ['RFO', 'solo ripristino finito (alternativa a MSO)'], ['BIO', 'opzione impermeabilizzazione Bioscud'],
                 ['Formula Albert', 'ore = 1/resa × 2 (squadra) × difficoltà/100; listino €/u = (ore × 30 + materiale) / 0,45; oneri 9,18% a parte [DA VERIFICARE]'],
                 ['Allestimento cantiere', 'escluso: blocco fisso di almeno 800 € per zona'], ['Fonti', d['fonti']], ['Creato', d['creato']]]:
        ws3.append(riga)
    for w in (ws, ws2, ws3):
        for col in w.columns: w.column_dimensions[col[0].column_letter].width = min(60, max(10, max(len(str(x.value or '')) for x in col) + 2))
    os.makedirs(os.path.dirname(XLSX), exist_ok=True); wb.save(XLSX)

if __name__ == '__main__':
    main()
