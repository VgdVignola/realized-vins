"""VinS Realized · TESTI per i Comuni con i modelli NVIDIA Nemotron (21/11/2026).
Scelta di Vincenzo dopo la prova del 21/11/2026 con la chiave attuale:
  base    nvidia/nemotron-3.5-super-vl-120b-a12b   (1,5–3 s, fedele ai dati)
  secondo nvidia/nemotron-3-ultra-550b-a55b         (4–16 s, analisi più ricche ma da rivedere)
  scartati: nemotron-3.5-lightning-30b (inventa dati), nemotron-3-nano-omni (confonde il punteggio), nemotron-3.5-bolt-e4b (solo testi brevissimi).
Regole: il modello riceve SOLO i dati strutturati della scheda; ogni testo passa un CONTROLLO DEI NUMERI (nessun numero che non sia nei dati);
se il controllo fallisce si riprova con il secondo modello; se fallisce ancora si restituisce il testo base della scheda con un avviso. Mai promesse di risparmio.
Uso: genera(ipa, tipo) → {'testo', 'modello', 'verifica', 'avvisi'}   tipi: apertura_sindaco · apertura_tecnico · apertura_ragioneria · riepilogo · miglioramenti · cronostoria"""
import json, re, time, urllib.request, datetime
import scheda_comune as SC
MODELLI = ['nvidia/nemotron-3.5-super-vl-120b-a12b', 'nvidia/nemotron-3-ultra-550b-a55b']
SISTEMA = ('Sei un consulente di Realized, società che aiuta i Comuni a controllare le spese per energia elettrica e a fare da interlocutore verso il fornitore di energia. '
           'Scrivi in italiano, tono professionale e rispettoso, senza markdown, senza elenchi puntati con trattini, senza segnaposto tra parentesi quadre. '
           'Scrivi sempre i numeri in cifre (esempio: 1.259.280 euro oppure 1,26 milioni di euro), mai in lettere. Usa SOLO i dati forniti: non inventare numeri, nomi, enti, date o percentuali; se un dato manca, non citarlo. Non promettere risparmi e non parlare di percentuali di risparmio. '
           'Il Comune decide e firma sempre: scrivi ipotesi da verificare insieme, non giudizi. Non attribuire responsabilità a persone.')
COMPITI = {
    'apertura_sindaco': 'Scrivi una frase di apertura (massimo 60 parole) per telefonare al sindaco o all’assessore e fissare un incontro di 20 minuti, citando due dati veri del Comune.',
    'apertura_tecnico': 'Scrivi una frase di apertura (massimo 60 parole) per telefonare al responsabile tecnico o RUP e proporre un incontro di 20 minuti, citando i progetti o i contratti su energia e illuminazione.',
    'apertura_ragioneria': 'Scrivi una frase di apertura (massimo 60 parole) per telefonare al responsabile del servizio finanziario e proporre un incontro di 20 minuti, citando l’andamento della spesa per energia.',
    'riepilogo': 'Scrivi un riepilogo di 5 righe per il tecnico commerciale che deve telefonare: situazione del Comune, cosa non torna nei dati, cosa chiedere.',
    'miglioramenti': 'Elenca 4 possibili aree di miglioramento del rapporto del Comune con il fornitore di energia (frasi brevi, numerate 1-4). Ogni punto è un’ipotesi da verificare, non una certezza.',
    'cronostoria': 'Scrivi 3 frasi di commento sulla storia recente del Comune sull’energia (cosa è cambiato con l’attuale amministrazione) e 2 domande da fare. Solo ipotesi da verificare.'}

