"""VinS Realized · Guardia dello spazio: sposta SEMPRE i file oltre 50 MB e, se sul disco del Mac restano meno di 12 GB liberi,, sposta su iCloud Drive › Realized › archivio-mac
i file oltre 25 MB della cartella «Realized - VinS» (dal più vecchio), finché si torna sopra 14 GB. Al posto del file lascia un collegamento,
così gli script continuano a trovarlo. NON tocca: dati in uso (guida-tc/dati/*.json, archivio-energia/energia.sqlite), file ANAC sul Mac (fonti-locali/anac), codice.
Avviato da launchd ogni 30 minuti. Nessun modello di linguaggio."""
import os, shutil, time, datetime, json
import registro_errori as RE
QUI = os.path.dirname(os.path.abspath(__file__)); RADICE = os.path.dirname(QUI)
DEST = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Library/Mobile Documents/com~apple~CloudDocs/Realized') + '/archivio-mac')
SOGLIA, OBIETTIVO, MIN, SEMPRE = 12 * 2**30, 14 * 2**30, 25 * 2**20, 50 * 2**20   # sotto 12 GB: file > 25 MB; sempre: file > 50 MB
ESCLUSI = [os.path.join(RADICE, 'fonti-locali', 'anac'), os.path.join(RADICE, 'archivio-energia', 'energia.sqlite')]
def libero(): return shutil.disk_usage(os.path.expanduser('~')).free
def escluso(p):
    if any(p.startswith(x) for x in ESCLUSI): return True
    if os.path.dirname(p) == os.path.join(QUI, 'dati'): return True          # dati in uso dal 9903
    return p.endswith(('.py', '.js', '.sh', '.html', '.css'))
REG = os.path.join(QUI, 'dati', 'guardia-spazio.json')
def main():
    poco = libero() < SOGLIA
    cand = []
    for d, _, fs in os.walk(RADICE):
        if '/.git' in d: continue
        for f in fs:
            p = os.path.join(d, f)
            if os.path.islink(p) or escluso(p): continue
            try: st = os.stat(p)
            except OSError: continue
            if st.st_size > SEMPRE or (poco and st.st_size > MIN): cand.append((st.st_mtime, p, st.st_size))
    cand.sort(); spost = []
    for _, p, sz in cand:
        if sz <= SEMPRE and libero() >= OBIETTIVO: continue
        dst = os.path.join(DEST, os.path.relpath(p, RADICE)); os.makedirs(os.path.dirname(dst), exist_ok=True)
        try: shutil.move(p, dst); os.symlink(dst, p); spost.append({'file': os.path.relpath(p, RADICE), 'mb': round(sz / 2**20)})
        except Exception as e: RE.segna('guardia_spazio', os.path.relpath(p, RADICE), f'Spostamento su iCloud non riuscito: {e}')
    try: L = json.load(open(REG))
    except Exception: L = []
    L.append({'quando': datetime.datetime.now().isoformat(timespec='minutes'), 'liberoGB': round(libero() / 2**30, 1), 'spostati': spost}); json.dump(L[-50:], open(REG, 'w'), ensure_ascii=False, indent=1)
    if not spost: return print('nessun file da spostare · liberi', round(libero() / 2**30, 1), 'GB')
    if libero() < SOGLIA: RE.segna('guardia_spazio', 'Disco del Mac', f'Spazio ancora sotto 12 GB ({round(libero() / 2**30, 1)} GB) dopo aver spostato {len(spost)} file: liberare spazio a mano.')
    os.system(f"osascript -e 'display notification \"Spostati {len(spost)} file su iCloud · liberi {round(libero() / 2**30, 1)} GB\" with title \"VinS · spazio disco\"'")
    print('spostati', len(spost), 'liberi', round(libero() / 2**30, 1), 'GB')
def libera_icloud():
    """spostare dentro iCloud Drive non libera spazio finché iCloud tiene la copia locale: chiede di toglierla (brctl evict) per i file già caricati"""
    import subprocess; n = 0
    for d, _, fs in os.walk(DEST):
        for f in fs:
            p = os.path.join(d, f)
            if f.startswith('.') or time.time() - os.path.getmtime(p) < 600: continue
            if subprocess.run(['brctl', 'evict', p], capture_output=True).returncode == 0: n += 1
    return n
if __name__ == '__main__':
    main(); print('copie locali liberate', libera_icloud(), '· liberi', round(libero() / 2**30, 1), 'GB')
