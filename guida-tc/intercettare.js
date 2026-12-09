/* v3.33.0 (16/10/2026, decisioni di Vincenzo) — due liste «di parcheggio» con una strada diversa:
   🎯 DA INTERCETTARE TRAMITE ALTRI: già chiamati ma non raggiunti o con una barriera (barriera · filtro · irraggiungibile);
   📧 SOLO MAILING LIST: chiedono solo la mailing list, niente telefonate.
   Come il cestino, il contatto ESCE dalle liste di origine (scritte in c.intercettare/c.soloMailing.dalleListe, per rimetterlo).
   1 pulsanti nell'appunto · 2 ricerca automatica · 3 scheda «Ponte» (chi può aprire la porta) · 4 cadenza di riprova
   5 negli incontri riusciti: «conosce qualcuno di questi?» · 6 uscita automatica quando ci si parla davvero */
const Intercetta = {
  LISTA: '🎯 Da intercettare tramite altri',
  MAILING: '📧 Solo mailing list',
  TIPI: {barriera:['🧱 Barriera', 90, 'riprovare con un tema nuovo (finanziamento, urgenza) o tramite un collega/consigliere'],
         filtro:['🚪 Filtro', 14, 'entrare dal collaboratore: mail e appuntamento telefonico con lui, o cellulare diretto'],
         irraggiungibile:['📵 Irraggiungibile', 7, 'cambiare canale: altro numero, WhatsApp + mail, PEC, passaggio in studio']},
  RX: {mailing:/solo (la )?mailing|mailing ?list|newsletter/i,
       barriera:/non (vuole|interess)|non (ci|le|gli|mi) serv|possiamo essere utile|ha già (un|una|la)|lavora già con|non ha bisogno|non mi interessa|no grazie/i,
       filtro:/segretari|collaborat|centralin|figli[oa]|socio|assente|le riferisc|gli riferisc|riferisce di/i},
  oggiPiu(gg){ const d = new Date(); d.setDate(d.getDate() + gg); while([0, 6].includes(d.getDay())) d.setDate(d.getDate() + 1);
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); },
  parcheggiato(c){ return !!(c.intercettare || c.soloMailing); },
  /* sposta nella lista (punto 1 e 2) */
  async metti(id, tipo, tramite, silenzioso){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    if(!tipo){
      const r = prompt('🎯 ' + c.nome + ' · che tipo?\n1 = 🧱 barriera (non interessato, ha già un\'impresa…)\n2 = 🚪 filtro (segretaria, collaboratore, figlio…)\n3 = 📵 irraggiungibile (non risponde mai)\n4 = 📧 solo mailing list', '1');
      if(r === null) return; tipo = {1:'barriera', 2:'filtro', 3:'irraggiungibile', 4:'mailing'}[r.trim()] || 'barriera';
    }
    if(tipo !== 'mailing' && tramite == null){ tramite = prompt('Tramite chi o cosa riprovare? (es. «consigliere di via Toledo 195», «segretaria Paola», «avv. Poti»)', ''); if(tramite === null) return; }
    const L = tipo === 'mailing' ? this.MAILING : this.LISTA, altre = [this.LISTA, this.MAILING, Clienti.LISTA_DISATTIVATI];
    const prima = (c.listeLavoro || []).filter(x => !altre.includes(x));
    const vecchie = ((c.intercettare || c.soloMailing || {}).dalleListe) || [];
    delete c.intercettare; delete c.soloMailing;
    if(tipo === 'mailing'){
      c.soloMailing = {data:U.oggi(), dalleListe:[...new Set([...vecchie, ...prima])]};
      c.fidelizzazione = Object.assign({}, c.fidelizzazione || {}); c.fidelizzazione.canali = Object.assign({}, c.fidelizzazione.canali || {}, {mailing:true});
    } else {
      const [et, gg, come] = this.TIPI[tipo];
      c.intercettare = {data:U.oggi(), tipo, tramite:(tramite || '').trim(), riprova:this.oggiPiu(gg), come, dalleListe:[...new Set([...vecchie, ...prima])]};
      // punto 4: la riprova diventa un richiamo vero (agenda / «da telefonare»)
      (c.seguiti = c.seguiti || []).push({id:U.id(), data:U.oggi(), ora:new Date().toTimeString().slice(0, 5), tipo:'nota',
        testo:'🎯 Da intercettare tramite altri · ' + et + (tramite ? ' · tramite ' + tramite : ''),
        azioni:[{id:U.id(), testo:'🎯 Riprovare ' + c.nome + ': ' + (tramite ? 'tramite ' + tramite + ' · ' : '') + come, data:c.intercettare.riprova, ora:'', fatto:false, fattoIl:''}]});
    }
    c.listeLavoro = [L]; c.modificato = new Date().toISOString();
    if(silenzioso) return;
    await API.post('/clienti', {clienti:STATO.clienti});
    avviso((tipo === 'mailing' ? '📧 ' : '🎯 ') + c.nome + ' → «' + L + '»' + (prima.length ? ' · tolto da «' + prima.join('», «') + '»' : '') + (c.intercettare ? ' · riprova il ' + U.data(c.intercettare.riprova) : ''), 'ok');
    try { chiudiModale(); } catch(e){}
    vaiA('clienti', true);
  },
  /* rimette nelle liste di origine (punto 6, anche a mano) */
  togli(c, perche){
    const k = c.intercettare || c.soloMailing; if(!k) return false;
    c.listeLavoro = [...new Set([...(c.listeLavoro || []).filter(x => x !== this.LISTA && x !== this.MAILING), ...(k.dalleListe || [])])];
    delete c.intercettare; delete c.soloMailing; c.modificato = new Date().toISOString();
    (c.seguiti = c.seguiti || []).push({id:U.id(), data:U.oggi(), ora:new Date().toTimeString().slice(0, 5), tipo:'nota', testo:'↺ Rientrato nelle liste' + (perche ? ': ' + perche : '')});
    return true;
  },
  async rientra(id){
    const c = STATO.clienti.find(x => x.id === id); if(!c || !this.togli(c, 'a mano')) return;
    await API.post('/clienti', {clienti:STATO.clienti}); avviso('↺ ' + c.nome + ' rimesso nelle sue liste', 'ok'); Clienti.apri(id);
  },
  /* punto 2: candidati da tutte le liste */
  candidati(){
    const out = [];
    STATO.clienti.forEach(c => {
      if(c.cestino || c.disattivato || c.fuoriTarget || this.parcheggiato(c) || (c.intercettaIgnora)) return;
      const tel = (c.seguiti || []).filter(x => ['telefonata', 'mail', 'whatsapp'].includes(x.tipo));
      if(!tel.length) return;
      const t = tel.map(x => x.testo || '').join(' · ');
      if(/appuntament[oi]? (fissat|pres)|preso appuntamento|incontro fissat|fissato (un )?incontro/i.test(t)) return;
      const nr = tel.filter(x => x.esito === 'non_risponde' || /non risponde|non raggiungibil|occupato/i.test(x.testo || '')).length;
      const parlato = tel.some(x => x.esito === 'parlato');
      const tipo = this.RX.mailing.test(t) ? 'mailing' : this.RX.barriera.test(t) ? 'barriera'
        : (this.RX.filtro.test(t) || tel.some(x => x.esito === 'segreteria')) && !/disponibil/i.test(t) ? 'filtro'
        : nr >= 2 && !parlato ? 'irraggiungibile' : '';
      if(tipo) out.push({c, tipo, t:t.slice(-160)});
    });
    return out;
  },
  apri(){
    const L = this.candidati(); this._L = L;
    const op = Object.entries(this.TIPI).map(([k, v]) => [k, v[0]]).concat([['mailing', '📧 Solo mailing']]);
    modale(`<h3>🎯 Da intercettare tramite altri · 📧 Solo mailing</h3>
      <p class="cl-origine">Chi hai già sentito ma non hai raggiunto o ti ha messo una barriera. Spunta, scegli il tipo e (se vuoi) tramite chi riprovare:
        escono dalle loro liste ed entrano in «${this.LISTA}» (con la data di riprova) o in «${this.MAILING}».</p>
      ${L.length ? `<div class="tab-scroll" style="max-height:55vh"><table class="tabdati" style="font-size:12px"><thead><tr><th></th><th>Contatto</th><th>Tipo</th><th>Tramite</th><th>Dalle note</th></tr></thead><tbody>
        ${L.map((x, i) => `<tr><td><input type="checkbox" class="ic-sel" data-i="${i}" checked></td>
          <td><b>${U.esc(x.c.nome)}</b><br><small>${U.esc((x.c.listeLavoro || []).join(', ') || '—')}</small></td>
          <td><select class="ic-tipo" data-i="${i}">${op.map(([k, t]) => `<option value="${k}" ${k === x.tipo ? 'selected' : ''}>${t}</option>`).join('')}</select></td>
          <td><input class="ic-tramite" data-i="${i}" placeholder="es. segretaria, collega…" style="min-width:140px"></td>
          <td><small class="cl-origine">«${U.esc(x.t)}»</small></td></tr>`).join('')}</tbody></table></div>` : '<p>Nessun candidato.</p>'}
      <div class="azioni">${L.length ? '<button class="b primario" onclick="Intercetta.applica()">Sposta gli spuntati</button>' : ''}<button class="b fantasma" onclick="chiudiModale()">Chiudi</button></div>`);
  },
  async applica(){
    let n = 0;
    document.querySelectorAll('.ic-sel:checked').forEach(x => {
      const i = +x.dataset.i, it = this._L[i];
      const tipo = document.querySelector('.ic-tipo[data-i="' + i + '"]').value, tr = document.querySelector('.ic-tramite[data-i="' + i + '"]').value;
      this.metti(it.c.id, tipo, tr, true); n++;
    });
    await API.post('/clienti', {clienti:STATO.clienti});
    avviso('🎯 ' + n + ' contatti spostati', 'ok'); chiudiModale(); vaiA('clienti', true);
  },
  /* punto 3: scheda «Ponte» — chi può aprire la porta */
  ponte(c){
    const l = Clienti.luogo(c) || {}, zona = (l.zona || '').toLowerCase(), cap = (c.cap || (c.indirizzo || '').match(/\b80\d{3}\b/) || [''])[0];
    const studio = (c.studio || '').toLowerCase().trim();
    const tel = n => (n || '').replace(/\D/g, '').slice(-9);
    const p = [];
    STATO.clienti.forEach(x => {
      if(x.id === c.id || x.cestino || this.parcheggiato(x)) return;
      const lx = Clienti.luogo(x) || {}, capx = (x.cap || (x.indirizzo || '').match(/\b80\d{3}\b/) || [''])[0];
      let perche = '';
      if(x.amministratoreId === c.id) perche = 'condominio che gestisce (consiglieri, condòmini)';
      else if(studio && (x.studio || '').toLowerCase().trim() === studio) perche = 'stesso studio';
      else if(c.presentatoDa === x.id || x.presentatoDa === c.id) perche = 've li siete presentati';
      else if((x.delibere || []).length && ((zona && (lx.zona || '').toLowerCase() === zona) || (cap && capx === cap))) perche = 'cliente con delibere nella stessa zona';
      else if(x.ottimoPotenziale && ((zona && (lx.zona || '').toLowerCase() === zona) || (cap && capx === cap))) perche = 'ottimo potenziale nella stessa zona';
      else if(['tecnico', 'avvocato'].includes(Clienti.tipoSoggetto(x)) && cap && capx === cap) perche = Clienti.tipoSoggetto(x) + ' nella stessa zona';
      if(perche) p.push({x, perche});
    });
    const ord = ['condominio che gestisce (consiglieri, condòmini)', 'stesso studio', 've li siete presentati', 'cliente con delibere nella stessa zona', 'ottimo potenziale nella stessa zona'];
    return p.sort((a, b) => (ord.indexOf(a.perche) + 99) % 99 - (ord.indexOf(b.perche) + 99) % 99).slice(0, 6);
  },
  box(c){
    if(c.soloMailing) return `<div class="box" style="border:2px solid #002D72;border-radius:10px;padding:8px 12px;margin:8px 0">📧 <b>Solo mailing list</b> dal ${U.data(c.soloMailing.data)} · niente telefonate
      · era in: ${U.esc((c.soloMailing.dalleListe || []).join(', ') || '—')} <button class="b piccolo" onclick="Intercetta.rientra('${c.id}')">↺ Rimetti nelle liste</button></div>`;
    if(!c.intercettare) return `<p><button class="b piccolo fantasma" onclick="Intercetta.metti('${c.id}')">🎯 Da intercettare tramite altri / 📧 solo mailing</button></p>`;
    const k = c.intercettare, P = this.ponte(c);
    return `<div class="box" style="border:2px solid #002D72;border-radius:10px;padding:8px 12px;margin:8px 0;background:#fffef2">
      🎯 <b>Da intercettare tramite altri</b> · ${U.esc((this.TIPI[k.tipo] || [''])[0])} dal ${U.data(k.data)}${k.tramite ? ' · tramite <b>' + U.esc(k.tramite) + '</b>' : ''}
      <br>⏰ Riprova il <b>${U.data(k.riprova)}</b> · ${U.esc(k.come || '')}
      <br><small class="cl-origine">era in: ${U.esc((k.dalleListe || []).join(', ') || '—')}</small>
      <div style="margin-top:6px"><b>🌉 Ponte · chi può aprire la porta</b>${P.length ? `<ul style="margin:4px 0">${P.map(y => `<li><a href="#" onclick="Clienti.apri('${y.x.id}');return false">${U.esc(y.x.nome)}</a>
        <small>· ${U.esc(y.perche)}${y.x.telefono ? ' · ' + U.esc(y.x.telefono) : ''}</small></li>`).join('')}</ul>` : '<br><small class="cl-origine">nessun contatto vicino trovato in VinS: chiedi ai clienti della zona o in rubrica</small>'}</div>
      <button class="b piccolo" onclick="Intercetta.rientra('${c.id}')">↺ Rimetti nelle liste</button></div>`;
  },
  /* punto 5: in un incontro riuscito, 3 nomi della lista nella stessa zona da chiedere */
  daChiedere(c){
    const l = Clienti.luogo(c) || {}, z = (l.zona || '').toLowerCase(), cap = (c.cap || (c.indirizzo || '').match(/\b80\d{3}\b/) || [''])[0];
    return STATO.clienti.filter(x => x.intercettare && x.id !== c.id && (((Clienti.luogo(x) || {}).zona || '').toLowerCase() === z && z
      || (cap && (x.cap || (x.indirizzo || '').match(/\b80\d{3}\b/) || [''])[0] === cap))).slice(0, 3);
  },
};