def fatti(ipa):
    """righe di dati strutturati che il modello può usare (e che servono al controllo dei numeri)"""
    d = SC.dati(ipa)
    if not d: return None, None
    c, E, prof, qual, sp = d['c'], d['E'], d['prof'], d['qual'], d['sp']; k = c['ruoliChiave']; L = []; eur = SC.eur
    L.append(f'Comune di {c["nome"]} ({c["provincia"]}, {c.get("regione") or "Campania"}), {c["abitanti"]:,} abitanti.'.replace(',', '.'))
    L.append(f'Spesa per energia elettrica (pagamenti SIOPE, IVA compresa): 2023 {eur(sp["2023"])}, 2024 {eur(sp["2024"])}, 2025 {eur(sp["2025"])}.')
    if d['var'][0] is not None: L.append(f'Variazione 2024 su 2023: {d["var"][0]:+.1f}%.'.replace('.', ','))
    if d['var'][1] is not None: L.append(f'Variazione 2025 su 2024: {d["var"][1]:+.1f}%.'.replace('.', ','))
    if d['sp26']['tot']: L.append(f'Spesa 2026 parziale: {eur(d["sp26"]["tot"])} in {d["sp26"]["mesi"]} mesi' + (f', {d["sp26"]["var"]:+.1f}% sugli stessi mesi del 2025.'.replace('.', ',') if d['sp26']['var'] is not None else '.'))
    if d['stabile']: L.append('La spesa 2023–2025 è stabile (varia al massimo del 10%).')
    L.append(f'Come compra l’energia: {prof["canaleNome"]}; affidamenti diretti {prof["nAffDiretti"]}, convenzioni {prof["nConvenzioni"]}, gare {prof["nGare"]}.')
    if E.get('fornitoreUltimo'): L.append(f'Ultimo fornitore noto: {E["fornitoreUltimo"]}.')
    if E.get('prossimaScadenza'): L.append(f'Scadenza stimata del contratto: {SC.it(E["prossimaScadenza"])} (stima da verificare).')
    if not E.get('nContrattiEE'): L.append('Non risultano CIG sull’energia elettrica 2023–2025.')
    if E.get('nLuce'): L.append(f'Contratti di servizio luce o illuminazione pubblica: {E["nLuce"]}.')
    L.append('Qualificazione ANAC: ' + ('livello ' + qual['livelloSF'] if qual.get('livelloSF') else 'non qualificata per servizi e forniture') + '.')
    if k['commissari']: L.append(f'Il Comune è commissariato ({k["commissari"][0]["carica"]}) dal {SC.it(k["commissari"][0].get("inCarica"))}.')
    elif k['sindaco']: L.append(f'Il sindaco è in carica dal {SC.it(k["sindaco"].get("inCarica"))}.')
    if any(u['nome'].startswith('ORGANISMO STRAORDINARIO') for u in c['uffici']): L.append('È presente l’Organismo Straordinario di Liquidazione (dissesto finanziario).')
    cal, tot = SC.punteggio_dettaglio(d); pp, np_, pg, ng = SC._classifica(c)
    L.append(f'Punteggio interno {tot:.1f}: ' + '; '.join(f'{a} {b:+.0f}' for a, b, n in cal) + f'. Posizione {pp} su {np_} in provincia.')
    opn = [o for o in d['OP'] if o.get('energia') and SC.recente(o)][:3]
    for o in opn: L.append(f'Progetto su energia o illuminazione: {o["titolo"][:90]}, {eur(o.get("importo"))}, anno {o.get("anno") or SC.it(o.get("data"))}.')
    ev, cut = SC._eventi(d)
    if cut: L.append(f'Dall’insediamento ({SC.it(cut)}): {sum(1 for x in ev if x[3] and x[1] == "Energia")} atti di acquisto su energia e {sum(1 for x in ev if x[3] and x[1] == "Opere")} opere rilevanti nelle fonti pubbliche.')
    sn = d['SN']; a = str(datetime.date.today().year - 1)
    if sn.get(a, {}).get('2.02'): L.append(f'Investimenti pagati nel {a}: {eur(sn[a]["2.02"])}.')
    return d, L

def _num(t):
    t = t.strip('.,')
    if re.fullmatch(r'\d{1,3}(\.\d{3})+(,\d+)?', t): return float(t.replace('.', '').replace(',', '.'))
    try: return float(t.replace(',', '.'))
    except Exception: return None

