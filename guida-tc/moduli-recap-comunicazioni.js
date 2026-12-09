/* Recap giornaliero comunicazioni — chi ha scritto OGGI (WA + mail), gia' classificato
   dall'agente (stessa classificazione di Comunicazioni: urgenza/tipo), con un tasto per
   metterlo "in programma": diventa un'azione nella Sessione di lavoro finche' non e' fatta.
   Nessun invio, nessuna automazione: solo lettura e una nota di pianificazione. */

const RC_Q_COLORE = {Q1:'#c0392b', Q2:'#159c62', Q3:'#d8850f', Q4:'#5b6880'};
const RC_TIPO_ETICHETTA = {preventivo:'Preventivo', sollecito:'Sollecito', informazione:'Informazione',
                          reclamo:'Reclamo', conferma:'Conferma', richiesta_appuntamento:'Appuntamento',
                          altro:'Altro'};

const RecapComunicazioni = {
  dati:null,

  async carica(){
    try{ this.dati = await API.get('/recap-comunicazioni'); }catch(e){ this.dati = null; }
    return this.dati;
  },

  box(){
    const d = this.dati;
    if(!d) return '';
    const righe = d.righe || [];
    return `<div class="box blu" id="rc-box">
      <div class="tit">Recap di oggi · ${righe.length} contatti ${d.daProgrammare ? '· ' + d.daProgrammare + ' da programmare' : ''}</div>
      ${righe.length ? `<div class="rc-lista">${righe.map(r => this.riga(r)).join('')}</div>`
                    : '<p class="rc-vuoto">Nessun messaggio WhatsApp o mail ricevuto oggi.</p>'}
    </div>`;
  },

  riga(r){
    const colore = RC_Q_COLORE[r.urgenza] || RC_Q_COLORE.Q3;
    const chi = U.esc(r.clienteNome || r.contatto || 'Contatto sconosciuto');
    const canale = r.canale === 'email' ? '✉️' : '📱';
    return `<div class="rc-riga${r.inProgramma ? ' rc-fatta' : ''}">
      <span class="rc-q" style="background:${colore}" title="${U.esc(r.urgenza)}"></span>
      <div class="rc-testo">
        <div class="rc-chi">${canale} ${chi} ${r.numeroMessaggi > 1 ? '· ' + r.numeroMessaggi + ' messaggi' : ''}</div>
        <div class="rc-msg">${U.esc(r.ultimoTesto || '')}</div>
      </div>
      <span class="rc-tipo">${RC_TIPO_ETICHETTA[r.tipo] || 'Altro'}</span>
      ${r.inProgramma
        ? '<small class="tenue">in programma</small>'
        : `<button class="bt piccolo" onclick="RecapComunicazioni.pianifica('${r.chiave}','${U.esc(chi).replace(/'/g,"\\'")}')">📌 Pianifica</button>`}
      ${r.clienteId ? `<button class="bt piccolo" onclick="vaiA('clienti'); setTimeout(()=>Clienti.apri('${r.clienteId}'),50)">Apri scheda</button>` : ''}
    </div>`;
  },

  async pianifica(chiave, chi){
    const quando = prompt('Per quando metti in programma la risposta a ' + chi + '? (AAAA-MM-GG, vuoto = oggi)', U.oggi());
    if(quando === null) return;
    const r = await API.post('/recap-comunicazioni/pianifica', {
      chiave, quando: quando || U.oggi(), titolo: 'Rispondere a ' + chi,
    });
    if(r && r.errore) return avviso(r.errore, 'err');
    avviso('Messo in programma: comparirà in Sessione di lavoro', 'ok');
    await this.carica();
    const box = document.getElementById('rc-box');
    if(box) box.outerHTML = this.box();
    if(typeof Azioni !== 'undefined' && Azioni.aggiornaBadge) Azioni.aggiornaBadge();
  },
};
