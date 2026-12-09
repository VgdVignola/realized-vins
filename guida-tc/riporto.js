/* ↪ Riporto delle attività perse — v3.16.0 (16/10/2026, decisioni di Vincenzo).
   Una volta al giorno, all'apertura di VinS: ogni attività di un giorno passato non fatta e non chiusa
   (richiami e azioni delle note dei clienti, impegni singoli dell'agenda: telefonate, mail, materiali)
   ricompare OGGI con «↪ riportata da … (N ª volta)». Il lunedì le telefonate vanno al martedì (mansionario).
   Incontri e sopralluoghi non si spostano da soli: restano al loro giorno segnati «da ri-fissare».
   Dopo 3 riporti VinS chiede di decidere: fai oggi · sposta a una data · chiudi con motivo.
   Le routine (voci ricorrenti) e le fasce non si toccano. */

const Riporto = {
  RE_INC:/incontr|sopralluog|riunion|assemblea|corso\b|appuntament|pranzo|cena|aperitiv|formazion/i,
  RE_TEL:/richiam|telefon|chiam|recall|ricontatt|risentir/i,
  RE_NO:/^(blocco|slot)\b/i,
  RE_COMPITO:/richiam|telefon|chiam|recall|ricontatt|mail|invia|manda|material|preventiv|verific|aggiorn|carica|recap|sollecit|preparar|controll/i,
  LIMITE:3,

  oggi(){ return U.oggi(); },
  giornoPer(testo){
    const d = new Date(this.oggi() + 'T12:00:00');
    while(d.getDay() === 0 || d.getDay() === 6) d.setDate(d.getDate() + 1);
    if(d.getDay() === 1 && this.RE_TEL.test(testo || '')) d.setDate(d.getDate() + 1);   // niente telefonate il lunedì
    return d.toISOString().slice(0, 10);
  },
  segna(x, testo){
    const dove = this.giornoPer(testo);
    if(dove === x.data) return false;
    x.riportoDa = x.riportoDa || x.data; x.riporti = (x.riporti || 0) + 1; x.data = dove;
    return true;
  },

  async avvia(){
    try {
      if(!STATO.online || typeof Agenda === 'undefined') return;
      await Agenda.carica();
      const ag = Agenda.dati, oggi = this.oggi();
      if(!ag || ag.riportoIl === oggi) return this.daDecidere();
      if(!(STATO.clienti || []).length) STATO.clienti = (await API.get('/clienti')).clienti || [];
      let nCl = 0, nAg = 0, nInc = 0; const toccati = new Set();
      // 1) azioni aperte nelle note dei clienti
      (STATO.clienti || []).forEach(c => (c.seguiti || []).forEach(n => (n.azioni || []).forEach(a => {
        if(a.fatto || !a.data || a.data >= oggi || !(a.testo || '').trim()) return;
        if(this.RE_INC.test(a.testo) && !/fissar|chieder|propor|richiam|telefon|mandar|inviar/i.test(a.testo)){ if(!a.daRifissare){ a.daRifissare = oggi; toccati.add(c); nInc++; } return; }
        if(this.segna(a, a.testo)){ n.modificato = new Date().toISOString(); toccati.add(c); nCl++; }
      })));
      // 2) impegni singoli dell'agenda non legati a un cliente (quelli dei clienti li riallinea sincronizzaAgenda)
      (ag.voci || []).forEach(v => {
        if(v.tipo !== 'una' || v.origine || v.natura === 'fascia' || !v.data || v.data >= oggi || v.disdetto) return;
        const k = v.id + '|' + v.data;
        if(ag.fatte[k] || ag.chiusure[k] || (ag.disattivate || {})[k] || this.RE_NO.test(v.t || '')) return;
        // solo i compiti (telefonate, mail, materiali, preventivi…): eventi, pranzi e appuntamenti con persone restano al loro giorno
        if(v.confermaDal || v.partecipanti || v.luogo || this.RE_INC.test(v.t || '') || !this.RE_COMPITO.test(v.t || '')) return;
        if(this.segna(v, v.t)) nAg++;
      });
      if(toccati.size){
        const r = await API.post('/clienti', {clienti:STATO.clienti});
        if(r && r.errore) return avviso('Riporto non salvato: ' + r.errore, 'err');
        for(const c of toccati) await Clienti.sincronizzaAgenda(c);
      }
      ag.riportoIl = oggi;
      await Agenda.salva();
      if(nCl + nAg + nInc) avviso('↪ Riportate a oggi ' + (nCl + nAg) + ' attività non fatte' + (nInc ? ' · ' + nInc + ' incontri/sopralluoghi da ri-fissare' : ''), 'ok');
      this.daDecidere();
    } catch(e){ console.warn('[riporto]', e); }
  },

  /* dopo 3 riporti: si decide */
  elenco(){
    const out = [];
    (STATO.clienti || []).forEach(c => (c.seguiti || []).forEach(n => (n.azioni || []).forEach(a => {
      if(!a.fatto && (a.riporti || 0) >= this.LIMITE) out.push({tipo:'az', c, n, a, t:a.testo + ' — ' + (c.nome || ''), da:a.riportoDa, r:a.riporti});
    })));
    ((Agenda.dati || {}).voci || []).forEach(v => {
      if(!v.origine && (v.riporti || 0) >= this.LIMITE && !Agenda.chiusa(v.id + '|' + v.data)) out.push({tipo:'ag', v, t:v.t, da:v.riportoDa, r:v.riporti});
    });
    return out;
  },
  daDecidere(){
    const el = this.elenco(); if(!el.length || this._mostrato === this.oggi()) return;
    this._mostrato = this.oggi(); this._el = el;
    modale(`<h3>↪ Da decidere: ${el.length} attività riportate ${this.LIMITE} volte o più</h3>
      <p class="cl-origine">Rimbalzano da giorni: scegli se farle oggi, spostarle a una data precisa o chiuderle con un motivo.</p>
      <table class="tab">${el.map((x, i) => `<tr><td><b>${U.esc(x.t)}</b><br><small>riportata ${x.r} volte · prevista il ${U.data(x.da)}</small></td>
        <td style="white-space:nowrap"><button class="b piccolo" onclick="Riporto.decidi(${i},'oggi')">Faccio oggi</button>
          <button class="b piccolo" onclick="Riporto.decidi(${i},'sposta')">📅 Sposta</button>
          <button class="b piccolo fantasma" onclick="Riporto.decidi(${i},'chiudi')">✕ Chiudi</button></td></tr>`).join('')}</table>
      <div class="azioni"><button class="b" onclick="chiudiModale()">Più tardi</button></div>`);
  },
  async decidi(i, cosa){
    const x = this._el[i]; if(!x) return;
    const o = x.tipo === 'az' ? x.a : x.v;
    if(cosa === 'oggi'){ o.riporti = this.LIMITE - 1; }   // resta oggi; se salta ancora torna a chiedere
    if(cosa === 'sposta'){
      const d = prompt('Nuova data (AAAA-MM-GG)', this.giornoPer(x.t)); if(!d || !/^\d{4}-\d{2}-\d{2}$/.test(d)) return;
      o.data = d; o.riporti = 0;
    }
    if(cosa === 'chiudi'){
      const m = prompt('Motivo della chiusura'); if(!m) return;
      if(x.tipo === 'az'){ o.fatto = true; o.fattoIl = this.oggi(); o.chiusaPer = m; }
      else Agenda.dati.chiusure[o.id + '|' + o.data] = {esito:'chiusa', nota:'Riporto: ' + m, il:this.oggi(), titolo:o.t, data:o.data};
    }
    if(x.tipo === 'az'){
      x.n.modificato = new Date().toISOString();
      const r = await API.post('/clienti', {clienti:STATO.clienti}); if(r && r.errore) return avviso(r.errore, 'err');
      await Clienti.sincronizzaAgenda(x.c);
    } else await Agenda.salva();
    this._el.splice(i, 1);
    avviso('Fatto', 'ok');
    if(this._el.length){ this._mostrato = ''; this.daDecidere(); } else chiudiModale();
  },
};
