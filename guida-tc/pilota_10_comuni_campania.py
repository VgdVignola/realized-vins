"""VinS Realized · Pilota: primi 10 Comuni della Campania su piattaforma Halley, pipeline completa (23/11/2026).
Per ciascun Comune: estrae gli atti su energia/gas/illuminazione dall'albo pretorio (albo_halley), tenta di
leggere il fornitore dall'oggetto dell'atto (regex, nessun modello linguistico), incrocia con i contratti ANAC
già in energia-comuni.json, e produce il modello 'fornitori' per categoria proposto nel brainstorming
(companybrain/00_Progetto/2026-11-23_BRAINSTORMING-fornitori-multipli-albo-pretorio-e-schede-clienti.md § 3).

Scrive, per ogni Comune, dati/pilota-fornitori/<ipa>.json e un riepilogo dati/pilota-fornitori/_riepilogo.json.
Nessun crediti Claude Code a runtime: solo richieste HTTP e regex."""
import json, os, re, sys, datetime
import albo_halley as AH

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
OUTDIR = os.path.join(DATI, 'pilota-fornitori'); os.makedirs(OUTDIR, exist_ok=True)

COMUNI_NOMI = [('Ponte', 'BN'), ('San Gregorio Matese', 'CE'), ('Santa Croce del Sannio', 'BN'),
               ('Calvi Risorta', 'CE'), ('Macerata Campania', 'CE'), ('Molinara', 'BN'), ('Valle Agricola', 'CE'),
               ('Nola', 'NA'), ('Padula', 'SA'), ('Teggiano', 'SA')]


def _dominio_halley_reale(record):
    """preferisce un link_albo che contenga 'halleyweb'; altrimenti usa 'sito' (sito del Comune, spesso Halley
    diretto senza sottodominio dedicato)."""
    for l in record.get('link_albo') or []:
        if 'halleyweb' in l:
            return l
    return record.get('sito') or ''


def _costruisci_comuni():
    D = {r['nome'] + '|' + r['provincia']: r for r in _j('albo-piattaforme.json', [])}
    out = []
    for nome, prov in COMUNI_NOMI:
        r = D.get(nome + '|' + prov)
        out.append((nome, prov, _dominio_halley_reale(r) if r else ''))
    return out

CATEGORIE = {
    'energia_elettrica': ('energia elettrica', 'energia'),
    'gas': ('gas', 'metano'),
}

# regex leggera per leggere il fornitore dall'oggetto di un atto Halley (CSV senza colonna fornitore dedicata)
FORNITORE_RE = re.compile(
    r"(?:alla\s+(?:societ[aà'’]?\s+)?|al(?:la)?\s+ditta\s+|fornitore\s+)"
    r"([A-Z][A-Za-z0-9&.’' ]{3,55}?)"
    r"(?:\s+s\.?p\.?a\.?|\s+s\.?r\.?l\.?)?\s*(?:\.|,|\s+per\b|\s+relativ|\s+CIG\b|$)",
    re.I)


# parole/termini generici che la regex a volte scambia per un nome di fornitore: da scartare
NON_FORNITORI = re.compile(
    r'^(fornitura|energia|gas|liquidazione|messa a norma|pubblica illuminazione|illuminazione pubblica|'
    r'impianti?|manutenzione|servizio|spesa|impegno)\b', re.I)


def leggi_fornitore(oggetto):
    m = FORNITORE_RE.search(oggetto or '')
    if not m:
        return None
    nome = m.group(1).strip(' .,')
    if len(nome) < 4 or NON_FORNITORI.match(nome):
        return None
    return nome


def _j(n, d):
    try: return json.load(open(os.path.join(DATI, n)))
    except ValueError: return __import__('archivio_sicuro').rovinato(os.path.join(DATI, n), d)
    except Exception: return d


