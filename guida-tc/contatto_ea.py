"""Contatto per la rubrica EA: dal cliente o dal possibile cliente al nome in rubrica,
al testo di riepilogo per WhatsApp e alla scheda contatto vCard (3.0) da salvare sul
telefono. Parti pure: il server trova i dati, invia e serve .vcf e QR."""
import re

PREFISSO = 'EA'
RUOLI = {'amministratore': 'Amm.', 'condominio': 'Cond.', 'privato': 'Priv.', 'azienda': 'Az.', 'tecnico': 'Tec.', 'avvocato': 'Avv.'}


def _p(s):
    return re.sub(r'\s+', ' ', str(s or '')).strip()


def _esc(s):
    """Caratteri speciali della vCard: \\ ; , e a capo."""
    return _p(s).replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,')


def da_cliente(c, luogo=None, amministratore=''):
    l = luogo or {}
    tel = c.get('telefoni') or ([{'numero': c['telefono'], 'tipo': ''}] if c.get('telefono') else [])
    return {'origine': 'cliente', 'nome': _p(c.get('nome')), 'ruolo': c.get('ruolo') or '', 'studio': _p(c.get('studio')),
            'telefoni': tel, 'email': _p(c.get('email')), 'pec': bool(c.get('emailPec')),
            'indirizzo': _p(l.get('indirizzoGoogle') or c.get('indirizzo')), 'citta': _p(c.get('citta')), 'cap': _p(c.get('cap')),
            'zona': _p(l.get('zona')), 'maps': l.get('maps') or '', 'sito': _p(c.get('sito')),
            'codice': _p(c.get('codiceCliente')), 'fonte': _p(c.get('fonte')),
            'stato': _p(c.get('statoManuale')), 'amministratore': _p(amministratore), 'lista': ''}


def da_prospetto(p, fase='', lista=''):
    return {'origine': 'possibile cliente', 'nome': _p(p.get('nome')), 'ruolo': p.get('ruolo') or '', 'studio': _p(p.get('studio')),
            'telefoni': p.get('telefoni') or [], 'email': _p(p.get('email')), 'pec': bool(p.get('emailPec')),
            'indirizzo': _p(p.get('indirizzoGoogle') or p.get('indirizzo')), 'citta': _p(p.get('citta')), 'cap': _p(p.get('cap')),
            'zona': _p(p.get('zona')), 'maps': p.get('maps') or '', 'sito': _p(p.get('sito')),
            'codice': '', 'fonte': _p(p.get('fonte')), 'stato': _p(fase), 'amministratore': '', 'lista': _p(lista)}


def nome_rubrica(d, prefisso=PREFISSO, nome=None):
    if _p(nome):
        return _p(nome)
    nm = d['nome'] or ''
    # v1.192.0 — i nomi di Albert arrivano spesso in MAIUSCOLO e con «AMM» davanti: «EA Amm. AMM DEL VECCHIO» → «EA Amm. Del Vecchio»
    if RUOLI.get(d['ruolo']):
        nm = re.sub(r'^\s*(amm(\.|inistratore)?|ammin\.?)\s+', '', nm, flags=re.I)
    if nm.isupper():
        nm = ' '.join(w.capitalize() for w in nm.split())
        nm = re.sub(r"\b(D|L)'(\w)", lambda m: m.group(1) + "'" + m.group(2).upper(), nm)
    parti = [prefisso, RUOLI.get(d['ruolo'], ''), nm]
    if d['studio'] and d['studio'].lower() not in d['nome'].lower():
        parti.append('(%s)' % d['studio'])
    return ' '.join(x for x in parti if x)


def _nota(d):
    righe = ['Rubrica Realized S.r.l. — %s' % d['origine']]
    if d['codice']:
        righe.append('Codice CRM %s' % d['codice'])
    if d['stato']:
        righe.append('Stato: %s' % d['stato'])
    if d['amministratore']:
        righe.append('Amministratore: %s' % d['amministratore'])
    if d['zona']:
        righe.append('Zona: %s' % d['zona'])
    if d['lista']:
        righe.append('Lista: %s' % d['lista'])
    if d['fonte']:
        righe.append('Fonte: %s' % d['fonte'])
    return righe


def vcard(d, prefisso=PREFISSO, nome=None, compatta=False):
    """compatta: per il QR, senza link di Maps e con la nota ridotta, così resta leggibile."""
    n = nome_rubrica(d, prefisso, nome)
    out = ['BEGIN:VCARD', 'VERSION:3.0', 'N:%s;;;;' % _esc(n), 'FN:%s' % _esc(n),
           'ORG:Realized S.r.l.%s' % (';' + _esc(d['studio']) if d['studio'] else '')]
    if d['ruolo']:
        out.append('TITLE:%s' % _esc(d['ruolo'].capitalize()))
    for t in d['telefoni']:
        if t.get('numero'):
            out.append('TEL;TYPE=%s:%s' % ('CELL' if t.get('tipo') == 'cellulare' else 'WORK,VOICE', t['numero']))
    if d['email']:
        out.append('EMAIL;TYPE=INTERNET%s:%s' % (',WORK' if not d['pec'] else '', d['email']))
    if d['indirizzo'] or d['citta']:
        out.append('ADR;TYPE=WORK:;;%s;%s;;%s;Italia' % (_esc(d['indirizzo']), _esc(d['citta']), _esc(d['cap'])))
    if d['sito']:
        out.append('URL:%s' % d['sito'])
    if d['maps'] and not compatta:
        out.append('URL;TYPE=Maps:%s' % d['maps'])
    nota = _nota(d)[:2] if compatta else _nota(d)
    out.append('NOTE:%s' % '\\n'.join(_esc(x) for x in nota))
    out.append('CATEGORIES:Realized S.r.l.%s' % (',' + _esc(d['ruolo']) if d['ruolo'] else ''))
    out.append('END:VCARD')
    return '\r\n'.join(out) + '\r\n'


def testo(d, prefisso=PREFISSO, nome=None):
    n = nome_rubrica(d, prefisso, nome)
    r = ['📇 *%s*' % n]
    info = ' · '.join(x for x in (d['ruolo'], d['origine'], ('stato ' + d['stato']) if d['stato'] else '') if x)
    if info:
        r.append(info)
    for t in d['telefoni']:
        if t.get('numero'):
            r.append('📞 %s%s' % (t['numero'], ' (%s)' % t['tipo'] if t.get('tipo') else ''))
    if d['email']:
        r.append('✉️ %s%s' % (d['email'], ' (PEC)' if d['pec'] else ''))
    if d['indirizzo']:
        r.append('📍 %s%s' % (d['indirizzo'], ' · ' + d['zona'] if d['zona'] else ''))
    if d['maps']:
        r.append('🗺 %s' % d['maps'])
    if d['sito']:
        r.append('🌐 %s' % d['sito'])
    extra = ' · '.join(x for x in (('CRM ' + d['codice']) if d['codice'] else '', ('amministratore ' + d['amministratore']) if d['amministratore'] else '',
                                   ('lista ' + d['lista']) if d['lista'] else '') if x)
    if extra:
        r.append('🔖 %s' % extra)
    r.append('_Tocca «Salva contatto» sulla scheda qui sotto: in rubrica il nome inizia con «%s»._' % prefisso)
    return '\n'.join(r)
