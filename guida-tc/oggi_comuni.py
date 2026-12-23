"""VinS Realized · Comuni nella pagina Oggi (v2.53.0, 22/12/2026). Solo lettura: non scrive nessun archivio.
- azioni di «Comuni del mese» da fare oggi o già scadute;
- contratti luce e gas che scadono entro GIORNI giorni, con quanto è solida la data e il numero da chiamare;
- le ultime «＋ Attività» accanto a ogni Comune del mese.
API: /api/oggi-comuni?prov=NA,SA · /api/comuni-mese"""
import datetime, math

GIORNI = 120      # quanto avanti guardare
QUANTI = 8        # righe mostrate in Oggi


def in_scadenza(righe, prov, oggi, giorni=GIORNI):
    """funzione pura: dalle righe di quadro_comuni.righe_priorita i contratti che scadono da oggi a «giorni» giorni.
    I giorni si ricontano qui: il modulo quadro_comuni tiene la data del giorno in cui è partito il server."""
    P = {x.strip() for x in (prov or '').split(',') if x.strip()}; out = []
    for r in righe:
        if P and r.get('prov') not in P: continue
        try: g = (datetime.date.fromisoformat(str(r.get('fine') or '')[:10]) - oggi).days
        except ValueError: continue
        if 0 <= g <= giorni:
            out.append({k: r.get(k) for k in ('ipa', 'comune', 'prov', 'commodity', 'fornitore', 'fine', 'solidita', 'comeFine')} | {'giorni': g})
    out.sort(key=lambda r: (r['giorni'], r['comune'] or '', r['commodity'] or ''))
    return out


def chi_chiamare(ipa, voce=None):
    """primo contatto con un telefono (tecnico, ragioneria, segreteria, centralino), None se le fonti non lo danno"""
    try:
        import scheda_comune as SC
        c = voce or SC.comune(ipa)                          # solo rubrica e sito: SC.dati() aprirebbe anche opere, spese e pagamenti
        if not c: return None
        for x in SC.contatti_suggeriti({'c': c, 'S': SC._j(f'rubrica-siti/{ipa}.json', {}) or {}}, 1):
            tel = x.get('tel') or x.get('diretto')
            if tel: return {'ruolo': x['ruolo'], 'nome': x.get('nome') or '', 'tel': tel, 'daVerificare': 'candidato' in (x.get('fonte') or '')}
    except Exception as ex:
        print('[oggi-comuni] contatto', ipa, repr(ex)[:120])
    return None


CHIAMATE = 5; AVANTI = 180; PAUSA = 14      # quanti Comuni al giorno · contratti fino a 6 mesi · giorni di pausa dopo un contatto


def candidati(righe, prov, oggi, fermi=()):
    """funzione pura: Comuni con un contratto che scade entro AVANTI giorni, dal più conveniente da chiamare.
    Punti: scadenza (40 fra 30 e 90 giorni, poi cala; 10 sotto i 30, perché di solito il Comune ha già deciso), data solida (fino a 20),
    spesa dell'anno scorso (fino a 24, il massimo da 100.000 € in su: oltre, le città grandi passerebbero sempre davanti). fermi = codici da non proporre."""
    spesa = {(r.get('ipa'), r.get('commodity')): r.get('spesaPrec') for r in righe}; best = {}
    for r in in_scadenza(righe, prov, oggi, AVANTI):
        if r['ipa'] in fermi: continue
        s = spesa.get((r['ipa'], r['commodity'])) or 0
        r['spesa'] = s if s > 0 else None
        r['punti'] = round((10 if r['giorni'] < 30 else 40 if r['giorni'] <= 90 else 40 * (AVANTI - r['giorni']) / (AVANTI - 90)) + {'alta': 20, 'media': 10}.get(r['solidita'], 0) + (min(24, 8 * max(0, math.log10(s) - 2)) if s > 0 else 0), 1)
        if r['ipa'] not in best or r['punti'] > best[r['ipa']]['punti']: best[r['ipa']] = r
    return sorted(best.values(), key=lambda r: (-r['punti'], r['comune'] or ''))


def _it(d): return '/'.join(reversed(str(d)[:10].split('-')))


def motivo(r):
    """funzione pura: perché chiamarlo oggi, in una riga"""
    g = r['giorni']; p = ['contratto %s in scadenza %s (%s%s)' % (r['commodity'], 'oggi' if g == 0 else 'domani' if g == 1 else 'fra %d giorni' % g, _it(r['fine']), '' if r['solidita'] == 'alta' else ', data da verificare' if r['solidita'] == 'media' else ', data stimata')]
    if r.get('spesa'): p.append('spesa %s %d: %s €' % (r['commodity'], r['anno'], format(int(round(r['spesa'], -2)), ',').replace(',', '.')))
    p.append('ultimo contatto ' + _it(r['ultimo']) if r.get('ultimo') else 'mai contattato')
    return ' · '.join(p)


