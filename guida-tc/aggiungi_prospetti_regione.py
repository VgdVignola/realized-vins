"""VinS Realized · Aggiunge i Comuni di una regione alla Pipeline (dati/prospetti.json): una lista «Comuni della <Regione> (Indice PA)».
Uso: REGIONE=basilicata python3 aggiungi_prospetti_regione.py   (non tocca i Comuni già presenti)"""
import json, os, datetime
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
REGIONE = os.environ.get('REGIONE', 'basilicata').lower(); NOME = {'emilia': 'Emilia-Romagna', 'piemonte': 'Piemonte', 'valledaosta': 'Valle d’Aosta', 'lombardia': 'Lombardia', 'trentino': 'Trentino-Alto Adige', 'veneto': 'Veneto', 'friuli': 'Friuli-Venezia Giulia', 'liguria': 'Liguria', 'sicilia': 'Sicilia', 'sardegna': 'Sardegna'}.get(REGIONE, REGIONE.capitalize()); LID = f'ls-comuni-{REGIONE}'
R = [c for c in json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni'] if (c.get('regione') or 'Campania') == NOME]
P = json.load(open(os.path.join(DATI, 'prospetti.json'))); gia = {p['id'] for p in P['prospetti']}; ora = datetime.datetime.now().isoformat(timespec='seconds')
if not any(l['id'] == LID for l in P['liste']):
    P['liste'].append({'id': LID, 'nome': f'Comuni della {NOME} (Indice PA)', 'descrizione': f'{len(R)} Comuni di {", ".join(sorted({c["provincia"] for c in R}))} da Indice PA open data: PEC, sindaco/responsabile, indirizzo, sito, codice IPA.',
                       'fonte': 'ipa', 'creata': ora, 'personale': True, 'proprietario': 'Vincenzo Vignola'})
n = 0
for c in R:
    if c['id'] in gia: continue
    r = c['responsabileIPA']
    P['prospetti'].append({'id': c['id'], 'listaId': LID, 'nome': 'Comune di ' + c['nome'], 'ruolo': 'ente · Comune', 'studio': 'Comune di ' + c['nome'], 'telefono': '', 'telefoni': [],
        'email': c['mail'], 'emailPec': False, 'sito': c['sito'].replace('https://', ''), 'indirizzo': c['indirizzo'], 'cap': c['cap'], 'citta': c['nome'], 'zona': c['provincia'], 'codiceFiscale': c['cf'],
        'fonte': 'Indice PA (IPA) open data · ' + datetime.date.today().strftime('%d/%m/%Y'),
        'extra': {'pec': c['pec'], 'codiceIPA': c['ipa'], 'istat': c['istat'], 'responsabile': r['nome'], 'titoloResponsabile': r['titolo'], 'aggiornatoIPA': c['aggiornatoIPA']},
        'proprietario': 'Vincenzo Vignola', 'tentativi': 0, 'storia': [], 'prossimaData': '', 'prossimaAzione': '', 'motivoScarto': '', 'clienteId': '', 'creato': ora, 'aggiornato': ora, 'fase': 'da_contattare', 'priorita': 0})
    n += 1
json.dump(P, open(os.path.join(DATI, 'prospetti.json'), 'w'), ensure_ascii=False, indent=1); print(n, 'Comuni aggiunti alla pipeline')
