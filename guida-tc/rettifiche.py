"""VinS Realized · Rettifiche e note manuali sulle schede dei Comuni (v1.36.0, 30/11/2026). Solo Python.
Regole di Vincenzo (30/11): la scheda si produce SEMPRE in automatico dalle fonti; le informazioni date a mano si AGGIUNGONO e si vedono:
 · dato della fonte barrato, nuovo valore evidenziato in giallo con ✏️ e la fonte («a mano»);
 · una rettifica resta valida finché la FONTE non cambia: se il valore automatico cambia, la rettifica non si applica più e compare «da ricontrollare»;
 · le note libere compaiono gialle nella sezione «Note e rettifiche». Nulla si cancella: ogni voce ha data e origine.
File: dati/rettifiche/<ipa>.json"""
import json, os, time
QUI = os.path.dirname(os.path.abspath(__file__)); DIR = os.path.join(QUI, 'dati', 'rettifiche'); os.makedirs(DIR, exist_ok=True)


def carica(ipa):
    try: return json.load(open(os.path.join(DIR, ipa + '.json')))
    except Exception: return {'ipa': ipa, 'voci': []}


def _salva(d):
    f = os.path.join(DIR, d['ipa'] + '.json'); json.dump(d, open(f + '.tmp', 'w'), ensure_ascii=False, indent=1); os.replace(f + '.tmp', f)


def aggiungi(ipa, tipo, testo='', vecchio='', nuovo='', fonte='a mano', origine='comando'):
    """tipo: 'rettifica' (vecchio→nuovo, barra il vecchio) oppure 'nota' (testo libero)"""
    d = carica(ipa); v = {'id': '%s-%d' % (ipa, len(d['voci']) + 1), 'tipo': tipo, 'testo': testo.strip(), 'vecchio': vecchio.strip(), 'nuovo': nuovo.strip(),
                          'fonte': fonte.strip() or 'a mano', 'origine': origine, 'data': time.strftime('%Y-%m-%d'), 'stato': 'attiva'}
    d['voci'].append(v); _salva(d); return v


def chiudi(ipa, vid):
    d = carica(ipa)
    for v in d['voci']:
        if v['id'] == vid: v['stato'] = 'chiusa'; v['chiusa'] = time.strftime('%Y-%m-%d')
    _salva(d)