def pipeline_comune(nome, prov, dominio):
    ipa_locale = None
    oggi = datetime.date.today().isoformat()
    E = _j('energia-comuni.json', {}).get('comuni', {})
    # trova l'ipa reale in rubrica, per agganciare i contratti ANAC già noti
    R = _j('rubrica-comuni.json', {'comuni': []})['comuni']
    reale = next((c for c in R if c['nome'] == nome and c['provincia'] == prov), None)
    ipa = reale['ipa'] if reale else ipa_locale
    contratti_anac = [c for c in (E.get(ipa) or {}).get('contratti', []) if c.get('categoria', '').startswith('Fornitura')]
    fornitori_anac_energia = {c.get('fornitore', '').strip().lower() for c in contratti_anac if c.get('fornitore')}

    fornitori = {'energia_elettrica': [], 'gas': []}
    atti_letti = []
    errore = None

    for categoria, parole in CATEGORIE.items():
        righe = []
        for anno in (2026, 2025):
            try:
                righe += AH.elenco_determine(dominio, anno, parole=list(parole))
            except Exception as ex:
                errore = f'{anno}: {str(ex)[:100]}'
        # l'oggetto deve parlare davvero di una FORNITURA (non di collaudi, consulenze, progettazioni che
        # citano "energia"/"illuminazione" solo come argomento) — altrimenti il nome letto dopo è spazzatura
        pertinenti = [r for r in righe if re.search(r'fornitura.{0,25}(energia|gas|metano)|energia.{0,25}fornitura', r['oggetto'], re.I)]
        # le determine di affidamento vengono prima (confermano un nuovo contratto); le liquidazioni dopo
        # (spesso ripetono comunque il nome del fornitore, utile a confermarlo nel tempo, come visto a Casalduni)
        affidamenti = [r for r in pertinenti if re.search(r'determina a contrarre|affidamento|adesione|contestuale affidamento', r['oggetto'], re.I)]
        liquidazioni = [r for r in pertinenti if r not in affidamenti]
        for r in (affidamenti + liquidazioni)[:10]:
            atti_letti.append(dict(r, categoria=categoria))
            nome_fornitore = leggi_fornitore(r['oggetto'])
            if not nome_fornitore:
                continue
            gia_in_anac = nome_fornitore.lower() in fornitori_anac_energia or any(nome_fornitore.lower() in f for f in fornitori_anac_energia)
            fornitori[categoria].append({
                'fornitore': nome_fornitore,
                'ambito': None,
                'dal': _data_iso(r['data']),
                'al': None,
                'responsabile': r.get('responsabile') or None,
                'ufficio': r.get('ufficio') or None,
                'fonte': 'albo_pretorio+anac' if gia_in_anac else 'albo_pretorio',
                'atto': {'numero': r['numero'], 'data': r['data'], 'oggetto': r['oggetto'][:150]},
                'stato': 'VERIFICATO' if gia_in_anac else 'DA VERIFICARE (nome letto per regex dall’oggetto, non dal testo integrale dell’atto)',
                'controllato': oggi,
            })

    # i contratti ANAC che l'albo non ha confermato restano comunque visibili (fonte 'anac')
    for c in contratti_anac:
        if not c.get('fornitore'):
            continue
        gia = any(c['fornitore'].strip().lower() == f['fornitore'].strip().lower() for f in fornitori['energia_elettrica'])
        if not gia:
            fornitori['energia_elettrica'].append({
                'fornitore': c['fornitore'], 'ambito': None, 'dal': c.get('data'), 'al': None,
                'responsabile': None, 'ufficio': None, 'fonte': 'anac',
                'atto': {'cig': c.get('cig'), 'data': c.get('data'), 'oggetto': (c.get('oggetto') or '')[:150]},
                'stato': 'VERIFICATO (CIG ANAC)', 'controllato': oggi,
            })

    risultato = {
        'ipa': ipa, 'nome': nome, 'provincia': prov, 'dominio_halley': dominio,
        'fornitori': fornitori, 'n_atti_letti': len(atti_letti), 'errore': errore, 'controllato': oggi,
    }
    json.dump(risultato, open(os.path.join(OUTDIR, f'{ipa}.json'), 'w'), ensure_ascii=False, indent=1)
    return risultato


def _data_iso(d):
    # Halley dà date in formato GG/MM/AAAA
    m = re.match(r'(\d{2})/(\d{2})/(\d{4})', d or '')
    return f'{m.group(3)}-{m.group(2)}-{m.group(1)}' if m else d


def main():
    riepilogo = []
    for nome, prov, dominio in _costruisci_comuni():
        print(f'--- {nome} ({prov}) · {dominio} ---')
        if not dominio:
            print('  nessun dominio Halley trovato nella mappatura, salto'); continue
        try:
            r = pipeline_comune(nome, prov, dominio)
        except Exception as ex:
            print('  ERRORE:', ex)
            riepilogo.append({'nome': nome, 'provincia': prov, 'errore': str(ex)[:150]})
            continue
        for cat, L in r['fornitori'].items():
            if L:
                print(f"  {cat}: " + '; '.join(f"{f['fornitore']} [{f['stato'].split(' ')[0]}]" for f in L))
            else:
                print(f'  {cat}: nessun fornitore trovato')
        riepilogo.append(r)
    json.dump(riepilogo, open(os.path.join(OUTDIR, '_riepilogo.json'), 'w'), ensure_ascii=False, indent=1)
    print('\nFatto. Dettaglio per Comune in', OUTDIR)


if __name__ == '__main__':
    main()