def numeri_consentiti(testo_fatti, extra=(20, 60, 5, 4, 3, 2, 1)):
    ok = set(float(x) for x in extra)
    for tok in re.findall(r'\d[\d.,]*\d|\d', testo_fatti):
        v = _num(tok)
        if v is None: continue
        v = abs(v); ok.add(round(v, 2))
        for dec in (0, 1, 2): ok.add(round(v, dec)); ok.add(round(v / 1e3, dec)); ok.add(round(v / 1e6, dec))
        ok.add(int(v))
    return ok

def controlla(testo, fatti_txt):
    ok = numeri_consentiti(fatti_txt); anni = {float(y) for y in range(2019, 2031)}; bad = []
    for tok in re.findall(r'\d[\d.,]*\d|\d', testo):
        v = _num(tok)
        if v is None: continue
        v = abs(v)
        if any(abs(v - a) <= max(0.006, a * 0.006) for a in ok) or v in anni: continue
        bad.append(tok)
    if re.search(r'\[[^\]]+\]', testo): bad.append('segnaposto tra parentesi quadre')
    if re.search(r'\b[a-zàèéìòù]*(?:cinquanta|cinquantanove|duecento|trecento|quattrocento|seicento|mila)[a-zàèéìòù]*\b', testo, re.I): bad.append('numero scritto in lettere')
    if re.search(r'risparmi(o|are)\s+(del|di|fino|pari)|garantiamo|garantisc', testo, re.I): bad.append('promessa di risparmio')
    return bad

def _chiama(modello, prompt, sistema=SISTEMA, max_token=700):
    body = json.dumps({'provider': 'nvidia', 'modello': modello, 'prompt': prompt, 'sistema': sistema, 'temperatura': 0.3, 'max_token': max_token, 'con_mansionario': False}).encode()
    r = json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:9903/api/llm/genera', data=body, headers={'Content-Type': 'application/json'}), timeout=150))
    return (r.get('testo') or '').strip(), r.get('errore')

def genera(ipa, tipo):
    if tipo not in COMPITI: return {'errore': 'Tipo di testo non valido'}
    d, L = fatti(ipa)
    if not d: return {'errore': 'Comune non trovato'}
    ft = '\n'.join('- ' + x for x in L); prompt = f'{COMPITI[tipo]}\n\nDATI DEL COMUNE (usa solo questi):\n{ft}'
    avvisi = []; t0 = time.time()
    for i, m in enumerate(MODELLI):
        for tentativo in (0, 1):
            try: testo, err = _chiama(m, prompt if tentativo == 0 else prompt + '\n\nATTENZIONE: nel testo precedente c’erano elementi non presenti nei dati (' + ', '.join(bad[:4]) + '). Riscrivi usando solo i dati elencati, senza numeri nuovi.')
            except Exception as ex: testo, err = '', str(ex)[:80]
            if err or not testo: avvisi.append(f'{m.split("/")[1]}: {err or "risposta vuota"}'); break
            bad = controlla(testo, ft)
            if not bad: return {'testo': testo, 'modello': m, 'verifica': 'numeri e vincoli controllati', 'avvisi': avvisi, 'secondi': round(time.time() - t0, 1), 'fatti': L}
            avvisi.append(f'{m.split("/")[1]}: da correggere ({", ".join(bad[:3])})')
    return {'testo': '', 'modello': '', 'verifica': 'non superato', 'avvisi': avvisi + ['Nessun modello ha prodotto un testo che rispetta i dati: usare le frasi di apertura già presenti nella scheda.'], 'secondi': round(time.time() - t0, 1), 'fatti': L}

if __name__ == '__main__':
    import sys
    r = genera(sys.argv[1], sys.argv[2]); r.pop('fatti', None); print(json.dumps(r, ensure_ascii=False, indent=1))
