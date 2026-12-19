"""v2.46.0 (19/12/2026) — rubrica Google (Contatti di Google) per chi scrive dal QR WhatsApp.

Decisione di Vincenzo: chi lascia nome, cognome, Ente e ruolo finisce nei suoi Contatti Google
come «R Nome Cognome» (Ente e ruolo nell'azienda), nel gruppo «Realized»; il telefono lo
sincronizza da solo. Si usa la Google People API con un consenso OAuth fatto una volta.

Le chiavi (client e token) stanno SOLO in dati/config.json → googleContatti, mai nel codice.
Qui: link del consenso, scambio del codice, token, creazione del contatto e lettura del
messaggio con i dati («Mario Rossi, Comune di Esempio, responsabile ufficio tecnico»).
"""
import json
import re
import time
import urllib.parse
import urllib.request

SCOPE = 'https://www.googleapis.com/auth/contacts'
AUTH = 'https://accounts.google.com/o/oauth2/v2/auth'
TOKEN = 'https://oauth2.googleapis.com/token'
PEOPLE = 'https://people.googleapis.com/v1/'
PREDEFINITO = {'attivo': False, 'clientId': '', 'clientSecret': '', 'refresh': '', 'prefisso': 'R', 'gruppo': 'Realized'}

_cache = {'token': '', 'scade': 0, 'refresh': ''}


def config(c=None):
    d = dict(PREDEFINITO)
    d.update({k: v for k, v in (c or {}).items() if k in PREDEFINITO or k in ('account', 'collegatoIl')})
    return d


def link_consenso(client_id, redirect, stato):
    return AUTH + '?' + urllib.parse.urlencode({
        'client_id': client_id, 'redirect_uri': redirect, 'response_type': 'code', 'scope': SCOPE,
        'access_type': 'offline', 'prompt': 'consent', 'state': stato, 'include_granted_scopes': 'true'})


