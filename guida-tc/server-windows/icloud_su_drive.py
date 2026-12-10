"""VinS Realized · copia tutta la cartella iCloud «Realized» in Google Drive di vgdvignola (Il mio Drive/Realized), per scaricarla su Windows.
Da lanciare SUL MAC. Non cancella nulla: iCloud resta com'è.
- 191.800 file sono troppi per Drive: si caricano come archivi ZIP, uno per cartella (e uno per regione dentro «comuni»).
- Sul Mac c'è poco spazio: dopo ogni ZIP i file appena letti da iCloud vengono liberati (brctl evict) e, se il disco scende
  sotto 6 GB liberi, si aspetta che Google Drive finisca di caricare.
- Si può fermare e rilanciare: salta gli ZIP già completi (registro .fatti.json).
Su Windows: scaricare la cartella Realized da drive.google.com ed estrarre ogni ZIP (tasto destro › Estrai tutto) in C:\\Realized,
oppure lanciare in Ubuntu: bash server-windows/estrai_da_drive.sh"""
import os, sys, json, time, zipfile, shutil, subprocess, datetime

SRC = os.path.expanduser('~/Library/Mobile Documents/com~apple~CloudDocs/Realized')
DST = os.path.expanduser('~/Library/CloudStorage/GoogleDrive-vgdvignola@gmail.com/Il mio Drive/Realized')
REG = os.path.join(DST, '.fatti.json')
MIN_LIBERO = 6e9
SALTA = {'.DS_Store'}


def libero(): return shutil.disk_usage(os.path.expanduser('~')).free


def log(m): print(datetime.datetime.now().strftime('%H:%M:%S'), m, flush=True)


def unita():
    """(nome zip, cartella sorgente, percorso dentro lo zip)"""
    out = []
    for d in sorted(os.listdir(SRC)):
        p = os.path.join(SRC, d)
        if d in SALTA or d.startswith('.'): continue
        if d == 'comuni' and os.environ.get('INCLUDI_COMUNI') != '1': continue   # 176.000 file piccoli: iCloud li consegna troppo lentamente
        if d == 'comuni' and os.path.isdir(p):
            for r in sorted(os.listdir(p)):
                if os.path.isdir(os.path.join(p, r)): out.append((f'Realized_comuni_{r}', os.path.join(p, r), os.path.join('comuni', r)))
        elif os.path.isdir(p): out.append((f'Realized_{d}', p, d))
        else: out.append((f'Realized_file_{d}', p, d))
    return out


SF_DATALESS = 0x40000000   # file iCloud non ancora sul disco


def scarica(p, attesa=900):
    """Se il file è solo in iCloud lo fa scaricare e aspetta (i file grandi letti «a freddo» vanno in timeout)."""
    try:
        if not os.stat(p).st_flags & SF_DATALESS: return
    except OSError: return
    subprocess.run(['brctl', 'download', p], capture_output=True)
    t = time.time()
    while time.time() - t < attesa and os.stat(p).st_flags & SF_DATALESS: time.sleep(1)


def prescarica(cartella):
    """Chiede a iCloud di scaricare tutta la cartella in una volta (molto più veloce che file per file)."""
    subprocess.run(['brctl', 'download', cartella], capture_output=True)


def scrivi(z, p, nome):
    for k in range(5):
        try:
            scarica(p); z.write(p, nome); return
        except (TimeoutError, OSError) as e:
            log(f'  riprovo ({k+1}/5) {os.path.basename(p)}: {e}'); time.sleep(20 * (k + 1))
    raise RuntimeError('iCloud non consegna il file ' + p)


def evict(percorso):
    subprocess.run(['brctl', 'evict', percorso], capture_output=True)


def zippa(nome, sorgente, arc):
    tmp = os.path.join(DST, nome + '.zip.parziale'); fin = os.path.join(DST, nome + '.zip')
    n = b = 0
    if os.path.isdir(sorgente): prescarica(sorgente)
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED, compresslevel=1, allowZip64=True) as z:
        if os.path.isfile(sorgente):
            scrivi(z, sorgente, arc); n, b = 1, os.path.getsize(sorgente); evict(sorgente)
        else:
            for dp, dn, fn in os.walk(sorgente):
                for f in fn:
                    if f in SALTA: continue
                    p = os.path.join(dp, f)
                    while libero() < MIN_LIBERO:
                        log(f'  disco quasi pieno ({libero()/1e9:.1f} GB): aspetto che Drive carichi…'); time.sleep(120)
                    scrivi(z, p, os.path.join(arc, os.path.relpath(p, sorgente)))
                    n += 1; b += os.path.getsize(p)
                    evict(p)
    os.replace(tmp, fin)
    return n, b


if __name__ == '__main__':
    os.makedirs(DST, exist_ok=True)
    fatti = json.load(open(REG)) if os.path.exists(REG) else {}
    U = unita(); t0 = time.time()
    log(f'{len(U)} archivi da preparare in {DST}')
    for i, (nome, s, arc) in enumerate(U, 1):
        if nome in fatti and os.path.exists(os.path.join(DST, nome + '.zip')): log(f'[{i}/{len(U)}] {nome}: già fatto'); continue
        t = time.time(); log(f'[{i}/{len(U)}] {nome}…')
        n, b = zippa(nome, s, arc)
        fatti[nome] = {'file': n, 'byte': b, 'quando': datetime.datetime.now().isoformat(timespec='seconds')}
        json.dump(fatti, open(REG, 'w'), indent=1)
        log(f'[{i}/{len(U)}] {nome}: {n} file, {b/1e9:.2f} GB in {(time.time()-t)/60:.1f} min · disco libero {libero()/1e9:.1f} GB')
    tot_n = sum(v['file'] for v in fatti.values()); tot_b = sum(v['byte'] for v in fatti.values())
    open(os.path.join(DST, 'LEGGIMI.txt'), 'w').write(
        f'Cartella Realized (iCloud) del {datetime.date.today():%d/%m/%Y}: {len(fatti)} archivi ZIP, {tot_n} file, {tot_b/1e9:.1f} GB.\n'
        'Su Windows: scarica questa cartella, poi estrai ogni ZIP in C:\\Realized (tasto destro › Estrai tutto › C:\\Realized).\n'
        'Gli ZIP «Realized_comuni_<Regione>» finiscono in C:\\Realized\\comuni\\<Regione>; la libreria atti va poi in C:\\Realized\\library.\n')
    log(f'FINITO: {len(fatti)} archivi, {tot_n} file, {tot_b/1e9:.1f} GB in {(time.time()-t0)/60:.0f} min')
