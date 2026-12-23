"""VinS Realized · File JSON che non si leggono (v2.64.0). Nessun modello di linguaggio.
Prima un archivio rovinato veniva letto come «vuoto» e il primo salvataggio lo cancellava per sempre.
Chi legge un archivio, se il JSON non è valido, chiama rovinato(percorso, valore_di_riserva):
  1. riprova dopo un attimo (un altro programma potrebbe essere a metà della scrittura);
     se il file è cambiato da meno di un minuto lo si considera «in scrittura»: nessuna copia e nessun avviso;
  2. se non si legge ancora, ne tiene una copia accanto (<nome>.rovinato-<data>), una per ogni versione rovinata;
  3. manda un avviso e lo scrive in dati/file-rovinati.jsonl (si vede in Impostazioni › Stato).
Mai copie di config.json: contiene le chiavi.
"""
import datetime, json, os, shutil, sys, time
DATI = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dati'); REGISTRO = os.path.join(DATI, 'file-rovinati.jsonl')
_GIA = {}      # percorso -> data del file già segnalato da questo programma


def rovinato(percorso, d=None):
    time.sleep(0.15)
    try:
        with open(percorso, encoding='utf-8') as f: return json.load(f)
    except ValueError: pass
    except OSError: return d
    try: metti_da_parte(percorso)
    except Exception as ex: print('[file rovinato]', os.path.basename(percorso), type(ex).__name__, file=sys.stderr)
    return d


def metti_da_parte(percorso):
    m = os.stat(percorso)
    if time.time() - m.st_mtime < 60: return
    if _GIA.get(percorso) == m.st_mtime_ns: return
    _GIA[percorso] = m.st_mtime_ns; nome = os.path.basename(percorso); copia = ''
    if m.st_size and nome != 'config.json':
        copia = percorso + '.rovinato-' + datetime.datetime.fromtimestamp(m.st_mtime).strftime('%Y%m%d-%H%M%S')
        if os.path.exists(copia): return           # già segnalato da un altro programma
        shutil.copy2(percorso, copia)
        with open(REGISTRO, 'a', encoding='utf-8') as f: f.write(json.dumps({'quando': datetime.datetime.now().isoformat(timespec='seconds'), 'copia': copia}, ensure_ascii=False) + '\n')
    import avviso_giri
    avviso_giri.segna('file rovinato: ' + nome, 'Il file %s non si legge%s. Il programma continua come se fosse vuoto: %s'
                      % (nome, '' if m.st_size else ' (è vuoto)', 'la copia è in ' + os.path.basename(copia) + '. Chiedi di recuperarlo dal backup.' if copia else 'recuperalo dal backup.'))


def da_recuperare():
    """copie ancora al loro posto"""
    try:
        with open(REGISTRO, encoding='utf-8') as f: r = [json.loads(x)['copia'] for x in f if x.strip()]
    except Exception: return []
    return sorted({x for x in r if os.path.exists(x)})
