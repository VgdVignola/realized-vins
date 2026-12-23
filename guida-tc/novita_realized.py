"""VinS Realized · Confronta i dati prima/dopo un aggiornamento e scrive le NOVITÀ (dati/realized-novita.json).
Uso: python3 novita_realized.py <rubrica-vecchia.json> <energia-vecchia.json>"""
import json, os, sys, datetime
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati'); OGGI = datetime.date.today().isoformat()
def j(p, d):
    try: return json.load(open(p))
    except ValueError: return __import__('archivio_sicuro').rovinato(p, d)
    except Exception: return d
Rv = {c['ipa']: c for c in j(sys.argv[1], {'comuni': []})['comuni']}; Rn = {c['ipa']: c for c in j(os.path.join(DATI, 'rubrica-comuni.json'), {'comuni': []})['comuni']}
Ev = j(sys.argv[2], {}).get('comuni', {}); En = j(os.path.join(DATI, 'energia-comuni.json'), {}).get('comuni', {})
nov = []
def add(c, tipo, testo): nov.append({'data': OGGI, 'ipa': c['ipa'], 'comune': c['nome'], 'provincia': c['provincia'], 'tipo': tipo, 'testo': testo})
for ipa, n in Rn.items():
    v = Rv.get(ipa)
    if not v: continue
    nome = lambda o: (o or {}).get('nome', '')
    if nome(n['ruoliChiave']['sindaco']) != nome(v['ruoliChiave']['sindaco']): add(n, '🏛 Sindaco', f"{nome(v['ruoliChiave']['sindaco']) or '—'} → {nome(n['ruoliChiave']['sindaco']) or '—'}")
    if bool(n['ruoliChiave']['commissari']) != bool(v['ruoliChiave']['commissari']): add(n, '⚖ Commissariamento', 'Comune commissariato' if n['ruoliChiave']['commissari'] else 'Fine del commissariamento')
    for r, et in [('tecnico', '🔧 Resp. Ufficio tecnico'), ('tesoreria', '💶 Resp. Ragioneria')]:
        a = {u['responsabile'] for u in v['ruoliChiave'][r]}; b = {u['responsabile'] for u in n['ruoliChiave'][r]}
        if a != b and b: add(n, et, f"ora: {', '.join(sorted(b))}")
    ev, en = Ev.get(ipa, {}), En.get(ipa, {})
    nuovi = {c['cig'] for c in en.get('contratti', [])} - {c['cig'] for c in ev.get('contratti', [])}
    for c in en.get('contratti', []):
        if c['cig'] in nuovi and c.get('categoria') == 'Fornitura energia elettrica':
            add(n, '⚡ Nuovo contratto energia', f"{c['data']} {c['oggetto'][:90]} · {c.get('fornitore') or 'fornitore n.d.'}{' · Consip' if c.get('consip') else ''}")
    if en.get('fornitoreUltimo') and en.get('fornitoreUltimo') != ev.get('fornitoreUltimo') and ev.get('fornitoreUltimo'): add(n, '🔁 Cambio fornitore', f"{ev['fornitoreUltimo']} → {en['fornitoreUltimo']}")
    sv, sn = ev.get('siope', {}), en.get('siope', {})
    for anno, mesi in sn.items():
        for m, imp in mesi.items():
            if m not in sv.get(anno, {}) and imp > 0 and anno >= '2026': add(n, '💶 Pagamento energia', f"{anno}-{m}: {imp:,.0f} €".replace(',', '.'))
storico = j(os.path.join(DATI, 'realized-novita.json'), []) + nov
json.dump(storico[-3000:], open(os.path.join(DATI, 'realized-novita.json'), 'w'), ensure_ascii=False, indent=1)
print(len(nov), 'novità')
