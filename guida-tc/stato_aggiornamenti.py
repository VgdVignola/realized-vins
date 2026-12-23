"""VinS Realized · Stato degli aggiornamenti (barra in alto a destra). Nessun modello di linguaggio.
Per ogni fonte: fino a quale mese abbiamo i dati, quale mese ci si aspetta oggi (tenendo conto dei ritardi di pubblicazione), % di completezza.
Per i Comuni: % con coordinate, spesa, contratti, verifica Consip, opere, pagamenti, albo, scheda PDF.
Elenca anche i dati da estrarre con strumenti più potenti (modelli di linguaggio come Opus) perché le regole fisse non bastano.
Uso: python3 stato_aggiornamenti.py  → dati/stato-aggiornamenti.json"""
import json, os, glob, datetime, collections
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati')
C = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Hermes/Realized - VinS/realized-dati'))
LOC = os.path.join(os.path.dirname(QUI), 'fonti-locali', 'anac')
ANAC = os.path.join(C, 'fonti', 'anac')   # dopo lo spostamento è un collegamento alla cartella sul Mac
def j(n, d=None):
    try: return json.load(open(os.path.join(D, n)))
    except ValueError: return __import__('archivio_sicuro').rovinato(os.path.join(D, n), d)
    except Exception: return d
oggi = datetime.date.today(); MESE = oggi.strftime('%Y-%m')
def meno(m, n):
    y, mm = int(m[:4]), int(m[5:7]) - n
    while mm <= 0: mm += 12; y -= 1
    return f'{y:04d}-{mm:02d}'
def gap(a, b):  # mesi da a a b
    return (int(b[:4]) * 12 + int(b[5:7])) - (int(a[:4]) * 12 + int(a[5:7])) if a and b else None
R = j('rubrica-comuni.json', {'comuni': []})['comuni']; N = len(R) or 1
E = (j('energia-comuni.json', {}) or {}); EC = E.get('comuni', {})
fonti = []
def fonte(chiave, nome, ultimo, atteso, freq, come, nota=''):
    g = gap(ultimo, atteso) if ultimo else None
    pct = 0 if not ultimo else max(0, min(100, round(100 - 100 * max(0, g) / 6)))  # 6 mesi indietro = 0%
    fonti.append({'chiave': chiave, 'nome': nome, 'datiAl': ultimo or '—', 'atteso': atteso, 'mesiMancanti': max(0, g) if g is not None else None, 'pct': pct, 'frequenza': freq, 'come': come, 'nota': nota})
# SIOPE: pubblicazione mensile, di solito con circa 1 mese di ritardo
fonte('siope', 'Spesa energia (SIOPE)', E.get('siopeFinoA', ''), meno(MESE, 1), 'mensile', 'script (scarica_fonti.sh, analisi_energia.py)')
# ANAC: file mensili, mese precedente disponibile
mesi_anac = collections.Counter()
for f in glob.glob(os.path.join(ANAC, '*', 'cig_csv_*.zip')):
    b = os.path.basename(f)[8:15].replace('_', '-'); mesi_anac[b] += 1
fonte('anac', 'Contratti (ANAC CIG)', max(mesi_anac) if mesi_anac else '', meno(MESE, 1), 'mensile', 'script (scarica_anac_regione.py, dividi_anac_regioni.py)', 'I file 2026 non risultano ancora scaricati: il sito ANAC il 25/11 rifiutava le richieste; li riprova l’aggiornamento notturno.')
MJ = j('cig-madri.json', {}) or {}; lm = [x[8:15].replace('_', '-') for x in MJ.get('letti', [])]
fonte('madri', 'Convenzioni madre (Consip e centrali)', max(lm) if lm else '', meno(MESE, 1), 'mensile', 'script (cig_madri.py)', f"{len(MJ.get('madri', {}))} convenzioni riconosciute")
VA = j('verifica-acquisto.json', {}) or {}
fonte('verifica', 'Verifica Consip / salvaguardia', (VA.get('_creato') or '')[:7], MESE, 'dopo ogni aggiornamento ANAC/SIOPE', 'script (verifica_acquisto.py)')
RF = j('realized-fonti.json', {}) or {}
ipa = (RF.get('ipa') or {}).get('datiAl') or ''
fonte('ipa', 'Uffici e referenti (Indice PA, Interno, ISTAT)', ipa[:7], meno(MESE, 5), 'semestrale (regola: dati con meno di 6 mesi non si riscaricano)', 'script (rubrica_comuni.py)')
PUN = j('pun-gme.json', {}) or {}
ps = sorted(x.get('lunedi', '') for x in (PUN.get('settimane') or []))
fonte('pun', 'Prezzo PUN (GME)', (ps[-1][:7] if ps else ''), MESE, 'settimanale', 'script (aggiorna_pun.py)')
OPJ = j('opere-comuni.json', {}) or {}
fonte('opere', 'Opere pubbliche (OpenCUP/ANAC)', (OPJ.get('letto') or '')[:7], meno(MESE, 3), 'trimestrale', 'script (opencup_estrai.py, opere_comuni.py)')
AU = os.path.join(os.path.dirname(QUI), 'fonti-ufficiali', 'salvaguardia-acquirente-unico')
fonte('salv', 'Esercenti di salvaguardia (Acquirente Unico)', '2026-11' if glob.glob(os.path.join(AU, '*2027-2028*')) else '', '2026-11', 'biennale', 'PDF ufficiale')
# copertura per Comune
G = j('geo-comuni.json', {}) or {}; OP = (OPJ.get('comuni') or {})
TP = set(os.path.basename(f)[:-5].lower() for f in glob.glob(os.path.join(D, 'rubrica-pagamenti', '*.json')))
import fornitori_pod as FP
albo = sum(1 for c in R if (lambda P: P and not P.get('errore') and (P.get('n_atti_letti') or 0) > 0)(FP.pilota(c['ipa'])))
cop = collections.OrderedDict()
cop['coordinate'] = sum(1 for c in R if c['id'] in G or c['ipa'] in G)
cop['spesa SIOPE'] = sum(1 for c in R if (EC.get(c['ipa']) or {}).get('siope'))
cop['contratti ANAC'] = sum(1 for c in R if (EC.get(c['ipa']) or {}).get('contratti'))
cop['verifica Consip con esito'] = sum(1 for c in R if (VA.get(c['ipa']) or {}).get('stato') not in (None, 'dati_insufficienti'))
cop['opere (OpenCUP)'] = sum(1 for c in R if c.get('cf', '').zfill(11) in OP)
cop['pagamenti in trasparenza letti'] = sum(1 for c in R if c['ipa'].lower() in TP)
cop['albo pretorio letto'] = albo
copertura = [{'voce': k, 'n': v, 'tot': N, 'pct': round(100 * v / N)} for k, v in cop.items()]
# regioni
reg = collections.defaultdict(lambda: [0, 0])
for c in R:
    r = c.get('regione') or 'Campania'; reg[r][0] += 1; reg[r][1] += (VA.get(c['ipa']) or {}).get('stato') not in (None, 'dati_insufficienti')
