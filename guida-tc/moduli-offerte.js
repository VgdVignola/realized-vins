/* Compilatore di offerte economiche (M-COM-4) — dentro Preventivi e listini.
   L'offerta nasce dallo stampo di un'offerta vera: impaginato identico. Le lavorazioni vengono
   dalla libreria dei cicli tecnici (knowledge-base/cicli-tecnici), gli importi li metti tu,
   condizioni generali, riferimenti normativi e privacy vengono dai modelli versionati
   (scheda «Condizioni e privacy»): nessun testo legale è scritto da un modello linguistico.
   Vincenzo Arch. Vignola — Scheda VgdV per Realized */

const Offerte = {
  d:null, o:null, vista:'elenco', timer:null, esito:null,
  CHIAVE:'offerta-bozza',

  async carica(){
    try { this.d = await API.get('/offerte'); } catch(e){ this.d = {errore:'Server non raggiungibile'}; }
    try { this.bozze = (await API.get('/offerte/bozze')).bozze || []; } catch(e){ this.bozze = []; }
    try { this.kat = await API.get('/catalogo'); } catch(e){ this.kat = {lavorazioni:[], parametri:{}, materiali:[]}; }
    try { this.commerciali = (await API.get('/commerciali')).commerciali || []; } catch(e){ this.commerciali = []; }
    if(!this.o){ try { this.o = JSON.parse(localStorage.getItem(this.CHIAVE) || 'null'); } catch(e){ this.o = null; } }
  },

  memorizza(){
    try { localStorage.setItem(this.CHIAVE, JSON.stringify(this.o)); } catch(e){}
    if(!this.o) return;
    if(!this.o.id) this.o.id = 'of-' + U.id();
    const el = document.getElementById('of-salvata'); if(el) el.textContent = 'salvo…';
    clearTimeout(this.tSalva);
    this.tSalva = setTimeout(() => this.salvaServer(), 900);
  },
  async salvaServer(){
    if(!this.o) return;
    const r = await API.post('/offerte/bozza', {bozza:this.o}).catch(() => null);
    const el = document.getElementById('of-salvata');
    if(!r || r.errore){ if(el) el.textContent = '⚠ non salvata sul server (resta in questo browser)'; return; }
    this.o.salvata = r.salvata;
    if(el) el.textContent = '✓ salvata alle ' + r.salvata.slice(11, 16);
  },
  // v3.52.0 — riprendi le modifiche fatte a mano nel Word dell'offerta (stessa finestra del sopralluogo)
  async riprendiWord(){
    if(!this.o || !this.o.id) return avviso('Salva prima la bozza', 'err');
    const r = await API.post('/offerte/word', {id:this.o.id}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    if(!(r.modifiche || []).length) return avviso('Riletto alle ' + r.letto + ' (salvato ' + r.salvato + '): nessuna differenza tra il Word e la bozza' + (r.apertoInWord ? ' · ⚠ il Word è ancora aperto: salva e riprova' : ''), r.apertoInWord ? 'err' : 'ok');
    const id = this.o.id;
    Sopralluoghi._applica = tags => API.post('/offerte/word', {id, tags, applica:true});
    Sopralluoghi._dopo = res => { if(res.nonApplicate && res.nonApplicate.length) avviso('Non ripresi: ' + res.nonApplicate.join('; '), 'err'); this.riprendiBozza(id); };
    Sopralluoghi.finestraModifiche(r, r.modifiche, 'Le modifiche scelte tornano nella bozza dell’offerta (titoli, fasi, importi 💶, condizioni particolari). La «Verifica preliminare di fattibilità» non si riprende mai. gestionale resta la fonte: correggi anche lì gli importi.');
  },
  async riprendiBozza(id){
    const r = await API.get('/offerte/bozza?id=' + encodeURIComponent(id)).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    this.o = r.bozza; this.esito = null;
    try { localStorage.setItem(this.CHIAVE, JSON.stringify(this.o)); } catch(e){}
    this.vista = 'editor'; vaiA('preventivi');
  },
  async togliBozza(id){
    if(!confirm('Togliere questa bozza dall’elenco? (va nel cestino delle bozze)')) return;
    await API.post('/offerte/bozza/togli', {id});
    if(this.o && this.o.id === id){ this.o = null; try { localStorage.removeItem(this.CHIAVE); } catch(e){} }
    vaiA('preventivi');
  },
  q(v){ return U.esc(v == null ? '' : String(v)); },
  ciclo(t){ return ((this.d.cicli || {}).cicli || []).find(c => c.titolo === t); },
  // testo legale di base: quello del modello scelto (Vins1 ha i suoi), altrimenti quello in vigore
  inVigore(tipo){
    const m = (((this.d || {}).stampi || {}).modelli || []).find(x => x.id === (this.o || {}).modello);
    return ((m || {}).versioni || {})[tipo] || (this.d.modelli.in_vigore || {})[tipo] || '';
  },
  versione(id){ return (this.d.modelli.versioni || []).find(v => v.id === id) || null; },

  /* ------------------------------------------------------------ elenco */
  pagina(){
    if(!this.d || this.d.errore) return `<div class="vuoto-msg">${U.esc((this.d || {}).errore || 'Caricamento…')}</div>`;
    if(this.vista === 'editor' && this.o) return this.editor();
    const m = this.d.modelli, mancano = Object.keys(m.tipi).filter(t => !m.in_vigore[t]);
    const el = this.d.elenco || [];
    return `
      <p class="occhiello">L'offerta economica si compone dalle <b>lavorazioni</b> (cicli ricavati da ${this.q((this.d.cicli || {}).offerte || 0)} offerte),
        con i tuoi importi a corpo, e dai <b>testi legali in vigore</b>. Esce un .docx identico alle offerte di Albert.</p>
      ${!m.stampo || mancano.length ? `<div class="box rosso"><div class="tit">Prima di iniziare</div>
        <p>${!m.stampo ? 'Manca lo stampo dell\'offerta. ' : ''}${mancano.length ? 'Mancano i testi: ' + mancano.map(t => U.esc(m.tipi[t])).join(', ') + '. ' : ''}
        Vai su <a href="#" onclick="PrevListini.scheda='modelli';vaiA('preventivi');return false">Condizioni e privacy</a>.</p></div>` : ''}
      <div class="azioni" style="margin-top:0">
        <button class="b primario" onclick="Offerte.nuova()">+ Nuova offerta</button>
        ${this.o ? `<button class="b" onclick="Offerte.vista='editor';vaiA('preventivi')">Riprendi la bozza${this.o.cliente && this.o.cliente.nome ? ' · ' + this.q(this.o.cliente.nome) : ''}</button>` : ''}
      </div>
      ${(this.bozze || []).length ? `<h3>Bozze salvate <small class="cl-origine">si salvano da sole mentre scrivi</small></h3>
        <div class="tab-scroll"><table class="tabdati"><thead><tr><th>Salvata</th><th>Cliente e palazzo</th><th>Lavorazioni</th><th></th></tr></thead><tbody>
        ${this.bozze.map(b => `<tr><td><small>${this.q((b.salvata || '').replace('T', ' ').slice(0, 16))}</small>${b.sopralluogoId ? '<br><small class="cl-origine">' + this.q(b.sopralluogoId) + '</small>' : ''}</td>
          <td><b>${this.q(b.cliente || '—')}</b><br><small class="cl-origine">${this.q(b.indirizzo)}</small></td>
          <td><small>${b.lavorazioni.filter(Boolean).map(l => this.q(l.charAt(0) + l.slice(1).toLowerCase())).join(' · ')}</small></td>
          <td style="white-space:nowrap"><button class="b piccolo primario" onclick="Offerte.riprendiBozza('${this.q(b.id)}')">Riprendi</button>
            <button class="b piccolo fantasma" onclick="Offerte.togliBozza('${this.q(b.id)}')">Togli</button></td></tr>`).join('')}</tbody></table></div>
        <h3>Offerte generate</h3>` : ''}
      ${el.length ? `<div class="tab-scroll"><table class="tabdati"><thead><tr><th>Generata</th><th>Cliente e palazzo</th><th>Lavorazioni</th>
        <th>Prot.</th><th class="num">Complessivo</th><th></th></tr></thead><tbody>
        ${el.map(x => `<tr><td><small>${this.q((x.generata || '').replace('T', ' ').slice(0, 16))}</small></td>
          <td><b>${this.q(x.cliente)}</b><br><small class="cl-origine">${this.q(x.indirizzo)}</small></td>
          <td><small>${x.lavorazioni.map(l => this.q(l.charAt(0) + l.slice(1).toLowerCase())).join(' · ')}</small></td>
          <td><small>${this.q(x.protocollo || '—')}</small></td>
          <td class="num">${U.euro2 ? U.euro2(x.totale) : U.euro(x.totale)}</td>
          <td style="white-space:nowrap"><button class="b piccolo" onclick="Offerte.apriFile(${U.esc(JSON.stringify(x.file))})">Apri</button>
            <button class="b piccolo fantasma" onclick="Offerte.duplica(${U.esc(JSON.stringify(x.json))})" title="Nuova revisione partendo da questa">Riprendi</button>
            <button class="b piccolo pericolo" onclick="Offerte.cancella(${U.esc(JSON.stringify(x.json))}, ${U.esc(JSON.stringify(x.nome))})" title="Sposta l’offerta nel cestino della sua cartella">Cancella</button></td></tr>`).join('')}
        </tbody></table></div>` : '<div class="vuoto-msg">Nessuna offerta generata ancora.</div>'}`;
  },

  nuova(){
    // la bozza in corso resta salvata sul server: si riprende dall'elenco «Bozze salvate»
    const allest = this.voceDaCiclo('ALLESTIMENTO CANTIERE');
    this.o = {id:'of-' + U.id(), cliente:{}, destinatario:{}, praticaId:'', protocollo:'', data:U.oggi(), luogo:'NAPOLI',
      voci: allest ? [allest] : [], pagamento:'', inizio:'Da concordarsi', durata:'60 giorni dalla sua emissione;',
      versioni:{}, escludiClausole:[]};
    this.esito = null; this.memorizza(); this.vista = 'editor'; vaiA('preventivi');
  },

  async duplica(json){
    const r = await API.get('/offerte/apri?json=' + encodeURIComponent(json));
    if(r.errore) return avviso(r.errore, 'err');
    const o = r.offerta;
    ['generata', 'versioniUsate', 'totali', 'file', 'semaforo', 'fotoSopralluogo'].forEach(k => delete o[k]);
    o.id = 'of-' + U.id();
    o.voci = (o.voci || []).map(v => v.righe ? v : this.righeDa(v));
    o.data = U.oggi(); o.versioni = {};
    this.o = o; this.esito = null; this.memorizza(); this.vista = 'editor'; vaiA('preventivi');
  },

  async cancella(json, nome){
    if(!confirm('Cancellare questa offerta?\n\n' + nome + '\n\nIl Word e i suoi dati vanno nella cartella «_cestino» accanto: se serve si recuperano da lì.')) return;
    const r = await API.post('/offerte/cancella', {json}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Offerta spostata nel cestino', 'ok');
    await this.carica(); vaiA('preventivi');
  },

  apriFile(percorso){ API.post('/apri', {percorso}).then(r => r.errore && avviso(r.errore, 'err')); },

  /* ------------------------------------------------------ lavorazioni */
  /* voce sempre presente: calo dei rifiuti e trasporto a discarica, anche a 0 («pari a 0») */
  DISCARICA:'CALO DEI RIFIUTI E TRASPORTO A DISCARICA',
  voceDiscarica(){
    return {titolo:this.DISCARICA, importo:'0', fissa:true, righe:[
      {testo:'Tiro in basso dei materiali e smaltimento presso discariche autorizzate;', on:true, tipo:true, lib:true},
      {testo:'Smaltimento dei materiali di risulta presso le discariche autorizzate;', on:false, tipo:false, lib:true}]};
  },
  /* elenco «Aggiungi una lavorazione» per macrocategoria › sottocategoria (CATALOGO-LAVORAZIONI.md) */
  opzioniLavorazioni(lista){
    const nome = x => this.q(x.titolo.charAt(0) + x.titolo.slice(1).toLowerCase()) +
      ` (${x.mio ? 'ciclo tuo' : x.offerte ? x.offerte + ' offerte' : 'catalogo'}${x.unita ? ' · ' + x.unita : ''}${x.fasi.some(f => f.bozza) ? ' · fasi in bozza' : ''})`;
    const gruppi = {};
    lista.forEach(x => { const g = x.macro ? x.macro + ' › ' + x.sotto : 'Altre lavorazioni'; (gruppi[g] = gruppi[g] || []).push(x); });
    return Object.entries(gruppi).map(([g, xs]) => `<optgroup label="${this.q(g)}">${xs.map(x => `<option value="${this.q(x.titolo)}">${nome(x)}</option>`).join('')}</optgroup>`).join('');
  },

  /* ---------------- Calcolo: costi e prezzi per lavorazione (sostituisce il file xlsx) ----------------
     stesse formule del calcolatore v1.0: quantità (mq = ml × larghezza) · fusti per eccesso · giorni squadra
     per eccesso a ½ · prezzo a misura × difficoltà (il margine non si calcola: decisione di Vincenzo 29/09/2026) */
  lav(titolo){ return ((this.kat || {}).lavorazioni || []).find(x => x.titolo === (titolo || '').trim().toUpperCase()); },
  n(x){ const v = this.num(x); return v == null ? 0 : v; },
  /* costi e prezzi della manodopera per questa offerta: di base dai Parametri del catalogo (costo operaio al giorno ÷ ore) */
  par(){
    const P = (this.kat || {}).parametri || {}, c = (this.o || {}).calcPar || {};
    const ore = this.n(c.ore) || 8, pers = this.n(c.persone) || this.n(P.persone) || 2;
    const costoOra = this.n(c.costoOra) || (this.n(P.costoOperaio) / ore);
    const prezzoOra = this.n(c.prezzoOra) || (this.n(P.prezzoSquadra) ? this.n(P.prezzoSquadra) / pers / ore : costoOra);
    return {ore, pers, costoOra, prezzoOra, sqC:costoOra * ore * pers, sqP:prezzoOra * ore * pers,
      ancP:this.n(P.prezzoAncoraggio), ancC:this.n(P.costoAncoraggio)};
  },
  parSet(k, val){ this.o.calcPar = Object.assign({}, this.o.calcPar, {[k]:val}); this.dopoCalcolo(); },
  calcola(v){
    const l = this.lav(v.titolo) || {}, c = v.calc || {}, X = this.par(), d = this.n(c.diff) || 1;
    const dato = (k, base) => c[k] !== undefined && c[k] !== '' ? this.n(c[k]) : base;
    if((l.calcolo || '') === 'nessuno' || /^VERIFICA PRELIMINARE/.test((v.titolo || '').toUpperCase())) return null;
    if((l.calcolo || '').startsWith('ancoraggi') || /^ALLESTIMENTO/.test((v.titolo || '').toUpperCase())){
      const na = this.n(c.a), pa = dato('p', X.ancP), ca = dato('cu', X.ancC || pa);
      const giorni = dato('g', 0), prezzo = na * pa * d + giorni * X.sqP, costo = na * ca * d + giorni * X.sqC;
      // v1.181.2 — il conto in chiaro e gli avvisi sotto la riga
      const avv = [];
      if(!na) avv.push('manca il numero di ancoraggi');
      if(na && !pa) avv.push('prezzo per ancoraggio a 0 (listino: ' + X.ancP + ' €): cancella il valore per usare il listino');
      if(giorni) avv.push('le giornate dell’allestimento sono già nel prezzo per ancoraggio: lascia Giorni vuoto, salvo casi particolari');
      const conto = na + ' anc. × ' + pa + ' €' + (d !== 1 ? ' × diff. ' + d : '') + (giorni ? ' + ' + giorni + ' g × ' + X.sqP + ' €' : '') + ' = ' + Math.round(prezzo * 100) / 100 + ' €';
      return {tipo:'ancoraggi', unita:'ancoraggi', quantita:na, fusti:0, giorni, pUnita:pa, cUnita:ca, costo, prezzo, conto, avv};
    }
    const unita = c.u || l.unita || v.unita || '';
    const quantita = unita === 'mq' ? this.n(c.a) * this.n(c.b) : this.n(c.a);
    const f = l.fusto || {}, fusti = this.n(f.copertura) > 0 ? Math.ceil(quantita / this.n(f.copertura)) : 0;
    const mat = (l.materiali || []).reduce((t, m) => { const x = ((this.kat || {}).materiali || []).find(y => y.nome.split(' (')[0] === m.nome); return t + (x && x.costoUnita ? x.costoUnita * (m.coefficiente || 1) : 0); }, 0);
    const cUnita = dato('cu', mat + this.n(l.costoExtra));
    const resa = dato('r', this.n(l.resa));
    const giorni = dato('g', resa > 0 ? Math.ceil(quantita / resa * d * 2) / 2 : 0);
    const pUnita = dato('p', this.n(l.prezzo));
    const costo = quantita * cUnita + fusti * this.n(f.costo) + giorni * X.sqC;
    const prezzo = fusti * this.n(f.prezzo) + giorni * X.sqP + quantita * pUnita * d;
    const avv = [];
    const suolo = /SUOLO PUBBLICO/.test((v.titolo || '').toUpperCase());
    if(!quantita && (giorni || pUnita)) avv.push(unita === 'mq' ? 'quantità 0: scrivi ml × m (servono tutte e due le misure)' : 'quantità 0: scrivi la misura');
    if(!quantita && giorni) avv.push(giorni + ' g di squadra conteggiati senza quantità');
    if(suolo) avv.push('il suolo pubblico lo paga il cliente al Comune (circa 120 €/giorno, da verificare): nell’offerta resta l’assistenza, importo «pari a 0» o a corpo');
    else if(quantita && !pUnita && !giorni) avv.push((l && l.prezzo == null ? 'prezzo non a listino (RICHIEDERE A RC)' : 'né prezzo né giorni') + ': scrivi il «Prezzo €/u», oppure Resa/g o Giorni se è lavoro di squadra — ora vale 0 €');
    const pz = [];
    if(quantita && pUnita) pz.push(Math.round(quantita * 100) / 100 + ' ' + unita + ' × ' + pUnita + ' €' + (d !== 1 ? ' × diff. ' + d : ''));
    if(giorni) pz.push(giorni + ' g × ' + X.sqP + ' €' + (resa && !c.g ? ' (' + Math.round(quantita * 100) / 100 + ' ÷ ' + resa + '/g' + (d !== 1 ? ' × ' + d : '') + ', per eccesso a ½)' : ''));
    if(fusti) pz.push(fusti + ' fusti × ' + this.n(f.prezzo) + ' €');
    const conto = (pz.join(' + ') || '0') + ' = ' + Math.round(prezzo * 100) / 100 + ' €';
    return {tipo:'misura', unita, quantita, fusti, giorni, resa, pUnita, cUnita, costo, prezzo, conto, avv};
  },
  calcSet(i, k, val){ const v = this.o.voci[i]; v.calc = Object.assign({}, v.calc, {[k]:val}); this.dopoCalcolo(); },
  /* gli importi delle voci seguono il calcolo, tranne quelli scritti a mano */
  dopoCalcolo(){
    this.o.voci.forEach((v, i) => {
      const r = this.calcola(v); if(!r || v.importoManuale) return;
      v.importo = r.prezzo ? String(Math.round(r.prezzo)) : '';
      const el = document.getElementById('of-imp-' + i); if(el) el.value = '€ ' + Math.round(this.num(v.importo)).toLocaleString('it-IT', {useGrouping:'always'});
      const t = document.getElementById('of-dal-' + i); if(t) t.outerHTML = this.rigaDalCalcolo(v, i);
    });
    this.pagamentoDiBase(this.o);
    this.memorizza(); this.pianifica();
    const el = document.getElementById('of-calc'); if(el) el.outerHTML = this.sezioneCalcolo();
  },
  rigaDalCalcolo(v, i){
    const r = this.calcola(v); if(!r) return '';
    const e = x => Math.round(x).toLocaleString('it-IT');
    return `<small class="cl-origine" id="of-dal-${i}">${r.quantita ? `📐 ${e(r.quantita)} ${this.q(r.unita)}${r.giorni ? ' · ' + r.giorni + ' g squadra' : ''} · prezzo ${e(r.prezzo)} € · costo ${e(r.costo)} €` : '📐 Quantità, costi e prezzi si scrivono in <b>2b · Calcolo</b> qui sotto'}
      ${v.importoManuale ? ` · <b>importo scritto a mano</b> <a href="#" onclick="Offerte.o.voci[${i}].importoManuale=false;Offerte.dopoCalcolo();return false">↺ usa il calcolo</a>` : ''}</small>`;
  },
  usaCalcolo(i){ this.o.voci[i].importoManuale = false; this.dopoCalcolo(); },
  usaTuttoCalcolo(){ this.o.voci.forEach(v => v.importoManuale = false); this.dopoCalcolo(); },
  /* riepilogo economico dell'offerta: listino, sconto (sezione 3), 3% sicurezza e costo (niente margine) */
  riepilogoCalcolo(costo){
    const o = this.o, X = this.par(), op = this.opere(o), x = this.scontati(o), lav = x ? x.lavori : op;
    if(!op) return '';
    const e = n => '€ ' + (Math.round(n * 100) / 100).toLocaleString('it-IT', {minimumFractionDigits:2, maximumFractionDigits:2, useGrouping:'always'});
    return `<table class="of-calc-riep"><tbody>
      <tr><td>Importo dei lavori ${x ? 'a listino' : ''} <small>(somma delle voci)</small></td><td class="num">${e(op)}</td></tr>
      ${x ? `<tr class="of-riep-sc"><td>Sconto <small>(${x.pct.toFixed(1).replace('.', ',')}% · si cambia in «3 · Condizioni»)</small></td><td class="num">− ${e(x.sconto)}</td></tr>
        <tr class="of-riep-sc"><td><b>Lavori scontati</b></td><td class="num"><b>${e(lav)}</b></td></tr>` : ''}
      <tr><td>3% oneri della sicurezza ${x ? 'sui lavori scontati' : ''} <small>(non si sconta)</small></td><td class="num">${e(lav * 0.03)}</td></tr>
      <tr><td><b>Totale offerta</b> <small>+ IVA</small></td><td class="num"><b>${e(lav * 1.03)}</b></td></tr>
      <tr><td>Costo stimato</td><td class="num">${e(costo)}</td></tr>
    </tbody></table>`;
  },
  sezioneCalcolo(){
    const kat = this.kat || {}, X = this.par(), cp = (this.o || {}).calcPar || {};
    const e = x => (Math.round(x * 100) / 100).toLocaleString('it-IT', {minimumFractionDigits:2, maximumFractionDigits:2});
    if(kat.errore) return `<div class="scheda" id="of-calc"><h3 class="of-h">2b · Calcolo</h3><p class="cl-origine">${this.q(kat.errore)}</p></div>`;
    const inp = (i, k, val, ph, w, tit) => `<input type="text" style="width:${w || 64}px" value="${this.q(val == null ? '' : val)}" placeholder="${this.q(ph)}" title="${this.q(tit || '')}" onchange="Offerte.calcSet(${i},'${k}',this.value)">`;
    const pin = (k, ph, tit) => `<label class="of-calc-par">${tit}<input type="text" value="${this.q(cp[k] == null ? '' : cp[k])}" placeholder="${this.q(ph)}" onchange="Offerte.parSet('${k}',this.value)"></label>`;
    let tc = 0, tp = 0, tg = 0, vuoti = 0;
    const righe = this.o.voci.map((v, i) => {
      const r = this.calcola(v); if(!r) return '';
      const c = v.calc || {}, l = this.lav(v.titolo), anc = r.tipo === 'ancoraggi';
      tc += r.costo; tp += r.prezzo; tg += r.giorni || 0;
      if(!anc && !r.pUnita && !r.giorni) vuoti++;
      const mis = anc ? `${inp(i, 'a', c.a, 'n.', 50, 'Numero di ancoraggi')} <small>anc.</small>`
        : `${inp(i, 'a', c.a, r.unita === 'mq' ? 'ml' : (r.unita || 'n.'), 56)}${r.unita === 'mq' ? ' × ' + inp(i, 'b', c.b, 'm', 46, 'Larghezza / altezza in metri') : ''} <small>${this.q(r.unita || '')}</small>`;
      return `<tr>
        <td><b>${this.q((v.titolo || '').charAt(0) + (v.titolo || '').slice(1).toLowerCase() || '—')}</b>${l ? '' : '<br><small class="cl-origine">non nel catalogo</small>'}${v.importoManuale ? '<br><small class="of-calc-sotto">importo scritto a mano</small>' : ''}
</td>
        <td>${mis}</td><td class="num">${e(r.quantita)}</td>
        <td>${inp(i, 'diff', c.diff, '1', 40, 'Difficoltà 0,1–3')}</td>
        <td>${inp(i, 'cu', c.cu, e(r.cUnita), 62, anc ? 'Costo interno per ancoraggio' : 'Costo materiali e altro per unità')}</td>
        <td>${inp(i, 'p', c.p, e(r.pUnita), 62, anc ? 'Prezzo per ancoraggio' : 'Prezzo al cliente per unità (oltre alla manodopera)')}</td>
        <td>${anc ? '' : inp(i, 'r', c.r, r.resa ? String(r.resa) : '—', 46, 'Resa della squadra: unità al giorno')}</td>
        <td>${inp(i, 'g', c.g, r.giorni ? String(r.giorni) : '0', 44, 'Giorni di squadra: calcolati dalla resa, o scrivili tu')}</td>
        <td class="num">${e(r.costo)}</td><td class="num"><b>${e(r.prezzo)}</b></td></tr>
      <tr class="of-conto-riga"><td colspan="10"><small class="of-conto" title="Come è calcolato il prezzo">🧮 ${this.q(r.conto)}</small>${(r.avv || []).map(a => ` <small class="of-avv">· ⚠ ${this.q(a)}</small>`).join('')}</td></tr>`;
    }).join('');
    return `<div class="scheda of-calc" id="of-calc"><h3 class="of-h">2b · Calcolo lavorazioni <small class="cl-origine">quantità, costi e prezzi · catalogo v${this.q(kat.versione || '')}</small></h3>
      <p class="cl-origine" style="margin-top:-4px">Qui si scrivono misure, costi e prezzi: l’importo di ogni voce in «2 · Lavorazioni» si compila da solo con il prezzo calcolato.
        I valori grigi vengono dal <a href="#" onclick="Offerte.apriFile(${U.esc(JSON.stringify(kat.file || ''))});return false">catalogo</a>; scrivendoci sopra valgono per questa offerta.</p>
      <div class="of-calc-pars"><b>Manodopera</b>
        ${pin('costoOra', e(X.costoOra), 'Costo €/ora operaio')}${pin('prezzoOra', e(X.prezzoOra), 'Prezzo €/ora al cliente')}
        ${pin('persone', String(X.pers), 'Operai in squadra')}${pin('ore', String(X.ore), 'Ore al giorno')}
        <small class="cl-origine">= giornata squadra: costo ${e(X.sqC)} € · prezzo ${e(X.sqP)} €</small></div>
      <div class="tabella-scorre"><table class="of-calc-t"><thead><tr><th>Lavorazione</th><th>Misure</th><th>Q.tà</th><th>Diff.</th><th>Costo €/u</th><th>Prezzo €/u</th><th>Resa/g</th><th>Giorni</th><th>Costo €</th><th>Prezzo €</th></tr></thead>
      <tbody>${righe}</tbody>
      <tfoot><tr><td colspan="7"><b>Totale</b></td><td class="num">${tg || ''}</td><td class="num">${e(tc)}</td><td class="num"><b>${e(tp)}</b></td></tr></tfoot></table></div>
      ${this.riepilogoCalcolo(tc)}
      <p class="cl-origine">${vuoti ? vuoti + ' lavorazioni senza prezzo né giorni' : ''}${(() => { const n = this.o.voci.map(v => this.calcola(v)).filter(r => r && (r.avv || []).length).length; return n ? ' · <b style="color:#c0392b">⚠ ' + n + ' righe da controllare</b> (vedi sotto ogni lavorazione)' : ''; })()}
        ${this.o.voci.some(v => v.importoManuale) ? ` · <a href="#" onclick="Offerte.usaTuttoCalcolo();return false">↺ riporta tutti gli importi al calcolo</a>` : ''}</p></div>`;
  },

  /* prima lavorazione sempre l'allestimento del cantiere: se manca si aggiunge, se è più giù torna in cima */
  conAllestimento(o){
    if(!o || !Array.isArray(o.voci)) return;
    const i = o.voci.findIndex(v => (v.titolo || '').trim().toUpperCase().startsWith('ALLESTIMENTO'));
    let a = i >= 0 ? o.voci[i] : null;
    if(!a){ try { a = this.voceDaCiclo('ALLESTIMENTO CANTIERE'); } catch(e){ a = null; } }   // cicli non ancora caricati: si riprova al prossimo disegno
    if(!a) return;
    if(i >= 0) o.voci.splice(i, 1);
    a.prima = true;
    o.voci.unshift(a);
  },
  discarica(si){
    if(!si && !confirm('Togliere «Calo dei rifiuti e trasporto a discarica» da questa offerta?\nUsalo solo se il lavoro non produce rifiuti (es. smontaggio e rimontaggio persiane).')) return;
    this.o.senzaDiscarica = !si;
    this.conDiscarica(this.o);
    this.salvaEDisegna();
  },
  conDiscarica(o){
    if(!o || !Array.isArray(o.voci)) return;
    const i = o.voci.findIndex(v => (v.titolo || '').trim().toUpperCase() === this.DISCARICA);
    if(o.senzaDiscarica){ if(i >= 0) o.voci.splice(i, 1); return; }   // lavoro senza rifiuti (es. solo smontaggio persiane)
    const d = i >= 0 ? o.voci.splice(i, 1)[0] : this.voceDiscarica();
    d.fissa = true;
    o.voci.push(d);                              // sempre in fondo alle lavorazioni
  },

  /* condizione di pagamento di base per fascia (REGOLE.pagamento): si aggiorna da sola con
     il totale finché non la scrivi tu; oltre 10.000 € resta la regola del mansionario */
  oggettoAuto(o){
    const fisse = ['VERIFICA PRELIMINARE', 'ALLESTIMENTO', this.DISCARICA];
    const n = (o.voci || []).map(v => (v.titolo || '').trim()).filter(t => t && !fisse.some(f => t.toUpperCase().startsWith(f)))
      .map(t => t.charAt(0).toUpperCase() + t.slice(1).toLowerCase());
    return n.length ? 'Lavori in facciata: ' + n.join('; ') : 'es. Lavori in facciata: messa in sicurezza balconi';
  },
  opere(o){ return (o.voci || []).filter(v => !v.variante).reduce((t, v) => t + this.num(v.importo), 0); },   // le varianti non si sommano

  /* ---------------- v1.182.0 — offerta divisa in PARTI (facciate, corpi, cortili, scale…): decisioni di Vincenzo 06/10/2026
     parti scelte a mano · parti comuni ripartite a mano · casella per parte nella conferma d'ordine · pacchetto opzionale ·
     priorità (urgente / programmabile) · varianti in alternativa · stato della delibera per parte */
  TIPI_PARTE:{facciata:'Facciata', corpo:'Corpo di fabbrica', cortile:'Cortile', scala:'Vano scala', copertura:'Copertura', altro:'Altro'},
  STATI_PARTE:['proposta', 'deliberata', 'rifiutata', 'da riproporre'],
  parti(o){ return ((o || this.o).parti || []).filter(p => (p.nome || '').trim()); },
  subtotaliParti(o){
    const P = this.parti(o), ids = new Set(P.map(p => p.id)), voci = (o.voci || []);
    const comuni = voci.filter(v => !ids.has(v.parte));
    const righe = P.map(p => {
      const quota = comuni.filter(v => !v.variante).reduce((t, v) => t + this.num((v.ripartizione || {})[p.id]), 0);
      const proprie = voci.filter(v => v.parte === p.id && !v.variante).reduce((t, v) => t + this.num(v.importo), 0);
      return {p, quota, proprie, sub:quota + proprie, varianti:voci.filter(v => v.parte === p.id && v.variante).length};
    });
    const totComuni = comuni.filter(v => !v.variante).reduce((t, v) => t + this.num(v.importo), 0);
    return {righe, totComuni, residuo:totComuni - righe.reduce((t, r) => t + r.quota, 0)};
  },
  sezioneParti(o){
    const P = o.parti || [], e = x => '€ ' + Math.round(x).toLocaleString('it-IT', {useGrouping:'always'});
    const s = P.length ? this.subtotaliParti(o) : null, pac = o.pacchetto || {};
    return `<div class="scheda of-parti"><h3 class="of-h">2a · Parti del fabbricato <small class="cl-origine">facoltativo: l’offerta si divide per parte, con subtotali e una casella per parte nella conferma d’ordine</small></h3>
      ${P.map((p, k) => `<div class="sf-riga of-parte">
        <select onchange="Offerte.parteSet(${k},'tipo',this.value)">${Object.entries(this.TIPI_PARTE).map(([v, n]) => `<option value="${v}" ${p.tipo === v ? 'selected' : ''}>${n}</option>`).join('')}</select>
        <input type="text" value="${this.q(p.nome)}" placeholder="Facciata Nord" onchange="Offerte.parteSet(${k},'nome',this.value)" style="flex:1">
        <select title="Priorità di sicurezza" onchange="Offerte.parteSet(${k},'priorita',this.value)">
          ${[['', 'priorità —'], ['urgente', '🔴 urgente'], ['programmabile', '🟢 programmabile']].map(([v, n]) => `<option value="${v}" ${(p.priorita || '') === v ? 'selected' : ''}>${n}</option>`).join('')}</select>
        <select title="Stato della delibera" onchange="Offerte.parteSet(${k},'stato',this.value)">
          ${this.STATI_PARTE.map(v => `<option ${(p.stato || 'proposta') === v ? 'selected' : ''}>${v}</option>`).join('')}</select>
        <button class="b piccolo fantasma" title="Togli la parte" onclick="Offerte.parteTogli(${k})">✕</button></div>`).join('')}
      <div class="sf-riga" style="margin-top:6px;flex-wrap:wrap">
        ${['Nord', 'Sud', 'Est', 'Ovest'].map(n => `<button class="b piccolo" onclick="Offerte.parteAggiungi('facciata','Facciata ${n}')">+ Facciata ${n}</button>`).join('')}
        <button class="b piccolo fantasma" onclick="Offerte.parteAggiungi('corpo','')">+ Corpo di fabbrica</button>
        <button class="b piccolo fantasma" onclick="Offerte.parteAggiungi('cortile','Cortile')">+ Cortile</button>
        <button class="b piccolo fantasma" onclick="Offerte.parteAggiungi('scala','Vano scala')">+ Vano scala</button>
        <button class="b piccolo fantasma" onclick="Offerte.parteAggiungi('altro','')">+ Altro</button></div>
      ${s ? `<table class="tabdati" style="margin-top:10px"><thead><tr><th>Parte</th><th>Priorità</th><th>Stato</th><th class="num">Voci proprie</th><th class="num">Quota parti comuni</th><th class="num">Subtotale</th></tr></thead><tbody>
        ${s.righe.map(r => `<tr><td><b>${this.q(r.p.nome)}</b>${r.varianti ? ` <small class="cl-origine">+ ${r.varianti} variante</small>` : ''}</td><td>${{urgente:'🔴 urgente', programmabile:'🟢 programmabile'}[r.p.priorita] || '—'}</td>
          <td>${this.q(r.p.stato || 'proposta')}</td><td class="num">${e(r.proprie)}</td><td class="num">${e(r.quota)}</td><td class="num"><b>${e(r.sub)}</b></td></tr>`).join('')}
        <tr><td colspan="5">Parti comuni non ripartite <small class="cl-origine">(in conferma d’ordine come voce a sé)</small></td><td class="num ${s.residuo < -0.5 ? 'of-avv' : ''}">${e(s.residuo)}</td></tr></tbody></table>
        ${s.residuo < -0.5 ? '<p class="of-avv">⚠ Le quote ripartite superano l’importo delle parti comuni</p>' : ''}
        <p class="cl-origine">Le voci senza parte sono «parti comuni»: sotto ogni voce comune scrivi a mano la quota da ripartire su ciascuna parte (facoltativo).
          Il margine del 55% va rispettato anche sulla singola parte, se l’assemblea ne delibera una sola.</p>
        <label class="interruttore"><input type="checkbox" ${pac.attivo ? 'checked' : ''} onchange="Offerte.o.pacchetto=Object.assign({},Offerte.o.pacchetto,{attivo:this.checked});Offerte.salvaEDisegna()">
          <span>Opzione «tutte le parti insieme» nella conferma d’ordine, con sconto del</span></label>
        <input type="text" style="width:50px" value="${this.q(pac.percentuale || '')}" placeholder="5" onchange="Offerte.o.pacchetto=Object.assign({},Offerte.o.pacchetto,{percentuale:this.value});Offerte.salvaEDisegna()"> %
        <small class="cl-origine">è un’opzione che il cliente sceglie: non cambia i totali dell’offerta</small>` : ''}
    </div>`;
  },
  parteAggiungi(tipo, nome){
    nome = nome || prompt('Nome della parte (es. Corpo B, Scala A)', '') || '';
    if(!nome.trim()) return;
    (this.o.parti = this.o.parti || []).push({id:'pt-' + U.id(), tipo, nome:nome.trim(), priorita:'', stato:'proposta'});
    this.salvaEDisegna();
  },
  parteSet(k, campo, val){ this.o.parti[k][campo] = val; this.salvaEDisegna(); },
  parteTogli(k){
    const p = this.o.parti[k];
    if(!confirm('Togliere «' + p.nome + '»? Le sue voci diventano parti comuni.')) return;
    this.o.voci.forEach(v => { if(v.parte === p.id) v.parte = ''; if(v.ripartizione) delete v.ripartizione[p.id]; });
    this.o.parti.splice(k, 1); this.salvaEDisegna();
  },
  /* v1.182.2 — gli spazi ____ delle fasi si compilano dalle misure del calcolo: «per mq ____» → la quantità,
     «giorni ____» → i giorni (per il suolo pubblico: la quantità in giorni), «ml ____» → i metri lineari */
  riempiSpazi(testo, v){
    let t = String(testo || '');
    if(!/_{3,}/.test(t)) return t;
    const r = this.calcola(v); if(!r) return t;
    const f = x => (Math.round(x * 100) / 100).toLocaleString('it-IT');
    const suolo = /SUOLO PUBBLICO/.test((v.titolo || '').toUpperCase());
    const un = (r.unita || '').toLowerCase().replace('m²', 'mq');
    // solo dove l'unità scritta nella fase è la stessa del calcolo (mq con mq, ml con ml): gli altri spazi restano da scrivere
    if(r.quantita && ['mq', 'ml', 'cad'].includes(un)) t = t.replace(/\b(mq|ml|m²|cad)(\s*)_{3,}/gi, (m, u, s) => (u.toLowerCase().replace('m²', 'mq') === un ? u + s + f(r.quantita) : m));
    const gg = suolo || un === 'giorni' ? r.quantita : r.giorni;
    if(gg) t = t.replace(/\b(giorni)(\s*)_{3,}/gi, (m, u, s) => u + s + f(gg));
    return t;
  },
  compilaSpazi(){
    let n = 0;
    this.o.voci.forEach(v => (v.righe || []).forEach(r => { const x = this.riempiSpazi(r.testo, v); if(x !== r.testo){ r.testo = x; n++; } }));
    avviso(n ? n + ' fasi compilate dalle misure del calcolo: rileggile' : 'Nessuno spazio ____ compilabile: mancano le misure nel calcolo, oppure è la «porzione di ____» da scrivere a mano', n ? 'ok' : 'err');
    this.salvaEDisegna();
  },
  rigaParte(v, i){
    const P = this.parti();
    if(!P.length) return `<label class="of-variante"><input type="checkbox" ${v.variante ? 'checked' : ''} onchange="Offerte.voceSet(${i},'variante',this.checked);Offerte.salvaEDisegna()"> variante in alternativa <small class="cl-origine">(non sommata nel totale)</small></label>`;
    const ids = new Set(P.map(p => p.id)), comune = !ids.has(v.parte);
    return `<div class="sf-riga of-parte-voce"><label>Parte <select onchange="Offerte.voceSet(${i},'parte',this.value);Offerte.salvaEDisegna()">
        <option value="" ${comune ? 'selected' : ''}>parti comuni</option>${P.map(p => `<option value="${p.id}" ${v.parte === p.id ? 'selected' : ''}>${this.q(p.nome)}</option>`).join('')}</select></label>
      <label class="of-variante"><input type="checkbox" ${v.variante ? 'checked' : ''} onchange="Offerte.voceSet(${i},'variante',this.checked);Offerte.salvaEDisegna()"> variante in alternativa</label>
      ${comune && !v.variante ? `<span class="cl-origine">ripartisci a mano:</span> ${P.map(p => `<label>${this.q(p.nome)} € <input type="text" style="width:70px" value="${this.q((v.ripartizione || {})[p.id] || '')}"
          onchange="Offerte.o.voci[${i}].ripartizione=Object.assign({},Offerte.o.voci[${i}].ripartizione,{['${p.id}']:this.value});Offerte.salvaEDisegna()"></label>`).join(' ')}` : ''}</div>`;
  },
  scontati(o){
    const sc = o.sconto || {}, op = this.opere(o), v = this.num(sc.valore);
    if(!sc.attivo || !(v > 0)) return null;
    const lav = sc.modo === 'euro' ? op - v : sc.modo === 'finale' ? v : op * (1 - v / 100);
    return {opere:op, lavori:Math.round(lav * 100) / 100, sconto:Math.round((op - lav) * 100) / 100, pct:op ? (100 * (op - lav) / op) : 0};
  },
  setSconto(k, v){
    this.o.sconto = Object.assign({attivo:false, modo:'percentuale', valore:''}, this.o.sconto || {}, {[k]:v});
    this.pagamentoDiBase(this.o);
    this.salvaEDisegna();
  },
  sezioneSconto(o){
    const sc = Object.assign({attivo:false, modo:'percentuale', valore:''}, o.sconto || {}), x = this.scontati(o);
    const eu = n => n.toLocaleString('it-IT', {minimumFractionDigits:2, maximumFractionDigits:2, useGrouping:'always'});
    return `<div class="of-sconto ${sc.attivo ? 'on' : ''}">
      <label class="interruttore"><input type="checkbox" ${sc.attivo ? 'checked' : ''} onchange="Offerte.setSconto('attivo', this.checked)"> <b>Sconto sul totale</b></label>
      ${sc.attivo ? `<div class="griglia g2">
          <div class="campo"><label>Come</label><select onchange="Offerte.setSconto('modo', this.value)">
            <option value="percentuale" ${sc.modo === 'percentuale' ? 'selected' : ''}>Percentuale sul totale delle opere</option>
            <option value="euro" ${sc.modo === 'euro' ? 'selected' : ''}>Euro di sconto</option>
            <option value="finale" ${sc.modo === 'finale' ? 'selected' : ''}>Importo finale dei lavori</option></select></div>
          <div class="campo"><label>${sc.modo === 'percentuale' ? 'Sconto %' : sc.modo === 'euro' ? 'Sconto in €' : 'Importo dei lavori scontato €'}</label>
            <input type="text" inputmode="decimal" value="${this.q(sc.valore)}" onchange="Offerte.setSconto('valore', this.value)"></div></div>
        ${x ? `<p class="${x.lavori <= 0 || x.lavori >= x.opere ? 'of-err' : 'cl-origine'}">Opere € ${eu(x.opere)} → lavori scontati <b>€ ${eu(x.lavori)}</b> (sconto € ${eu(x.sconto)}, ${x.pct.toFixed(1).replace('.', ',')}%)
          + 3% sicurezza € ${eu(x.lavori * 0.03)}, che non si sconta.<br>Nell’offerta, sotto la conferma d’ordine: «SI PRECISA CHE SU QUESTA OFFERTA SI APPLICA UNO SCONTO, PERTANTO L’IMPORTO DEI LAVORI SARA’ DI ${eu(x.lavori)} + 3% + IVA.»</p>`
          : '<p class="cl-origine">Inserisci il valore dello sconto.</p>'}`
        : '<p class="cl-origine">Spento: nell’offerta non compare nessuno sconto.</p>'}</div>`;
  },
  /* v3.11.0 — condizioni di pagamento SOLO dalla tabella aziendale (REGOLE.json → condizioni_pagamento,
     fasce per importo deliberato, condizioni A/B/C) oppure il finanziamento: le chiede al server per l'importo. */
  condPag:{importo:null, opzioni:[], fascia:null},
  importoPagamento(o){
    const x = this.scontati(o), opere = x ? x.lavori : this.opere(o);
    return Math.round((opere || 0) * 1.03 * 100) / 100;
  },
  /* v3.5 (18/10/2026, Vincenzo): offerta di base 50% + 50%; sotto 1.500 € 100% a saldo. La tabella aziendale resta tra le opzioni */
  PAG_SALDO: {codice:'S', testo:'100% SALDO A FINE LAVORI', rate:[[100, 'SALDO A FINE LAVORI']]},
  regolaPag(imp){ return imp > 0 && imp < 1500 ? this.PAG_SALDO : this.PAG_5050; },
  pagamentoDiBase(o){
    if(!o) return;
    const imp = this.importoPagamento(o);
    if(!o.pagamento || o.pagamentoAuto){ const g = this.regolaPag(imp); Object.assign(o, {pagamento:g.testo, pagamentoCodice:g.codice, pagamentoAuto:true}); }
    if(!imp || (this.condPag.importo === imp && this.condPag.opzioni.length)) return;
    clearTimeout(this._tPag);
    this._tPag = setTimeout(async () => {   // la tabella aziendale serve solo per le opzioni del menu, non cambia più la scelta di base
      try { const r = await API.get('/condizioni-pagamento?importo=' + imp); this.condPag = r; } catch(e){ return; }
      const box = document.getElementById('of-pag-box');
      if(box) box.innerHTML = this.campoPagamento(o);
    }, 250);
  },
  /* v3.21.0 (15/10/2026) — senza importo (lavorazioni ancora vuote) la tabella non risponde: si propone comunque la 50% + 50% */
  PAG_5050: {codice:'A', testo:'50% ACCONTO PRE INIZIO LAVORI + 50% FINE LAVORI', rate:[[50, 'ACCONTO PRE INIZIO LAVORI'], [50, 'FINE LAVORI']]},
  opzioniPag(){ const op = (this.condPag || {}).opzioni || []; return [this.PAG_5050, this.PAG_SALDO].concat(op.filter(x => x.testo !== this.PAG_5050.testo && x.testo !== this.PAG_SALDO.testo)); },
  applicaCondizione(o){
    const op = this.opzioniPag();
    if(!op.length) return;
    const uguale = t => (t || '').replace(/\s+/g, ' ').replace(/;$/, '').trim().toUpperCase();
    const ok = op.find(x => uguale(x.testo) === uguale(o.pagamento));
    if(ok && !o.pagamentoAuto){ o.pagamentoCodice = ok.codice; return; }
    const scelta = op.find(x => x.codice === (o.pagamentoCodice || 'A')) || op[0];
    o.pagamento = scelta.testo; o.pagamentoCodice = scelta.codice; o.pagamentoAuto = scelta.codice === 'A' && !o.pagamentoScelto;
  },
  scegliPagamento(codice){
    const x = this.opzioniPag().find(y => y.codice === codice);
    if(!x) return;
    Object.assign(this.o, {pagamento:x.testo, pagamentoCodice:x.codice, pagamentoAuto:false, pagamentoScelto:true});
    const box = document.getElementById('of-pag-box'); if(box) box.innerHTML = this.campoPagamento(this.o);
    this.memorizza(); this.pianifica();
  },
  campoPagamento(o){
    const op = this.opzioniPag(), f = (this.condPag || {}).fascia;
    const nomi = {A:'Condizione A (base)', B:'Condizione B', C:'Condizione C', FIN:'Finanziamento a tasso zero'};
    const uguale = t => (t || '').replace(/\s+/g, ' ').replace(/;$/, '').trim().toUpperCase();
    const valida = op.some(x => uguale(x.testo) === uguale(o.pagamento));
    const eu = n => Number(n).toLocaleString('it-IT', {maximumFractionDigits:0});
    return `<label>Condizione di pagamento *</label>
      <select onchange="Offerte.scegliPagamento(this.value)">
        ${!valida ? '<option value="" selected>— scegli una condizione della tabella —</option>' : ''}
        ${op.map(x => `<option value="${x.codice}" ${valida && x.codice === o.pagamentoCodice ? 'selected' : ''}>${nomi[x.codice] || x.codice}: ${this.q(x.testo)}</option>`).join('')}
      </select>
      <small class="cl-origine">${f ? 'Fascia ' + (f.da > 1 ? 'da ' + eu(f.da) + ' €' : 'fino a') + (f.a ? ' a ' + eu(f.a) + ' €' : ' in su') + ' (importo con sicurezza ' + eu(this.condPag.importo) + ' €). ' : ''}
        ${(this.condPag || {}).opzioni && this.condPag.opzioni.length ? 'Solo le condizioni della tabella aziendale o il finanziamento; la base è la A e segue il totale finché non ne scegli un’altra.' : 'Importo non ancora calcolato: proposta la 50% acconto + 50% fine lavori; con le lavorazioni compaiono tutte le condizioni della fascia.'}</small>
      ${o.pagamento && !valida ? `<small class="of-err">La condizione attuale («${this.q(o.pagamento)}») non è nella tabella: scegline una.</small>` : ''}`;
  },
  scegliCommerciale(id){
    const c = (this.commerciali || []).find(x => x.id === id);
    this.o.commerciale = c ? {id:c.id, titolo:c.titolo || '', nome:c.nome, email:c.email, telefono:c.telefono, ruolo:c.ruolo} : null;
    this.salvaEDisegna();
  },

  togliDiscarica(t){
    t = t || '';
    if(/^\s*(smaltimento|tiro in basso|calo|trasporto)\b[^;]*?(discaric|a rifiuto)/i.test(t)) return '';
    [/,?\s*con relativo carico e trasporto (in|a|presso)( una| la)? (pubblica )?discarica( autorizzata)?/gi,
     /,?\s*e (relativo )?(carico e )?trasporto (in|a|presso)( una| la)? (pubblica )?discarica( autorizzata)?/gi,
     /,?\s*(calo a terra e )?successivo smaltimento/gi].forEach(rx => t = t.replace(rx, ''));
    return t.replace(/\s+([;.,])/g, '$1').trim();
  },

  voceDaCiclo(titolo){
    const c = this.ciclo(titolo);
    if(!c) return null;
    // calo e smaltimento stanno solo nella voce finale «Calo dei rifiuti e trasporto a discarica»
    const righe = c.fasi.map(f => ({testo:this.togliDiscarica(f.testo), on:!!f.tipo, tipo:!!f.tipo, offerte:f.offerte, lib:true})).filter(x => x.testo);
    return {titolo, importo:'', unita:c.unita || '', prezzo:c.prezzo || '', quantita:'', righe};
  },

  righeDa(v){  // offerta salvata senza righe: le fasi usate diventano righe accese
    const c = this.ciclo(v.titolo), usate = v.fasi || [];
    const righe = (c ? c.fasi : []).map(f => ({testo:f.testo, on:false, tipo:!!f.tipo, offerte:f.offerte, lib:true}));
    usate.forEach(t => {
      const r = righe.find(x => !x.on && x.testo.split(/_{3,}/)[0] && t.startsWith(x.testo.split(/_{3,}/)[0]));
      if(r){ r.on = true; r.testo = t; } else righe.push({testo:t, on:true, lib:false});
    });
    return {titolo:v.titolo, importo:v.importo, righe};
  },

  aggiungi(){
    const t = document.getElementById('of-ciclo').value;
    if(!t) return;
    const v = t === '__libera' ? {titolo:'', importo:'', righe:[{testo:'', on:true, lib:false}]} : this.voceDaCiclo(t);
    this.o.voci.push(v); this.salvaEDisegna();
  },

  /* quantità × €/unità: se ci sono entrambi l'importo a corpo si calcola da solo */
  num(x){ let s = String(x || '').trim(); if(s.includes(',')) s = s.replace(/\./g, '').replace(',', '.');   // 1.250,50 oppure 12.5
    const n = parseFloat(s); return isNaN(n) ? null : n; },
  rifTesto(v){
    const q = this.num(v.quantita), p = this.num(v.prezzo);
    return q != null && p != null ? `= ${(q * p).toLocaleString('it-IT', {minimumFractionDigits:2, maximumFractionDigits:2})} € ${v.unita ? '(' + q + ' ' + v.unita + ')' : ''}` : 'con quantità e €/unità l’importo si calcola da solo';
  },
  voceRif(i, k, val){
    const v = this.o.voci[i]; v[k] = val;
    const q = this.num(v.quantita), p = this.num(v.prezzo);
    if(q != null && p != null){
      const imp = (Math.round(q * p * 100) / 100).toString().replace('.', ',');
      const el = document.getElementById('of-imp-' + i); if(el) el.value = imp;
      this.voceSet(i, 'importo', imp);
    } else this.memorizza();
    const t = document.getElementById('of-rif-' + i); if(t) t.textContent = this.rifTesto(v);
  },

  /* libreria dei cicli: aggiungi i tuoi, nascondi i vecchi, valori di riferimento */
  gestisciCicli(){
    const cc = ((this.d.cicli || {}).cicli || []).filter(c => !c.titolo.startsWith('VERIFICA PRELIMINARE'));
    this.bozzaCicli = {aggiunti: cc.filter(c => c.mio).map(c => ({titolo:c.titolo, fasi:c.fasi.map(f => f.testo)})),
      nascosti: cc.filter(c => c.nascosto).map(c => c.titolo),
      riferimenti: Object.fromEntries(cc.filter(c => c.unita || c.prezzo).map(c => [c.titolo, {unita:c.unita, prezzo:c.prezzo}]))};
    this.disegnaCicli();
  },
  disegnaCicli(){
    const b = this.bozzaCicli, cc = ((this.d.cicli || {}).cicli || []).filter(c => !c.titolo.startsWith('VERIFICA PRELIMINARE') && !c.mio);
    const tutti = [...cc.map(c => ({titolo:c.titolo, mio:false, info:c.offerte + ' offerte'})), ...b.aggiunti.map(c => ({titolo:c.titolo, mio:true, info:c.fasi.length + ' fasi · tuo'}))];
    const unita = t => { const r = b.riferimenti[t] || {}; return `<select onchange="Offerte.rifCiclo(${this.q(JSON.stringify(t))}, 'unita', this.value)">${['', 'mq', 'ml', 'cad', 'a corpo'].map(u =>
      `<option value="${u}" ${(r.unita || '') === u ? 'selected' : ''}>${u || '—'}</option>`).join('')}</select>
      <input type="text" style="width:90px" value="${this.q(r.prezzo || '')}" placeholder="€/unità" oninput="Offerte.rifCiclo(${this.q(JSON.stringify(t))}, 'prezzo', this.value)">`; };
    modale(`<div class="modulo"><h3>⚙ Cicli di lavorazione</h3>
      <p class="cl-origine">Unità e €/unità sono i valori di riferimento: una lavorazione aggiunta all'offerta li porta con sé. I cicli nascosti non compaiono più nell'elenco; quelli presi da gestionale si possono solo nascondere, i tuoi anche cancellare.</p>
      <table class="tab"><tr><th>Ciclo</th><th>Unità · €/unità</th><th></th></tr>
      ${tutti.map(c => `<tr style="${b.nascosti.includes(c.titolo) ? 'opacity:.45' : ''}"><td><b>${this.q(c.titolo)}</b><br><small class="cl-origine">${this.q(c.info)}</small></td>
        <td><div class="sf-riga">${unita(c.titolo)}</div></td>
        <td>${c.mio ? `<button class="b piccolo fantasma" onclick="Offerte.togliCiclo(${this.q(JSON.stringify(c.titolo))})">✕ Cancella</button>`
          : `<label class="interruttore"><input type="checkbox" ${b.nascosti.includes(c.titolo) ? 'checked' : ''} onchange="Offerte.nascondiCiclo(${this.q(JSON.stringify(c.titolo))}, this.checked)"> nascosto</label>`}</td></tr>`).join('')}</table>
      <h4 style="margin-top:14px">+ Nuovo ciclo</h4>
      <div class="griglia g2"><div class="campo"><label>Titolo</label><input id="cc-tit" placeholder="es. IMPERMEABILIZZAZIONE A FREDDO CON BIOSCUD"></div>
        <div class="campo"><label>Unità · €/unità</label><div class="sf-riga"><select id="cc-u">${['mq', 'ml', 'cad', 'a corpo'].map(u => `<option>${u}</option>`).join('')}</select>
          <input id="cc-p" placeholder="€/unità" style="width:100px"></div></div>
        <div class="campo" style="grid-column:1/-1"><label>Fasi <small>(una per riga; ____ per gli spazi da compilare)</small></label><textarea id="cc-fasi" rows="5"></textarea></div></div>
      <button class="b" onclick="Offerte.nuovoCiclo()">+ Aggiungi il ciclo</button>
      <div class="azioni"><button class="b primario" onclick="Offerte.salvaCicli(this)">Salva</button><button class="b fantasma" onclick="chiudiModale()">Annulla</button></div></div>`);
  },
  rifCiclo(t, k, v){ const r = this.bozzaCicli.riferimenti[t] = this.bozzaCicli.riferimenti[t] || {}; r[k] = v; },
  nascondiCiclo(t, si){ const n = this.bozzaCicli.nascosti; si ? n.push(t) : n.splice(n.indexOf(t), 1); this.disegnaCicli(); },
  togliCiclo(t){
    if(!confirm('Cancellare il ciclo «' + t + '»? Le offerte già fatte non cambiano.')) return;
    const b = this.bozzaCicli; b.aggiunti = b.aggiunti.filter(c => c.titolo !== t); delete b.riferimenti[t]; this.disegnaCicli();
  },
  nuovoCiclo(){
    const t = document.getElementById('cc-tit').value.trim().toUpperCase();
    const fasi = document.getElementById('cc-fasi').value.split('\n').map(x => x.trim()).filter(Boolean);
    if(!t) return avviso('Scrivi il titolo del ciclo', 'err');
    if(!fasi.length) return avviso('Scrivi almeno una fase', 'err');
    if(((this.d.cicli || {}).cicli || []).some(c => c.titolo === t && !c.mio) || this.bozzaCicli.aggiunti.some(c => c.titolo === t)) return avviso('Esiste già un ciclo con questo titolo', 'err');
    this.bozzaCicli.aggiunti.push({titolo:t, fasi});
    this.bozzaCicli.riferimenti[t] = {unita:document.getElementById('cc-u').value, prezzo:document.getElementById('cc-p').value.trim()};
    this.disegnaCicli();
  },
  async salvaCicli(bt){
    bt.disabled = true;
    const r = await API.post('/offerte/cicli', {miei:this.bozzaCicli}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore){ bt.disabled = false; return avviso(r.errore, 'err'); }
    this.d.cicli = r.cicli; chiudiModale(); avviso('Cicli salvati', 'ok'); this.salvaEDisegna();
  },

  sposta(i, d){
    const v = this.o.voci, j = i + d;
    if(j < 0 || j >= v.length || v[i].prima || v[j].prima) return;   // l'allestimento resta primo
    [v[i], v[j]] = [v[j], v[i]]; this.salvaEDisegna();
  },

  /* ------------------------------------------------------------ editor */
  // scelta del modello in alto a destra nella pagina (v1.94.0)
  sceltaModello(){
    // senza un'offerta aperta la scelta vale per la prossima offerta nuova
    const el = document.getElementById('pl-modello'); if(!el) return;
    const st = (this.d || {}).stampi || {}, mm = st.modelli || [];
    const scelto = this.o ? this.o.modello : (this.modelloNuovo || st.predefinito);
    const cambia = this.o ? "Offerte.o.versioni={};Offerte.set('modello', this.value)" : 'Offerte.modelloNuovo=this.value';
    el.innerHTML = `<label>Modello</label>
      <select onchange="${cambia}">${mm.map(m =>
        `<option value="${this.q(m.id)}" ${scelto === m.id ? 'selected' : ''}>${this.q(m.nome)}${m.id === st.predefinito ? ' (predefinito)' : ''}</option>`).join('')}</select>`;
    const ms = mm.find(m => m.id === scelto) || {};
    el.title = ms.note || '';
    el.insertAdjacentHTML('beforeend', `<small class="cl-origine" style="display:block;margin-top:4px">
      ${ms.versione ? 'v' + this.q(ms.versione) + ' · pubblicato ' + this.q(ms.pubblicato || '') + ' · ' : ''}
      <a href="#" onclick="Offerte.vediModello('${this.q(ms.id || '')}');return false">👁 Vedi</a> ·
      <a href="#" onclick="Offerte.apriFile(${this.q(JSON.stringify(ms.percorso || ''))});return false">Apri in Word</a></small>`);
  },
  // anteprima del modello dentro la dashboard (HTML da Quick Look, sola lettura)
  vediModello(id){
    const m = (((this.d || {}).stampi || {}).modelli || []).find(x => x.id === id) || {};
    let w = document.getElementById('modello-anteprima');
    if(!w){ w = document.createElement('div'); w.id = 'modello-anteprima'; document.body.appendChild(w);
      w.addEventListener('click', e => { if(e.target === w) w.remove(); }); }
    w.innerHTML = `<div class="ma-box"><div class="ma-testa"><b>${this.q(m.nome || '')}</b>
      <span>${m.versione ? 'v' + this.q(m.versione) + ' · pubblicato ' + this.q(m.pubblicato || '') : ''}</span>
      <button class="b piccolo" onclick="Offerte.apriFile(${this.q(JSON.stringify(m.percorso || ''))})">Apri in Word</button>
      <button class="aiuto-x" onclick="document.getElementById('modello-anteprima').remove()">×</button></div>
      <iframe src="/api/offerte/modelli/anteprima?id=${encodeURIComponent(id)}"></iframe>
      <small class="cl-origine">Anteprima di sola lettura: impaginazione indicativa. I campi {{…}} li riempie il compilatore.</small></div>`;
  },
  editor(){
    setTimeout(() => { this.colora(); this.riepilogo(); this.sceltaModello(); }, 60);
    this.conAllestimento(this.o);
    this.conDiscarica(this.o);
    this.o.voci.forEach(v => { if(!v.calc){ if(this.num(v.importo)) v.importoManuale = true; if(v.quantita || v.prezzo) v.calc = {a:v.quantita || '', p:v.prezzo || ''}; } });
    this.o.voci.forEach(v => { const r = !v.importoManuale && v.calc ? this.calcola(v) : null; if(r) v.importo = r.prezzo ? String(Math.round(r.prezzo)) : ''; });   // vecchio «Riferimento»
    this.pagamentoDiBase(this.o);
    if(!this.o.commerciale){                     // di base: Vincenzo (dal sopralluogo arriva gia' chi l'ha fatto)
      const v = (this.commerciali || []).find(c => c.id === 'vignola');
      if(v) this.o.commerciale = {id:v.id, titolo:v.titolo || '', nome:v.nome, email:v.email, telefono:v.telefono, ruolo:v.ruolo};
    }
    if(!this.o.modello){                         // modello di base: il predefinito (Vins1)
      this.o.modello = this.modelloNuovo || ((this.d || {}).stampi || {}).predefinito || '';
    }
    const o = this.o, d = this.d, c = o.cliente, cicli = (d.cicli || {}).cicli || [];
    const clienti = (STATO.clienti || []).slice().sort((a, b) => (a.nome || '').localeCompare(b.nome || ''));
    return `
      <div class="of-testa"><button class="b piccolo fantasma" onclick="Offerte.vista='elenco';vaiA('preventivi')">← Offerte</button>
        <span class="cl-origine" id="of-salvata">${this.o.salvata ? '✓ salvata alle ' + this.q(this.o.salvata.slice(11, 16)) : 'si salva da sola mentre scrivi'}</span></div>
      <div class="of-griglia">
      <div>
        <div class="scheda of-s1"><h3 class="of-h">1 · Cliente e palazzo</h3>
          <div class="griglia g2">
            <div class="campo"><label>Pratica dell'archivio</label><select onchange="Offerte.scegliPratica(this.value)">
              <option value="">— nessuna (salva in dati/offerte) —</option>
              ${(d.pratiche || []).map(p => `<option value="${p.id}" ${o.praticaId === p.id ? 'selected' : ''}>${this.q(p.cliente)} · ${this.q(p.cantiere)}</option>`).join('')}</select>
              <span class="aiuto">Con la pratica, il .docx va in <code>2_Preventivo/</code>.</span></div>
            <div class="campo"><label>Dall'anagrafica</label><select onchange="Offerte.scegliCliente(this.value)"><option value="">—</option>
              ${clienti.map(x => `<option value="${x.id}">${this.q(x.nome)} (${this.q(x.ruolo || '')})</option>`).join('')}</select></div>
            ${this.campo('Cliente *', 'cliente.nome', c.nome, 'Condominio Parco Margherita')}
            ${this.campo('Indirizzo del palazzo *', 'cliente.indirizzo', c.indirizzo, 'Via Toledo 195 - Napoli')}
            ${this.campo('Destinatario (Spettabile)', 'destinatario.nome', o.destinatario.nome, 'se diverso dal cliente')}
            ${this.campo('Indirizzo del destinatario', 'destinatario.indirizzo', o.destinatario.indirizzo, 'se diverso')}
            ${this.campo('c/o', 'destinatario.co', o.destinatario.co, 'Studio …')}
            ${this.campo('Protocollo gestionale', 'protocollo', o.protocollo, '26IT00…-2')}
            ${this.campo('Luogo', 'luogo', o.luogo, 'NAPOLI')}
            <div class="campo"><label>Data</label><input type="date" value="${this.q(o.data)}" onchange="Offerte.set('data', this.value)"></div>
          </div>
          <details ${c.cf || c.pec ? 'open' : ''}><summary class="cl-origine" style="cursor:pointer">Dati della conferma d'ordine</summary>
            <div class="griglia g2" style="margin-top:8px">
              ${this.campo('Codice fiscale / P.IVA', 'cliente.cf', c.cf)}
              ${this.campo('Amministratore', 'cliente.amministratore', c.amministratore)}
              ${this.campo('Via / Tel. / mail', 'cliente.contatti', c.contatti)}
              ${this.campo('PEC / Codice SDI', 'cliente.pec', c.pec)}
            </div></details>
        </div>

        ${this.sezioneParti(o)}

        <div class="scheda of-s2"><h3 class="of-h">2 · Lavorazioni e cicli</h3>
          <p class="cl-origine" style="margin-top:-4px">La <b>verifica preliminare</b> e l'onere del 3% entrano sempre, come in tutte le offerte.
            Le fasi <span class="of-tipo">tipo</span> sono accese; le varianti si accendono se servono. Compila gli spazi <code>____</code>
            <button class="b piccolo" onclick="Offerte.compilaSpazi()" title="Mette nelle fasi le misure scritte in 2b · Calcolo (mq, ml, giorni)">✎ Compila gli spazi dalle misure</button></p>
          ${o.voci.map((v, i) => this.voce(v, i)).join('')}
          <div class="sf-riga" style="margin-top:10px">
            <select id="of-ciclo"><option value="">+ Aggiungi una lavorazione…</option>
              ${this.opzioniLavorazioni(cicli.filter(x => !x.titolo.startsWith('VERIFICA PRELIMINARE') && !x.titolo.startsWith('ALLESTIMENTO') && !x.nascosto))}
              <option value="__libera">Lavorazione libera (senza ciclo)</option></select>
            <button class="b" onclick="Offerte.aggiungi()">Aggiungi</button>
            <button class="b fantasma" onclick="Offerte.gestisciCicli()">⚙ Gestisci i cicli</button></div>
          ${o.senzaDiscarica ? `<p class="cl-origine">Senza «Calo dei rifiuti e trasporto a discarica»: il lavoro non produce rifiuti.
            <button class="b piccolo" onclick="Offerte.discarica(true)">+ Rimetti la voce</button></p>` : ''}
        </div>

        ${this.sezioneCalcolo()}

        <div class="scheda of-s3"><h3 class="of-h">3 · Condizioni particolari</h3>
          <div class="griglia g2">
            <div class="campo" style="grid-column:1/-1"><label>Oggetto dell’offerta <small>(sotto il titolo «OFFERTA ECONOMICA»)</small></label>
              <input type="text" value="${this.q(o.oggetto || '')}" placeholder="${this.q(this.oggettoAuto(o))}" oninput="Offerte.set('oggetto', this.value, true)">
              <small class="cl-origine">Vuoto = composto dalle lavorazioni. In testata, dopo l’indirizzo, va il riferimento del commerciale scelto qui sotto.</small></div>
            ${o.sopralluogoId ? `<div class="campo" style="grid-column:1/-1"><label class="interruttore"><input type="checkbox" ${o.conFoto !== false ? 'checked' : ''}
              onchange="Offerte.o.conFoto=this.checked;Offerte.memorizza()"> Includi tutte le foto del sopralluogo ${this.q(o.sopralluogoId)} dopo la relazione</label></div>` : ''}
            <div class="campo sp-largo" style="grid-column:1/-1">${this.sezioneSconto(o)}</div>
            <div class="campo"><label>Commerciale che propone l’offerta</label>
              <select onchange="Offerte.scegliCommerciale(this.value)">${(this.commerciali || []).filter(c => c.attivo !== false).map(c =>
                `<option value="${c.id}" ${(o.commerciale || {}).id === c.id ? 'selected' : ''}>${this.q(c.nome)}</option>`).join('')}</select>
              <small class="cl-origine">La sua email va nella riga «Da restituirci a mano o a mezzo mail a …»${o.sopralluogoId ? ' · di base chi ha fatto il sopralluogo ' + this.q(o.sopralluogoId) : ''}</small></div>
            <div class="campo" id="of-pag-box" style="grid-column:1/-1">${this.campoPagamento(o)}</div>
            ${this.campo('Data presunta inizio lavori', 'inizio', o.inizio)}
            ${this.campo('Durata dell\'offerta', 'durata', o.durata)}
          </div></div>

        <div class="scheda of-s4"><h3 class="of-h">4 · Testi legali</h3>${this.legali()}</div>
      </div>

      <div><div class="scheda of-riep"><h3 class="of-h">Riepilogo</h3><div id="of-riep"><small class="cl-origine">Calcolo…</small></div>
        <div class="azioni" style="flex-direction:column;align-items:stretch">
          ${o.protocollo ? '' : `<div class="box" style="padding:10px;border:2px solid #002D72"><b>① Avvia la pratica su gestionale</b>
              <small>Come il caricamento delle attività: gestionale si apre su «Nuova Richiesta», VinS compila ogni pagina e si ferma.
              Tu controlli e premi 💾 Salva (e «ok») pagina per pagina. Il codice della pratica torna qui da solo come protocollo.</small>
              <button class="b giallo" style="margin-top:6px" onclick="Offerte.avviaPraticaAlbert()">🚀 Avvia la pratica su gestionale</button>
              <button class="b piccolo" onclick="Offerte.controllaProtocollo()">↻ Ho salvato: prendi il protocollo</button></div>`}
          ${o.protocollo ? `<div class="box verde" style="padding:8px 10px">✅ Protocollo gestionale <b>${this.q(o.protocollo)}</b> <button class="b piccolo" onclick="Offerte.set('protocollo','');vaiA(vistaCorrente)">cambia</button></div>`
            : `<div class="box rosso" style="padding:10px;border:2px solid #C62828;background:#FDECEA"><b style="color:#C62828">② ⚠ Protocollo gestionale mancante</b>
              <small>L'offerta esce con «da assegnare». Crea la pratica su gestionale, scrivi qui il codice e il Word (e il PDF) si rigenerano con il protocollo.</small>
              <input id="of-prot" placeholder="26IT001071234" style="border:2px solid #C62828;margin:6px 0;font-weight:700">
              <button class="b primario" onclick="Offerte.assegnaProtocollo()">Assegna protocollo · rigenera Word e PDF</button></div>`}
          <button class="b primario" id="of-genera" onclick="Offerte.genera()">Genera l'offerta .docx</button>
          <button class="b" onclick="Offerte.riprendiWord()" title="Rilegge l’ultimo Word generato da questa bozza e corretto a mano: titoli, fasi, importi e condizioni particolari tornano nella bozza">⤵ Riprendi le modifiche dal Word</button>
          <button class="b fantasma" onclick="Offerte.scarta()">Scarta la bozza</button></div>
        <div id="of-esito">${this.esito ? this.htmlEsito(this.esito) : ''}</div></div></div>
      </div>`;
  },

  /* v3.22.0 (15/10/2026) — clic su un punto del semaforo: si va al campo da compilare, evidenziato */
  vaiAlPunto(k){
    const m = ((this._semaforo || [])[k] || {}).messaggio || '';
    const $ = s => document.querySelector(s);
    const tit = (m.match(/«([^»]+)»/) || [])[1] || '';
    let el = null;
    if(/nome del cliente/i.test(m)) el = $('[data-k="cliente.nome"]');
    else if(/indirizzo del palazzo/i.test(m)) el = $('[data-k="cliente.indirizzo"]');
    else if(/Protocollo gestionale/i.test(m)) el = $('[data-k="protocollo"]');
    else if(/Codice fiscale/i.test(m)) el = $('[data-k="cliente.cf"]');
    else if(/PEC/i.test(m)) el = $('[data-k="cliente.pec"]');
    else if(/condizione di pagamento/i.test(m)) el = $('#of-pag-box select') || $('#of-pag-box');
    else if(/^Sconto/i.test(m)) el = $('.of-sconto');
    else if(/Nessuna lavorazione/i.test(m)) el = $('.of-voce') || $('#of-calc');
    else if(/clausol/i.test(m)) el = $('[data-legale] details') || $('[data-legale]');
    else if(/versione/i.test(m) && tit) el = [...document.querySelectorAll('[data-legale]')].find(x => x.dataset.legale.toLowerCase() === tit.toLowerCase());
    else if(/CONTRATTO QUADRO|20\.000/i.test(m)) el = $('#of-genera');
    else if(tit){
      const v = [...document.querySelectorAll('.of-voce')].find(x => x.dataset.voce === tit.toUpperCase());
      if(v) el = /importo/i.test(m) ? v.querySelector('.of-imp') || v : (/fase|____/i.test(m) ? v.querySelector('textarea') || v : v);
    }
    if(!el){ avviso('Punto non collegato: cercalo nel modulo', 'info'); return; }
    const det = el.closest('details'); if(det) det.open = true;
    if(el.tagName === 'DETAILS') el.open = true;
    el.scrollIntoView({behavior:'smooth', block:'center'});
    const box = el.closest('.campo, .of-voce, .of-sconto') || el;
    box.style.transition = 'box-shadow .3s'; box.style.boxShadow = '0 0 0 4px #F7EA48, 0 0 0 7px #002D72';
    setTimeout(() => { box.style.boxShadow = ''; }, 2200);
    if(/^(INPUT|SELECT|TEXTAREA)$/.test(el.tagName) && !el.readOnly) setTimeout(() => el.focus({preventScroll:true}), 400);
  },
  campo(etichetta, chiave, valore, segnaposto){
    return `<div class="campo"><label>${etichetta}</label><input type="text" data-k="${chiave}" value="${this.q(valore)}"
      placeholder="${this.q(segnaposto || '')}" oninput="Offerte.set('${chiave}', this.value, true)"></div>`;
  },

  voce(v, i){
    const c = this.ciclo(v.titolo), n = this.o.voci.length;
    return `<div class="of-voce" data-voce="${this.q((v.titolo || '').trim().toUpperCase())}" data-i="${i}">
      <div class="sf-riga">
        <input type="text" class="of-tit" value="${this.q(v.titolo)}" placeholder="TITOLO DELLA LAVORAZIONE" oninput="Offerte.voceSet(${i}, 'titolo', this.value)">
        ${v.importoManuale || !this.calcola(v)
          ? `<input type="text" class="of-imp" id="of-imp-${i}" value="${this.q(v.importo)}" placeholder="€ a corpo" oninput="Offerte.voceSet(${i}, 'importo', this.value)" title="${this.calcola(v) ? 'Importo scritto a mano: «↺ usa il calcolo» per prenderlo da 2b' : 'Voce senza calcolo: importo a corpo'}">`
          : `<input type="text" class="of-imp of-imp-calc" id="of-imp-${i}" value="${this.q(v.importo ? '€ ' + Math.round(this.num(v.importo)).toLocaleString('it-IT', {useGrouping:'always'}) : '')}" placeholder="da 2b · Calcolo" readonly
              title="Prezzo calcolato in 2b · Calcolo lavorazioni: si cambia da lì" onclick="document.getElementById('of-calc').scrollIntoView({behavior:'smooth'})">`}
        ${v.prima ? '' : `<button class="b piccolo fantasma" title="Su" ${i > 1 || (i === 1 && !this.o.voci[0].prima) ? '' : 'disabled'} onclick="Offerte.sposta(${i},-1)">↑</button>
        <button class="b piccolo fantasma" title="Giù" ${i < n - 1 ? '' : 'disabled'} onclick="Offerte.sposta(${i},1)">↓</button>`}
        ${v.prima ? '' : v.fissa ? `<button class="b piccolo fantasma" title="Togli questa voce: il lavoro non produce rifiuti da portare in discarica" onclick="Offerte.discarica(false)">✕</button>`
          : `<button class="b piccolo fantasma" title="Togli" onclick="Offerte.o.voci.splice(${i},1);Offerte.salvaEDisegna()">✕</button>`}</div>
      ${this.rigaParte(v, i)}
      ${this.rigaDalCalcolo(v, i)}
      ${v.prima ? `<small class="cl-origine">Prima lavorazione in ogni offerta: resta sempre in cima e non si toglie.</small>` : ''}
      ${v.fissa ? `<small class="cl-origine">Voce presente di base in ogni offerta: con importo 0 nell’offerta si scrive «pari a 0». Scegli la dicitura qui sotto, oppure ✕ se il lavoro non produce rifiuti.</small>` : ''}
      ${c ? `<small class="cl-origine">Ciclo da ${c.offerte} offerte · es. ${c.protocolli.slice(0, 3).map(p => this.q(p)).join(', ')}</small>` : ''}
      <div class="of-fasi">${v.righe.map((r, j) => `<div class="of-fase ${r.on ? '' : 'spenta'}">
        <input type="checkbox" ${r.on ? 'checked' : ''} onchange="Offerte.faseSet(${i}, ${j}, 'on', this.checked, true)">
        <div style="flex:1">${r.lib ? `<small class="${r.tipo ? 'of-tipo' : 'of-var'}">${r.tipo ? 'tipo' : 'variante'}${r.offerte != null ? ' · ' + r.offerte + ' offerte' : ' · voce fissa'}</small>` : '<small class="of-lib">scritta da te</small>'}
          ${r.on ? `<textarea rows="${Math.min(6, Math.ceil((r.testo || '').length / 95) + 1)}" class="${/_{3,}/.test(r.testo) ? 'of-vuoto' : ''}"
            oninput="Offerte.faseSet(${i}, ${j}, 'testo', this.value);this.classList.toggle('of-vuoto', /_{3,}/.test(this.value))">${this.q(r.testo)}</textarea>`
            : `<div class="of-anteprima">${this.q(r.testo)}</div>`}</div>
        ${r.lib ? '' : `<button class="b piccolo fantasma" onclick="Offerte.o.voci[${i}].righe.splice(${j},1);Offerte.salvaEDisegna()">✕</button>`}</div>`).join('')}</div>
      <button class="b piccolo" onclick="Offerte.o.voci[${i}].righe.push({testo:'', on:true, lib:false});Offerte.salvaEDisegna()">+ Fase scritta da te</button>
    </div>`;
  },

  legali(){
    const m = this.d.modelli, o = this.o;
    return Object.entries(m.tipi).map(([tipo, nome]) => {
      const scelta = (o.versioni || {})[tipo] || this.inVigore(tipo);
      const vv = m.versioni.filter(v => v.tipo === tipo), v = this.versione(scelta);
      return `<div class="campo" data-legale="${this.q(nome)}"><label>${U.esc(nome)}</label>
        <div class="sf-riga"><select onchange="Offerte.o.versioni['${tipo}']=this.value;Offerte.salvaEDisegna()">
          ${vv.map(x => `<option value="${x.id}" ${x.id === scelta ? 'selected' : ''}>${this.q(x.etichetta)}${x.id === this.inVigore(tipo) ? ' — di base per questo modello' : x.in_vigore ? ' — in vigore' : ''}</option>`).join('') || '<option>nessuna versione</option>'}</select>
          ${v ? `<button class="b piccolo fantasma" onclick="Offerte.vediTesto('${v.id}')">Leggi</button>` : ''}</div>
        ${tipo === 'condizioni' && v && v.clausole ? `<details ${(o.escludiClausole || []).length ? 'open' : ''}><summary class="cl-origine" style="cursor:pointer">
            Clausole incluse: ${v.clausole.length - (o.escludiClausole || []).length} di ${v.clausole.length}</summary>
          <div class="of-clausole">${v.clausole.map(c => `<label><input type="checkbox" ${(o.escludiClausole || []).includes(c.n) ? '' : 'checked'}
            onchange="Offerte.clausola(${c.n}, this.checked)"> <b>${c.n}.</b> ${this.q(c.titolo)}</label>`).join('')}</div>
          <small class="cl-origine">Togliere una clausola rende l'offerta diversa dal modello M-COM-4: il riepilogo te lo segnala.</small></details>` : ''}
      </div>`;
    }).join('');
  },

  clausola(n, dentro){
    const e = new Set(this.o.escludiClausole || []);
    dentro ? e.delete(n) : e.add(n);
    this.o.escludiClausole = [...e].sort((a, b) => a - b); this.salvaEDisegna();
  },

  /* ------------------------------------------------------ stato e calcolo */
  set(chiave, valore, soloDati){
    const p = chiave.split('.');
    let x = this.o;
    p.slice(0, -1).forEach(k => { x[k] = x[k] || {}; x = x[k]; });
    x[p[p.length - 1]] = valore;
    this.memorizza();
    soloDati ? this.pianifica() : this.salvaEDisegna();
  },
  voceSet(i, k, v){
    this.o.voci[i][k] = v;
    if(k === 'importo'){                          // la condizione di base segue il totale
      this.pagamentoDiBase(this.o);                // v3.11.0: la tendina si aggiorna da sola con la fascia
    }
    this.memorizza(); this.pianifica();
  },
  faseSet(i, j, k, v, ridisegna){ this.o.voci[i].righe[j][k] = v; this.memorizza(); ridisegna ? this.salvaEDisegna() : this.pianifica(); },

  scegliPratica(id){
    this.o.praticaId = id;
    const p = (this.d.pratiche || []).find(x => x.id === id);
    if(p){
      if(!this.o.cliente.nome) this.o.cliente.nome = p.cliente;
      if(!this.o.cliente.indirizzo) this.o.cliente.indirizzo = p.indirizzo;
      if(p.clienteId) return this.scegliCliente(p.clienteId, true);
    }
    this.salvaEDisegna();
  },

  scegliCliente(id, soloVuoti){
    const x = (STATO.clienti || []).find(c => c.id === id);
    if(!x) return;
    const c = this.o.cliente, amm = (STATO.clienti || []).find(a => a.id === x.amministratoreId);
    const metti = (k, v) => { if(v && (!soloVuoti || !c[k])) c[k] = v; };
    metti('nome', x.nome);
    metti('tipo', x.ruolo);
    metti('indirizzo', [x.indirizzo, x.citta].filter(Boolean).join(' - '));
    metti('amministratore', amm ? amm.nome : (x.ruolo === 'amministratore' ? x.nome : ''));
    metti('contatti', [x.telefono, x.email].filter(Boolean).join(' · '));
    metti('pec', x.emailPec);
    if(amm && !this.o.destinatario.co) this.o.destinatario.co = amm.studio || amm.nome;
    this.salvaEDisegna();
  },

  pulita(){  // quello che va al server: le fasi accese, nell'ordine
    this.pagamentoDiBase(this.o);
    const o = JSON.parse(JSON.stringify(this.o));
    o.voci = o.voci.map(v => ({titolo:(v.titolo || '').trim().toUpperCase(), importo:v.importo,
      parte:v.parte || '', variante:!!v.variante, ripartizione:v.ripartizione || {},
      fasi:(v.righe || []).filter(r => r.on && (r.testo || '').trim()).map(r => this.riempiSpazi(r.testo, v).trim())}));
    const vers = {};
    Object.keys(this.d.modelli.tipi).forEach(t => vers[t] = (this.o.versioni || {})[t] || this.inVigore(t));
    o.versioni = vers;
    return o;
  },

  async salvaEDisegna(){
    this.memorizza();
    const y = window.scrollY;
    await vaiA('preventivi');
    setTimeout(() => window.scrollTo(0, y), 30);
  },
  pianifica(){ clearTimeout(this.timer); this.timer = setTimeout(() => this.riepilogo(), 450); },

  /* rosa = da compilare per forza (quelli che il semaforo segna in rosso), giallo = facoltativo */
  colora(){
    document.querySelectorAll('.of-s1 .campo, .of-s2 .campo, .of-s3 .campo, .of-s4 .campo').forEach(c => {
      const l = c.querySelector('label');
      const obbl = l && /\*/.test(l.textContent);
      c.classList.toggle('of-obbl', !!obbl);
      c.classList.toggle('of-facolt', !obbl);
    });
    // titolo, importo e fasi accese delle lavorazioni servono sempre (la voce discarica puo' stare a 0)
    document.querySelectorAll('.of-s2 .of-tit, .of-s2 .of-imp').forEach(x => x.classList.add('of-obbl-in'));
  },

  async riepilogo(){
    const el = document.getElementById('of-riep');
    if(!el) return;
    let r;
    try { r = await API.post('/offerte/verifica', {offerta:this.pulita()}); } catch(e){ return; }
    const t = r.totali, E = n => '€ ' + Number(n || 0).toLocaleString('it-IT', {minimumFractionDigits:2, maximumFractionDigits:2, useGrouping:'always'});
    const ic = {rosso:'🔴', giallo:'🟡', verde:'🟢'};
    el.innerHTML = `<table class="tabdati"><tbody>
        ${this.pulita().voci.filter(v => v.titolo).map(v => `<tr><td><small>${this.q(v.titolo.charAt(0) + v.titolo.slice(1).toLowerCase())}</small></td><td class="num"><small>${v.titolo === this.DISCARICA && !Offerte.num(v.importo) ? 'pari a 0' : E(Offerte.num(v.importo))}</small></td></tr>`).join('')}
        <tr><td>Totale opere</td><td class="num">${E(t.opere)}</td></tr>
        <tr><td>3% ricerca e sviluppo sicurezza <small class="cl-origine">non scontabile</small></td><td class="num">${E(t.sicurezza)}</td></tr>
        <tr><td>${t.sconto ? 'Importo complessivo a listino' : '<b>Importo complessivo</b>'}</td><td class="num">${t.sconto ? E(t.totale) : '<b>' + E(t.totale) + '</b>'} <small>+ IVA</small></td></tr>
        ${t.sconto ? `<tr class="of-riep-sc"><td>Sconto <small>(${String(t.scontoPct).replace('.', ',')}%)</small></td><td class="num">− ${E(t.scontoEuro)}</td></tr>
          <tr class="of-riep-sc"><td>Lavori scontati</td><td class="num">${E(t.lavoriScontati)}</td></tr>
          <tr class="of-riep-sc"><td>3% sicurezza sui lavori scontati</td><td class="num">${E(t.sicurezzaScontata)}</td></tr>
          <tr class="of-riep-sc"><td><b>Importo complessivo scontato</b></td><td class="num"><b>${E(t.totaleScontato)}</b> <small>+ IVA</small></td></tr>` : ''}</tbody></table>
      <p class="cl-origine" style="margin:6px 0 10px">Vale la clausola <b>${t.clausola}</b>${t.contratto ? ' · serve il contratto quadro M-COM-5' : ' · basta la firma dell\'offerta'}</p>
      <div class="of-semaforo">${r.semaforo.map((s, k) => `<div class="of-s ${s.livello}" style="cursor:pointer" title="Vai al punto da compilare"
        onclick="Offerte.vaiAlPunto(${k})">${ic[s.livello]} ${U.esc(s.messaggio)} <span style="opacity:.6">→</span></div>`).join('')}</div>`;
    this._semaforo = r.semaforo;
    const b = document.getElementById('of-genera');
    if(b) b.disabled = r.semaforo.some(s => s.livello === 'rosso');
  },

  num(v){ if(typeof v === 'number') return v; const s = String(v || '').replace(/[€\s]/g, ''); return Number(s.includes(',') ? s.replace(/\./g, '').replace(',', '.') : s) || 0; },

  /* v1.197.0 — regola: prima dell'M-COM-4 il verbale M-COM-2 deve essere compilato e approvato.
     Se manca, banner al centro della pagina che porta al sopralluogo; l'offerta non si genera. */
  async controllaMcom2(){
    let r; try { r = await API.get('/offerte/mcom2?sopralluogoId=' + encodeURIComponent(this.o.sopralluogoId || '')); } catch(e){ r = {ok:true}; }
    return r.ok ? null : r;
  },
  bannerMcom2(r){
    document.getElementById('of-mcom2-banner')?.remove();
    const passi = {'senza-sopralluogo':'Questa offerta non è collegata a un sopralluogo.', 'sopralluogo-mancante':'Il sopralluogo collegato non si trova.',
      'da-compilare':'Il verbale M-COM-2 non è ancora compilato e creato.', 'da-approvare':'Il verbale M-COM-2 è creato ma non ancora approvato.'};
    const st = document.createElement('style'); st.id = 'of-mcom2-stile';
    st.textContent = '#of-mcom2-banner{position:fixed;inset:0;z-index:9999;background:rgba(10,20,50,.55);display:flex;align-items:center;justify-content:center}' +
      '#of-mcom2-banner .box{background:#fff;border-radius:16px;max-width:520px;width:92vw;padding:22px 24px;box-shadow:0 18px 50px rgba(0,0,0,.35);border-top:8px solid #F5E84B}' +
      '#of-mcom2-banner h3{margin:0 0 8px;color:#1D3F8F}#of-mcom2-banner ol{margin:10px 0 0 18px;padding:0}#of-mcom2-banner .az{display:flex;gap:10px;justify-content:flex-end;margin-top:16px}';
    if(!document.getElementById('of-mcom2-stile')) document.head.appendChild(st);
    const d = document.createElement('div'); d.id = 'of-mcom2-banner';
    d.innerHTML = `<div class="box"><h3>📄 Prima l’M-COM-2, poi l’M-COM-4</h3>
      <p><b>${U.esc(passi[r.mcom2] || r.errore || '')}</b></p>
      <p>Il verbale di sopralluogo M-COM-2 va <b>compilato in ogni parte e approvato</b> prima di generare l’offerta M-COM-4. Se serve, puoi comunque generare il Word con «⚠ Genera comunque».</p>
      <ol><li>Apri il sopralluogo → <b>📄 Verbale M-COM-2</b></li><li>Compila i campi e premi <b>Crea il verbale Word</b></li><li>Controllalo e premi <b>✔ Approva il verbale</b></li><li>Torna qui e genera l’offerta</li></ol>
      <div class="az"><button class="b" onclick="document.getElementById('of-mcom2-banner').remove()">Chiudi</button>
        <button class="b" title="Genera il Word M-COM-4 anche senza verbale M-COM-2 approvato: decidi tu" onclick="document.getElementById('of-mcom2-banner').remove();Offerte.genera(true)">⚠ Genera comunque</button>
        ${r.sopralluogoId ? `<button class="b primario" onclick="document.getElementById('of-mcom2-banner').remove();vaiA('sopralluoghi');setTimeout(()=>{Sopralluoghi.apri('${U.esc(r.sopralluogoId)}');setTimeout(()=>document.getElementById('sp-mcom2')?.scrollIntoView({behavior:'smooth'}),900)},400)">📄 Vai al verbale M-COM-2</button>` : ''}</div></div>`;
    d.addEventListener('click', ev => { if(ev.target === d) d.remove(); });
    document.body.appendChild(d);
  },

  async genera(forza){
    if(!forza){ const blocco = await this.controllaMcom2(); if(blocco) return this.bannerMcom2(blocco); }
    const b = document.getElementById('of-genera');
    b.disabled = true; b.innerHTML = '<span class="filo"></span> Compongo il documento…';
    const r = await API.post('/offerte/genera', {offerta:Object.assign(this.pulita(), forza ? {forza:true} : {})});
    b.disabled = false; b.textContent = 'Genera l\'offerta .docx';
    if(r.mcom2) return this.bannerMcom2(r);
    if(r.errore && r.forzabile && confirm(r.errore + '\n\nGenerare comunque il Word con i dati che ci sono? (potrai completarlo a mano)')) return this.genera(true);
    if(r.errore){ avviso('Offerta non generata', 'err'); this.esito = {errore:r.errore}; }
    else { avviso('Offerta generata', 'ok'); this.esito = r; }
    document.getElementById('of-esito').innerHTML = this.htmlEsito(this.esito);
  },

  /* v3.87.0 — protocollo gestionale: si assegna alla bozza, si rigenera il Word e se ne fa il PDF */
  async avviaPraticaAlbert(){
    if(!this.o) return;
    await this.salvaServer();
    const r = await API.post('/albert/richiesta/prepara', {bozzaId:this.o.id});
    if(!r.ok) return avviso(r.errore || 'Non preparata', 'err');
    window.open(r.url, '_blank');
    avviso('gestionale › Nuova Richiesta: VinS compila pagina per pagina, tu premi 💾. Soggetto: ' + (r.scheda.soggetto || '—'), 'ok');
  },
  async controllaProtocollo(){
    const x = await API.get('/albert/richiesta/stato').catch(() => ({}));
    const es = (x && x.esito) || {};
    if(!es.codice) return avviso(es.richiesta ? 'Richiesta ' + es.richiesta + ' creata: il codice pratica 26IT… non è ancora comparso. Scrivilo nella casella rossa.' : 'gestionale non ha ancora mandato il codice: scrivilo nella casella rossa', 'err');
    const box = document.getElementById('of-prot'); if(box) box.value = es.codice;
    await this.assegnaProtocollo();
  },
  async pdf(){
    if(!this.esito || !this.esito.percorso) return;
    const r = await API.post('/offerte/pdf', {percorso:this.esito.percorso}).catch(() => ({errore:'server non raggiungibile'}));
    if(!r.pdf) return avviso('PDF non creato: ' + (r.errore || ''), 'err');
    this.esito.pdf = r.pdf; document.getElementById('of-esito').innerHTML = this.htmlEsito(this.esito); avviso('PDF creato', 'ok');
  },
  async assegnaProtocollo(){
    const v = (document.getElementById('of-prot').value || '').trim().toUpperCase().replace(/\s+/g, '');
    if(!/^\d{2}IT\d{9}(-\d+)?$/.test(v)) return avviso('Protocollo non valido: es. 26IT001071234', 'err');
    this.o.protocollo = v; this.o.praticaId = v.replace(/-\d+$/, '');
    await this.salvaServer();
    await this.genera(true);
    if(this.esito && this.esito.percorso){
      const r = await API.post('/offerte/pdf', {percorso:this.esito.percorso}).catch(() => ({errore:'server non raggiungibile'}));
      this.esito.pdf = r.pdf || ''; this.esito.avvisi = (this.esito.avvisi || []).concat(r.pdf ? [] : ['PDF non creato: ' + (r.errore || '')]);
      document.getElementById('of-esito').innerHTML = this.htmlEsito(this.esito);
    }
    vaiA(vistaCorrente);
  },

  /* v3.86.1 — dall'M-COM-4 appena generato alla procedura gestionale (richiesta · protocollo · preventivo) */
  async versoAlbert(){
    if(!this.o) return;
    await this.salvaServer();
    if(!this.o.sopralluogoId) return avviso('Questo M-COM-4 non è legato a un sopralluogo: aprilo dal sopralluogo per la procedura gestionale', 'err');
    if(typeof Sopralluoghi === 'undefined') return avviso('Modulo Sopralluoghi non caricato', 'err');
    Sopralluoghi.albert(this.o.sopralluogoId, this.o.id);
  },

  htmlEsito(r){
    if(r.errore) return `<div class="box rosso" style="margin-top:10px"><p>${U.esc(r.errore)}</p></div>`;
    return `<div class="box verde" style="margin-top:10px"><div class="tit">Offerta pronta</div>
      <p class="mono" style="font-size:11.5px;word-break:break-all">${U.esc(r.percorso)}</p>
      ${(r.avvisi || []).map(a => '<p>⚠️ ' + U.esc(a) + '</p>').join('')}
      <div class="azioni" style="margin:6px 0 0"><button class="b piccolo primario" onclick="Offerte.apriFile(${U.esc(JSON.stringify(r.percorso))})">Apri in Word</button>
        <button class="b piccolo" onclick="API.post('/apri', {percorso:${U.esc(JSON.stringify(r.percorso))}, rivela:true})">Mostra nel Finder</button>
        <button class="b piccolo giallo" onclick='Condividi.apri({percorso:${U.esc(JSON.stringify(r.percorso))}, titolo:"Offerta"})'>📤 Condividi</button>
        ${r.pdf ? `<button class="b piccolo" onclick="API.post('/apri', {percorso:${U.esc(JSON.stringify(r.pdf))}})">📄 Apri il PDF</button>` : `<button class="b piccolo" onclick="Offerte.pdf()">📄 Crea il PDF</button>`}
        ${r.mcom5 ? `<button class="b piccolo primario" onclick="API.post('/apri', {percorso:${U.esc(JSON.stringify(r.mcom5))}})">📄 Apri il contratto M-COM-5</button>` : ''}
        <button class="b piccolo giallo" title="Richiesta, protocollo e preventivo su gestionale da questo M-COM-4 (non salva su gestionale)" onclick="Offerte.versoAlbert()">🚀 Crea su gestionale</button></div>
      <p class="cl-origine" style="margin-top:8px">Rileggila, poi caricala su gestionale.</p></div>`;
  },

  scarta(){
    if(!confirm('Scartare la bozza dell\'offerta? (va nel cestino delle bozze)')) return;
    if(this.o && this.o.id) API.post('/offerte/bozza/togli', {id:this.o.id});
    this.o = null; this.esito = null;
    try { localStorage.removeItem(this.CHIAVE); } catch(e){}
    this.vista = 'elenco'; vaiA('preventivi');
  },

  /* ------------------------------------------------ condizioni e privacy */
  paginaModelli(){
    if(!this.d || this.d.errore) return `<div class="vuoto-msg">${U.esc((this.d || {}).errore || 'Caricamento…')}</div>`;
    const m = this.d.modelli;
    return `
      <p class="occhiello">Condizioni generali, riferimenti normativi e privacy sono <b>modelli con versioni</b>.
        Quando esce un nuovo M-COM-4 lo importi, lo confronti con quello in vigore e lo metti in vigore:
        le offerte già fatte restano legate alla versione con cui sono nate. Nessun testo legale viene riscritto dall'assistente.</p>
      <div class="griglia g2">
        <div class="scheda"><h3 class="of-h">Importa da un documento Word</h3>
          <p class="cl-origine" style="margin-top:-4px">Un M-COM-4 aggiornato o un'offerta recente esportata da Albert. Riconosco da solo i blocchi che contiene.</p>
          <div class="campo"><label>File .docx</label><input type="file" id="om-file" accept=".docx"></div>
          <div class="campo"><label>Cosa importare</label><div class="of-clausole">
            ${Object.entries(m.tipi).map(([t, n]) => `<label><input type="checkbox" class="om-tipo" value="${t}" checked> ${U.esc(n)}</label>`).join('')}
            <label><input type="checkbox" id="om-stampo" ${m.stampo ? '' : 'checked'}> Usalo anche come <b>stampo</b> (impaginato, logo, tabelle)</label></div></div>
          <div class="griglia g2">
            <div class="campo"><label>Codice</label><input type="text" id="om-codice" value="M-COM-4"></div>
            <div class="campo"><label>Valida dal</label><input type="date" id="om-dal" value="${U.oggi()}"></div></div>
          <div class="campo"><label>Nome della versione</label><input type="text" id="om-etichetta" placeholder="es. M-COM-4 rev. 12 del 2026-10-01"></div>
          <div class="campo"><label>Note</label><input type="text" id="om-note" placeholder="cosa è cambiato, chi l'ha inviato"></div>
          <div class="azioni"><button class="b primario" onclick="Offerte.importa()">Importa</button></div></div>

        <div class="scheda"><h3 class="of-h">Oppure incolla il testo</h3>
          <p class="cl-origine" style="margin-top:-4px">Righe «12. Titolo» diventano clausole, righe «- voce» elenchi. Prende gli stili dallo stampo.</p>
          <div class="campo"><label>Modello</label><select id="oi-tipo">${Object.entries(m.tipi).map(([t, n]) => `<option value="${t}">${U.esc(n)}</option>`).join('')}</select></div>
          <div class="campo"><label>Nome della versione</label><input type="text" id="oi-etichetta"></div>
          <div class="campo"><label>Testo</label><textarea id="oi-testo" rows="8" placeholder="1. Documenti costituenti parte integrativa…"></textarea></div>
          <div class="azioni"><button class="b" onclick="Offerte.incolla()">Crea la versione</button></div></div>
      </div>
      <div class="scheda"><b>Stampo:</b> ${m.stampo ? '✓ ' + this.q(m.stampoFonte) : '<span style="color:var(--err)">mancante</span>'}</div>
      ${Object.entries(m.tipi).map(([t, n]) => {
        const vv = m.versioni.filter(v => v.tipo === t);
        return `<h2>${U.esc(n)}</h2>${vv.length ? `<div class="tab-scroll"><table class="tabdati"><thead><tr><th>Versione</th><th>Valida dal</th><th>Fonte</th><th>Contenuto</th><th>Stato</th><th></th></tr></thead><tbody>
          ${vv.map(v => `<tr><td><b>${this.q(v.etichetta)}</b><br><small class="cl-origine">${this.q(v.codice)} · impronta ${this.q(v.hash.slice(0, 10))}${v.note ? ' · ' + this.q(v.note) : ''}</small></td>
            <td><small>${this.q(v.valida_dal)}</small></td><td><small>${this.q(v.fonte)}</small><br><small class="cl-origine">importata ${this.q(v.importata.replace('T', ' ').slice(0, 16))}</small></td>
            <td><small>${v.clausole ? v.clausole.length + ' clausole · ' : ''}${v.righe} paragrafi</small></td>
            <td>${v.in_vigore ? '<span class="tag attivo">in vigore</span>' : '<span class="tag neutro">archiviata</span>'}</td>
            <td style="white-space:nowrap"><button class="b piccolo" onclick="Offerte.vediTesto('${v.id}')">Leggi</button>
              ${v.in_vigore ? '' : `<button class="b piccolo" onclick="Offerte.confronta('${v.id}')">Confronta</button>
              <button class="b piccolo primario" onclick="Offerte.vigore('${v.id}')">Metti in vigore</button>`}</td></tr>`).join('')}
          </tbody></table></div>` : '<div class="vuoto-msg">Nessuna versione.</div>'}`;
      }).join('')}`;
  },

  async importa(){
    const f = document.getElementById('om-file').files[0];
    if(!f) return avviso('Scegli un file .docx', 'err');
    const file = await new Promise(ok => { const r = new FileReader(); r.onload = () => ok(r.result); r.readAsDataURL(f); });
    const v = id => document.getElementById(id).value.trim();
    const r = await API.post('/offerte/modelli/importa', {file, nome:f.name, stampo:document.getElementById('om-stampo').checked,
      tipi:[...document.querySelectorAll('.om-tipo:checked')].map(x => x.value), codice:v('om-codice'),
      etichetta:v('om-etichetta'), validaDal:v('om-dal'), note:v('om-note')});
    if(r.errore) return avviso(r.errore, 'err');
    const parti = [];
    if(r.stampo && r.stampo.ok) parti.push('stampo aggiornato');
    if((r.create || []).length) parti.push(r.create.length + ' versioni nuove');
    if((r.uguali || []).length) parti.push(r.uguali.length + ' identiche a versioni già presenti');
    if((r.nonTrovati || []).length) parti.push('non trovati: ' + r.nonTrovati.join(', '));
    avviso(parti.join(' · ') || 'Importato', 'ok');
    vaiA('preventivi');
  },

  async incolla(){
    const r = await API.post('/offerte/modelli/incolla', {tipo:document.getElementById('oi-tipo').value,
      testo:document.getElementById('oi-testo').value, etichetta:document.getElementById('oi-etichetta').value});
    if(r.errore) return avviso(r.errore, 'err');
    avviso((r.create || []).length ? 'Versione creata (non ancora in vigore se ne esisteva una)' : 'Testo identico a una versione esistente', 'ok');
    vaiA('preventivi');
  },

  async vigore(id){
    const v = this.versione(id);
    if(!confirm('Mettere in vigore «' + (v ? v.etichetta : id) + '»? Le nuove offerte useranno questo testo.')) return;
    const r = await API.post('/offerte/modelli/vigore', {id});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Versione in vigore', 'ok'); vaiA('preventivi');
  },

  async vediTesto(id){
    const r = await API.get('/offerte/modelli/testo?id=' + encodeURIComponent(id));
    if(r.errore) return avviso(r.errore, 'err');
    modale(`<h3>${U.esc(r.versione.etichetta)}</h3><p class="cl-origine">${U.esc(r.versione.codice)} · valida dal ${U.esc(r.versione.valida_dal)} · ${U.esc(r.versione.fonte)}</p>
      <div class="of-legale">${r.righe.map(t => /^\d{1,2}\s*\.\s*\D/.test(t) && t.length < 230 ? '<h4>' + U.esc(t) + '</h4>' : '<p>' + U.esc(t) + '</p>').join('')}</div>`);
  },

  async confronta(id){
    const r = await API.get('/offerte/modelli/confronta?id=' + encodeURIComponent(id));
    if(r.errore) return avviso(r.errore, 'err');
    modale(`<h3>Cosa cambia</h3><p class="cl-origine">«${U.esc(r.nuova.etichetta)}» rispetto a «${U.esc((r.vecchia || {}).etichetta || 'nessuna')}» (in vigore)</p>
      ${r.differenze.length ? r.differenze.map(x => `<div class="of-diff"><span class="tag ${x.tipo === 'aggiunto' ? 'attivo' : x.tipo === 'tolto' ? 'inattivo' : 'semiattivo'}">${x.tipo}</span>
        ${x.prima.map(t => '<p class="of-meno">− ' + U.esc(t) + '</p>').join('')}${x.dopo.map(t => '<p class="of-piu">+ ' + U.esc(t) + '</p>').join('')}</div>`).join('')
        : '<div class="vuoto-msg">Nessuna differenza nel testo.</div>'}
      ${r.differenze.length ? `<div class="azioni"><button class="b primario" onclick="chiudiModale();Offerte.vigore('${r.nuova.id}')">Metti in vigore</button></div>` : ''}`);
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `
  .of-testa{display:flex;gap:12px;align-items:center;margin-bottom:10px;flex-wrap:wrap}
  .of-griglia{display:grid;grid-template-columns:minmax(0,1fr) 330px;gap:16px;align-items:start}
  @media (max-width:1000px){.of-griglia{grid-template-columns:minmax(0,1fr)}}
  .of-riep{position:sticky;top:12px}
  .of-riep-sc td{background:#fff7ed;color:#9a3412}
  .scheda.of-s1{background:#eef4ff}.scheda.of-s2{background:#effaf3}.scheda.of-s3{background:#f6f0ff}.scheda.of-s4{background:#fff4ec}
  .of-obbl input,.of-obbl select,.of-obbl textarea,input.of-obbl-in{background:#fde2ea !important;border-color:#f3a6bd !important}
  .of-facolt input:not([type=checkbox]),.of-facolt select,.of-facolt textarea{background:#fff8d6 !important;border-color:#f0dc8a !important}
  .of-h{margin:0 0 10px;font-size:15px;color:var(--blu)}
  .of-voce{border:1px solid var(--bordo);border-radius:12px;padding:10px 12px;margin:10px 0;background:#fbfcfe}
  .of-voce .sf-riga{display:flex;gap:6px;align-items:center;flex-wrap:wrap}
  .of-tit{flex:1;min-width:200px;font-weight:700;text-transform:uppercase}
  .of-imp{width:130px;text-align:right}
  .of-fasi{margin:8px 0}
  .of-fase{display:flex;gap:8px;align-items:flex-start;padding:5px 0;border-top:1px dashed #e3e8f0}
  .of-fase input[type=checkbox]{margin-top:4px}
  .of-fase textarea{width:100%;font-size:13px;line-height:1.45;margin-top:2px}
  .of-fase.spenta .of-anteprima{color:var(--tenue);font-size:12.5px;line-height:1.4}
  .of-sconto{border:1px dashed var(--bordo);border-radius:10px;padding:8px 12px;background:#fafbfc}
  .of-sconto.on{border:1px solid #f59e0b;background:#fffbeb}.of-sconto p{margin:6px 0 0;font-size:13px}
  .of-err{color:#b91c1c;font-weight:600}
  .of-tipo{color:#166534;font-weight:600}.of-var{color:#92400e;font-weight:600}.of-lib{color:#1d4ed8;font-weight:600}
  small.of-tipo,small.of-var,small.of-lib{font-size:11px;text-transform:uppercase;letter-spacing:.3px}
  textarea.of-vuoto{border-color:#dc2626;background:#fff5f5}
  .of-clausole{display:flex;flex-direction:column;gap:3px;font-size:13px;margin:6px 0}
  .of-semaforo{display:flex;flex-direction:column;gap:5px}
  .of-s{font-size:12.5px;padding:6px 8px;border-radius:8px;line-height:1.35}
  .of-s.rosso{background:#fef2f2}.of-s.giallo{background:#fffbeb}.of-s.verde{background:#f0fdf4}
  .of-legale{max-height:65vh;overflow:auto;font-size:13px;line-height:1.5}.of-legale h4{margin:12px 0 4px}
  .of-diff{border-top:1px solid var(--bordo);padding:8px 0;font-size:13px}
  .of-meno{background:#fef2f2;margin:4px 0;padding:4px 6px}.of-piu{background:#f0fdf4;margin:4px 0;padding:4px 6px}`;
  document.head.appendChild(st);
})();
