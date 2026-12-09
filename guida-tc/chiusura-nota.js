/* v1.199.0 — «✅ Chiudi la nota»: dalla nota alle call to action.
   Appena una nota è analizzata si apre il pannello: appuntamenti in agenda, promemoria e follow-up per me,
   WhatsApp di recap e mail di riepilogo (con invito calendario) al cliente, segno «chiusura attuata».
   Ai clienti non parte nulla senza l'ok: «Salva come bozze» oppure «Chiudi e invia tutto». */

const ChiusuraNota = {
  p:null, id:'',

  daChiudere(n){ return !!(n && n.analizzataIl && (n.testo || '').trim() && !n.chiusura); },

  /* riga da mettere nella scheda della nota */
  riquadro(n){
    if(!n || !(n.testo || '').trim()) return '';
    if(n.chiusura) return `<div class="box verde"><b>✅ Chiusura attuata</b> · ${U.esc((n.chiusura.il || '').replace('T', ' ').slice(0, 16))}
        ${n.chiusura.manuale ? ' · segnata a mano' : ''}${n.chiusura.riassunto ? '<br><small>' + U.esc(n.chiusura.riassunto) + '</small>' : ''}
        <br><button class="b piccolo" onclick="ChiusuraNota.apri('${U.esc(n.id)}')">Rivedi le call to action</button>
        <button class="b piccolo fantasma" onclick="ChiusuraNota.riapri('${U.esc(n.id)}')">↺ Riapri</button></div>`;
    return `<div class="box giallo"><b>🎯 Nota da chiudere</b> — prepara appuntamenti, promemoria, WhatsApp e mail di recap.
        <div class="azioni"><button class="b primario" onclick="ChiusuraNota.apri('${U.esc(n.id)}')">✅ Chiudi la nota</button>
        <button class="b piccolo fantasma" onclick="ChiusuraNota.segnaFatta('${U.esc(n.id)}')">Segna «chiusura attuata» senza azioni</button></div></div>`;
  },

  async apri(id){
    this.id = id;
    modale('<h3>✅ Chiudi la nota</h3><p class="cl-origine"><span class="nv-giro"></span> Leggo la nota e preparo le call to action…</p>');
    const p = await API.post('/nota/chiusura/proponi', {id}).catch(() => ({errore:'Server non raggiungibile'}));
    if(p.errore){ chiudiModale(); return avviso(p.errore, 'err'); }
    this.p = p;
    this.disegna();
  },

  riga(lista, i, campi){
    return `<div class="cn-riga" data-l="${lista}" data-i="${i}">
      <label class="interruttore"><input type="checkbox" class="cn-on" checked></label>
      ${campi}
      <button class="b piccolo fantasma" title="Togli" onclick="this.closest('.cn-riga').remove()">✕</button></div>`;
  },

  disegna(){
    const p = this.p, n = (NoteVocali.note || []).find(x => x.id === this.id) || {};
    const app = p.appuntamenti.map((a, i) => this.riga('app', i, `
        <input class="cn-t" value="${U.esc(a.titolo || '')}" placeholder="Titolo" style="flex:2">
        <select class="cn-k">${['call', 'incontro', 'sopralluogo'].map(k => `<option ${a.tipo === k ? 'selected' : ''}>${k}</option>`).join('')}</select>
        <input type="date" class="cn-d" value="${U.esc(a.data || '')}"><input type="time" class="cn-o" value="${U.esc(a.ora || '')}">
        <input class="cn-du" type="number" min="15" step="15" value="${Number(a.durata) || 60}" style="width:70px" title="minuti">
        <input class="cn-lu" value="${U.esc(a.luogo || '')}" placeholder="Luogo" style="flex:2">`)).join('');
    const prom = [...p.promemoria.map(x => Object.assign({fu:false}, x)), ...p.followup.map(x => Object.assign({fu:true}, x))]
      .map((x, i) => this.riga('prom', i, `<span title="${x.fu ? 'follow-up automatico' : 'dalla nota'}">${x.fu ? '🔁' : '⏰'}</span>
        <input class="cn-t" value="${U.esc(x.testo || '')}" style="flex:3">
        <input type="date" class="cn-d" value="${U.esc(x.data || '')}"><input type="time" class="cn-o" value="${U.esc(x.ora || '')}">`)).join('');
    modale(`<div class="cn-pannello"><h3>✅ Chiudi la nota · ${U.esc(n.titolo || '')}</h3>
      <p class="cl-origine">${p.cliente ? '👤 ' + U.esc(p.cliente) : '⚠️ nessun cliente collegato: collegalo nella nota per WhatsApp e mail'}
        ${p.ai ? ' · proposta di ' + U.esc(p.ai) : ' · senza LLM: compila tu'}${p.chiusura ? ' · già chiusa il ' + U.esc((p.chiusura.il || '').slice(0, 10)) : ''}</p>
      <div class="griglia g2">
        <div class="campo"><label>Esito</label><select id="cn-esito">${Object.entries(p.esiti).map(([k, t]) => `<option value="${k}" ${p.esito === k ? 'selected' : ''}>${t}</option>`).join('')}</select></div>
        <div class="campo"><label>Riassunto per la scheda cliente</label><input id="cn-ria" value="${U.esc(p.riassunto || '')}"></div>
      </div>
      ${p.decisioni.length ? `<div class="box blu"><b>Deciso:</b><ul>${p.decisioni.map(x => '<li>' + U.esc(x) + '</li>').join('')}</ul></div>` : ''}
      <h4>📅 Appuntamenti e call in agenda</h4>
      <div id="cn-app">${app || '<p class="cl-origine">Nessun appuntamento nella nota.</p>'}</div>
      <button class="b piccolo" onclick="ChiusuraNota.aggiungi('app')">➕ Appuntamento</button>
      <h4>⏰ Promemoria e 🔁 follow-up per me</h4>
      <div id="cn-prom">${prom}</div>
      <button class="b piccolo" onclick="ChiusuraNota.aggiungi('prom')">➕ Promemoria</button>
      ${p.nominativi.length ? `<div class="box giallo"><b>Nominativi emersi:</b> ${p.nominativi.map(x => U.esc([x.nome, x.ruolo, x.telefono].filter(Boolean).join(' · '))).join('; ')}
        <br><small>Aggiungili in «Possibili clienti».</small></div>` : ''}
      <h4><label class="interruttore"><input type="checkbox" id="cn-wa-on" ${p.wa ? 'checked' : ''}> 💬 WhatsApp di recap al cliente</label></h4>
      <textarea id="cn-wa" rows="6">${U.esc(p.wa || '')}</textarea>
      <small class="cl-origine">${p.cellulare ? '📱 ' + U.esc(p.cellulare) : '⚠️ nessun cellulare in scheda: resta da inviare in Comunicazioni'}</small>
      <h4><label class="interruttore"><input type="checkbox" id="cn-mail-on" ${p.email && (p.mail.corpo || '').trim() ? 'checked' : ''}> ✉️ Mail di riepilogo</label></h4>
      <div class="griglia g2"><div class="campo"><label>A</label><input id="cn-mail-a" value="${U.esc(p.email || '')}" placeholder="email del cliente"></div>
        <div class="campo"><label>Oggetto</label><input id="cn-mail-o" value="${U.esc(p.mail.oggetto || '')}"></div></div>
      <textarea id="cn-mail-c" rows="8">${U.esc(p.mail.corpo || '')}</textarea>
      <label class="interruttore"><input type="checkbox" id="cn-inv" checked> 📎 Invito calendario per gli appuntamenti (.ics + link Google Calendar)</label>
      ${p.documenti.length ? `<p class="cl-origine">📄 Documenti promessi: ${p.documenti.map(U.esc).join(', ')} — allegali tu dalla cartella della pratica.</p>` : ''}
      <div class="azioni" style="position:sticky;bottom:0;background:var(--sfondo,#fff);padding-top:8px">
        <button class="b" onclick="ChiusuraNota.conferma(false)">💾 Chiudi e salva come bozze</button>
        <button class="b primario" onclick="ChiusuraNota.conferma(true)">🚀 Chiudi e invia tutto</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div></div>`);
  },

  aggiungi(lista){
    const box = document.getElementById(lista === 'app' ? 'cn-app' : 'cn-prom');
    if(lista === 'app' && !box.querySelector('.cn-riga')) box.innerHTML = '';
    const tmp = document.createElement('div');
    tmp.innerHTML = lista === 'app'
      ? this.riga('app', Date.now(), `<input class="cn-t" placeholder="Titolo" style="flex:2"><select class="cn-k"><option>call</option><option>incontro</option><option>sopralluogo</option></select>
          <input type="date" class="cn-d"><input type="time" class="cn-o"><input class="cn-du" type="number" value="60" style="width:70px"><input class="cn-lu" placeholder="Luogo" style="flex:2">`)
      : this.riga('prom', Date.now(), `<span>⏰</span><input class="cn-t" style="flex:3"><input type="date" class="cn-d"><input type="time" class="cn-o">`);
    box.appendChild(tmp.firstElementChild);
  },

  leggiRighe(id){
    return [...document.querySelectorAll('#' + id + ' .cn-riga')].filter(r => r.querySelector('.cn-on').checked).map(r => {
      const v = c => (r.querySelector(c) || {}).value || '';
      return {titolo:v('.cn-t').trim(), tipo:v('.cn-k'), data:v('.cn-d'), ora:v('.cn-o'), durata:Number(v('.cn-du')) || 15, luogo:v('.cn-lu').trim()};
    }).filter(x => x.titolo);
  },

  async conferma(invia){
    const p = this.p, n = (NoteVocali.note || []).find(x => x.id === this.id) || {};
    const app = this.leggiRighe('cn-app'), prom = this.leggiRighe('cn-prom');
    const wa = {on:document.getElementById('cn-wa-on').checked, testo:document.getElementById('cn-wa').value.trim(), destinatario:p.cellulare};
    const mail = {on:document.getElementById('cn-mail-on').checked, a:document.getElementById('cn-mail-a').value.trim(),
      oggetto:document.getElementById('cn-mail-o').value.trim(), corpo:document.getElementById('cn-mail-c').value.trim(),
      invito:document.getElementById('cn-inv').checked};
    if(invia){
      const cosa = [wa.on && wa.testo ? 'WhatsApp a ' + (p.cellulare || '?') : '', mail.on && mail.a ? 'mail a ' + mail.a : ''].filter(Boolean);
      if(cosa.length && !confirm('Invio adesso: ' + cosa.join(' e ') + '. Confermi?')) return;
    }
    // 1) agenda: appuntamenti, promemoria e follow-up (dal browser, come le altre voci, per non sovrascrivere l'agenda aperta)
    if(!Agenda.dati) await Agenda.carica();
    const ids = [], oggi = U.oggi();
    app.filter(a => a.data).forEach(a => { const id = 'cn-' + U.id(); ids.push(id);
      Agenda.dati.voci.push({id, t:a.titolo + (p.cliente && !a.titolo.includes(p.cliente) ? ' — ' + p.cliente : ''), area:'Commerciale', q:2, tipo:'una',
        data:a.data, ora:a.ora, durata:a.durata || 60, avviso:30, clienteId:p.clienteId || undefined, luogo:a.luogo || undefined,
        nota:'Dalla nota «' + (n.titolo || '') + '»' + (a.luogo ? ' · ' + a.luogo : ''), origine:{notaVocaleId:this.id, chiusura:true}}); });
    prom.forEach(x => { const id = 'cn-' + U.id(); ids.push(id);
      Agenda.dati.voci.push({id, t:x.titolo + (p.cliente ? ' — ' + p.cliente : ''), area:'Commerciale', q:2, tipo:'una', data:x.data || oggi,
        ora:x.ora || '', durata:15, avviso:15, clienteId:p.clienteId || undefined, nota:'Promemoria dalla nota «' + (n.titolo || '') + '»',
        origine:{notaVocaleId:this.id, chiusura:true}}); });
    if(ids.length) await Agenda.salva();
    // 2) diario della scheda cliente
    const c = p.clienteId && STATO.clienti.find(x => x.id === p.clienteId), ria = document.getElementById('cn-ria').value.trim();
    if(c){
      c.seguiti = c.seguiti || [];
      c.seguiti.push({id:U.id(), creato:new Date().toISOString(), data:oggi, ora:'', durata:0, tipo:'nota', esito:'', argomenti:[], sottoprodotti:[],
        modificato:new Date().toISOString(), testo:'✅ ' + (p.esiti[document.getElementById('cn-esito').value] || '') + (ria ? ': ' + ria : ''),
        azioni:prom.map(x => ({id:U.id(), testo:x.titolo, data:x.data || '', fatto:false}))});
      await API.post('/clienti', {clienti:STATO.clienti});
    }
    // 3) WhatsApp, mail e segno di chiusura sul server
    const r = await API.post('/nota/chiusura/conferma', {id:this.id, invia, esito:document.getElementById('cn-esito').value, riassunto:ria,
      appuntamenti:app, agendaIds:ids, cliente:p.cliente, wa, mail});
    if(r.errore) return avviso(r.errore, 'err');
    if(r.nota){ Object.assign(n, r.nota); }
    chiudiModale();
    const e = r.esiti || {};
    avviso('✅ Nota chiusa · ' + ids.length + ' in agenda' + (e.wa ? ' · WhatsApp: ' + e.wa : '') + (e.mail ? ' · mail: ' + e.mail : ''), 'ok');
    if(typeof NoteVocali !== 'undefined' && NoteVocali.disegnaElenco) NoteVocali.disegnaElenco();
    if(typeof PromemoriaWA !== 'undefined') PromemoriaWA.aggiornaBadge();
  },

  async segnaFatta(id){
    const nota = prompt('Chiusura attuata a mano. Nota (facoltativa):', '');
    if(nota === null) return;
    const r = await API.post('/nota/chiusura/segna', {id, nota});
    if(r.errore) return avviso(r.errore, 'err');
    const n = NoteVocali.note.find(x => x.id === id); if(n) Object.assign(n, r.nota);
    avviso('✅ Segnata come chiusa', 'ok'); NoteVocali.apri(id);
  },
  async riapri(id){
    if(!confirm('Riaprire la chiusura di questa nota?')) return;
    const r = await API.post('/nota/chiusura/segna', {id, riapri:true});
    const n = NoteVocali.note.find(x => x.id === id); if(n && r.nota) Object.assign(n, r.nota);
    NoteVocali.apri(id);
  },

  /* appena una nota è pronta (analizzata) e non ancora chiusa, il pannello si apre da solo — una volta per nota */
  controlla(){
    const visti = (() => { try { return JSON.parse(sessionStorage.getItem('cn-visti') || '[]'); } catch(e){ return []; } })();
    const limite = Date.now() - 2 * 3600e3;
    const n = (NoteVocali.note || []).filter(x => this.daChiudere(x) && !visti.includes(x.id) && Date.parse(x.analizzataIl) > limite)
      .sort((a, b) => (b.analizzataIl || '').localeCompare(a.analizzataIl || ''))[0];
    if(!n || document.getElementById('velo')?.classList.contains('aperto')) return;
    visti.push(n.id); try { sessionStorage.setItem('cn-visti', JSON.stringify(visti)); } catch(e){}
    this.apri(n.id);
  },
};
setInterval(() => { try { if(typeof NoteVocali !== 'undefined') ChiusuraNota.controlla(); } catch(e){} }, 20000);
