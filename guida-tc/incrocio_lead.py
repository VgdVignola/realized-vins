"""Incrocio Clienti vs Napoli Lead -> lista «Da contattare» dei possibili clienti.

Legge il foglio «Non presenti in Clienti» (gli studi del lead di Napoli che non risultano
tra i Clienti). NUOVO = nessun riscontro; DA VERIFICARE = riscontro debole (stesso indirizzo
o stesso nome di un cliente) da controllare a mano. Le righe vuote in fondo al foglio si ignorano.
Idempotente: ripetuto non duplica; chi e' gia' nei possibili clienti riceve solo il segno.
"""
import re
import openpyxl
import anagrafica, prospetti

NOME_LISTA = 'Incrocio Clienti vs Napoli Lead'
FOGLIO = 'Non presenti in Clienti'


def leggi(percorso):
    wb = openpyxl.load_workbook(percorso, data_only=True, read_only=True)
    ws = wb[FOGLIO]
    righe = ws.iter_rows(values_only=True)
    testa = [str(x or '').strip() for x in next(righe)]
    out = []
    for r in righe:
        d = dict(zip(testa, r))
        if d.get('Esito') in ('NUOVO', 'DA VERIFICARE') and anagrafica.pulisci(d.get('Studio / Amministratore')):
            out.append(d)
    return out


def _grezzo(d, file, chi):
    fonti = [f.strip() for f in re.split(r'\s\+\s', str(d.get('Fonte Dati') or '')) if f.strip()]
    voto, rec = prospetti._voto(str(d.get('Valutazione') or '')) if d.get('Valutazione') else (None, 0)
    try:
        rec = int(float(d.get('N. Recensioni') or 0))
    except Exception:
        pass
    return {'nome': d['Studio / Amministratore'], 'telefoni': [d.get('Telefono')], 'email': d.get('Email'),
            'sito': d.get('Sito Web'), 'indirizzo': d.get('Indirizzo Completo'),
            'cap': d.get('CAP') if re.fullmatch(r'\d{5}', str(d.get('CAP') or '')) else '',
            'citta': d.get('Comune'), 'zona': d.get('Quartiere / Zona') if d.get('Quartiere / Zona') != 'Intero Comune' else '',
            'fonte': 'Ricerca personale di %s' % chi,
            'extra': {'origine': 'personale', 'proprietario': chi, 'file': file, 'fontiOriginali': fonti,
                      'voto': voto, 'recensioni': rec}}


def importa(dati, clienti, percorso, proprietario, adesso, file=''):
    """dati = contenuto di prospetti.json (modificato sul posto). Restituisce i conteggi."""
    lista = next((l for l in dati['liste'] if l.get('nome') == NOME_LISTA), None)
    if not lista:
        lista = prospetti.nuova_lista(NOME_LISTA, 'excel', proprietario, adesso,
                                      'Studi del Napoli Lead che non risultano tra i Clienti (incrocio del %s). '
                                      'V arancione sulla mappa. NUOVO = nessun riscontro; DA VERIFICARE = '
                                      'possibile corrispondenza con un cliente.' % adesso[:10])
        lista['personale'] = True
        dati['liste'].append(lista)
    esistenti = dati['prospetti']
    per_chiave = {}
    per_nome = {}
    for p in esistenti:
        for k in prospetti.chiavi(p):
            per_chiave.setdefault(k, p)
        per_nome.setdefault((prospetti._nome_norm(p.get('nome')), prospetti._nome_norm(p.get('citta'))), p)
    conti = {'righe': 0, 'nuovi': 0, 'giaPresenti': 0, 'giaClienti': 0, 'daVerificare': 0}
    gia_clienti = set()
    for c in clienti:
        gia_clienti |= prospetti.chiavi(c)
    eliminati = set(dati.get('eliminatiIncrocio') or [])
    for d in leggi(percorso):
        conti['righe'] += 1
        if prospetti._nome_norm(d.get('Studio / Amministratore')) + '|' + prospetti._nome_norm(d.get('Comune')) in eliminati:
            conti['eliminatiPrima'] = conti.get('eliminatiPrima', 0) + 1
            continue
        g = _grezzo(d, file, proprietario)
        n = prospetti.nuovo_prospetto(g, lista['id'], proprietario, adesso)
        segno = {'esito': d['Esito'], 'clienteCorrispondente': d.get('Cliente corrispondente') or '',
                 'campi': d.get('Campi coincidenti') or ''}
        if d['Esito'] == 'DA VERIFICARE':
            conti['daVerificare'] += 1
        k = prospetti.chiavi(n)
        if k & gia_clienti:
            conti['giaClienti'] += 1
            continue
        esiste = next((per_chiave[x] for x in k if x in per_chiave), None) \
            or per_nome.get((prospetti._nome_norm(n['nome']), prospetti._nome_norm(n['citta'])))
        if esiste:
            esiste['incrocio'] = segno          # gia' nei possibili clienti: solo il segno
            conti['giaPresenti'] += 1
            continue
        n['incrocio'] = segno
        esistenti.append(n)
        for x in k:
            per_chiave.setdefault(x, n)
        per_nome[(prospetti._nome_norm(n['nome']), prospetti._nome_norm(n['citta']))] = n
        conti['nuovi'] += 1
    return dict(conti, listaId=lista['id'])
