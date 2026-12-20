/* Conflitti d'agenda e «Trova data» — v1.115.0.
   Regola di Vincenzo (27/09/2026): due impegni non si sovrappongono MAI. Nessuna eccezione:
   o si cambia orario, o si sposta / si cancella l'altro evento. Un solo controllo, usato da
   editor dell'Agenda, azioni delle note vocali e «Trova data».
   Tipi di attività:
     fisso        riunioni, verifiche, piano di battaglia, appuntamenti con i clienti → non si sovrappone nulla
     contenitore  «Blocco incontri», «Blocco sopralluoghi» → è il posto giusto per gli appuntamenti
     spostabile   preventivi, slot mail, controllo fatture, gestionale, recap vocale… → si sposta
   Impostazioni (in dati/agenda.json → impostazioniConflitti): margine di viaggio tra appuntamenti
   fuori sede (30′), proposte per risolvere un conflitto (5), proposte al telefono (3). */
const Conflitti = {
  TIPI:{fisso:'🔒 fisso', contenitore:'📦 contenitore', spostabile:'↔ spostabile'},
  DALLE:8 * 60 + 30, ALLE:19 * 60 + 30, PASSO:30, GIORNI_AVANTI:10,
  opzioni:[],   // orari proposti al telefono, tenuti liberi per 15 minuti

  imp(){
    const d = (Agenda.dati && Agenda.dati.impostazioniConflitti) || {};
    return {margine:d.margine ?? 30, proposte:d.proposte ?? 5, telefono:d.telefono ?? 3};
  },
  async salvaImp(k, v){
    Agenda.dati.impostazioniConflitti = Object.assign({}, Agenda.dati.impostazioniConflitti, {[k]:Math.max(0, Number(v) || 0)});
    await Agenda.salva();
  },

  tipo(v){
    if(v.blocco && this.TIPI[v.blocco]) return v.blocco;
    const t = (v.t || '').toLowerCase();
    if(/^blocco (incontri|sopralluoghi)/.test(t)) return 'contenitore';
    if(/preventiv|slot mail|controllo fatture|albert: inserimento|recupero preventivi|nota vocale di recap/.test(t) ||
       v.area === 'Amministrazione') return 'spostabile';
    return 'fisso';
  },
  fuori(v){ return !!(v.clienteId || v.luogo); },   // appuntamento fuori sede: serve il margine di viaggio
  min(h){ const [a, b] = (h || '0:0').split(':').map(Number); return a * 60 + b; },
  hhmm(m){ return String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0'); },
  norm(s){ return (s || '').toLowerCase().replace(/[^a-zà-ù0-9 ]/g, ' ').split(/\s+/).filter(p => p.length > 2 && !['con', 'per', 'del', 'della'].includes(p)); },

  // le date su cui controllare un candidato: il suo giorno, o le prossime 4 settimane per una ricorrenza
  date(c){
    if(c.tipo !== 'settimanale') return c.data ? [Agenda.daYmd(c.data)] : [];
    const out = [], oggi = new Date();
    for(let i = 0; i < 28; i++){ const d = Agenda.piu(oggi, i); if((c.giorni || []).includes(d.getDay())) out.push(d); }
    return out;
  },

  // chi si sovrappone al candidato c ({t, data|giorni, ora, durata, id, clienteId, luogo}) in quel giorno
  suGiorno(c, d, ignora){
    if(!c.ora) return [];
    const m = this.imp().margine;
    const i0 = this.min(c.ora), f0 = i0 + (c.durata || 30);
    const out = Agenda.del(d).filter(o => o.v.ora && o.v.id !== c.id && !(ignora || []).includes(o.chiave) && this.tipo(o.v) !== 'contenitore')
      .filter(o => {
        const extra = this.fuori(c) && this.fuori(o.v) ? m : 0;
        const i1 = this.min(o.v.ora), f1 = i1 + (o.v.durata || 30);
        return i1 < f0 + extra && f1 + extra > i0;
      }).map(o => ({o, tipo:this.tipo(o.v), data:Agenda.ymd(d)}));
    // orari tenuti per una telefonata in corso
    const ymd = Agenda.ymd(d);
    this.opzioni.filter(p => p.scade > Date.now() && p.data === ymd && p.id !== c.id && this.min(p.ora) < f0 && this.min(p.ora) + p.durata > i0)
      .forEach(p => out.push({o:{v:{t:'Orario proposto al telefono (' + p.chi + ')', ora:p.ora, durata:p.durata}, chiave:''}, tipo:'opzione', data:ymd}));
    return out;
  },
  trova(c, ignora){ return this.date(c).flatMap(d => this.suGiorno(c, d, ignora)); },

  // stesso cliente o titolo molto simile nello stesso giorno: probabilmente è lo stesso impegno
  doppioni(c){
    if(c.tipo === 'settimanale' || !c.data) return [];
    const p = new Set(this.norm(c.t));
    return Agenda.del(Agenda.daYmd(c.data)).filter(o => o.v.id !== c.id && o.v.tipo === 'una').filter(o => {
      if(c.clienteId && o.v.clienteId === c.clienteId) return true;
      const q = this.norm(o.v.t), comuni = q.filter(x => p.has(x)).length;
      return comuni && comuni / Math.max(1, Math.min(p.size, q.length)) >= 0.6;
    });
  },

  // spazi liberi dal migliore al peggiore: stesso giorno e ora vicina prima; dentro il blocco giusto è meglio
  proposte(c, n, ignora){
    const out = [], base = c.data ? Agenda.daYmd(c.data) : new Date(), durata = c.durata || 30;
    const vuole = c.ora ? this.min(c.ora) : 10 * 60, oggi = Agenda.ymd(new Date()), adesso = new Date();
    const contenitore = /sopralluog/i.test(c.t || '') ? /blocco sopralluoghi/i : /blocco incontri/i;
    for(let g = 0; g <= this.GIORNI_AVANTI; g++){
      const d = Agenda.piu(base, g), ymd = Agenda.ymd(d), dow = d.getDay();
      if(ymd < oggi || dow === 0) continue;
      const blocchi = Agenda.del(d).filter(o => o.v.ora && contenitore.test(o.v.t));
      for(let m = this.DALLE; m + durata <= this.ALLE; m += this.PASSO){
        if(ymd === oggi && m < adesso.getHours() * 60 + adesso.getMinutes() + 30) continue;
        if(dow === 6 && m >= 13 * 60) continue;
        const prova = Object.assign({}, c, {tipo:'una', data:ymd, ora:this.hhmm(m)});
        if(this.suGiorno(prova, d, ignora).length) continue;
        if(c.evitaPioggia && this.pioggia(ymd) > 30) continue;
        const dentro = blocchi.some(o => m >= this.min(o.v.ora) && m + durata <= this.min(o.v.ora) + (o.v.durata || 0));
        const punti = g * 600 + Math.abs(m - vuole) - (dentro ? 90 : 0) + (dow === 6 ? 900 : 0);
        out.push({data:ymd, ora:this.hhmm(m), punti, dentro});
      }
    }
    return out.sort((a, b) => a.punti - b.punti).slice(0, n);
  },
  pioggia(ymd){
    try { const d = Meteo.dati; const i = d.time.indexOf(ymd); return i >= 0 ? d.precipitation_probability_max[i] : 0; } catch(e){ return 0; }
  },
  quando(p){ return new Date(p.data + 'T12:00').toLocaleDateString('it-IT', {weekday:'long', day:'numeric', month:'long'}) + ' alle ' + p.ora; },

  /* ----------------------------------------------- il controllo che blocca
     restituisce una Promise: {ok:true} se si può salvare (eventualmente con data/ora cambiate
     nel candidato), {ok:false} se si annulla. */
  verifica(c){
    const conf = this.trova(c), dop = this.doppioni(c);
    if(!conf.length && !dop.length) return Promise.resolve({ok:true});
    return new Promise(fine => { this._fine = fine; this._c = c; this._ignora = []; this.mostra(); });
  },

  mostra(){
    const c = this._c, conf = this.trova(c, this._ignora), dop = this.doppioni(c);
    if(!conf.length && !dop.length){ const f = this._fine; this._fine = null; window._alChiudereModale = null; chiudiModale(); return f && f({ok:true}); }
    const n = this.imp().proposte, prop = this.proposte(c, n, this._ignora);
    const riga = (x, k) => `<div class="cf-riga t-${x.tipo}"><div><b>${U.esc(x.o.v.ora || '')}–${this.hhmm(this.min(x.o.v.ora) + (x.o.v.durata || 30))} ${U.esc(x.o.v.t)}</b>
        <small>${this.TIPI[x.tipo] || 'orario tenuto al telefono'} · ${U.data(x.data)}${x.o.v.tipo === 'settimanale' ? ' · ricorrente' : ''}</small></div>
      ${x.tipo === 'opzione' ? '' : `<div class="cf-az">${this.proposteAltro(x).map(p => `<button class="b piccolo" onclick="Conflitti.spostaAltro(${k},'${p.data}','${p.ora}')">↔ ${U.esc(this.quando(p))}</button>`).join('')}
        <button class="b piccolo pericolo" onclick="Conflitti.cancellaAltro(${k})">✗ Cancella${x.o.v.tipo === 'settimanale' ? ' solo questa volta' : ''}</button></div>`}</div>`;
    this._conf = conf;
    window._alChiudereModale = null;   // ridisegnando non si annulla
    modale(`<div class="cf"><h2>⚠ Sovrapposizione in agenda</h2>
      <p class="cf-cand"><b>${U.esc(c.t)}</b> · ${c.data ? U.data(c.data) + ' ' : 'ogni settimana '}${U.esc(c.ora || '')}${c.durata ? ' · ' + c.durata + '′' : ''}</p>
      <p class="cl-origine">Due impegni non possono sovrapporsi: scegli un altro orario, oppure sposta o cancella l’altro evento.
        ${this.fuori(c) ? 'Tra due appuntamenti fuori sede servono ' + this.imp().margine + ' minuti di viaggio.' : ''}</p>
      ${dop.length ? `<div class="box giallo"><div class="tit">Sembra lo stesso impegno</div>
        ${dop.map(o => `<p>${U.esc(o.v.ora || '')} ${U.esc(o.v.t)} è già in agenda lo stesso giorno.</p>`).join('')}
        <button class="b" onclick="Conflitti.esci(false,'doppione')">Non aggiungerlo: c’è già</button></div>` : ''}
      ${conf.length ? `<h4>Si sovrappone a</h4>${conf.map(riga).join('')}` : ''}
      ${c.tipo !== 'settimanale' ? `<h4>Oppure scegli un altro orario <small class="cl-origine">(${n} proposte, dalla migliore)</small></h4>
        <div class="cf-prop">${prop.map((p, i) => `<button class="b ${i ? '' : 'primario'}" onclick="Conflitti.scegli('${p.data}','${p.ora}')">${i + 1}. ${U.esc(this.quando(p))}${p.dentro ? ' 📦' : ''}</button>`).join('') || '<p class="tenue">Nessuno spazio libero nei prossimi giorni.</p>'}</div>
        <p class="cl-origine">📦 = dentro il blocco incontri o sopralluoghi della settimana tipo.</p>` : ''}
      <div class="azioni"><button class="b fantasma" onclick="Conflitti.esci(false)">Annulla, non salvare</button></div></div>`);
    window._alChiudereModale = () => { if(this._fine){ const f = this._fine; this._fine = null; f({ok:false}); } };
  },

  // per l'altro evento: 2 orari liberi nello stesso giorno o nei giorni vicini
  proposteAltro(x){
    const v = x.o.v, altro = {t:v.t, id:v.id, tipo:'una', data:x.data, ora:v.ora, durata:v.durata || 30, clienteId:v.clienteId, luogo:v.luogo};
    const cand = this._c.tipo === 'settimanale' ? [] : [this._c];
    const salva = this.opzioni;
    this.opzioni = salva.concat(cand.map(c => ({data:c.data, ora:c.ora, durata:c.durata || 30, scade:Date.now() + 1e6, chi:'questo impegno', id:'__cand'})));
    const p = this.proposte(altro, 2, [x.o.chiave]);
    this.opzioni = salva;
    return p;
  },

  async spostaAltro(k, data, ora){
    const x = this._conf[k], v = x.o.v;
    if(v.tipo === 'settimanale' || v.tipo === 'mensile'){
      // una sola occorrenza: si spegne quella e se ne crea una copia nel nuovo orario
      Agenda.dati.disattivate[x.o.chiave] = U.oggi();
      Agenda.dati.voci.push(Object.assign({}, v, {id:U.id(), tipo:'una', data, ora, giorni:[], dal:'', al:'',
        googleEventId:undefined, googleFirma:undefined, googleTaskId:undefined, googleTaskFirma:undefined,
        nota:((v.nota || '') + ' · spostata dal ' + U.data(x.data) + ' ' + v.ora).trim(), spostataDa:x.o.chiave}));
    } else Object.assign(v, {data, ora});
    await Agenda.salva();
    avviso('«' + v.t + '» spostata a ' + this.quando({data, ora}), 'ok');
    this.mostra();
  },

  async cancellaAltro(k){
    const x = this._conf[k], v = x.o.v;
    if(!confirm('Cancellare «' + v.t + '» del ' + U.data(x.data) + (v.tipo === 'una' ? '' : ' (solo questa volta)') + '?')) return;
    if(v.tipo === 'una') Agenda.dati.voci = Agenda.dati.voci.filter(y => y.id !== v.id);
    else Agenda.dati.disattivate[x.o.chiave] = U.oggi();
    await Agenda.salva();
    this.mostra();
  },

  scegli(data, ora){ Object.assign(this._c, {data, ora}); this.mostra(); },

  esci(ok, perche){
    const f = this._fine; this._fine = null; window._alChiudereModale = null; chiudiModale();
    if(f) f({ok, perche});
  },

  /* ----------------------------------------------- sovrapposizioni già in agenda (prossimi 14 giorni) */
  esistenti(){
    if(!Agenda.dati) return [];
    const out = [], visti = new Set();
    for(let g = 0; g < 14; g++){
      const d = Agenda.piu(new Date(), g), el = Agenda.del(d).filter(o => o.v.ora && this.tipo(o.v) !== 'contenitore');
      el.forEach((a, i) => el.slice(i + 1).forEach(b => {
        const ia = this.min(a.v.ora), fa = ia + (a.v.durata || 30), ib = this.min(b.v.ora), fb = ib + (b.v.durata || 30);
        const k = [a.chiave, b.chiave].sort().join('~');
        if(ia < fb && ib < fa && !visti.has(k)){ visti.add(k); out.push({d:Agenda.ymd(d), a, b}); }
      }));
    }
    return out;
  },

  banner(){
    const el = this.esistenti();
    if(!el.length) return '';
    return `<div class="box rosso cf-banner"><div class="tit">⚠ ${el.length} sovrapposizion${el.length > 1 ? 'i' : 'e'} nei prossimi 14 giorni</div>
      ${el.slice(0, 6).map((x, i) => `<p>${U.data(x.d)} · <b>${U.esc(x.a.v.ora + ' ' + x.a.v.t)}</b> e <b>${U.esc(x.b.v.ora + ' ' + x.b.v.t)}</b>
        <button class="b piccolo" onclick="Conflitti.risolvi(${i})">Risolvi</button></p>`).join('')}</div>`;
  },

  // si rimette in discussione l'impegno meno rigido dei due (lo spostabile, o il più recente)
  async risolvi(i){
    const x = this.esistenti()[i]; if(!x) return;
    const peso = o => ({spostabile:0, fisso:1})[this.tipo(o.v)] ?? 1;
    const [muovi] = [x.a, x.b].sort((p, q) => peso(p) - peso(q) || (q.v.tipo === 'una') - (p.v.tipo === 'una'));
    const v = muovi.v, ric = v.tipo !== 'una';
    const c = {t:v.t, id:ric ? '__nuovo' : v.id, tipo:'una', data:x.d, ora:v.ora, durata:v.durata || 30, clienteId:v.clienteId, luogo:v.luogo};
    const r = await this.verifica(c);
    if(!r.ok) return;
    if(ric){
      Agenda.dati.disattivate[muovi.chiave] = U.oggi();
      Agenda.dati.voci.push(Object.assign({}, v, {id:U.id(), tipo:'una', data:c.data, ora:c.ora, giorni:[], dal:'', al:'',
        googleEventId:undefined, googleFirma:undefined, googleTaskId:undefined, googleTaskFirma:undefined, spostataDa:muovi.chiave}));
    } else Object.assign(v, {data:c.data, ora:c.ora});
    await Agenda.salva(); Agenda.ridisegna();
    avviso('Sovrapposizione risolta', 'ok');
  },

  /* ----------------------------------------------- «Trova data» mentre sei al telefono */
  TIPI_APP:{incontro:['🤝 Incontro', 60], sopralluogo:['🏢 Sopralluogo', 30], call:['📞 Call', 15]},
  trovaData(clienteId){
    this._td = {clienteId:clienteId || '', tipo:'incontro', data:'', ora:'', note:'', dove:null};
    this.disegnaTrova();
  },
  disegnaTrova(){
    const s = this._td, [nome, durata] = this.TIPI_APP[s.tipo], n = this.imp().telefono;
    const cl = STATO.clienti.find(x => x.id === s.clienteId);
    const c = {t:nome.slice(3) + (cl ? ' — ' + cl.nome : ''), tipo:'una', durata, clienteId:s.clienteId, luogo:cl ? cl.luogoId : '',
               evitaPioggia:s.tipo === 'sopralluogo', data:Agenda.ymd(Agenda.piu(new Date(), 1)), ora:'09:30'};
    const prop = this.proposte(c, n);
    // i giorni diversi prima: al telefono si offrono alternative su giorni diversi
    const vari = [], visti = new Set();
    prop.concat(this.proposte(c, n * 4)).forEach(p => { if(!visti.has(p.data) && vari.length < n){ visti.add(p.data); vari.push(p); } });
    this._prop = vari; this._cand = c;
    const frase = vari.length >= 2 ? `«Sarei disponibile ${vari.slice(0, -1).map(p => this.quando(p)).join(', ')} o ${this.quando(vari[vari.length - 1])}: per lei va bene?»` : '';
    modale(`<div class="cf"><h2>📅 Trova data</h2>
      <div class="griglia g2">
        <div class="campo"><label>Cliente</label><input list="td-cl" value="${U.esc(cl ? cl.nome : '')}" placeholder="Scrivi il nome…"
          onchange="Conflitti._td.clienteId=(STATO.clienti.find(x=>x.nome===this.value.trim())||{}).id||'';Conflitti.disegnaTrova()">
          <datalist id="td-cl">${STATO.clienti.map(x => `<option value="${U.esc(x.nome)}">`).join('')}</datalist></div>
        <div class="campo"><label>Cosa fissare</label><div class="cf-prop">${Object.entries(this.TIPI_APP).map(([k, [t, m]]) =>
          `<button class="b ${s.tipo === k ? 'primario' : ''}" onclick="Conflitti._td.tipo='${k}';Conflitti.disegnaTrova()">${t} ${m}′</button>`).join('')}</div></div>
      </div>
      <p class="cl-origine">Spazi liberi nei prossimi ${this.GIORNI_AVANTI} giorni, rispettando la settimana tipo, i ${this.imp().margine}′ di viaggio tra appuntamenti
        fuori sede${s.tipo === 'sopralluogo' ? ' e il meteo (niente giorni con pioggia oltre il 30%)' : ''}. Proposte: <input type="number" min="1" max="6" value="${n}" style="width:56px"
        onchange="Conflitti.salvaImp('telefono', this.value).then(() => Conflitti.disegnaTrova())"></p>
      ${frase ? `<div class="cf-frase">${U.esc(frase)}</div>` : ''}
      <div class="cf-prop">${vari.map((p, i) => `<button class="b ${i ? '' : 'primario'}" onclick="Conflitti.prenota(${i})">✓ ${U.esc(this.quando(p))}${p.dentro ? ' 📦' : ''}</button>`).join('') || '<p class="tenue">Nessuno spazio libero.</p>'}</div>
      <div class="cf-manuale"><b>Oppure una data a scelta</b> <small class="cl-origine">(quella concordata al telefono)</small>
        <div class="griglia g3"><div class="campo"><label>Giorno</label><input type="date" id="td-data" value="${U.esc(s.data || '')}" onchange="Conflitti._td.data=this.value"></div>
          <div class="campo"><label>Ora</label><input type="time" id="td-ora" value="${U.esc(s.ora || '')}" onchange="Conflitti._td.ora=this.value"></div>
          <div class="campo"><label>Dove</label><input id="td-dove" value="${U.esc(s.dove != null ? s.dove : (cl && cl.indirizzo) || '')}" oninput="Conflitti._td.dove=this.value"></div></div></div>
      <div class="campo"><label>📝 Note della telefonata <small class="cl-origine">(vanno nel diario del cliente e nella nota dell'appuntamento)</small></label>
        <textarea id="td-note" rows="3" style="width:100%" oninput="Conflitti._td.note=this.value" placeholder="es. vuole il confronto delle bollette, giunta a gennaio, chiedere dell’ufficio tecnico…">${U.esc(s.note || '')}</textarea></div>
      <div class="azioni"><button class="b primario" onclick="Conflitti.prenota(-1)">✓ Fissa a questa data</button>
        <button class="b" onclick="Conflitti.tieni()">⏳ Tieni liberi questi orari per 15 minuti</button>
        <button class="b fantasma" onclick="chiudiModale()">Chiudi</button></div></div>`);
  },
  tieni(){
    const cl = STATO.clienti.find(x => x.id === this._td.clienteId);
    this.opzioni = this.opzioni.filter(p => p.scade > Date.now()).concat(this._prop.map(p => ({data:p.data, ora:p.ora, durata:this._cand.durata,
      scade:Date.now() + 15 * 60000, chi:cl ? cl.nome : 'telefonata'})));
    avviso('Orari tenuti liberi per 15 minuti', 'ok');
  },
  async prenota(i){
    const s0 = this._td, c = this._cand;
    const v = id => (document.getElementById(id) || {}).value || '';
    const note = v('td-note').trim(), dove = v('td-dove').trim();
    let p;
    if(i < 0){                                     // v3.60.9: data e ora scelte a mano
      if(!v('td-data') || !v('td-ora')) return avviso('Scrivi giorno e ora', 'err');
      p = {data:v('td-data'), ora:v('td-ora')};
    } else p = this._prop[i];
    this.opzioni = this.opzioni.filter(o => !(o.data === p.data && o.ora === p.ora));
    const voce = {id:U.id(), t:(this._td.tipo === 'incontro' ? '🤝 ' : this._td.tipo === 'sopralluogo' ? '🏢 ' : '') + c.t + (dove ? ' · ' + dove.split(',')[0] : ''),
      area:this._td.tipo === 'sopralluogo' ? 'Cantiere' : 'Commerciale', q:1, tipo:'una', data:p.data, ora:p.ora,
      durata:c.durata, avviso:30, nota:'Fissato al telefono' + (note ? ': ' + note : ''), clienteId:c.clienteId || null, luogo:c.luogo || '', indirizzo:dove,
      origine:{clienteId:c.clienteId || ''}};
    if(this._td.tipo !== 'call') voce.appuntamento = {stato:'preso', presoIl:U.oggi(), tipo:this._td.tipo};
    const r = await this.verifica(voce);
    if(!r.ok) return;
    Agenda.dati.voci.push(voce);
    await Agenda.salva();
    // note della telefonata nel diario: si aggiungono alla nota «appuntamento fissato» di oggi, se c'è
    const cl = STATO.clienti.find(x => x.id === c.clienteId);
    if(cl && (note || true)){
      const oggi = (cl.seguiti || []).filter(n => n.data === U.oggi() && /Appuntamento fissato al telefono/.test(n.testo || '')).pop();
      const q = p.data.split('-').reverse().join('/') + ' ore ' + p.ora + (dove ? ' presso ' + dove : '');
      const app = {tipo:this._td.tipo, data:p.data, ora:p.ora, luogo:dove, stato:'preso', agendaId:voce.id};
      if(oggi){ oggi.testo = '✅ Appuntamento fissato al telefono: ' + q + (note ? '. ' + note : ''); oggi.appuntamento = app;
        oggi.sottoprodotti = [...new Set([...(oggi.sottoprodotti || []), 'telefonateNuovi', 'appuntamentiNuovi'])]; oggi.modificato = new Date().toISOString(); }
      else (cl.seguiti = cl.seguiti || []).push({id:U.id(), creato:new Date().toISOString(), data:U.oggi(), ora:new Date().toTimeString().slice(0, 5), durata:5,
        tipo:'telefonata', esito:'parlato', argomenti:[], testo:'✅ Appuntamento fissato al telefono: ' + q + (note ? '. ' + note : ''), azioni:[], fasePiramide:'',
        sottoprodotti:['telefonateNuovi', 'appuntamentiNuovi'], appuntamento:app, modificato:new Date().toISOString()});
      await API.post('/clienti', {clienti:STATO.clienti});
    }
    chiudiModale();
    avviso('Fissato: ' + this.quando(voce) + (c.clienteId ? ' · i recap al cliente si preparano da soli' : ''), 'ok');
    if(c.clienteId && typeof WaEvento !== 'undefined')
      setTimeout(() => WaEvento.proponi({clienteId:c.clienteId, tipo:this._td.tipo, data:voce.data, ora:voce.ora, durata:voce.durata, luogo:voce.indirizzo, note:''}), 500);
    if(vistaCorrente === 'agenda') Agenda.ridisegna();
  }
};

(function(){ const st = document.createElement('style'); st.textContent = '.cf-manuale{border:1px dashed var(--bordo);border-radius:10px;padding:8px 10px;margin:10px 0}'; document.head.appendChild(st); })();
