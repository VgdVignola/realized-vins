"""v3.67.0 — Come rivolgersi ai clienti nei messaggi (regola di Vincenzo, 26/10/2026).

  amministratori → «Amm. Cognome», salvo un titolo già noto (Avv., Ing., Arch., Dott., Geom., Rag., Prof.)
  privati        → «Dott. Cognome» / «Dott.ssa Cognome» se il nome di battesimo è femminile
  scelta a mano  → campo «comeRivolgersi» del cliente, che vince sempre

L'anagrafica ha i nomi scritti in tanti modi («EMIDIO DE ANGELIS», «CESARANO BONAVENTURA», «Studio Filosa»):
il cognome si trova togliendo il nome di battesimo, riconosciuto da un elenco dei nomi più comuni.
Quando il calcolo non è sicuro, `incerto` lo dice: quei clienti vanno sistemati a mano una volta."""
import re

TITOLI = [(r'avv(ocato|\.)?', 'Avv.'), (r'dott\.?ssa|dottoressa', 'Dott.ssa'), (r'dott(ore|\.)?|dr\.?', 'Dott.'),
          (r'ing(egnere|\.)?', 'Ing.'), (r'arch(itetto|\.)?', 'Arch.'), (r'geom(etra|\.)?', 'Geom.'),
          (r'rag(ioniere|\.)?', 'Rag.'), (r'prof\.?ssa|professoressa', 'Prof.ssa'), (r'prof(essore|\.)?', 'Prof.'),
          (r'notaio', 'Notaio'), (r'amm(\.|inistratore)?', 'Amm.'), (r'sig\.?ra|signora', ''), (r'sig(\.|nor)?', '')]
_RX_TITOLO = re.compile(r'^\s*(' + '|'.join(p for p, _ in TITOLI) + r')(?=[\s.]|$)\.?\s*', re.I)
ENTITA = re.compile(r'\b(studio|condominio|amministrazion[ei]|gestion[ei]|immobiliar[ei]|s\.?r\.?l\.?s?|s\.?a\.?s\.?|s\.?n\.?c\.?|'
                    r's\.?p\.?a\.?|società|associati|group|service[s]?|consulting|edil\w*|hotel|parrocchia|ente|comune)\b', re.I)
PARTICELLE = {'de', 'di', 'del', 'della', 'dello', 'dei', 'degli', 'da', 'la', 'lo', 'le', 'li', "d'", 'dal', 'van', 'von'}

MASCHILI = set('''alberto alessandro alessio alfonso alfredo andrea angelo antonio arcangelo armando arturo attilio aurelio
bartolomeo biagio bruno camillo carlo carmine ciro claudio corrado cosimo cristian cristiano dario davide domenico donato
edoardo elia emanuele emidio emilio enrico enzo ernesto eugenio fabio fabrizio federico felice ferdinando filippo flavio
francesco franco gabriele gaetano gennaro gerardo giacomo gianluca giancarlo gianfranco gianmarco gian giorgio giovanni
giulio giuseppe gregorio guido ignazio leonardo libero lorenzo luca luciano luigi marcello marco mario massimiliano
massimo matteo mattia maurizio michele modestino nicola nunzio oreste ottavio pasquale paolo patrizio pietro raffaele
raimondo renato riccardo roberto rocco rosario ruggiero salvatore samuele sergio silvio simone stefano tommaso ugo umberto
valerio vincenzo vito vittorio sabato aniello costantino lucio mauro manuel nello rino tonino peppe pino gustavo amedeo
mohamad mohamed sivio silvano giona renzo bonaventura costanzo diego sosio cataldo lio carmelo gioacchino nazario
luigino tullio teodoro severino ciriaco crescenzo raffaello sossio'''.split())
FEMMINILI = set('''adele adriana agnese alba alessandra alessia alice anna annamaria antonella antonietta assunta barbara
beatrice benedetta bianca camilla carla carmela carolina caterina cecilia chiara claudia concetta cristina daniela debora
diana donatella elena eleonora elisa elisabetta emanuela emma enza erika federica filomena flora franca francesca gabriella
gaia giada gina giovanna giulia giuliana giuseppina grazia immacolata ida ilaria irene laura lea letizia liana lidia
lina livia loredana lucia luciana luisa maddalena manuela mara margherita maria mariarosaria mariateresa marina marta
michela milena miriam monica nadia natalia nunzia ornella paola patrizia raffaella rita roberta rosa rosaria rossella
sabrina sara serena silvana silvia simona sofia stefania susanna teresa tiziana valentina valeria vanessa veronica
vincenza viviana ivana mariaivana roberta marianna rosanna annalisa eugenia dolores antonietta
fiorella rosalba titina tina carmen jolanda iolanda brunella mariella gemma imma rosetta'''.split())
NOMI = MASCHILI | FEMMINILI


def _bello(w):
    """«DE ANGELIS» → «De Angelis», «d'ambrosio» → «D'Ambrosio»; particelle in maiuscolo solo in testa."""
    pezzi = []
    for i, p in enumerate(w.split()):
        q = '-'.join("'".join(s[:1].upper() + s[1:].lower() for s in x.split("'")) for x in p.split('-'))
        pezzi.append(q)
    return ' '.join(pezzi)


