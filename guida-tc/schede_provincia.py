"""Rigenera le schede PDF di tutti i Comuni di una provincia: python3 schede_provincia.py NA"""
import json, sys, scheda_comune_pdf as SC
P = sys.argv[1]; n = 0
for c in json.load(open('dati/rubrica-comuni.json'))['comuni']:
    if c['provincia'] == P:
        try: n += 1 if SC.genera(c['ipa']) else 0
        except Exception as e: print('scheda non riuscita', c['nome'], str(e)[:60], flush=True)
print(P, n, 'schede', flush=True)