regioni = [{'regione': r, 'comuni': a, 'conEsito': b, 'pct': round(100 * b / a)} for r, (a, b) in sorted(reg.items())]
# da estrarre con strumenti più potenti (modelli di linguaggio)
nd = sum(1 for v in VA.values() if isinstance(v, dict) and v.get('stato') == 'dati_insufficienti')
npro = sum(1 for v in VA.values() if isinstance(v, dict) and v.get('stato') in ('salv_probabile',))
llm = [
 {'cosa': 'Comuni con dati insufficienti', 'quanti': nd, 'perche': 'Nessun CIG luce né canone riconoscibile: servono lettura di delibere/determine e bilanci in PDF scritti in modo libero.', 'strumento': 'Opus 5.5 su atti scaricati (per lotti, con conferma)'},
 {'cosa': 'Salvaguardia probabile da confermare', 'quanti': npro, 'perche': 'La durata delle convenzioni è stimata: serve leggere l’atto di adesione o la determina di proroga.', 'strumento': 'Opus 5.5 / Nemotron su atti dell’albo'},
 {'cosa': 'Albi pretori non Halley', 'quanti': N - albo, 'perche': 'Piattaforme diverse e pagine non strutturate: un modello può riconoscere la struttura e scrivere l’adattatore.', 'strumento': 'Claude Code per scrivere gli adattatori, poi script'},
 {'cosa': 'Pagamenti in trasparenza disordinati', 'quanti': len(TP), 'perche': 'File XLS/PDF con colonne diverse e testo sporco: un modello estrae beneficiario, importo, oggetto.', 'strumento': 'Nemotron (locale/economico), Opus per i casi difficili'},
 {'cosa': 'Contenuto dei canoni (luce inclusa?)', 'quanti': sum(1 for v in VA.values() if isinstance(v, dict) and v.get('stato') == 'energia_canone'), 'perche': 'Capire se l’energia è dentro il canone richiede leggere il contratto o il capitolato.', 'strumento': 'Opus 5.5 su contratto/capitolato'},
 {'cosa': 'Opere completate e POD collegati', 'quanti': cop['opere (OpenCUP)'], 'perche': 'OpenCUP dice finanziato/attivo, non quali contatori alimenta l’opera: servono collaudo, determina di liquidazione o bollette.', 'strumento': 'Opus 5.5 su atti + verifica con il tecnico'}]
tot = round(sum(f['pct'] for f in fonti) / len(fonti) * 0.5 + sum(x['pct'] for x in copertura) / len(copertura) * 0.5)
base = round(sum(f['pct'] for f in fonti) / len(fonti))
out = {'creato': datetime.datetime.now().isoformat(timespec='minutes'), 'meseCorrente': MESE, 'totale': tot, 'fontiPct': base,
       'fonti': fonti, 'copertura': copertura, 'regioni': regioni, 'daLLM': llm,
       'notte': j('aggiornamento-notte.json', {}) or {}, 'rotazione': j('rotazione.json', {}) or {}, 'errori': [x for x in (j('errori.json', []) or []) if x.get('stato') != 'risolto'], 'daFare': j('da-fare.json', []) or []}
json.dump(out, open(os.path.join(D, 'stato-aggiornamenti.json'), 'w'), ensure_ascii=False, indent=1)
print('totale', tot, '% · fonti', base, '%')
