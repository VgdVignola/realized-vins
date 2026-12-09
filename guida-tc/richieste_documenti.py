"""VinS Realized · Bozze di PEC «richiesta documenti per la valutazione gratuita» (punto 4: bollette e POD si chiedono al Comune).
Una bozza per Comune, indirizzata alla PEC dell'Ente e all'attenzione del Responsabile tecnico e del Responsabile finanziario
presi dalla Rubrica. Intestate a Realized S.r.l. (recapiti del sito). NON vengono inviate: le invia Vincenzo dopo averle controllate.
Uso: python3 richieste_documenti.py <elenco.json> <cartella-base-crucial>"""
import json, os, sys, subprocess, datetime
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
OGGI = datetime.date.today().strftime('%d/%m/%Y')

def primo(l): return l[0] if l else None

def bozza(e):
    k = e['ruoliChiave']; t = primo(k['tecnico']); f = primo(k['tesoreria'])
    vertice = (f"Sindaco {k['sindaco']['nome']}" if k['sindaco'] else ('Commissione Straordinaria' if k['commissari'] else 'Sindaco'))
    att = [x for x in [f"{vertice}", t and f"Responsabile {t['nome'].title()} — {t['responsabile']}", f and f"Responsabile {f['nome'].title()} — {f['responsabile']}"] if x]
    return f"""---
title: "Richiesta documenti per valutazione gratuita delle forniture elettriche"
---

**A:** {e['denominazione']} — PEC: {e['pec']}
**Alla c.a.:** {'; '.join(att)}
**Oggetto:** Realized S.r.l. — richiesta documenti per una valutazione gratuita delle forniture di energia elettrica dell’Ente

Napoli, {OGGI}

Gentili,

Realized S.r.l. supporta oltre 400 Comuni italiani nella gestione delle utenze elettriche: controllo delle fatture per capitoli di bilancio, verifica delle aliquote IVA, back office con distributori e fornitori (attivazioni, volture, variazioni di potenza, reclami) e un **Bill Audit semestrale** con consumi, risparmi e stato dei contratti.

Per predisporre una **prima analisi gratuita e senza impegno** delle forniture del Comune di {e['nome']}, Vi chiediamo, se disponibili:

1. **elenco delle utenze elettriche** intestate all’Ente (numero POD, indirizzo di fornitura, uso: edifici, scuole, illuminazione pubblica, impianti);
2. **ultime fatture** di energia elettrica (almeno gli ultimi 12 mesi, anche in formato elettronico);
3. **storico dei consumi** disponibile;
4. estremi del **contratto di fornitura in corso** (fornitore, adesione a convenzione Consip o altra procedura, CIG, scadenza);
5. nominativo del **referente interno** per le utenze.

I documenti possono essere inviati a questa casella o consegnati in occasione di un breve incontro con l’Ufficio tecnico e la Ragioneria, che saremo lieti di fissare nei prossimi giorni.

Il servizio non comporta costi per l’Ente e l’eventuale incarico è revocabile in qualsiasi momento senza penali.

Restando a disposizione, porgiamo cordiali saluti.

**Vincenzo Vignola** — tecnico commerciale Realized
**Realized S.r.l.** · Via Console Cesario 3, 80132 Napoli · P.IVA 09243891216
Tel. 081 342 5450 · WhatsApp 379 163 9039 · assistenza_pa@realizedsrl.it · www.realizedpa.it

*Informativa: i dati ricevuti saranno trattati solo per l’analisi richiesta, ai sensi del Regolamento UE 2016/679.* [testo da validare con Realized]
"""

if __name__ == '__main__':
    elenco = json.load(open(sys.argv[1])); base = sys.argv[2]
    R = {c['ipa']: c for c in json.load(open(os.path.join(DATI, 'rubrica-comuni.json')))['comuni']}
    for c in elenco:
        e = R[c['ipa']]; cart = os.path.join(base, 'comuni', e['provincia'], e['nome'], 'richiesta-documenti'); os.makedirs(cart, exist_ok=True)
        md = os.path.join(cart, f"{datetime.date.today()}_BOZZA-PEC_richiesta-documenti_{e['nome'].replace(' ', '-')}.md")
        open(md, 'w', encoding='utf-8').write(bozza(e))
        subprocess.run(['pandoc', md, '-o', md[:-3] + '.docx'], check=False)
        print(e['nome'], '→', md[:-3] + '.docx')
