/* Chiamate: raccolta delle note → attività (v1.124.0).

   1. «Raccogli le note» (Da telefonare): legge le note delle telefonate registrate su VinS
      (clienti, tipo «telefonata», da una data in poi), riconosce con regole locali cosa c'è
      da fare — nessun testo esce dal Mac — e propone esito e attività per ogni nota.
      Vincenzo rivede, corregge, spunta e conferma. Le attività diventano azioni ☐ della
      nota: quelle con una data finiscono da sole in Agenda e su Google Calendar
      (Clienti.sincronizzaAgenda), e la nota compare in «Da caricare su gestionale».
      Le operazioni sul CRM (cancellare, correggere numeri, nuovi contatti) diventano
      azioni «gestionale: …» da fare, perché vanno riportate anche sul gestionale.
   2. «Esito» al posto di «✓ Chiamato»: esito con un tocco, nota e richiami proposti,
      salvati come nota di telefonata. */

const Raccolta = {
  MESI:{gennaio:1, febbraio:2, marzo:3, aprile:4, maggio:5, giugno:6, luglio:7, agosto:8, settembre:9, ottobre:10, novembre:11, dicembre:12},
  GIORNI:{domenica:0, lunedi:1, 'lunedì':1, martedi:2, 'martedì':2, mercoledi:3, 'mercoledì':3, giovedi:4, 'giovedì':4, venerdi:5, 'venerdì':5, sabato:6},
  ESITI:{parlato:'Parlato', non_risponde:'Non risponde', segreteria:'Segreteria / collaboratore', numero_errato:'Numero errato'},

  iso(d){ return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); },

  /* data e ora scritte nella nota: «mercoledì 30 settembre», «lunedì pomeriggio», «domani», «30/09», «ore 17.00», «0re 17» */
  quando(t, base){
    const s = t.toLowerCase(), oggi = base ? new Date(base + 'T12:00:00') : new Date();
    let data = '', ora = '';
    const o = s.match(/\b[o0]re\s*(\d{1,2})(?:[.:,](\d{2}))?\b/) || s.match(/\balle\s*(\d{1,2})(?:[.:,](\d{2}))?\b/);
    if(o && +o[1] < 24) ora = String(o[1]).padStart(2, '0') + ':' + (o[2] || '00');
    const dm = s.match(/\b(\d{1,2})\s*(?:\/|-)\s*(\d{1,2})\b/) || s.match(new RegExp('\\b(\\d{1,2})\\s+(' + Object.keys(this.MESI).join('|') + ')\\b'));
    if(dm){ const g = +dm[1], m = isNaN(+dm[2]) ? this.MESI[dm[2]] : +dm[2];
      if(m >= 1 && m <= 12 && g >= 1 && g <= 31){ const d = new Date(oggi.getFullYear(), m - 1, g); if(d < oggi && (oggi - d) > 864e5 * 60) d.setFullYear(d.getFullYear() + 1); data = this.iso(d); } }
    if(!data){
      const gg = s.match(new RegExp('\\b(' + Object.keys(this.GIORNI).join('|') + ')\\b'));
      if(gg){ const d = new Date(oggi); do { d.setDate(d.getDate() + 1); } while(d.getDay() !== this.GIORNI[gg[1]]); data = this.iso(d); }
      else if(/\bdomani\b/.test(s)){ const d = new Date(oggi); d.setDate(d.getDate() + 1); data = this.iso(d); }
      else if(/\bdopodomani\b/.test(s)){ const d = new Date(oggi); d.setDate(d.getDate() + 2); data = this.iso(d); }
    }
    if(data && !ora){ if(/pomeriggio/.test(s)) ora = '15:30'; else if(/mattin/.test(s)) ora = '10:00'; }
    return {data, ora};
  },
  numeri(t){ return (t.match(/(?:\+39\s?)?\b(?:3\d{2}|0\d{1,3})[\s.]?\d{3}[\s.]?\d{3,4}\b/g) || []).map(x => x.replace(/[\s.]/g, '')); },
  email(t){ return t.match(/[\w.+-]+@[\w-]+\.[\w.]+/g) || []; },

  /* esito e attività proposte per una nota (regole locali) */
  proponi(c, n){
    const t = (n.testo || '').trim(), s = t.toLowerCase(), nome = c.nome || '', az = [];
    const q = this.quando(t, n.data);
    let esito = n.esito || '';
    const nr = /(non risponde|non c'?è linea|non raggiungibile|staccat|spento|squilla|occupato|non prende)/.test(s);
    if(!esito) esito = /numero\s+(di\s+(telefono|cellulare)\s+)?(sbagliat|errat)|numero non (è |e )?corrett/.test(s) ? 'numero_errato'
      : /segreteria|collaborat|segretari/.test(s) ? 'segreteria' : nr ? 'non_risponde'
      : /(parlat|disponibile|attaccat|interessat|ok\b|appuntamento|fissat|richiamare|invito|cancellar|penalista|non amministra|sostituit)/.test(s) ? 'parlato' : '';
    const nums = this.numeri(t), mails = this.email(t);
    const fuori = /(cancellar|non (svolge|fa) più|non è più|non e' più|penalista|non amministra|non si occupa)/.test(s);
    const sostituto = s.match(/sostituit[oa] da\s+([a-zà-ù' ]{2,40}?)(?:\s+(?:\+39\s?)?\d|[,.;]|$)/i);
    if(sostituto) az.push({testo:`gestionale: inserire nuovo contatto ${sostituto[1].trim()}${nums[0] ? ' ' + nums[0] : ''} (sostituisce ${nome})`, data:this.utile(1), ora:'', tipo:'crm'});
    if(fuori) az.push({testo:`gestionale: segnare ${nome} fuori target / da cancellare dal CRM`, data:this.utile(1), ora:'', tipo:'crm'});
    if(esito === 'numero_errato' || /memorizzar|aggiornar[ei] (il )?numero|nuovo numero/.test(s)){
      if(nums.length || mails.length) az.push({testo:`Aggiornare i contatti di ${nome}: ${[...nums, ...mails].join(' · ')} (anche su gestionale)`, data:this.utile(1), ora:'', tipo:'crm',
        scheda:{telefono:nums[0] || '', email:mails[0] || ''}});
      else az.push({testo:`Cercare il numero giusto di ${nome}`, data:this.utile(1), ora:'', tipo:'crm'});
    }
    if(/(aperitiv|invit|evento)/.test(s)) az.push({testo:`Invito: ${t.match(/richiamare[^/.;]*/i) ? t.match(/richiamare[^/.;]*/i)[0] : 'contattare'} — ${nome}`, data:q.data || this.utile(1), ora:q.ora || '', tipo:'commerciale'});
    else if(q.data) az.push({testo:`Richiamare ${nome}${/appuntament/.test(s) ? ' (appuntamento)' : ''}`, data:q.data, ora:q.ora, tipo:'richiamo'});
    else if(nr || esito === 'segreteria' || /(richiamar|ricontattar|riprovar)/.test(s)){
      const f = this.fasciaMattina(n.ora);                 // amministratori: 9:00–12:30 (mansionario)
      const tent = (Clienti.tentativiAVuoto ? Clienti.tentativiAVuoto(c) : 0) + 1;
      az.push({testo:`Richiamare ${nome} in fascia diversa (tentativo ${tent})`, data:this.utile(1), ora:f, tipo:'richiamo'});
    }
    return {esito, azioni:az.map(a => Object.assign({on:true}, a))};
  },
  fasciaMattina(ora){                                     // un'ora diversa da quella del tentativo andato a vuoto
    const F = ['09:30', '11:00', '12:00'], h = parseInt(ora || '0', 10);
    return F.find(x => Math.abs(parseInt(x, 10) - h) >= 1) || F[0];
  },
  utile(g){ return Clienti.piuGiorniUtili ? Clienti.piuGiorniUtili(g, true) : this.iso(new Date(Date.now() + g * 864e5)); },

  /* ------------------------------------------------ 1. raccolta e revisione */
  apri(dal){
    this.dal = dal || this.dal || U.oggi();
    const righe = [];
    (STATO.clienti || []).forEach(c => (c.seguiti || []).forEach(n => {
      if(n.tipo !== 'telefonata' || (n.data || '') < this.dal || !(n.testo || '').trim()) return;
      if(n.raccolta && !this.ancheRaccolte) return;
      // già raccolta: si mostrano le attività salvate sulla nota, non si ricalcolano
      const p = n.raccolta ? {esito:n.esito || '', azioni:(n.azioni || []).map(a => ({on:true, salvata:true, testo:a.testo, data:a.data, ora:a.ora, fatto:a.fatto}))}
        : this.proponi(c, n);
      righe.push({cid:c.id, nid:n.id, nome:c.nome, ora:n.ora || '', data:n.data, testo:n.testo, esito:p.esito, esitoPrima:n.esito || '', azioni:p.azioni, raccolta:n.raccolta});
    }));
    righe.sort((a, b) => (a.data + a.ora).localeCompare(b.data + b.ora));
    this.righe = righe;
    this.disegna();
  },
  disegna(){
    const R = this.righe || [], opz = e => `<option value="">— esito —</option>` + Object.entries(this.ESITI).map(([k, t]) => `<option value="${k}" ${e === k ? 'selected' : ''}>${t}</option>`).join('');
    const tot = R.reduce((t, r) => t + r.azioni.filter(a => a.on).length, 0);
    modale(`<h2>Raccogli le note delle telefonate</h2>
      <p class="cl-origine">Note di telefonata scritte su VinS dal <input type="date" value="${this.dal}" onchange="Raccolta.apri(this.value)">
        <label style="margin-left:10px"><input type="checkbox" ${this.ancheRaccolte ? 'checked' : ''} onchange="Raccolta.ancheRaccolte=this.checked;Raccolta.apri()"> anche quelle già raccolte</label><br>
        Le proposte sono lette dal testo con regole locali (nulla esce dal Mac): <b>controlla e correggi</b>. Le attività con una data vanno in Agenda e su Calendar;
        le «gestionale: …» ti ricordano cosa aggiornare sul gestionale. La nota resta in «Da caricare su gestionale».</p>
      ${R.length ? `<div class="rn-lista">${R.map((r, i) => `<div class="rn-nota">
        <div class="rn-testa"><b>${U.esc(r.nome)}</b> <small class="cl-origine">${U.data(r.data)} ${U.esc(r.ora)}${r.raccolta ? ' · già raccolta' : ''}</small>
          <select onchange="Raccolta.righe[${i}].esito=this.value">${opz(r.esito)}</select></div>
        <blockquote>${U.esc(r.testo)}</blockquote>
        ${r.azioni.map((a, j) => `<div class="rn-az ${a.on ? '' : 'spenta'}"><input type="checkbox" ${a.on ? 'checked' : ''} onchange="Raccolta.righe[${i}].azioni[${j}].on=this.checked;this.parentNode.classList.toggle('spenta',!this.checked)">
          <input class="rn-t" value="${U.esc(a.testo)}" oninput="Raccolta.righe[${i}].azioni[${j}].testo=this.value">
          <input type="date" value="${a.data || ''}" oninput="Raccolta.righe[${i}].azioni[${j}].data=this.value"><input type="time" value="${a.ora || ''}" oninput="Raccolta.righe[${i}].azioni[${j}].ora=this.value">
          ${a.scheda ? `<label class="rn-sch" title="Scrive nella scheda del cliente"><input type="checkbox" ${a.aggiornaScheda ? 'checked' : ''} onchange="Raccolta.righe[${i}].azioni[${j}].aggiornaScheda=this.checked"> aggiorna scheda</label>` : ''}</div>`).join('')
          || '<small class="cl-origine">Nessuna attività riconosciuta.</small>'}
        <button class="b piccolo fantasma" onclick="Raccolta.righe[${i}].azioni.push({on:true,testo:'',data:Raccolta.utile(1),ora:'',tipo:'altro'});Raccolta.disegna()">+ attività</button></div>`).join('')}</div>
        <div class="azioni"><button class="b primario" onclick="Raccolta.conferma()">Conferma: ${tot} attività su ${R.length} note + recap</button>
          <button class="b" onclick="Raccolta.recap(false)" title="Scrive solo il file di recap, senza creare attività">📄 Solo il recap</button><button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`
        : '<div class="vuoto-msg">Nessuna nota di telefonata da raccogliere in questo periodo.</div>'}`);
  },
  async conferma(){
    const toccati = new Set(); let n = 0, schede = 0;
    for(const r of this.righe || []){
      const c = STATO.clienti.find(x => x.id === r.cid), nota = c && (c.seguiti || []).find(x => x.id === r.nid);
      if(!nota) continue;
      if(r.esito && !nota.esito) nota.esito = r.esito;
      nota.azioni = nota.azioni || [];
      r.azioni.filter(a => a.on && (a.testo || '').trim()).forEach(a => {
        if(nota.azioni.some(x => x.testo === a.testo.trim() && !x.fatto)) return;       // già presente
        nota.azioni.push({id:U.id(), testo:a.testo.trim(), data:a.data || '', ora:a.ora || '', fatto:false, origine:'raccolta'});
        if(a.aggiornaScheda && a.scheda){ if(a.scheda.telefono) c.telefono = a.scheda.telefono; if(a.scheda.email) c.email = a.scheda.email; schede++; }
        n++;
      });
      nota.raccolta = new Date().toISOString(); nota.modificato = nota.raccolta;
      toccati.add(c);
    }
    try { await API.post('/clienti', {clienti:STATO.clienti}); } catch(e){ return avviso('Salvataggio non riuscito: server non raggiungibile', 'err'); }
    for(const c of toccati) await Clienti.sincronizzaAgenda(c);
    await this.recap(true);
    chiudiModale();
    avviso(`${n} attività create da ${toccati.size} clienti${schede ? ' · ' + schede + ' schede aggiornate' : ''} · quelle con data sono in Agenda`, 'ok');
    vaiA('urgenti', true);
  },

  /* ------------------------------------------------ recap: file .md con tutte le note, cosa è successo e cosa c'è da fare */
  testoRecap(confermato){
    const R = this.righe || [], ora = new Date().toTimeString().slice(0, 5), E = this.ESITI;
    const cl = id => STATO.clienti.find(x => x.id === id) || {};
    const az = R.flatMap(r => r.azioni.filter(a => a.on && !a.fatto && (a.testo || '').trim()).map(a => Object.assign({chi:r.nome, cid:r.cid}, a)));
    const conta = {}; R.forEach(r => conta[r.esito || '—'] = (conta[r.esito || '—'] || 0) + 1);
    const albert = az.filter(a => /^gestionale:|anche su gestionale/.test(a.testo));
    const fare = az.filter(a => !albert.includes(a)).sort((a, b) => ((a.data || '9') + (a.ora || '')).localeCompare((b.data || '9') + (b.ora || '')));
    const q = a => (a.data ? U.data(a.data) : 'senza data') + (a.ora ? ' ' + a.ora : '');
    const cella = x => String(x || '').replace(/\|/g, '/').replace(/\n+/g, ' / ');
    const L = [`# Recap telefonate · ${U.data(U.oggi())}`, '',
      `Note di telefonata dal ${U.data(this.dal)} · generato da VinS alle ${ora} · ${confermato ? '**attività confermate** (azioni ☐ sulle note, quelle con data in Agenda e su Calendar)' : '**bozza**: attività proposte, non ancora confermate'}.`, '',
      '## In sintesi', '',
      `- **Telefonate:** ${R.length} — ` + Object.entries(conta).map(([k, n]) => `${E[k] || (k === '—' ? 'esito non indicato' : k)} ${n}`).join(' · '),
      `- **Attività da fare:** ${fare.length} · **da riportare su gestionale:** ${albert.length}`,
      `- Ricorda: le ${R.length} telefonate vanno registrate su gestionale (pagina «Da caricare su gestionale»).`, '',
      '## Da fare', ''];
    if(fare.length){ L.push('| Quando | Attività | Chi | Telefono |', '|---|---|---|---|');
      fare.forEach(a => L.push(`| ${q(a)} | ${cella(a.testo)} | ${cella(a.chi)} | ${cella(cl(a.cid).telefono)} |`)); }
    else L.push('_Nessuna attività._');
    L.push('', '## Da riportare su gestionale', '');
    albert.forEach(a => L.push(`- [ ] ${cella(a.testo)} _(${q(a)})_`));
    L.push(`- [ ] Registrare le ${R.length} telefonate`, '', '## Telefonata per telefonata', '');
    R.forEach(r => { const c = cl(r.cid);
      L.push(`### ${r.ora || '--:--'} · ${r.nome} — ${E[r.esito] || 'esito non indicato'}`, '');
      if(c.telefono || c.indirizzo) L.push(`- ${[c.telefono, c.email, c.indirizzo].filter(Boolean).join(' · ')}`);
      L.push(`- **Nota:** ${cella(r.testo)}`);
      const a = r.azioni.filter(x => x.on && (x.testo || '').trim());
      L.push(a.length ? '- **Attività:** ' + a.map(x => `${x.fatto ? '☑' : '☐'} ${cella(x.testo)} (${q(x)})`).join('; ') : '- **Attività:** nessuna', ''); });
    return L.join('\n') + '\n';
  },
  async recap(confermato){
    const nome = U.oggi() + '_vins_recap-telefonate_' + new Date().toTimeString().slice(0, 5).replace(':', '') + (confermato ? '' : '_bozza');
    const r = await API.post('/chiamate/recap', {nome, testo:this.testoRecap(confermato)}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso('Recap non salvato: ' + r.errore, 'err');
    this.ultimoRecap = r.percorso;
    avviso('Recap salvato: ' + r.nome, 'ok');
    API.post('/apri', {percorso:r.percorso}).catch(() => {});
  },

  /* ------------------------------------------------ 2. esito con un tocco (al posto di «✓ Chiamato») */
  esito(tipo, id){
    if(tipo !== 'cliente') return Urgenti.chiamato(tipo, id, (Urgenti.voci.find(v => v.id === id) || {}).nome || '');   // possibili clienti: flusso di prima
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    this.q = {cid:id, esito:'', testo:'', azioni:[], togli:true};
    const B = [['parlato', '💬 Parlato'], ['non_risponde', '📵 Non risponde'], ['segreteria', '📠 Segreteria'], ['numero_errato', '❌ Numero errato'],
      ['appuntamento', '📅 Appuntamento'], ['richiamare', '🔁 Richiamare'], ['fuori', '🚫 Fuori target / cancellare'], ['sostituito', '👤 Sostituito da…']];
    modale(`<h2>Esito della telefonata · ${U.esc(c.nome)}</h2>
      <div class="rn-esiti">${B.map(([k, t]) => `<button class="b" id="rq-${k}" onclick="Raccolta.scegli('${k}')">${t}</button>`).join('')}</div>
      <div class="campo"><label>Nota</label><textarea id="rq-testo" rows="3" placeholder="Cosa ti ha detto, cosa resta da fare (date e ore le riconosco: «mercoledì ore 17»)" oninput="Raccolta.ricalcola()"></textarea></div>
      <div id="rq-az"></div>
      <label><input type="checkbox" id="rq-togli" checked> togli da «Da telefonare»</label>
      <div class="azioni"><button class="b primario" onclick="Raccolta.salvaEsito()">Salva la telefonata</button><button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
  },
  scegli(k){
    document.querySelectorAll('.rn-esiti .b').forEach(b => b.classList.toggle('primario', b.id === 'rq-' + k));
    this.q.scelta = k;
    const t = document.getElementById('rq-testo'), pref = {appuntamento:'Appuntamento fissato ', richiamare:'Richiamare ', fuori:'Non è più amministratore / non in target: cancellare. ',
      sostituito:'Sostituito da ', numero_errato:'Numero sbagliato, nuovo numero: '}[k];
    if(pref && !t.value.trim()){ t.value = pref; t.focus(); }
    document.getElementById('rq-togli').checked = !['non_risponde', 'segreteria', 'richiamare'].includes(k);
    this.ricalcola();
  },
  ricalcola(){
    const c = STATO.clienti.find(x => x.id === this.q.cid), k = this.q.scelta || '';
    const testo = (document.getElementById('rq-testo') || {}).value || '';
    const esito = {non_risponde:'non_risponde', segreteria:'segreteria', numero_errato:'numero_errato'}[k] || (k ? 'parlato' : '');
    const n = {testo:(k === 'non_risponde' ? 'non risponde. ' : '') + testo, data:U.oggi(), ora:new Date().toTimeString().slice(0, 5), esito};
    const p = this.proponi(c, n);
    if(k === 'appuntamento' && !p.azioni.length) p.azioni.push({on:true, testo:`Appuntamento con ${c.nome}`, data:'', ora:'', tipo:'richiamo'});
    this.q.esito = esito; this.q.azioni = p.azioni;
    document.getElementById('rq-az').innerHTML = p.azioni.length ? '<b>Attività</b>' + p.azioni.map((a, j) => `<div class="rn-az"><input type="checkbox" checked onchange="Raccolta.q.azioni[${j}].on=this.checked">
        <input class="rn-t" value="${U.esc(a.testo)}" oninput="Raccolta.q.azioni[${j}].testo=this.value"><input type="date" value="${a.data || ''}" oninput="Raccolta.q.azioni[${j}].data=this.value">
        <input type="time" value="${a.ora || ''}" oninput="Raccolta.q.azioni[${j}].ora=this.value"></div>`).join('')
      + (k === 'appuntamento' ? '<small class="cl-origine">Dopo un appuntamento chiedi 2–5 nominativi di colleghi.</small>' : '') : '';
  },
  async salvaEsito(){
    const c = STATO.clienti.find(x => x.id === this.q.cid); if(!c) return;
    if(!this.q.scelta) return avviso('Scegli l’esito', 'err');
    const testo = (document.getElementById('rq-testo').value || '').trim() || (this.ESITI[this.q.esito] || '');
    const nuovo = REGOLE.statoCliente(c) === 'potenziale', sp = [nuovo ? 'telefonateNuovi' : 'telefonateClienti'];
    const n = {id:U.id(), creato:new Date().toISOString(), data:U.oggi(), ora:new Date().toTimeString().slice(0, 5), durata:0, tipo:'telefonata', esito:this.q.esito,
      argomenti:[], testo, fasePiramide:'', sottoprodotti:sp, raccolta:new Date().toISOString(), modificato:new Date().toISOString(),
      azioni:this.q.azioni.filter(a => a.on && a.testo.trim()).map(a => ({id:U.id(), testo:a.testo.trim(), data:a.data || '', ora:a.ora || '', fatto:false, origine:'esito'}))};
    c.seguiti = c.seguiti || []; c.seguiti.push(n);
    try { await API.post('/clienti', {clienti:STATO.clienti}); } catch(e){ return avviso('Server non raggiungibile', 'err'); }
    if(Clienti.aggiornaContatori) await Clienti.aggiornaContatori(null, {sett:U.settimana(n.data), sp});
    const inAgenda = await Clienti.sincronizzaAgenda(c);
    if(document.getElementById('rq-togli').checked) await Urgenti.invia({azione:'togli', tipo:'cliente', id:c.id});
    chiudiModale();
    avviso('Telefonata registrata' + (n.azioni.length ? ' · ' + n.azioni.length + ' attività' + (inAgenda ? ', in agenda' : '') : '') + ' · ricordati di caricarla su gestionale', 'ok');
    vaiA('urgenti', true);
  }
};