def da_chiamare(righe, prov, oggi, A):
    """prima i richiami promessi e arrivati a scadenza, poi i Comuni nuovi scelti sui contratti"""
    import comuni_mese as CM, diario_realized as DR, storia_comune as ST, scheda_comune as SC
    P = ST._j('realized-pipeline.json', {}) or {}; note = DR.carica(); d = CM._carica(); mese = CM.mese_corrente(); stato = {}
    for m in sorted(d['mesi']):
        if m <= mese: stato.update(d['mesi'][m].get('comuni') or {})
    def contatto(ipa):
        D = [e['data'] for e in (A.get(ipa) or {}).get('eventi') or []]
        D += [r['data'] for r in ST.righe(ipa) if r.get('tipo') in ('telefonata', 'incontro')]
        D += [a.get('data', '') for a in (P.get('pr-ipa-' + ipa) or {}).get('attivita') or [] if a.get('fatto') is not False]
        D += [n.get('data', '') for n in note if ipa in (n.get('comuni') or [])]
        return max([x for x in D if x and x <= oggi.isoformat()] or [''])
    PR = {x.strip() for x in (prov or '').split(',') if x.strip()}; richiami, fermi = [], set()
    V = {c['ipa']: c for c in (SC._j('rubrica-comuni.json', {'comuni': []}) or {}).get('comuni', [])}      # la rubrica si apre una volta sola
    for ipa, r in stato.items():
        fermi.add(ipa)                                  # già nel Percorso: si propone solo quando arriva il suo richiamo
        ap = sorted([a for a in r['azioni'] if a['stato'] == 'da fare' and a['tipo'] in ('telefonata', 'recall') and a['scadenza'] <= oggi.isoformat()], key=lambda a: a['scadenza'])
        if not ap or r['stato'] == 'contratto' or (PR and V.get(ipa) and V[ipa].get('provincia') not in PR): continue
        a, s = ap[0], r.get('soggetto') or {}; u = contatto(ipa)
        richiami.append({'ipa': ipa, 'comune': r['nome'], 'tipo': 'richiamo', 'scadenza': a['scadenza'], 'ora': a.get('ora', ''),
                         'motivo': ' · '.join(x for x in ('richiamo del ' + _it(a['scadenza']) + (' alle ' + a['ora'] if a.get('ora') else ''), a['testo'], '%d tentativi senza risposta' % a['tentativi'] if a.get('tentativi', 0) > 1 else '', 'ultimo contatto ' + _it(u) if u else '') if x),
                         'chiama': {'ruolo': s.get('ruolo') or 'Referente', 'nome': s.get('nome') or '', 'tel': s['telefono'], 'daVerificare': False} if s.get('telefono') else None})
    richiami.sort(key=lambda r: (r['scadenza'], r['ora'] or '99'))
    fermi |= {k[7:] for k, v in P.items() if k.startswith('pr-ipa-') and isinstance(v, dict) and v.get('fase') in ('attivo', 'scartato')}
    out = richiami[:CHIAMATE]
    for r in out: r['chiama'] = r['chiama'] or chi_chiamare(r['ipa'], V.get(r['ipa']))
    limite = (oggi - datetime.timedelta(days=PAUSA)).isoformat(); senza = []
    for r in candidati(righe, prov, oggi, fermi)[:40]:
        if len(out) >= CHIAMATE: break
        r['ultimo'] = contatto(r['ipa'])
        if r['ultimo'] > limite: continue
        r['anno'] = oggi.year - 1; tel = chi_chiamare(r['ipa'], V.get(r['ipa']))
        x = {'ipa': r['ipa'], 'comune': '%s (%s)' % (r['comune'], r['prov']), 'tipo': 'nuovo', 'motivo': motivo(r), 'chiama': tel}
        (out if tel else senza).append(x)               # senza un numero si propone solo se mancano gli altri
    return (out + senza)[:CHIAMATE], len(richiami)


def _attivita(clienti):
    import diario_comune as DCO, diario_realized as DR
    return DCO.attivita_per_comune(clienti, DR._comuni())


def con_attivita(vista, clienti):
    """aggiunge a ogni Comune del mese le ultime 2 «＋ Attività» registrate"""
    try: A = _attivita(clienti)
    except Exception as ex: print('[comuni-mese] attività', repr(ex)[:120]); return vista
    for r in vista.get('comuni', []):
        r['attivita'] = [{k: e[k] for k in ('data', 'ora', 'testo')} for e in A.get(r['ipa'], {}).get('eventi', [])[:2]]
    return vista


def oggi(prov, clienti):
    import comuni_mese as CM, quadro_comuni as QC
    adesso = datetime.date.today(); avvisi = []
    try: azioni = [{k: a.get(k) for k in ('ipa', 'comune', 'testo', 'scadenza', 'ora', 'tipo', 'soggetto')} for a in CM.agenda(0)]
    except Exception as ex: azioni = []; avvisi.append('Comuni del mese non letti: ' + repr(ex)[:120])
    try: righe_ = QC.righe_priorita(); tutte = in_scadenza(righe_, prov, adesso)
    except Exception as ex: righe_, tutte = [], []; avvisi.append('Scadenze non lette: ' + repr(ex)[:120])
    try: A = _attivita(clienti)
    except Exception as ex: A = {}; avvisi.append('Attività non lette: ' + repr(ex)[:120])
    try: chiama, richiami = da_chiamare(righe_, prov, adesso, A)
    except Exception as ex: chiama, richiami = [], 0; avvisi.append('Elenco delle chiamate non preparato: ' + repr(ex)[:120])
    azioni = [a for a in azioni if a['tipo'] not in ('telefonata', 'recall')]      # le telefonate stanno in «Chi chiamo oggi»
    righe = tutte[:QUANTI]
    for r in righe:
        r['chiama'] = chi_chiamare(r['ipa']); ev = A.get(r['ipa'], {}).get('eventi') or []
        r['ultima'] = {k: ev[0][k] for k in ('data', 'testo')} if ev else None
    return {'chiama': chiama, 'richiami': richiami, 'azioni': azioni[:QUANTI], 'azioniTotale': len(azioni), 'scadenze': righe, 'scadenzeTotale': len(tutte), 'giorni': GIORNI,
            'dati': bool(QC.quadro().get('comuni')), 'creato': QC.quadro().get('creato'), 'avvisi': avvisi}
