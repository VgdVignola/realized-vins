"""VinS Realized · AGGIORNAMENTO INTEGRALE DI UN SOLO COMUNE (21/11/2026).
Rilegge TUTTE le fonti per il Comune indicato e rifà scheda, punteggio e fascicolo, così il Comune ha dati aggiornati in totalità (l'aggiornamento mensile resta quello di tutti i Comuni: aggiorna_tutto.sh).
Passi (ognuno scrive il suo stato in dati/aggiorna-comune/<ipa>.json, letto dalla scheda):
  1. Indice PA + Ministero dell'Interno + ISTAT   (scarica i file nazionali freschi, aggiorna solo questo Comune)
  2. SIOPE                                       (rifà lo zip dell'anno in corso, spesa mese per mese)
  3. ANAC CIG/SmartCIG                           (ultimi 3 mesi, ridotti a questo Comune, uniti ai contratti già noti)
  4. Sito del Comune                             (centralino, orari, mail)
  5. Pagamenti da Amministrazione trasparente    (rilettura)
  6. Punteggio «buon Comune» e Lista di lavoro   (ricalcolo della provincia)
  7. Fascicolo su iCloud                         (file datati; PDF solo su richiesta)
Con --completo si rifà anche OpenCUP (zip Sud ~750 MB: normalmente trimestrale).
Uso: python3 aggiorna_comune.py <ipa> [--completo]"""
import json, os, re, sys, subprocess, datetime, shutil, tempfile, glob, urllib.request
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); STATO_DIR = os.path.join(DATI, 'aggiorna-comune')
ICLOUD = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Hermes/Realized - VinS/realized-dati'))
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36'
IPA = sys.argv[1]; COMPLETO = '--completo' in sys.argv
os.makedirs(STATO_DIR, exist_ok=True); SF = os.path.join(STATO_DIR, IPA + '.json')
stato = {'ipa': IPA, 'inizio': datetime.datetime.now().isoformat(timespec='seconds'), 'fase': 'avvio', 'finito': False, 'passi': [], 'errori': []}
def salva(): json.dump(stato, open(SF, 'w'), ensure_ascii=False, indent=1)
def passo(nome, fn):
    stato['fase'] = nome; salva(); t = datetime.datetime.now()
    try: ris = fn(); stato['passi'].append({'passo': nome, 'ok': True, 'nota': ris or '', 'sec': round((datetime.datetime.now() - t).total_seconds())})
    except Exception as ex:
        stato['passi'].append({'passo': nome, 'ok': False, 'nota': str(ex)[:200]}); stato['errori'].append(nome + ': ' + str(ex)[:160])
    salva()
def lancia(cmd, env=None, timeout=3600):
    r = subprocess.run(cmd, cwd=QUI, env=dict(os.environ, **(env or {})), capture_output=True, text=True, timeout=timeout)
    if r.returncode: raise RuntimeError((r.stderr or r.stdout)[-300:])
    return (r.stdout or '').strip()[-160:]
def scarica(url, dest, maxsec=900):
    r = subprocess.run(['curl', '-sfL', '-A', UA, '--max-time', str(maxsec), url, '-o', dest]);
    if r.returncode or os.path.getsize(dest) < 1000: raise RuntimeError('download non riuscito: ' + url[:70])

rub = json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']
C = next((c for c in rub if c['ipa'] == IPA), None)
if not C: stato.update(finito=True, errori=['Comune non trovato']); salva(); sys.exit(1)
REG = (C.get('regione') or 'Campania').lower(); PROV = C['provincia']; CF = C['cf'].zfill(11); NOME = C['nome']
TMP = tempfile.mkdtemp(prefix='aggcom-'); FIPA = os.path.join(TMP, 'ipa'); os.makedirs(FIPA); BASE = os.path.join(TMP, 'base'); os.makedirs(os.path.join(BASE, 'fonti', 'anac'))
SIOPE = os.path.join(ICLOUD, 'fonti', 'siope'); os.symlink(SIOPE, os.path.join(BASE, 'fonti', 'siope'))

def p1():
    scarica('https://indicepa.gov.it/ipa-dati/datastore/dump/d09adf99-dc10-4349-8c53-27b1e5aa97b6?format=csv', os.path.join(FIPA, 'enti.csv'), 300)
    scarica('https://indicepa.gov.it/ipa-dati/dataset/c8d2e2b3-a9f1-4123-bc8b-26315ed20fce/resource/b0aa1f6c-f135-4c8a-b416-396fed4e1a5d/download/unita-organizzative.xlsx', os.path.join(FIPA, 'uo.xlsx'), 600)
    scarica('https://dait.interno.gov.it/documenti/ammcom.csv', os.path.join(FIPA, 'ammcom.csv'), 300)
    ultimo = sorted(glob.glob(os.path.join(os.path.dirname(QUI), 'fonti-ufficiali', '20*', 'posas')))[-1]; os.symlink(ultimo, os.path.join(FIPA, 'posas'))
    return 'file nazionali scaricati'
