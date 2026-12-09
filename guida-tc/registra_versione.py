"""v3.0.0 — Registro delle versioni (VgdV_Log) da riga di comando, con le colonne sempre al loro posto.

Uso:
  python3 registra_versione.py v3.0.0 Aggiunto "Dettaglio" "Richiesta di origine" "file1, file2"
  python3 registra_versione.py --ripara        # riallinea le righe con le colonne sfasate

Colonne di archivio_versioni.xlsx:
  Versione · Data · Orario · Modello LLM · Tipo Intervento · Dettaglio Modifiche · Prompt Origine · File Impattati · Riferimento Sito
Autore: Vincenzo Arch. Vignola — Scheda VgdV per Realized
"""
import os
import sys
import time

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
ARCHIVIO = os.path.join(BASE, 'archivio_versioni.xlsx')
TIPI = ('Aggiunto', 'Modificato', 'Corretto', 'Rimosso', 'Sicurezza', 'Deprecato', 'Ristrutturato')
MODELLO = 'claude-opus-5-5'


def registra(versione, tipo, dettaglio, prompt='', file_impattati='', modello=MODELLO):
    if tipo not in TIPI:
        raise SystemExit('Tipo non valido: %s (ammessi: %s)' % (tipo, ', '.join(TIPI)))
    wb = openpyxl.load_workbook(ARCHIVIO)
    ws = wb[wb.sheetnames[0]]
    gia = {str(r[0]) for r in ws.iter_rows(min_row=2, values_only=True) if r and r[0]}
    if versione in gia:
        raise SystemExit('La versione %s è già nel registro' % versione)
    ws.append([versione, time.strftime('%Y-%m-%d'), time.strftime('%H:%M:%S'), modello, tipo,
               dettaglio, prompt, file_impattati, ''])
    wb.save(ARCHIVIO)
    print('registrata', versione)


def ripara():
    """righe scritte con Tipo nella colonna Orario, Dettaglio in Modello e Prompt in Tipo"""
    wb = openpyxl.load_workbook(ARCHIVIO)
    ws = wb[wb.sheetnames[0]]
    n = 0
    for riga in ws.iter_rows(min_row=2):
        v = [c.value for c in riga]
        if len(v) < 9 or not v[0]:
            continue
        if v[2] in TIPI and v[4] not in TIPI and not v[5]:
            tipo, dettaglio, prompt = v[2], v[3], v[4]
            riga[2].value = ''
            riga[3].value = MODELLO
            riga[4].value = tipo
            riga[5].value = dettaglio
            riga[6].value = prompt
            n += 1
    wb.save(ARCHIVIO)
    print('righe riallineate:', n)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--ripara']:
        ripara()
    elif len(a) >= 3:
        registra(a[0], a[1], a[2], a[3] if len(a) > 3 else '', a[4] if len(a) > 4 else '')
    else:
        print(__doc__)
