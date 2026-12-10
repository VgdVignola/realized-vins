"""VinS Realized · Dall'archivio completo già scaricato di un Comune ricava la cartella con i SOLI atti pertinenti ai termini (nessuna rete, nessun doppione di scarico).
Copia PDF e testo degli atti che hanno almeno un termine nell'oggetto in libreria-atti/<PROV>/<Comune>/<anno>/ e scrive indice e CSV.
Uso: python3 libreria_filtra.py <cartella-sorgente> <Comune> [PROV=NA]   (es. "Agerola tutto" Agerola)"""
import os, sys, csv, json, shutil
import libreria_termini as T
from percorso_libreria import libreria_base
BASE = libreria_base()   # 10/12/2026: C:\\Realized\\library sul server Windows


def main():
    src_nome, comune = sys.argv[1], sys.argv[2]; prov = sys.argv[3] if len(sys.argv) > 3 else 'NA'
    src = os.path.join(BASE, prov, src_nome); dst = os.path.join(BASE, prov, comune)
    cfg = T.carica(); termini = cfg['termini']; righe = []; tot = sel = byte = 0
    for anno in sorted(a for a in os.listdir(src) if a.isdigit()):
        ind = os.path.join(src, anno, '_atti-pdf.json')
        if not os.path.exists(ind): continue
        voci = json.load(open(ind)); out = {}
        for href, v in voci.items():
            tot += 1; tr = T.trovati(v.get('oggetto'), termini)
            if not tr: continue
            sel += 1; v = dict(v); v['termini_trovati'] = tr; out[href] = v
            for f in v.get('file', []):
                for sub in ('pdf', os.path.join('pdf', 'testo')):
                    n = f['nome'] if sub == 'pdf' else f['nome'][:-4] + '.txt'
                    a = os.path.join(src, anno, sub, n)
                    if os.path.exists(a):
                        d = os.path.join(dst, anno, sub); os.makedirs(d, exist_ok=True)
                        b = os.path.join(d, n)
                        if not os.path.exists(b): shutil.copy2(a, b)
                        if sub == 'pdf': byte += os.path.getsize(b)
            righe.append({'anno': anno, 'numero': v.get('numero'), 'data': v.get('data_iso'), 'tipo': v.get('tipo'), 'ufficio': v.get('ufficio'), 'oggetto': v.get('oggetto'),
                          'termini': '; '.join(tr), 'file': '; '.join(f['nome'] for f in v.get('file', [])), 'pagina': v.get('pagina')})
        if out:
            os.makedirs(os.path.join(dst, anno), exist_ok=True); json.dump(out, open(os.path.join(dst, anno, '_atti-pdf.json'), 'w'), ensure_ascii=False, indent=1)
    if righe:
        with open(os.path.join(dst, 'indice.csv'), 'w', newline='') as f:
            w = csv.DictWriter(f, list(righe[0].keys())); w.writeheader(); w.writerows(righe)
    print(f'{comune}: {sel} atti pertinenti su {tot}; {round(byte / 1e6, 1)} MB; cartella {dst}')


if __name__ == '__main__':
    main()
