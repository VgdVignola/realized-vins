#!/usr/bin/env python3
"""Casi studio EXTRA per il dimensionatore: lavorazioni sulla guaina e sulle superfici del cornicione, costruite sulle voci del catalogo Albert.
Scrive dati/prezzario/casi-extra.json (resa e materiale presi dal catalogo; prezzo = formula Albert come gli altri casi). Si rilancia a server acceso:  python3 casi_extra.py

Log versioni (VgdV_Log)
  1.1.0  2026-11-02  Aggiunto  Pulizia dal verde: gronde, pluviali, cornicioni, coperture piane.
  1.0.0  2026-10-30  Aggiunto  Cornicioni: guaina a caldo, pulizia e vernice protettiva (antisolare), Bioscud, Sika.
"""
import json, os, urllib.request

QUI = os.path.dirname(os.path.abspath(__file__))
CALDO, FREDDO = 'IMPERMEABILIZZAZIONE CORNICIONE A CALDO', 'IMPERMEABILIZZAZIONE CORNICIONE A FREDDO'
RICETTE = [
    ('cornicione-guaina-caldo', 'Cornicioni — impermeabilizzazione a caldo con guaina bituminosa', [
        (CALDO, 'PULIZIA DEL PIANO DI POSA OGGETTO DI INTERVENTO'), (CALDO, 'FORNITURA E POSA PRIMER BITUMINOSO DI ADESIONE'),
        (CALDO, 'FORNITURA E POSA 1 STRATO DI GUAINA BITUMINOSA'), (CALDO, 'ANTISOLARE GRIGIO')]),
    ('cornicione-protettivo', 'Cornicioni — pulizia e vernice protettiva sulla guaina esistente', [
        (CALDO, 'PULIZIA DEL PIANO DI POSA OGGETTO DI INTERVENTO'), (CALDO, 'ANTISOLARE GRIGIO')]),
    ('cornicione-bioscud', 'Cornicioni — impermeabilizzazione a freddo (Bioscud BT)', [
        (FREDDO, 'PULIZIA E SPAZZOLATURA DEL PIANO DI POSA OGGETTO DI INTERVENTO'), (FREDDO, 'FORNITURA E POSA 1 STRATO BIOSCUD BT')]),
    ('cornicione-sika', 'Cornicioni — impermeabilizzazione a freddo (Sika)', [
        (FREDDO, 'PULIZIA E SPAZZOLATURA DEL PIANO DI POSA OGGETTO DI INTERVENTO'), (FREDDO, 'FORNITURA E POSA 1 STRATO SIKA 612 O 614')]),
    ('lucernaio-sigillatura', 'Lucernaio in vetro — sigillatura (silicone Sika Sikasil C + bandella butilica Sika Multiseal BT)', [
        ('IMPERMEABILIZZAZIONE COPERTURA PIANA A FREDDO', 'FORNITURA E POSA 1 STRATO SIKA 612 O 614')]),
]

VERDE = [
    ('verde-gronde', 'Pulizia dal verde — gronde e canali', 'GRONDE', 'PULIZIA DI GRONDA', 'ml'),
    ('verde-pluviali', 'Pulizia dal verde — pluviali (⚠️ voce «Pulizia di gronda»: da concordare con l’RA)', 'GRONDE', 'PULIZIA DI GRONDA', 'ml'),
    ('verde-cornicioni', 'Pulizia dal verde — cornicioni (⚠️ voce «Pulizia e spazzolatura»: da concordare con l’RA)', FREDDO, 'PULIZIA E SPAZZOLATURA', 'ml'),
    ('verde-coperture', 'Pulizia dal verde — coperture piane (⚠️ voce «Pulizia e spazzolatura»: da concordare con l’RA)', 'IMPERMEABILIZZAZIONE COPERTURA PIANA A FREDDO', 'PULIZIA E SPAZZOLATURA', 'mqc'),
]


def main():
    cat = json.load(urllib.request.urlopen('http://127.0.0.1:9901/api/preventivatore/dati', timeout=30))['catalogo']
    F = json.load(urllib.request.urlopen('http://127.0.0.1:9901/api/casi-studio', timeout=30))['formula']
    casi = []
    for cid, nome, voci in RICETTE:
        righe, macro = [], []
        for mf, fase in voci:
            m = next(x for x in cat if x['macrofase'] == mf)
            f = next(x for x in m['fasi'] if x['fase'].upper().startswith(fase.upper()))
            resa, mat = f.get('prodOraria') or 0, f.get('costoMateriale') or 0
            ore = (1 / resa * F['squadra']) if resa else 0
            righe.append({'macrofase': mf, 'fase': f['fase'], 'um': f.get('um') or 'ML', 'q': 'mqs' if cid.startswith('lucernaio') else 'ml', 'livello': 'MS', 'resa': resa, 'materiale': mat,
                          'albertEu': round((ore * F['costoOra'] + mat) / (1 - F['mlc']), 2), 'realeEu': None, 'realeN': 0, 'realeP25': None, 'realeP75': None})
            if mf not in macro:
                macro.append(mf)
        casi.append({'id': cid, 'nome': nome, 'misure': ['mqs'] if cid.startswith('lucernaio') else ['ml', 'mqs'], 'esempio': {'ml': 0, 'mqs': 40} if cid.startswith('lucernaio') else {'ml': 40, 'mqs': 20}, 'unitaSintesi': 'mq' if cid.startswith('lucernaio') else 'ml', 'bioscud': 'bioscud' in cid, 'macro': macro, 'righe': righe,
                     'riferimenti': [], 'pratiche': [], 'extra': True})
    # 1.1.0 — pulizia dal verde: Albert non ha una voce dedicata, si usa quella di pulizia della stessa parte; prezzo reale dalle pratiche se c'è
    reali = {(r['macrofase'], r['fase']): r for c in json.load(open(os.path.join(QUI, 'dati', 'prezzario', 'casi-studio.json')))['casi'] for r in c['righe']}
    for cid, nome, mf, fase, mis in VERDE:
        m = next(x for x in cat if x['macrofase'] == mf)
        f = next(x for x in m['fasi'] if x['fase'].upper().startswith(fase))
        resa, mat = f.get('prodOraria') or 0, f.get('costoMateriale') or 0
        ore = (1 / resa * F['squadra']) if resa else 0
        re_ = reali.get((mf, f['fase'])) or {}
        casi.append({'id': cid, 'nome': nome, 'misure': [mis], 'esempio': {mis: 20}, 'unitaSintesi': 'mq' if mis == 'mqc' else 'ml', 'bioscud': False, 'macro': [mf],
                     'righe': [{'macrofase': mf, 'fase': f['fase'], 'um': f.get('um') or 'ML', 'q': mis, 'livello': 'MS', 'resa': resa, 'materiale': mat,
                                'albertEu': round((ore * F['costoOra'] + mat) / (1 - F['mlc']), 2), 'realeEu': re_.get('realeEu'), 'realeN': re_.get('realeN', 0),
                                'realeP25': re_.get('realeP25'), 'realeP75': re_.get('realeP75')}],
                     'riferimenti': [], 'pratiche': [], 'extra': True})
    with open(os.path.join(QUI, 'dati', 'prezzario', 'casi-extra.json'), 'w') as fh:
        json.dump({'casi': casi, 'creato': __import__('time').strftime('%Y-%m-%dT%H:%M:%S')}, fh, ensure_ascii=False, indent=1)
    for c in casi:
        print(c['id'], [(r['fase'][:40], r['um'], r['albertEu']) for r in c['righe']])


if __name__ == '__main__':
    main()
