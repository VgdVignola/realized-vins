/* v1.133.0 — Recap dopo l'incontro con call to action (CTA).
   Ogni incontro, sopralluogo o appuntamento passato deve chiudersi con un prossimo passo:
   v2.49.1 (Comuni): 1 raccolta bollette · 2 confronto offerte · 3 nuovo incontro · 4 contatti di altri Comuni · 5 restare in contatto (minimo).
   L'AI propone dal riassunto della nota vocale, Vincenzo conferma: si creano l'impegno in agenda,
   l'azione sulla scheda del cliente e il messaggio di recap (con fatture aperte), da inviare appena possibile.
   Il riquadro compare in Dashboard, Agenda, Comunicazioni e nella scheda del cliente. */

const CTA = {
  d:null, prop:null,

  async carica(){
    try { this.d = await API.get('/cta'); } catch(e){ this.d = null; }
    return this.d;
  },

  /* segnaposto che si riempie da solo: usabile anche nei render sincroni */
  banner(){
    setTimeout(() => this.riempi(), 0);
    return '<div class="cta-slot"></div>';
  },
  async riempi(){
    const slot = [...document.querySelectorAll('.cta-slot')];
    if(!slot.length) return;
    await this.carica();
    slot.forEach(s => s.innerHTML = this.box());
  },

  box(){
    const d = this.d;
    if(!d || !d.incontri.length) return '';
    const manca = d.incontri.filter(x => x.stato === 'manca'), fatti = d.incontri.filter(x => x.stato === 'segnato');
    return `<div class="box ${manca.length ? 'giallo' : 'verde'} cta-box">
      <div class="tit">🎯 Dopo l’incontro · ${manca.length ? manca.length + ' senza prossimo passo' : 'tutti con il prossimo passo'}</div>
      ${manca.map(x => `<div class="cta-riga">
          <span><b>${U.esc(x.cliente)}</b> · ${U.data(x.data)} ${U.esc(x.ora)} · ${U.esc(x.titolo)}
          ${x.note.length ? `<small class="cl-origine">🎙 ${x.note.length} nota vocale</small>` : '<small class="cl-origine">nessuna nota vocale</small>'}</span>
          <button class="b piccolo giallo" onclick="CTA.apri('${U.esc(x.chiave)}')">Prossimo passo →</button></div>`).join('')}
      ${fatti.length ? `<details><summary>${fatti.length} già segnati</summary>${fatti.map(x => `<div class="cta-riga fatta">
          <span>✔ <b>${U.esc(x.cliente)}</b> · ${U.data(x.data)} · ${x.cta ? U.esc(d.gradini[x.cta.gradino] + ': ' + x.cta.azione) : U.esc(x.come)}</span></div>`).join('')}</details>` : ''}
    </div>`;
  },

  /* riga per la scheda del cliente */
  perCliente(id){
    setTimeout(async () => {
      if(!this.d) await this.carica();
      const el = document.getElementById('cta-cl-' + id);
      if(!el || !this.d) return;
      const x = this.d.incontri.filter(i => i.clienteId === id);
      el.innerHTML = x.map(i => i.stato === 'manca'
        ? `<div class="box giallo"><b>🎯 Incontro del ${U.data(i.data)} senza prossimo passo</b>
            <button class="b piccolo giallo" onclick="chiudiModale();CTA.apri('${U.esc(i.chiave)}')">Prossimo passo →</button></div>`
        : `<p class="cl-origine">🎯 Incontro del ${U.data(i.data)}: ${i.cta ? U.esc(this.d.gradini[i.cta.gradino] + ' — ' + i.cta.azione) : U.esc(i.come)}</p>`).join('');
    }, 0);
    return `<div id="cta-cl-${U.esc(id)}"></div>`;
  },

  async apri(chiave){
    modale('<h3>🎯 Prossimo passo</h3><p class="cl-origine">Leggo la nota vocale e preparo la proposta…</p>');
    const p = await API.post('/cta/proponi', {chiave});
    if(p.errore){ chiudiModale(); return avviso(p.errore, 'err'); }
    this.prop = Object.assign({chiave}, p);
    const x = (this.d.incontri || []).find(i => i.chiave === chiave) || {};
    const gr = this.d.gradini;
    modale(`<h3>🎯 Prossimo passo · ${U.esc(p.cliente)}</h3>
      <p class="cl-origine">${U.esc(x.titolo || '')} · ${U.data(x.data)} ${U.esc(x.ora || '')}
        ${p.note.length ? ' · 🎙 ' + p.note.map(n => U.esc(n.titolo)).join(', ') : ' · nessuna nota vocale: propongo il minimo'}
        ${p.ai ? ' · proposta di ' + U.esc(p.ai) : ''}</p>
      <div class="box blu"><b>Perché:</b> ${U.esc(p.motivo || '')}</div>
      <div class="griglia">
        <div class="campo"><label>Passo</label><select id="cta-g">${Object.entries(gr).map(([k, n]) =>
          `<option value="${k}" ${Number(k) === Number(p.gradino) ? 'selected' : ''}>${k} · ${U.esc(n)}</option>`).join('')}</select></div>
        <div class="campo"><label>Cosa fare</label><input id="cta-a" value="${U.esc(p.azione || '')}"></div>
        <div class="campo"><label>Quando (giorno e ora, se è un impegno)</label>
          <div style="display:flex;gap:6px"><input type="date" id="cta-d" value="${U.esc(p.data || '')}"><input type="time" id="cta-o" value="${U.esc(p.ora || '')}">
          <button class="b piccolo" onclick="CTA.dateLibere()" title="Due date libere dal calendario">📅 Date libere</button></div>
          <div id="cta-libere" class="cl-origine"></div></div>
        ${p.fatture.length ? `<div class="box giallo"><b>Fatture aperte:</b> ${p.fatture.map(f => `n. ${U.esc(f.numero)} · ${U.euro(f.residuo)} · scad. ${U.data(f.scadenza)}`).join(' · ')}
          <br><small>Il messaggio le ricorda con garbo.</small></div>` : ''}
        <div class="campo"><label>Messaggio di recap (WhatsApp, appena possibile)</label>
          <textarea id="cta-m" style="min-height:150px">${U.esc(p.messaggio || '')}</textarea>
          <small class="cl-origine">${p.destinatario ? '📱 ' + U.esc(p.destinatario) : '⚠️ nessun cellulare: lo apri in WhatsApp e scegli tu il contatto'}</small></div>
      </div>
      <div class="azioni">
        <button class="b primario" onclick="CTA.conferma()">✔ Conferma: crea impegno, nota e messaggio</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
  },

  /* due date libere nelle fasce di lavoro dei prossimi giorni (tecnica delle «due date precise») */
  async dateLibere(){
    if(!Agenda.dati) await Agenda.carica();
    const out = [];
    for(let i = 1; i < 15 && out.length < 2; i++){
      const d = Agenda.piu(new Date(), i);
      if(d.getDay() === 0 || d.getDay() === 6) continue;
      const ev = Agenda.del(d).filter(o => o.v.ora).map(o => {
        const s = Agenda.minuti(o.v.ora); return {s, e: s + Math.max(15, o.v.durata || 30), k: Agenda.tipoCal(o.v)};
      });
      // spazi liberi di almeno un'ora, contando gli impegni veri (le fasce riservate restano prenotabili);
      // prima quelli dentro una fascia riservata a incontri/sopralluoghi
      const slot = ev.filter(x => x.k === 'slot');
      const lib = Agenda.liberi(Agenda.CAL.ORARI, ev.filter(x => x.k !== 'slot')).filter(([a, b]) => b - a >= 60);
      const dentro = lib.map(([a, b]) => { const f = slot.find(x => x.e > a && x.s < b); return f ? Math.max(a, f.s) : null; })
                        .filter(x => x !== null && x + 60 <= Math.max(...lib.map(l => l[1])));
      const ora = dentro.length ? Agenda.hhmm(dentro[0]) : lib.length ? Agenda.hhmm(lib[0][0]) : '';
      if(ora) out.push([Agenda.ymd(d), ora]);
    }
    document.getElementById('cta-libere').innerHTML = out.length ? 'Proponi: ' + out.map(([g, o]) =>
      `<a href="#" onclick="document.getElementById('cta-d').value='${g}';document.getElementById('cta-o').value='${o}';return false">${U.data(g)} alle ${o}</a>`).join(' oppure ')
      : 'Nessuno spazio libero nei prossimi 14 giorni';
  },

  async conferma(){
    const p = this.prop, v = id => document.getElementById(id).value.trim();
    const g = Number(v('cta-g')), azione = v('cta-a'), data = v('cta-d'), ora = v('cta-o'), msg = v('cta-m');
    const titoli = {1:'raccolta bollette', 2:'confronto offerte', 3:'incontro', 4:'richiamare per contatti di altri Comuni', 5:'risentire'};   // v2.49.1
    let impegnoId = '';
    // 1) impegno in agenda (bollette, confronto, incontro: con data; gli altri come promemoria se c'è una data)
    if(data){
      if(!Agenda.dati) await Agenda.carica();
      impegnoId = 'cta-' + U.id();
      Agenda.dati.voci.push({id:impegnoId, t:titoli[g] + ' — ' + p.cliente, area:'Commerciale', q:2, tipo:'una', data,
        ora: ora || '', durata: g <= 3 ? 60 : 15, avviso:30, clienteId:p.clienteId || undefined,
        nota:'Prossimo passo dopo l’incontro: ' + azione, origine:{cta:p.chiave, clienteId:p.clienteId || ''}});
      await Agenda.salva();
    }
    // 2) azione sulla scheda del cliente; con il passo minimo, iscrizione alle offerte del mese
    const c = p.clienteId && STATO.clienti.find(x => x.id === p.clienteId);
    if(c){
      c.seguiti = c.seguiti || [];
      c.seguiti.push({id:U.id(), creato:new Date().toISOString(), data:new Date().toISOString().slice(0, 10), ora:'', durata:0,
        tipo:'nota', esito:'', argomenti:[], sottoprodotti:[], modificato:new Date().toISOString(),
        testo:'🎯 Prossimo passo dopo l’incontro del ' + U.data(p.chiave.split('|')[1]) + ': ' + this.d.gradini[g] + ' — ' + azione + (p.motivo ? '\n' + p.motivo : ''),
        azioni:[{id:U.id(), testo:azione || this.d.gradini[g], data:data || '', fatto:false}]});
      if(g === 5) c.fidelizzazione = Object.assign({canale: c.telefono ? 'whatsapp' : 'email'}, c.fidelizzazione || {}, {attiva:true});
      await API.post('/clienti', {clienti:STATO.clienti});
    }
    // 3) registro della CTA e messaggio di recap programmato «adesso»
    const x = (this.d.incontri || []).find(i => i.chiave === p.chiave) || {};
    const r = await API.post('/cta/conferma', {chiave:p.chiave, gradino:g, azione, data, ora, messaggio:msg, impegnoId,
      destinatario:p.destinatario, clienteId:p.clienteId, cliente:p.cliente, titolo:x.titolo});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale();
    avviso('Prossimo passo segnato' + (msg ? ': il recap è tra i messaggi da inviare in Comunicazioni' : ''), 'ok');
    await this.riempi();
    if(typeof PromemoriaWA !== 'undefined') PromemoriaWA.aggiornaBadge();
  },
};