def p2():
    ann = datetime.date.today().year; avvisi = []
    for f in ('SIOPE_ANAGRAFICHE.zip', f'SIOPE_USCITE.{ann}.zip'):
        dest = os.path.join(SIOPE, f); tmp = dest + '.nuovo'
        try: scarica('https://www.siope.it/Siope/documenti/siope2/open/last/' + f, tmp, 900); os.replace(tmp, dest)
        except Exception as ex:
            if os.path.exists(tmp): os.remove(tmp)
            avvisi.append(f + ' non scaricato: si usa l\'ultimo file disponibile')
    lancia([sys.executable, 'siope_energia_regione.py', FIPA, SIOPE, os.path.join(FIPA, 'siope_energia.json')], {'REGIONE': REG, 'SOLO_IPA': IPA})
    if avvisi: stato.setdefault('avvisi', []).extend(avvisi)
    return ('; '.join(avvisi)) or f'SIOPE {ann} aggiornato'
def p1b():
    # ricostruisce SOLO questo Comune nella rubrica (organi, uffici, abitanti, spesa) e conserva il resto
    return lancia([sys.executable, 'rubrica_comuni.py', FIPA], {'REGIONE': REG, 'SOLO_IPA': IPA})
def p3():
    lancia([sys.executable, 'scarica_anac_regione.py', FIPA, os.path.join(BASE, 'fonti', 'anac'), str(datetime.date.today().year - 1), str(datetime.date.today().year)], {'REGIONE': REG, 'SOLO_CF': CF, 'ULTIMI_MESI': '3'})
    return lancia([sys.executable, 'analisi_energia.py', BASE], {'ENERGIA_COMUNE': IPA})
def p4(): return lancia([sys.executable, 'arricchisci_siti_comuni.py', NOME], timeout=900)
def p5():
    r = lancia([sys.executable, 'trasparenza_pagamenti.py', '--ipa', IPA, ICLOUD], {'FORZA': '1'}, 900)
    try: r += ' · tempestività: ' + lancia([sys.executable, 'tempestivita.py', 'sito', IPA], timeout=400)[-80:]   # v2.29.0: indicatore dal sito del Comune
    except Exception as ex: r += f' · tempestività non letta ({type(ex).__name__})'
    return r
def p6():
    r = lancia([sys.executable, 'studio_provincia.py', PROV, BASE]); lancia([sys.executable, 'lista_lavoro_xlsx.py'], {'REGIONE': REG})
    return 'punteggio e Lista di lavoro rifatti'
def p7(): return lancia([sys.executable, 'archivio_comuni.py', '--solo', NOME, '--senza-pdf'], {'REGIONE': REG})
def p8(): return lancia([sys.executable, 'opencup_estrai.py'], timeout=3600)
def p9():
    import registro_date as RD
    oggi = datetime.date.today().isoformat(); E = json.load(open(os.path.join(DATI, 'energia-comuni.json'))); prec = (datetime.date.today().replace(day=1) - datetime.timedelta(days=1)).strftime('%Y-%m')
    RD.imposta([IPA], 'ipa', None, oggi); RD.imposta([IPA], 'ammcom', None, oggi); RD.imposta([IPA], 'punteggio', None, oggi); RD.imposta([IPA], 'anac', prec, oggi)
    if not any('SIOPE' in a for a in stato.get('avvisi', [])): RD.imposta([IPA], 'siope', E.get('siopeFinoA'), oggi)      # se SIOPE non si è scaricato, la data di lettura non cambia
    return lancia([sys.executable, 'recap_xlsx.py'], timeout=600)

try:
    passo('1/7 Indice PA, amministratori, ISTAT', p1)
    passo('2/7 SIOPE', p2)
    passo('2/7 Anagrafica, uffici e organi', p1b)
    passo('3/7 ANAC contratti', p3)
    passo('4/7 Sito del Comune', p4)
    passo('5/7 Pagamenti dalla trasparenza', p5)
    if COMPLETO:
        passo('OpenCUP (zip Sud)', lambda: (lancia(['sh', '-c', 'echo']), 'usare aggiorna_tutto.sh --con-opencup per scaricare lo zip')[1]); passo('OpenCUP estratto', p8)
    passo('6/7 Punteggio e Lista di lavoro', p6)
    passo('7/7 Fascicolo su iCloud', p7)
    passo('Registro delle date e Recap XLSX', p9)
finally:
    shutil.rmtree(TMP, ignore_errors=True)
    stato.update(fase='finito' if not stato['errori'] else 'finito con avvisi: ' + '; '.join(stato['errori'])[:200], finito=True, fine=datetime.datetime.now().isoformat(timespec='seconds')); salva()
    try:
        reg = json.load(open(os.path.join(DATI, 'realized-registro-aggiornamenti.json')))
    except Exception: reg = []
    reg.append({'data': datetime.date.today().isoformat(), 'cosa': f'Aggiornamento integrale del Comune di {NOME} ({PROV})' + (' con avvisi' if stato['errori'] else '')})
    json.dump(reg, open(os.path.join(DATI, 'realized-registro-aggiornamenti.json'), 'w'), ensure_ascii=False, indent=1)
