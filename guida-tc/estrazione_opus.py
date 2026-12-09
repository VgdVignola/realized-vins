"""v1.13.0 — Estrazione con Opus 5.5 (sforzo basso) per i Comuni con verifica incompleta.
Uso: python3 estrazione_opus.py [--prov AV,BN,CE,NA,SA] [--max N]
Esito in dati/estrazione-opus.json come PROPOSTA (non tocca verifica-acquisto.json)."""
import json, os, subprocess, sys, time, re
raise SystemExit("BLOCCATO (26/11/2026, decisione di Vincenzo): niente ricerche con Opus; solo script Python.")
B = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(B, 'dati')
OUT = os.path.join(D, 'estrazione-opus.json'); LOG = os.path.join(D, 'estrazione-opus.log')
STATI = ('dati_insufficienti', 'salv_probabile', 'salv_molto_probabile', 'energia_canone')
a = sys.argv; prov = set((a[a.index('--prov') + 1] if '--prov' in a else 'AV,BN,CE,NA,SA').split(','))
mx = int(a[a.index('--max') + 1]) if '--max' in a else 9999
VA = json.load(open(os.path.join(D, 'verifica-acquisto.json')))
fatto = json.load(open(OUT)) if os.path.exists(OUT) else {}
DOM = {'dati_insufficienti': "come il Comune acquista l'energia elettrica (Consip, centrale regionale, contratto proprio con quale fornitore, salvaguardia)",
       'salv_probabile': "se il Comune è davvero in regime di salvaguardia per l'energia elettrica e da quando (atti di adesione, proroghe, determine di liquidazione all'esercente di salvaguardia)",
       'salv_molto_probabile': "se il Comune è davvero in regime di salvaguardia per l'energia elettrica e da quando",
       'energia_canone': "se il canone/contratto di servizio (es. pubblica illuminazione, servizio energia) include la fornitura di energia elettrica"}
def chiedi(k, v):
    p = f"""Sei un analista. Comune di {v['nome']} ({v['prov']}), codice IPA {k}.
Domanda: {DOM[v['stato']]}.
Dati già noti: {json.dumps({x: v.get(x) for x in ('stato','passi','contrattiLuce','fineCopertura')}, ensure_ascii=False)[:3500]}
Cerca sul web SOLO fonti pubbliche (albo pretorio, Amministrazione trasparente, delibere, determine, ANAC, Consip). Non inventare: se non trovi, dillo.
Rispondi SOLO con un JSON: {{"stato_proposto":"consip|regionale|proprio|salv_confermata|salv_probabile|energia_canone_inclusa|energia_canone_esclusa|dati_insufficienti","fornitore":"","dal":"AAAA-MM","fine":"AAAA-MM","fonti":["url"],"prove":"frase breve citando l'atto (numero, data)","fiducia":"alta|media|bassa"}}"""
    r = subprocess.run(['claude', '-p', p, '--model', 'claude-opus-5-5', '--effort', 'low',
                        '--allowedTools', 'WebSearch,WebFetch', '--output-format', 'text'],
                       capture_output=True, text=True, timeout=600, cwd=D,
                       env={k: x for k, x in os.environ.items() if k not in ('ANTHROPIC_BASE_URL', 'ANTHROPIC_AUTH_TOKEN', 'ANTHROPIC_API_KEY', 'CLAUDE_CODE_LAUNCHED_BY_SESSION_IDS')})
    m = re.search(r'\{.*\}', r.stdout, re.S)
    return json.loads(m.group(0)) if m else {'errore': (r.stdout or r.stderr)[-300:]}
lista = [(k, v) for k, v in VA.items() if isinstance(v, dict) and v.get('prov') in prov and v.get('stato') in STATI and (k not in fatto or 'errore' in fatto[k])][:mx]
for i, (k, v) in enumerate(lista, 1):
    try: e = chiedi(k, v)
    except Exception as x: e = {'errore': str(x)[:300]}
    e.update(nome=v['nome'], prov=v['prov'], stato_prima=v['stato'], quando=time.strftime('%Y-%m-%d %H:%M'), modello='claude-opus-5-5 low')
    fatto[k] = e; json.dump(fatto, open(OUT, 'w'), ensure_ascii=False, indent=1)
    open(LOG, 'a').write(f"{e['quando']} {i}/{len(lista)} {v['nome']} {v['stato']} -> {e.get('stato_proposto', 'ERRORE')} ({e.get('fiducia', '')})\n")
