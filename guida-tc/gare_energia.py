"""VinS Realized · Agente gare energia, livello 1: fonti nazionali aperte (oggi TED, gare sopra soglia europea).
Cerca avvisi di fornitura di energia elettrica (CPV 09310000, 65300000) in Italia, li AGGIUNGE a dati/gare-energia.json
(deduplicati per fonte+id, mai sostituiti) e stampa le novità. Solo regole Python, nessun modello di linguaggio.
Uso: python3 gare_energia.py [giorni=45]
Prossime fonti (da collegare): MePA/acquistinretepa, pubblicità legale ANAC, piattaforme regionali, siti dei Comuni."""
import os, sys, json, time, datetime
import requests

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
ARCH = os.path.join(DATI, 'gare-energia.json')
API = 'https://api.ted.europa.eu/v3/notices/search'
CAMPI = ['notice-title', 'buyer-name', 'buyer-legal-type', 'publication-date', 'deadline-receipt-tender-date-lot', 'estimated-value-lot', 'notice-type', 'procedure-type', 'description-lot']
CPV = ('09310000', '65300000')


def _primo(x):
    if isinstance(x, dict):
        for lingua in ('ita', 'eng'):
            if x.get(lingua): return _primo(x[lingua])
        for v in x.values(): return _primo(v)
    if isinstance(x, list): return _primo(x[0]) if x else ''
    return x if x is not None else ''


def ted(giorni):
    da = (datetime.date.today() - datetime.timedelta(days=giorni)).strftime('%Y%m%d')
    out = []
    for cpv in CPV:
        pagina = 1
        while pagina <= 20:
            q = {'query': f'classification-cpv={cpv} AND buyer-country=ITA AND publication-date>={da}', 'fields': CAMPI, 'limit': 100, 'page': pagina}
            r = requests.post(API, json=q, timeout=60)
            if r.status_code != 200: print('TED errore', r.status_code, r.text[:200]); break
            n = r.json().get('notices', [])
            for x in n:
                pn = x.get('publication-number')
                val = x.get('estimated-value-lot') or []
                try: tot = sum(float(v) for v in val)
                except Exception: tot = None
                scad = _primo(x.get('deadline-receipt-tender-date-lot'))
                out.append({'fonte': 'TED', 'id': pn, 'titolo': _primo(x.get('notice-title')), 'ente': _primo(x.get('buyer-name')),
                            'tipo_ente': _primo(x.get('buyer-legal-type')), 'pubblicato': str(_primo(x.get('publication-date')))[:10],
                            'scadenza_offerte': str(scad)[:10] if scad else '', 'valore_eur': tot, 'tipo_avviso': _primo(x.get('notice-type')),
                            'procedura': _primo(x.get('procedure-type')), 'cpv': cpv, 'link': f'https://ted.europa.eu/it/notice/{pn}/html'})
            if len(n) < 100: break
            pagina += 1; time.sleep(0.5)
    return out


def main():
    giorni = int(sys.argv[1]) if len(sys.argv) > 1 else 45
    arch = json.load(open(ARCH)) if os.path.exists(ARCH) else {'gare': {}}
    nuove = []
    for g in ted(giorni):
        k = f"{g['fonte']}:{g['id']}"
        if k in arch['gare']:
            arch['gare'][k].update({x: g[x] for x in ('scadenza_offerte', 'tipo_avviso') if g.get(x)}); continue
        g['primaVolta'] = datetime.datetime.now().isoformat(timespec='minutes'); arch['gare'][k] = g; nuove.append(g)
    arch['aggiornato'] = datetime.datetime.now().isoformat(timespec='minutes')
    json.dump(arch, open(ARCH, 'w'), ensure_ascii=False, indent=1)
    print(f'{len(nuove)} nuove, {len(arch["gare"])} in archivio')
    oggi = datetime.date.today().isoformat()
    for g in sorted(nuove, key=lambda x: x['scadenza_offerte'] or '9'):
        aperta = ('APERTA' if g['scadenza_offerte'] >= oggi else 'scaduta') if g['scadenza_offerte'] else (g['tipo_avviso'] or 'n.d.')
        print(f"- [{aperta}] {g['ente'][:45]} | {g['titolo'][:70]} | {g['valore_eur'] or '—'} € | scade {g['scadenza_offerte'] or '—'} | {g['link']}")


if __name__ == '__main__':
    main()
