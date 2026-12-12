"""VinS Realized · Avvisi dei giri automatici (v2.9.0, 12/12/2026). Nessun modello di linguaggio.
Quando un passo del giro notturno, un servizio systemd o l'aggiornamento da GitHub falliscono, questo script AGGIUNGE una riga
a dati/avvisi-giri.jsonl. Non parla con Telegram: il bot gira in un posto solo (server.py, porta 9903), che legge le righe nuove
ogni minuto e le manda alle chat VgdV abbinate. Così l'avviso arriva sul telefono senza un secondo bot.

Uso da script:
  python3 avviso_giri.py segna "<titolo>" "<testo>"     titolo = chiave dell'avviso (lo stesso titolo non si ripete entro 6 ore)
  python3 avviso_giri.py unit <nome-servizio>           usato da vins-avviso@.service (OnFailure= delle unit systemd)
  python3 avviso_giri.py elenco                         ultimi 20 avvisi
"""
import os, sys, json, datetime, subprocess
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, 'dati'); F = os.path.join(D, 'avvisi-giri.jsonl')
PAUSA_ORE = 6


def _righe():
    try:
        with open(F, encoding='utf-8') as f: return [json.loads(x) for x in f if x.strip()]
    except Exception: return []


def segna(titolo, testo):
    adesso = datetime.datetime.now()
    for x in reversed(_righe()[-200:]):   # stesso avviso da poco: non si ripete (niente raffiche di messaggi)
        if x.get('titolo') == titolo:
            try:
                if adesso - datetime.datetime.fromisoformat(x['quando']) < datetime.timedelta(hours=PAUSA_ORE): return None
            except Exception: pass
            break
    r = {'quando': adesso.isoformat(timespec='seconds'), 'titolo': titolo[:120], 'testo': (testo or '')[:1500]}
    os.makedirs(D, exist_ok=True)
    with open(F, 'a', encoding='utf-8') as f: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    return r


def unit(nome):
    coda = ''
    try:
        coda = subprocess.run(['journalctl', '-u', nome, '-n', '8', '--no-pager', '-o', 'cat'], capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception: pass
    return segna('servizio ' + nome, 'Il servizio %s si è fermato con un errore.%s\nDettagli: journalctl -u %s -n 50'
                 % (nome, ('\nUltime righe:\n' + coda[-900:]) if coda else '', nome))


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == 'segna': print(segna(a[1], a[2]) or 'già avvisato da poco')
    elif len(a) >= 2 and a[0] == 'unit': print(unit(a[1]) or 'già avvisato da poco')
    elif a[:1] == ['elenco']:
        for x in _righe()[-20:]: print(x['quando'], '·', x['titolo'], '·', x['testo'][:120].replace('\n', ' '))
    else: print(__doc__)
