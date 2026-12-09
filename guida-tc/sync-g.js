/* Sync G — v1.110.0. Un solo tasto in alto aggiorna tutto: WhatsApp, mail, Google Calendar e
   Google Tasks. Lo sfondo dice lo stato (verde allineato, giallo modifiche in attesa, blu in corso,
   rosso errore) con data e ora dell'ultimo giro; passandoci sopra: cosa è stato aggiornato.
   Clic = aggiorna; tasto destro o clic lungo = pannello con storico e interruttori.
   Il server fa da solo un giro ogni 15 minuti (dati/sync-stato.json). */
const SyncG = {
  st:null, _t:null,
  NOMI:{whatsapp:'WhatsApp', email:'Mail', calendar:'Google Calendar', tasks:'Google Tasks'},

  async carica(){ try { this.st = await API.get('/sync-g'); } catch(e){ this.st = null; } this.disegna(); this.programma(); },
  programma(){ clearTimeout(this._t); this._t = setTimeout(() => this.carica(), this.st && this.st.inCorso ? 3000 : 60000); },

  quando(iso){
    if(!iso) return 'mai';
    const d = new Date(iso), oggi = new Date();
    const ora = d.toLocaleTimeString('it-IT', {hour:'2-digit', minute:'2-digit'});
    return d.toDateString() === oggi.toDateString() ? 'oggi ' + ora : d.toLocaleDateString('it-IT', {day:'2-digit', month:'2-digit'}) + ' ' + ora;
  },

  riga(k, e){
    if(!e) return '';
    if(e.spento) return this.NOMI[k] + ': spento';
    if(!e.ok) return this.NOMI[k] + ': ✗ ' + (e.errore || 'errore');
    const bit = [];
    if(e.ricevuti || e.inviati){                       // v3.5.0: WhatsApp in entrata e in uscita
      if(e.ricevuti) bit.push(e.ricevuti + ' ricevuti');
      if(e.inviati) bit.push(e.inviati + ' inviati');
    } else if(e.nuovi) bit.push(e.nuovi + ' nuovi');
    if(e.creati) bit.push(e.creati + ' creati');
    if(e.aggiornati) bit.push(e.aggiornati + ' aggiornati');
    if(e.eliminati) bit.push(e.eliminati + ' eliminati');
    return this.NOMI[k] + ': ✓ ' + (bit.join(', ') || 'nessuna modifica');
  },

  disegna(){
    const b = document.getElementById('sync-g'); if(!b) return;
    const s = this.st, u = s && s.ultimo;
    let classe = 'ok', sotto = u ? this.quando(u.fine) : 'mai';
    if(!s) { classe = 'err'; sotto = 'server?'; }
    else if(s.inCorso) { classe = 'corso'; sotto = s.passo ? 'aggiorno ' + (this.NOMI[s.passo] || s.passo) : 'in corso…'; }
    else if(u && !u.ok) classe = 'err';
    else if(s.inAttesa) { classe = 'attesa'; sotto += ' · ' + s.inAttesa + ' in attesa'; }
    else if(!u || Date.now() - new Date(u.fine) > (s.ogniMin * 2 + 5) * 60000) classe = 'attesa';
    b.className = 'bt sync-g s-' + classe;
    b.innerHTML = `<span class="sg-t">↻ Sync G</span><small>${U.esc(sotto)}</small>`;
    b.title = !s ? 'Server non raggiungibile' :
      'Aggiorna tutto: WhatsApp, mail, Google Calendar e Google Tasks\n' +
      (u ? '\nUltimo giro (' + (u.origine === 'automatico' ? 'automatico' : 'da te') + ') ' + this.quando(u.fine) + ':\n' +
           Object.entries(u.esiti || {}).map(([k, e]) => '• ' + this.riga(k, e)).join('\n') : '\nMai sincronizzato') +
      (s.inAttesa ? '\n\n' + s.inAttesa + ' modifiche d’agenda non ancora su Google' : '\n\nAgenda allineata con Google') +
      '\nGiro automatico ogni ' + s.ogniMin + ' minuti · tasto destro: storico e interruttori';
  },

  async avvia(){
    const r = await API.post('/sync-g', {}).catch(() => null);
    if(!r || r.errore) return avviso(r ? r.errore : 'Server non raggiungibile', 'err');
    this.st = r; this.disegna(); this.programma();
  },

  // per chi deve aspettare la fine (Agenda dopo un salvataggio)
  async avviaEAttendi(){
    await this.avvia();
    for(let i = 0; i < 120 && this.st && this.st.inCorso; i++){
      await new Promise(r => setTimeout(r, 2500));
      try { this.st = await API.get('/sync-g'); } catch(e){ break; }
      this.disegna();
    }
    this.programma();
    return this.st;
  },

  pannello(){
    const s = this.st || {};
    modale(`<h2>↻ Sync G</h2>
      <p class="cl-origine">Un giro aggiorna WhatsApp, mail, Google Calendar e Google Tasks. Automatico ogni ${s.ogniMin || 15} minuti.
        ${s.inAttesa ? '<b>' + s.inAttesa + ' modifiche d’agenda in attesa.</b>' : 'Agenda allineata.'}</p>
      <div class="sg-interr">
        <label><input type="checkbox" ${s.calendarioAuto ? 'checked' : ''} onchange="SyncG.interruttore('calendarioAuto', this.checked)"> Google Calendar</label>
        <label><input type="checkbox" ${s.tasksAuto ? 'checked' : ''} onchange="SyncG.interruttore('tasksAuto', this.checked)"> Google Tasks</label>
        <a class="b piccolo" href="https://calendar.google.com/calendar/u/?authuser=vgdvignola@gmail.com" target="_blank" rel="noopener">Apri Google Calendar ↗</a>
        <button class="b piccolo primario" onclick="SyncG.avvia();chiudiModale()">↻ Aggiorna ora</button>
      </div>
      <h4>Ultimi giri</h4>
      ${(s.storico || []).length ? (s.storico || []).map(g => `<div class="sg-giro ${g.ok ? '' : 'ko'}"><b>${this.quando(g.fine)}</b>
          <small>${g.origine === 'automatico' ? 'automatico' : 'da te'}</small>
          <div>${Object.entries(g.esiti || {}).map(([k, e]) => U.esc(this.riga(k, e))).join('<br>')}</div></div>`).join('')
        : '<p class="tenue">Nessun giro registrato.</p>'}`);
  },

  async interruttore(chiave, valore){
    const r = await API.post('/sync-g', {azione:'interruttore', chiave, valore}).catch(() => null);
    if(!r || r.errore) return avviso('Non salvato', 'err');
    this.st = r; this.disegna();
    if(STATO.config){ STATO.config.integrazioni = Object.assign({}, STATO.config.integrazioni, {[chiave]:valore}); }
  },

  monta(){
    const b = document.getElementById('sync-g'); if(!b) return;
    b.onclick = () => { if(this._lungo){ this._lungo = false; return; } this.avvia(); };
    b.oncontextmenu = e => { e.preventDefault(); this.pannello(); };
    let t;
    b.addEventListener('pointerdown', () => { t = setTimeout(() => { this._lungo = true; this.pannello(); }, 600); });
    ['pointerup', 'pointerleave'].forEach(ev => b.addEventListener(ev, () => clearTimeout(t)));
    this.carica();
  }
};
if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => SyncG.monta()); else SyncG.monta();
