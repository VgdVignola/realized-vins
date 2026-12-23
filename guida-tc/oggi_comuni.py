"""VinS Realized · Comuni nella pagina Oggi (v2.53.0, 22/12/2026). Solo lettura: non scrive nessun archivio.
- azioni di «Comuni del mese» da fare oggi o già scadute;
- contratti luce e gas che scadono entro GIORNI giorni, con quanto è solida la data e il numero da chiamare;
- le ultime «＋ Attività» accanto a ogni Comune del mese.
API: /api/oggi-comuni?prov=NA,SA · /api/comuni-mese"""
import datetime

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


def chi_chiamare(ipa):
    """primo contatto con un telefono (tecnico, ragioneria, segreteria, centralino), None se le fonti non lo danno"""
    try:
        import scheda_comune as SC
        c = SC.comune(ipa)                          # solo rubrica e sito: SC.dati() aprirebbe anche opere, spese e pagamenti
        if not c: return None
        for x in SC.contatti_suggeriti({'c': c, 'S': SC._j(f'rubrica-siti/{ipa}.json', {}) or {}}, 1):
            tel = x.get('tel') or x.get('diretto')
            if tel: return {'ruolo': x['ruolo'], 'nome': x.get('nome') or '', 'tel': tel, 'daVerificare': 'candidato' in (x.get('fonte') or '')}
    except Exception as ex:
        print('[oggi-comuni] contatto', ipa, repr(ex)[:120])
    return None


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
    try: tutte = in_scadenza(QC.righe_priorita(), prov, adesso)
    except Exception as ex: tutte = []; avvisi.append('Scadenze non lette: ' + repr(ex)[:120])
    try: A = _attivita(clienti)
    except Exception as ex: A = {}; avvisi.append('Attività non lette: ' + repr(ex)[:120])
    righe = tutte[:QUANTI]
    for r in righe:
        r['chiama'] = chi_chiamare(r['ipa']); ev = A.get(r['ipa'], {}).get('eventi') or []
        r['ultima'] = {k: ev[0][k] for k in ('data', 'testo')} if ev else None
    return {'azioni': azioni[:QUANTI], 'azioniTotale': len(azioni), 'scadenze': righe, 'scadenzeTotale': len(tutte), 'giorni': GIORNI,
            'dati': bool(QC.quadro().get('comuni')), 'creato': QC.quadro().get('creato'), 'avvisi': avvisi}
