/* VinS · Aiuto al passaggio del mouse: ogni pulsante con una spiegazione mostra un fumetto (CSS, attributo data-aiuto).
   Le spiegazioni si associano al testo del pulsante (inizio del testo); anche i «title» esistenti diventano fumetti. */
const AiutoPulsanti = {
  T: {
    '📍 La mia posizione': 'Usa il GPS del dispositivo: mostra dove sei e i Comuni entro 15 km in linea d’aria, ordinati per punteggio.',
    '🧭 10 vicini in auto': 'Calcola con Google (traffico attuale) i 10 Comuni raggiungibili prima in macchina, con punteggio, centralino, ufficio fatture e navigatore.',
    '🧭': 'Ricalcola i 10 Comuni più vicini in auto partendo da questo Comune (per costruire il giro a catena).',
    '📍 Dalla mia posizione (GPS)': 'Parte dalla posizione GPS attuale (sul telefono serve l’indirizzo https di Tailscale).',
    '👥 Colleghi': 'Mostra a chi sono assegnati i Comuni e colora la mappa per collega.',
    '+ Giro': 'Aggiunge il Comune al Giro del giorno (massimo 9 tappe, partenza Centro Direzionale Isola G8).',
    'Fascicolo': 'Apre la scheda completa del Comune: chi decide, uffici, spesa energia, contratti, attività.',
    '📲 Invia elenco su WhatsApp': 'Invia con il WhatsApp collegato a VinS l’elenco dei 10 Comuni (tempi, punteggi, telefoni, link al navigatore). Prima vedi il testo: parte solo con «Invia».',
    'Prepara messaggio WhatsApp': 'Apre WhatsApp con l’elenco già scritto (tempi, punteggi, telefoni, link al navigatore). Il messaggio parte solo quando premi Invia.',
    'Ordine migliore': 'Riordina le tappe del giro per fare meno strada possibile.',
    'Svuota': 'Toglie tutte le tappe dal Giro del giorno.',
    'Proponi i giri': 'Propone giri settimanali raggruppando i Comuni migliori vicini tra loro.',
    'Ottimizza con i tempi reali': 'Ricalcola l’ordine del giro usando i tempi di guida reali.',
    '📅 Metti in calendario': 'Inserisce le tappe nel calendario come «appuntamenti da fissare» (da confermare con i Comuni).',
    'Chiedi': 'Invia la domanda al second brain: risponde solo con schede e fonti ufficiali, indicando l’affidabilità.',
    'Salva': 'Salva le modifiche di questa sezione.',
    'Prova le chiavi': 'Verifica le chiavi Google: ricerca luoghi (Places) e un percorso vero Napoli → Pozzuoli (Routes).',
    'Rimuovi chiavi': 'Cancella le chiavi Google Maps salvate sul Mac.',
    'Riavvia server': 'Riavvia VinS sul Mac (serve dopo un aggiornamento).',
    '📲 Percorso': 'Invia con il WhatsApp collegato a VinS il link Google Maps al municipio (toccandolo parte il navigatore), con centralino e ufficio fatture. Prima vedi il testo: parte solo con «Invia».',
    '📲 Percorso + scheda PDF': 'Invia con il WhatsApp collegato a VinS il link del navigatore verso il municipio, centralino, ufficio fatture e la scheda PDF del Comune. Prima vedi il testo: parte solo con «Invia».',
    '📲 Percorso + PDF': 'Invia con il WhatsApp collegato a VinS il link del navigatore, i telefoni e la scheda PDF del Comune. Parte solo con «Invia».',
    '📄 PDF': 'Apre la scheda PDF del Comune (formato telefono, numeri e link cliccabili): dati, referenti, dati Excel, spesa, contratti, pagamenti.',
  },
  applica(radice){
    (radice || document).querySelectorAll('button, a.b, .b').forEach(b => {
      if(b.dataset.aiuto) return;
      if(b.title){ b.dataset.aiuto = b.title; b.removeAttribute('title'); return; }
      const t = (b.textContent || '').trim(); if(!t) return;
      const k = Object.keys(this.T).filter(k => t === k || t.startsWith(k)).sort((a, z) => z.length - a.length)[0];
      if(k) b.dataset.aiuto = this.T[k];
    });
  },
  avvia(){
    this.applica();
    new MutationObserver(m => { clearTimeout(this._t); this._t = setTimeout(() => this.applica(), 120); }).observe(document.body, {childList:true, subtree:true});
  },
};
document.addEventListener('DOMContentLoaded', () => AiutoPulsanti.avvia());
