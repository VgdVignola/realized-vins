"""VinS Realized · Indicatore «potenziale EPC» (bozza 25/11/2026, regole di Vincenzo).
Clienti preferiti: Comuni in salvaguardia e Comuni non (più) in Consip → obiettivo: portarli fuori dalla salvaguardia e proporre servizi ESCo/EPC.
Punteggio 0–100 = somma di criteri semplici e dichiarati (nessun dato inventato); le motivazioni compaiono nel popup della mappa."""
def valuta(c):
    a = c.get('stAcq') or {}; p = 0; perche = []
    va = (c.get('va') or {}).get('stato')
    if va:   # verifica a regole fisse (verifica_acquisto.py) ha la precedenza sulla stima
        a = dict(a); a['salv'] = {'salv_confermata': 'confermata', 'salv_molto_probabile': 'probabile', 'salv_probabile': 'probabile'}.get(va, 'no')
        a['consip'] = 'attuale' if va in ('consip', 'regionale', 'convenzione') else ('passato' if va.startswith('uscito') else 'no')
    if a.get('salv') == 'confermata': p += 30; perche.append('in salvaguardia (confermata): priorità, portarlo fuori')
    elif a.get('salv') == 'probabile': p += 22; perche.append('salvaguardia probabile: da verificare in bolletta')
    if a.get('consip') == 'passato': p += 15; perche.append('uscito da Consip')
    elif a.get('consip') != 'attuale': p += 12; perche.append('non in Consip')
    s = c.get('spesa24') or 0
    if s >= 200000: p += 20; perche.append('spesa energia 2024 ≥ 200.000 €')
    elif s >= 80000: p += 14; perche.append('spesa energia 2024 ≥ 80.000 €')
    elif s >= 30000: p += 7; perche.append('spesa energia 2024 ≥ 30.000 €')
    if (c.get('euroAb') or 0) >= 45: p += 10; perche.append('spesa per abitante alta (≥ 45 €)')
    ab = c.get('abitanti') or 0
    if 0 < ab <= 15000: p += 15; perche.append('fino a 15.000 abitanti: Conto Termico 3.0 fino al 100% sugli edifici comunali [DA VERIFICARE caso per caso]')
    if c.get('commissariato'): p -= 10; perche.append('commissariato: tempi più lunghi')
    p = max(0, min(100, p))
    return {'punti': p, 'livello': 'alto' if p >= 60 else ('medio' if p >= 35 else 'basso'),
            'preferito': (va in ('salv_confermata', 'salv_molto_probabile', 'salv_probabile', 'uscito_consip', 'uscito_convenzione', 'proprio', 'energia_canone')) if va else (a.get('salv') in ('confermata', 'probabile') or a.get('consip') != 'attuale'), 'perche': perche}