def _post(url, campi, timeout=20):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(campi).encode(), method='POST',
                                 headers={'Content-Type': 'application/x-www-form-urlencoded'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        try:
            d = json.loads(e.read().decode('utf-8'))
        except Exception:
            d = {}
        return {'errore': d.get('error_description') or d.get('error') or 'Google: errore %s' % e.code}
    except Exception as e:
        return {'errore': 'Google non risponde: %s' % e}


def scambia_codice(cfg, codice, redirect):
    """dal codice del consenso al token che dura (refresh)"""
    d = _post(TOKEN, {'code': codice, 'client_id': cfg['clientId'], 'client_secret': cfg['clientSecret'],
                      'redirect_uri': redirect, 'grant_type': 'authorization_code'})
    if d.get('errore'):
        return d
    if not d.get('refresh_token'):
        return {'errore': 'Google non ha dato il permesso permanente: rifai «Collega» (serve la schermata di consenso)'}
    _cache.update(token=d.get('access_token', ''), scade=time.time() + int(d.get('expires_in', 3000)) - 60, refresh=d['refresh_token'])
    return {'refresh': d['refresh_token']}


def token(cfg):
    if _cache['token'] and _cache['refresh'] == cfg.get('refresh') and time.time() < _cache['scade']:
        return _cache['token']
    if not (cfg.get('clientId') and cfg.get('clientSecret') and cfg.get('refresh')):
        raise RuntimeError('Rubrica Google non collegata')
    d = _post(TOKEN, {'client_id': cfg['clientId'], 'client_secret': cfg['clientSecret'],
                      'refresh_token': cfg['refresh'], 'grant_type': 'refresh_token'})
    if d.get('errore'):
        raise RuntimeError('Rubrica Google: ' + d['errore'])
    _cache.update(token=d['access_token'], scade=time.time() + int(d.get('expires_in', 3000)) - 60, refresh=cfg['refresh'])
    return _cache['token']


def _api(cfg, metodo, percorso, corpo=None, timeout=20):
    req = urllib.request.Request(PEOPLE + percorso, method=metodo,
                                 data=json.dumps(corpo).encode() if corpo is not None else None,
                                 headers={'Authorization': 'Bearer ' + token(cfg), 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            t = r.read().decode('utf-8')
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read().decode('utf-8')).get('error', {}).get('message', '')
        except Exception:
            msg = ''
        raise RuntimeError('Rubrica Google: %s %s' % (e.code, msg))


def gruppo(cfg, nome):
    """resourceName del gruppo (etichetta) con quel nome; lo crea se non c'è"""
    d = _api(cfg, 'GET', 'contactGroups?pageSize=200')
    for g in d.get('contactGroups') or []:
        if (g.get('name') or '').strip().lower() == nome.strip().lower() or (g.get('formattedName') or '').strip().lower() == nome.strip().lower():
            return g['resourceName']
    return _api(cfg, 'POST', 'contactGroups', {'contactGroup': {'name': nome}})['resourceName']


def verifica(cfg):
    """prova di sola lettura: il collegamento funziona? quanti gruppi vede?"""
    d = _api(cfg, 'GET', 'contactGroups?pageSize=200')
    return {'ok': True, 'gruppi': [g.get('formattedName') or g.get('name') for g in d.get('contactGroups') or [] if g.get('groupType') == 'USER_CONTACT_GROUP']}


def persona(dati, cfg):
    """corpo People API: «R Nome» / «Cognome», Ente e ruolo nell'azienda, telefono, mail, nota"""
    pref = (cfg.get('prefisso') or '').strip()
    nome = (dati.get('nome') or '').strip()
    p = {'names': [{'givenName': ((pref + ' ') if pref else '') + nome, 'familyName': (dati.get('cognome') or '').strip()}]}
    if dati.get('ente') or dati.get('ruolo'):
        p['organizations'] = [{'name': dati.get('ente') or '', 'title': dati.get('ruolo') or ''}]
    if dati.get('telefono'):
        p['phoneNumbers'] = [{'value': dati['telefono'], 'type': 'mobile'}]
    if dati.get('mail'):
        p['emailAddresses'] = [{'value': dati['mail'], 'type': 'work'}]
    if dati.get('nota'):
        p['biographies'] = [{'value': dati['nota'], 'contentType': 'TEXT_PLAIN'}]
    return p


def crea(cfg, dati):
    """crea il contatto e lo mette nel gruppo (es. «Realized»). Mai modifica contatti esistenti."""
    p = persona(dati, cfg)
    g = (cfg.get('gruppo') or '').strip()
    if g:
        p['memberships'] = [{'contactGroupMembership': {'contactGroupResourceName': gruppo(cfg, g)}}]
    r = _api(cfg, 'POST', 'people:createContact?personFields=names', p)
    return {'ok': True, 'id': r.get('resourceName', ''), 'nome': ' '.join(x for x in (p['names'][0]['givenName'], p['names'][0]['familyName']) if x)}


# --- lettura del messaggio con i dati -----------------------------------------------------------
_ENTE = re.compile(r"\b(comune|citt[aà] metropolitana|provincia|regione|unione dei comuni|unione|comunit[aà] montana|consorzio|asl|azienda|istituto|"
                   r"scuola|liceo|universit[aà]|ente|parco|camera di commercio|prefettura|ministero|agenzia|ater|acer)\b", re.I)
_RUOLO = re.compile(r"\b(sindac[oa]|vice ?sindac[oa]|assessor[ea]|consiglier[ea]|segretari[oa]|dirett(?:ore|rice)|dirigente|responsabile|"
                    r"funzionari[oa]|istruttore|tecnic[oa]|geometra|ingegnere|architetto|ragioniere|economo|rup|presidente|commissari[oa]|"
                    r"impiegat[oa]|addett[oa]|capo ?(?:ufficio|settore|area)|ufficio|settore|area|servizio)\b", re.I)
_SALUTI = re.compile(r"^\s*(buon ?giorno|buona ?sera|salve|ciao|gentile|egregio|grazie|sono|mi chiamo|io sono)\b[\s,.!:]*", re.I)


def leggi_riferimento(testo):
    """{'nome','cognome','ente','ruolo'} da un messaggio breve, o None se non sembra un messaggio con i dati.
    Esempi: «Mario Rossi, Comune di Esempio, responsabile ufficio tecnico» · «Sono Anna Bianchi
    sindaco di Paese Inventato». Prudente: nel dubbio restituisce None e il messaggio lo legge Vincenzo."""
    t = (testo or '').strip()
    if not t or len(t) > 300 or '?' in t or re.search(r'https?://', t):
        return None
    t = re.sub(r'[\u2013\u2014]', '-', t)
    parti = [p.strip(' .;:-') for p in re.split(r'[,\n;]+|\s-\s', t) if p.strip(' .;:-')]
    if len(parti) == 1:                                  # tutto in una frase: si spezza davanti a Ente e ruolo
        s = parti[0]
        cut = [m.start() for m in (_ENTE.search(s), _RUOLO.search(s)) if m and m.start() > 0]
        if cut:
            a = min(cut)
            resto = s[a:]
            m2 = [m.start() for m in (_ENTE.search(resto), _RUOLO.search(resto)) if m and m.start() > 0]
            parti = [s[:a], resto[:min(m2)], resto[min(m2):]] if m2 else [s[:a], resto]
            parti = [re.sub(r'\b(del|della|dello|dell\'|di|presso|al|alla)\s*$', '', p.strip(), flags=re.I).strip(' .,-') for p in parti if p.strip()]
    ente = ruolo = ''
    persona_ = ''
    for p in parti:
        p0 = _SALUTI.sub('', p).strip()
        if not p0:
            continue
        if not ente and _ENTE.search(p0) and _ENTE.search(p0).start() <= 2:
            ente = p0
        elif not ruolo and _RUOLO.search(p0):
            ruolo = p0
        elif not persona_ and re.fullmatch(r"[A-Za-zÀ-ÿ'’ .]{3,60}", p0) and 1 <= len(p0.split()) <= 4:
            persona_ = p0
        elif not ente and _ENTE.search(p0):
            ente = p0
    m = re.match(r"(sindac[oa]|vice ?sindac[oa]|segretari[oa](?: comunale)?)\s+(?:del comune\s+)?di\s+(.+)$", ruolo, re.I) if ruolo and not ente else None
    if m:                                                # «sindaco di Paese» → Ente «Comune di Paese», ruolo «Sindaco»
        ruolo, ente = m.group(1), 'Comune di ' + m.group(2)
    if not persona_ or not (ente or ruolo):
        return None
    w = [x for x in re.split(r'\s+', persona_) if x and not re.fullmatch(r'(dott|dr|ing|arch|geom|avv|rag|sig|prof)\.?(ssa)?', x, re.I)]
    if not w:
        return None
    tit = lambda x: x if not x.isupper() and not x.islower() else x[:1].upper() + x[1:].lower()
    return {'nome': tit(w[0]), 'cognome': ' '.join(tit(x) for x in w[1:]), 'ente': ente[:1].upper() + ente[1:], 'ruolo': ruolo}