def analizza(nome, ruolo=''):
    """→ {'titolo', 'cognome', 'femminile', 'incerto', 'testo'}"""
    n = re.sub(r'\s+', ' ', str(nome or '')).strip(' .,-·')
    if not n or '@' in n:
        return {'titolo': '', 'cognome': '', 'femminile': False, 'incerto': True, 'testo': ''}
    titolo = ''
    m = _RX_TITOLO.match(n)
    if m:
        t = m.group(1).lower()
        titolo = next(v for p, v in TITOLI if re.fullmatch(p, t, re.I))
        n = n[m.end():].strip()
    incerto = False
    if not titolo:                                   # «Studio Legale Avv. Armando Rossi - Napoli» → Avv. Rossi
        m2 = re.search(r'\b(avv|dott\.?ssa|dott|ing|arch|geom|prof)\.?\s+([A-Za-zÀ-ÿ\' ]+?)(?:\s*[-–,(]|$)', n, re.I)
        if m2 and ENTITA.search(n):
            return analizza(m2.group(1) + '. ' + m2.group(2), ruolo)
    m3 = re.match(r'^studio\s+legale\s+(.+)$', n, re.I)
    if m3 and not titolo:                            # «STUDIO LEGALE GRANO» → Avv. Grano
        titolo, n = 'Avv.', m3.group(1)
    if ENTITA.search(n):
        resto = ENTITA.sub(' ', n)
        resto = re.sub(r'\b(di|del|della|dei|e)\b', ' ', resto, flags=re.I)
        parole = [w for w in re.findall(r"[A-Za-zÀ-ÿ']+", resto) if len(w) > 1]
        parole = [w for w in parole if w.lower() not in NOMI] or parole
        if len(parole) == 1 or (parole and parole[0].lower() in PARTICELLE):
            n, incerto = ' '.join(parole), True
        else:
            return {'titolo': titolo, 'cognome': '', 'femminile': False, 'incerto': True, 'testo': _bello(n)}
    toks = n.split()
    low = [t.lower() for t in toks]
    fem = False
    if len(toks) == 1:
        cognome = toks[0]
        incerto = incerto or low[0] in NOMI
    elif low[0] in NOMI and not (low[-1] in NOMI and len(toks) == 2 and low[0] in PARTICELLE):
        # «Emidio De Angelis», «Maria Ivana Romano»: salto i nomi di battesimo in testa
        i = 0
        while i < len(toks) - 1 and low[i] in NOMI:
            i += 1
        cognome = ' '.join(toks[i:])
        fem = low[0] in FEMMINILI
    elif low[-1] in NOMI:
        # «CESARANO BONAVENTURA», «PRUDENTE LIANA»: cognome prima, nome dopo
        j = len(toks)
        while j > 1 and low[j - 1] in NOMI:
            j -= 1
        cognome = ' '.join(toks[:j])
        fem = low[-1] in FEMMINILI
    elif low[0] in PARTICELLE:
        cognome = ' '.join(toks)                     # «DEL VECCHIO»: è già il cognome
    else:
        cognome = ' '.join(toks[1:])
        incerto = True
    cognome = _bello(cognome)
    r = (ruolo or '').lower()
    if not titolo:
        if r == 'amministratore':
            titolo = 'Amm.'
        elif r in ('privato', 'tecnico', '', 'altro', 'soggetto', 'other'):
            titolo = 'Dott.ssa' if fem else 'Dott.'
    elif titolo == 'Dott.' and fem:
        titolo = 'Dott.ssa'
    elif titolo == 'Prof.' and fem:
        titolo = 'Prof.ssa'
    testo = (titolo + ' ' + cognome).strip() if cognome else _bello(n)
    return {'titolo': titolo, 'cognome': cognome, 'femminile': fem, 'incerto': incerto, 'testo': testo}


def come_rivolgersi(c, nome=''):
    """Il saluto per un cliente (dizionario dell'anagrafica) o per un nome libero (partecipanti, rubrica)."""
    if isinstance(c, dict):
        if (c.get('comeRivolgersi') or '').strip():
            return c['comeRivolgersi'].strip()
        if (c.get('ruolo') or '') == 'condominio':
            return ''                                    # al condominio si scrive tramite l'amministratore
        return analizza(c.get('nome') or nome, c.get('ruolo') or '')['testo'] or (c.get('nome') or nome)
    return analizza(nome)['testo'] or nome


if __name__ == '__main__':
    for n, r in [('EMIDIO DE ANGELIS', 'amministratore'), ('CESARANO BONAVENTURA', 'privato'), ('Studio Filosa', 'amministratore'),
                 ('Luigi Tavassi', 'amministratore'), ('Stefano Romano', 'amministratore'), ('PRUDENTE LIANA', 'privato'),
                 ('MARIA CHIEFFO', 'privato'), ('ING SQUITIRI GIONA', 'privato'), ('AMM. RAFFAELE APORTA', 'amministratore'),
                 ('Avv. Armando Rossi', 'amministratore'), ('fusco santoro', 'privato'), ('Maria Ivana Romano', 'amministratore'),
                 ('Gestioni Immobiliari Molfini S.a.s.', 'amministratore'), ('Dott. Bruno', 'privato'), ('FERRI FRANCA FLORA', 'amministratore'),
                 ('Sor. MariRosaria Saggese', 'privato'), ('Costanzo', 'amministratore'), ("Gianluca D'AMBROSIO", 'privato')]:
        print('%-40s %-15s → %s %s' % (n, r, analizza(n, r)['testo'], '(incerto)' if analizza(n, r)['incerto'] else ''))


# parole da ignorare quando si confrontano i nomi dei soggetti (abbinamento con Albert)
_PAROLE_VUOTE_ALB = {'amm', 'avv', 'dott', 'ing', 'arch', 'geom', 'studio', 'condominio', 'via', 'vico', 'della', 'delle', 'dei', 'del', 'srl', 'sas', 'snc', 'spa', 'amministrazioni', 'amministrazione', 'test'}
