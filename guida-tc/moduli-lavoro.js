/* Moduli operativi: Dashboard e Clienti */

/* ==================================================================
   DASHBOARD
   ================================================================== */
const Dashboard = {

  render(){
    const sett = U.settimana();
    const s = STATO.attivita.settimane[sett] || {};
    const prec = STATO.attivita.settimane[U.settimanaPrec(sett)] || {};
    const cond = REGOLE.condizione(s, prec);
    const cl = STATO.clienti;

    const conta = {};
    REGOLE.ordineStati.forEach(k => conta[k] = 0);
    cl.forEach(c => conta[REGOLE.statoCliente(c)]++);

    const attivi = conta.attivo + conta.fidelizzato;
    const pipeline = STATO.proposte
      .filter(p => p.stato === 'inviata' || p.stato === 'trattativa')
      .reduce((t,p) => t + (Number(p.importo) || 0), 0);
    const chiuseMese = STATO.proposte.filter(p => p.stato === 'chiusa' &&
      (p.dataChiusura || '').slice(0,7) === U.oggi().slice(0,7));
    const vendutoMese = chiuseMese.reduce((t,p) => t + (Number(p.importo) || 0), 0);

    const liv = (STATO.config.profilo || {}).livello || 'junior';
    const provv = liv === 'senior' ? 0.13 : 0.11;
    const guadagnoStimato = vendutoMese * 0.60 * provv;

    return `
      <h1>Dashboard</h1>
      <p class="occhiello">Settimana ${sett} · ${U.data(U.oggi())} —
        i numeri che il mansionario chiede di guardare ogni venerdì.</p>
      ${typeof CTA !== 'undefined' ? CTA.banner() : ''}

      <div class="condizione ${cond.tipo}">
        <div class="icona">${cond.icona}</div>
        <div class="testo"><b>${cond.nome}</b><span>${cond.testo}</span></div>
      </div>

      <div class="kpi">
        <div class="k"><div class="v">${cl.length}</div><div class="l">Clienti in anagrafica</div></div>
        <div class="k"><div class="v">${attivi}</div><div class="l">Attivi + fidelizzati</div></div>
        <div class="k"><div class="v">${U.euro(pipeline)}</div><div class="l">Preventivi in trattativa</div></div>
        <div class="k"><div class="v">${U.euro(vendutoMese)}</div><div class="l">Venduto del mese</div></div>
        <div class="k"><div class="v">${U.euro(guadagnoStimato)}</div><div class="l">Compenso stimato (MLC 60% · ${(provv*100)}%)</div></div>
      </div>

      <h2>Sottoprodotti della settimana <button class="b piccolo giallo" style="vertical-align:middle;margin-left:10px" onclick="typeof RevisioneSp !== 'undefined' && RevisioneSp.apri()">🔎 Rivedi le schede</button></h2>
      <p>Registra qui i numeri man mano che la settimana avanza. Le barre confrontano
        il tuo dato con l’obiettivo del mansionario.</p>
      <div class="sp" id="sp-barre">${this.barre(s)}</div>

      <div class="scheda">
        <h3>Aggiorna i sottoprodotti</h3>
        <div class="griglia g3" id="sp-campi">
          ${Object.keys(REGOLE.obiettivi).map(k => `
            <div class="campo">
              <label>${REGOLE.obiettivi[k].nome} <small style="text-transform:none">— numero di ${(((typeof RevisioneSp !== 'undefined') && RevisioneSp.UNITA) || {})[k] || 'attività'}</small></label>
              <input type="number" min="0" data-sp="${k}" value="${s[k] || 0}">
              <span class="aiuto">obiettivo ${REGOLE.obiettivi[k].meta} ${(((typeof RevisioneSp !== 'undefined') && RevisioneSp.UNITA) || {})[k] || ''} a settimana (non ore) · ${REGOLE.obiettivi[k].fonte}</span>
            </div>`).join('')}
        </div>
        <div class="azioni">
          <button class="b giallo" onclick="typeof RevisioneSp !== 'undefined' && RevisioneSp.apri()" title="Una scheda per sottoprodotto, da scorrere a destra e a sinistra: correggi contatori e note">🔎 Rivedi le schede una per una</button>
          <button class="b primario" onclick="Dashboard.salvaSottoprodotti()">Salva la settimana</button>
          <button class="b" onclick="Dashboard.pianoBattaglia()">Genera il piano di battaglia del venerdì</button>
        </div>
      </div>

      <h2>Distribuzione del portafoglio</h2>
      <div class="kpi">
        ${REGOLE.ordineStati.map(k => `
          <div class="k"><div class="v">${conta[k]}</div>
          <div class="l"><span class="tag ${k}">${REGOLE.etichettaStato[k]}</span></div></div>`).join('')}
      </div>
      ${conta.inattivo + conta.semiattivo > 0 ? `
        <div class="box giallo"><div class="tit">Da riattivare subito</div>
        <p>Hai <strong>${conta.inattivo} clienti inattivi</strong> e
        <strong>${conta.semiattivo} semi-attivi</strong>.
        Il mansionario dice di contattarli subito: offerta dedicata sull’ultimo preventivo
        consegnato e non deliberato.
        <button class="b piccolo" style="margin-left:8px"
          onclick="vaiA('clienti');setTimeout(()=>Clienti.filtra('inattivo'),60)">Vedi l’elenco</button></p></div>` : ''}

      <div id="dash-documenti"></div>

      <h2>Scadenze aperte</h2>
      ${this.scadenze()}
    `;
  },

  async avvisoDocumenti(){
    const c = document.getElementById('dash-documenti');
    if(!c) return;
    let r;
    try { r = await API.get('/documenti'); } catch(e){ return; }
    const critici = (r.documenti || []).filter(d =>
      d.stato === 'scaduto' || d.stato === 'inScadenza');
    if(!critici.length) return;
    c.innerHTML = `<h2>Documenti da rinnovare</h2>
      <div class="box rosso"><div class="tit">${critici.length} document${critici.length===1?'o':'i'} fuori validità</div>
        <p>${critici.map(d => '<strong>' + U.esc(d.codice) + '</strong> ' + U.esc(d.nome) +
          ' — ' + (d.stato === 'scaduto' ? 'scaduto il ' : 'scade il ') +
          U.data(d.scadenza)).join('<br>')}</p>
        <p style="margin-top:8px">Sono i documenti che l'amministratore chiede prima di deliberare.
          <button class="b piccolo" style="margin-left:6px" onclick="vaiA('documenti')">Vai all'archivio</button></p>
      </div>`;
  },

  barre(s){
    return Object.keys(REGOLE.obiettivi).map(k => {
      const o = REGOLE.obiettivi[k];
      const v = Number(s[k]) || 0;
      const pct = Math.min(100, o.meta ? v / o.meta * 100 : 0);
      const cl = pct >= 100 ? 'pieno' : (pct < 50 ? 'basso' : '');
      return `<div class="riga"><div class="nome">${o.nome}</div>
        <div class="traccia"><div class="riemp ${cl}" style="width:${pct}%"></div></div>
        <div class="val">${v} / ${o.meta}</div></div>`;
    }).join('');
  },

  scadenze(){
    const righe = [];
    STATO.proposte.forEach(p => {
      if(p.stato === 'chiusa' || p.stato === 'persa') return;
      (REGOLE.scadenze(p.dataRichiesta) || []).forEach(sc => {
        const fatto = (p.tappe || {})[sc.cosa];
        if(fatto) return;
        const ritardo = Date.now() > sc.entro.getTime();
        righe.push({p, sc, ritardo});
      });
    });
    STATO.proposte.forEach(p => {
      if(p.stato !== 'chiusa' || !p.dataChiusura) return;
      const g = U.giorniDa(p.dataChiusura);
      if(g > 7 && !(p.tappe || {})['Programmazione comunicata'])
        righe.push({p, sc:{cosa:'Contattare per programmazione',
          entro:new Date(new Date(p.dataChiusura).getTime() + 7*86400000),
          regola:'entro 7 giorni dalla delibera'}, ritardo:true});
    });
    righe.sort((a,b) => a.sc.entro - b.sc.entro);
    if(!righe.length) return '<div class="vuoto-msg">Nessuna scadenza aperta. ' +
      'Le scadenze compaiono quando registri una proposta con la data della richiesta.</div>';
    return `<div class="tab-scroll"><table class="tabdati"><thead><tr>
      <th>Scadenza</th><th>Cliente / cantiere</th><th>Entro</th><th>Regola</th><th></th>
      </tr></thead><tbody>${righe.slice(0,20).map(r => `
      <tr><td>${r.ritardo ? '<span class="tag inattivo">in ritardo</span> ' : ''}${U.esc(r.sc.cosa)}</td>
        <td>${U.esc(r.p.cliente || '—')}<br><small style="color:var(--tenue)">${U.esc(r.p.condominio || '')}</small></td>
        <td>${U.data(r.sc.entro)}</td>
        <td><small>${U.esc(r.sc.regola)}</small></td>
        <td><button class="b piccolo" onclick="Dashboard.segnaTappa('${r.p.id}','${U.esc(r.sc.cosa)}')">Fatto</button></td>
      </tr>`).join('')}</tbody></table></div>`;
  },

  async segnaTappa(idProposta, tappa){
    const p = STATO.proposte.find(x => x.id === idProposta);
    if(!p) return;
    p.tappe = p.tappe || {}; p.tappe[tappa] = U.oggi();
    await API.post('/proposte', {proposte: STATO.proposte});
    avviso('Tappa registrata', 'ok'); vaiA('dashboard');
  },

  async salvaSottoprodotti(){
    const sett = U.settimana();
    const s = STATO.attivita.settimane[sett] || {};
    document.querySelectorAll('[data-sp]').forEach(i => {
      s[i.dataset.sp] = Number(i.value) || 0;
    });
    STATO.attivita.settimane[sett] = s;
    await API.post('/attivita', STATO.attivita);
    document.getElementById('sp-barre').innerHTML = this.barre(s);
    avviso('Settimana salvata', 'ok');
    vaiA('dashboard');
  },

  pianoBattaglia(){
    const sett = U.settimana();
    const s = STATO.attivita.settimane[sett] || {};
    const prec = STATO.attivita.settimane[U.settimanaPrec(sett)] || {};
    const cond = REGOLE.condizione(s, prec);
    const prof = STATO.config.profilo || {};
    const chiuse = STATO.proposte.filter(p => p.stato === 'chiusa' &&
      (p.dataChiusura || '').slice(0,7) === U.oggi().slice(0,7));
    const venduto = chiuse.reduce((t,p) => t + (Number(p.importo) || 0), 0);
    const pipeline = STATO.proposte.filter(p => p.stato === 'inviata' || p.stato === 'trattativa')
      .reduce((t,p) => t + (Number(p.importo) || 0), 0);

    const testo =
`PIANO COMMERCIALE — settimana ${sett}
${prof.nome ? prof.nome + ' · ' : ''}${prof.sede || ''}

1. AUTOANALISI DELLA SETTIMANA
${Object.keys(REGOLE.obiettivi).map(k => {
  const o = REGOLE.obiettivi[k], v = Number(s[k]) || 0;
  return `   ${o.nome}: ${v} (obiettivo ${o.meta})${v >= o.meta ? ' ✓' : ''}`;
}).join('\n')}

2. CONDIZIONE OPERATIVA
   ${cond.nome}
   ${cond.testo}

3. VENDUTO
   Venduto del mese: ${U.euro2(venduto)}
   Previsionale mese (trattative in piedi): ${U.euro2(pipeline)}
   Numero chiusure del mese: ${chiuse.length}

4. INCASSATO
   Incassato della settimana: ____________
   Incassato del mese: ____________
   Previsionale del mese (fatture fuori): ____________

5. AZIONI PER LA SETTIMANA PROSSIMA
   -
   -
   -

6. PROBLEMATICHE RISCONTRATE
   -

7. AZIONI DI SUCCESSO
   -

Da inviare al Responsabile Commerciale o Responsabile Area
entro e non oltre le 12:00 di venerdì.`;

    modale(`<h3>Piano di battaglia — ${sett}</h3>
      <p class="aiuto" style="color:var(--tenue);font-size:13.5px">
        Compila i campi vuoti, poi copialo nella mail per il tuo RC / RA.</p>
      <textarea id="pb-testo" style="min-height:420px" class="mono">${U.esc(testo)}</textarea>
      <div class="azioni">
        <button class="b primario" onclick="U.copia(document.getElementById('pb-testo').value)">Copia</button>
        <button class="b" onclick="Dashboard.pianoMail()">Apri nel client di posta</button>
        <button class="b" onclick="U.scarica('piano-${sett}.txt',document.getElementById('pb-testo').value)">Scarica .txt</button>
      </div>`);
  },

  pianoMail(){
    const t = document.getElementById('pb-testo').value;
    location.href = 'mailto:?subject=' +
      encodeURIComponent('PIANO COMMERCIALE ' + U.settimana()) +
      '&body=' + encodeURIComponent(t);
  }
};


/* ==================================================================
   CLIENTI
   ================================================================== */
const Clienti = {
  filtroStato:'', listaLavoro:'', filtroFid:'',
  cerca:'',
  // raggruppamento, ordine e file di origine esclusi: restano nel browser tra una visita e l'altra
  raggruppa:'', ordina:'nome', escluse:[],
  vista:'elenco', luoghi:[], anag:null, baseDefault:'', mappa:null, _caricato:false,
  filtriMappa:{amministratori:true, condomini:true, cantieri:true},
  giro:[], posizione:null, itin:null, giroModo:'DRIVE', giroRitorno:false,

  async carica(){
    try {
      const r = await API.get('/anagrafica');
      this.luoghi = r.luoghi || []; this.anag = r.stato || null; this.baseDefault = r.baseDefault || '';
    } catch(e){}
  },
  async ricarica(){
    try { STATO.clienti = (await API.get('/clienti')).clienti || []; } catch(e){}
    await this.carica();
  },
  luogo(c){ return c && c.luogoId ? this.luoghi.find(l => l.id === c.luogoId) : null; },
  /* v3.50.1 — mappa con la collocazione dello studio nella scheda cliente (Google Maps incorporata, senza chiave):
     usa le coordinate del luogo se ci sono, altrimenti l'indirizzo della scheda */
  mappaStudio(c, sez){
    const l = this.luogo(c);
    const dove = l && l.lat != null ? l.lat + ',' + l.lng : [c.indirizzo, c.cap, c.citta].filter(Boolean).join(', ');
    if(!dove) return '';
    const src = 'https://www.google.com/maps?q=' + encodeURIComponent(dove) + '&z=16&output=embed';
    const apri = 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(dove);
    return sez('📍 ' + (c.ruolo === 'privato' ? 'Dove si trova' : 'Dove si trova lo studio'), `
      <p class="cl-origine">${U.esc(c.indirizzo || dove)}${l && l.lat == null ? ' · posizione dall’indirizzo (luogo non ancora localizzato)' : ''}</p>
      <iframe class="cl-mappa" style="width:100%;height:260px;border:0;border-radius:10px;margin:6px 0" src="${U.esc(src)}" loading="lazy" referrerpolicy="no-referrer-when-downgrade" title="Mappa dello studio"></iframe>
      <div class="azioni"><a class="b piccolo" href="${U.esc(apri)}" target="_blank" rel="noopener">🗺 Apri in Google Maps</a> ${this.azioniLuogo(l)}</div>`, true);
  },

  /* percorso migliore in auto (da dove sei, se hai rilevato la posizione) e, per i palazzi, foto e rilievo */
  azioniLuogo(l){
    if(!l || l.lat == null) return '';
    const q = new URLSearchParams({api:1, destination:l.lat + ',' + l.lng, travelmode:'driving'});
    if(l.placeId) q.set('destination_place_id', l.placeId);
    if(this.posizione) q.set('origin', this.posizione.lat + ',' + this.posizione.lng);
    return `<a class="b piccolo" href="https://www.google.com/maps/dir/?${q}" target="_blank" rel="noopener">🧭 Percorso</a>` +
      (l.tipo !== 'studio' ? ` <button class="b piccolo" onclick="SchedaFab.apri('${U.esc(l.id)}')">🏢 Scheda</button>` +
        ` <button class="b piccolo" onclick="Fabbricato.apri('${U.esc(l.id)}')">📷 Foto e rilievo</button>` : '');
  },

  /* segnalino della posizione: 📍 localizzato al civico, ⚠ da verificare, ○ da localizzare */
  pin(l){
    if(!l) return '<span class="pin nessuno" title="Nessun indirizzo">—</span>';
    const t = {ok:['📍','Localizzato (' + (l.precisione||'') + ')'], da_verificare:['⚠️','Posizione approssimata (' + (l.precisione||'') + '): da verificare'],
               non_trovato:['✕','Indirizzo non trovato su Google Maps'], da_localizzare:['○','Da localizzare']}[l.stato] || ['○','Da localizzare'];
    return `<span class="pin ${l.stato}" title="${U.esc(t[1])}">${t[0]}</span>`;
  },

  completezza(c){
    const l = this.luogo(c);
    const p = [!!c.nome && !c.nome.includes('@'), (c.telefoni||[]).some(t => t.tipo === 'cellulare') || /^\+?39?3/.test(c.telefono||''),
               !!c.email && !c.emailPec, !!c.indirizzo, !!(l && l.lat)];
    return Math.round(100 * p.filter(Boolean).length / p.length);
  },

  render(){
    if(!this._caricato){ this._caricato = true; this.carica().then(() => { if(vistaCorrente === 'clienti') vaiA('clienti'); }); }
    /* una volta sola: senza la guardia il .then richiamerebbe render() all'infinito */
    if(!SelezioneEA._esportatiCaricati)
      SelezioneEA.caricaEsportati().then(() => { if(vistaCorrente === 'clienti') vaiA('clienti', true); });
    this.leggiPreferenze();
    const cl = this.elenco();
    const a = this.anag && this.anag.ultimaBase;
    const daLoc = this.luoghi.filter(l => !l.lat).length;
    const intest = `
      <h1>Clienti</h1>
      <p class="occhiello">Anagrafica e stati secondo il capitolo 5: lo stato si calcola
        da solo in base alle delibere e a quanto tempo è passato dall’ultima.</p>

      <div class="azioni">
        <button class="b primario" onclick="Clienti.modifica()">+ Nuovo cliente</button>
        <button class="b" onclick="Clienti.strumenti()" title="Importa, esporta, doppioni, localizza, gestionale, rubrica, ricerca per zona…">⚙ Strumenti contatti ▾</button>
        <button class="b giallo" onclick="vaiA('dachiamare')">📞 Da chiamare</button>
      </div>
      <div class="cl-viste">
        <button class="b ${this.vista === 'elenco' ? 'primario' : ''}" onclick="Clienti.cambiaVista('elenco')">Elenco</button>
        <button class="b ${this.vista === 'mappa' ? 'primario' : ''}" onclick="Clienti.cambiaVista('mappa')">Mappa</button>
      </div>
      ${this.schedeProp()}

`;
    if(this.vista === 'mappa'){
      setTimeout(() => this.disegnaMappa(), 0);
      const f = this.filtriMappa, n = this.contaMappa();
      const voce = (k, simbolo, testo) => `<label class="cl-filtro"><input type="checkbox" ${f[k] ? 'checked' : ''}
        onchange="Clienti.filtraMappa('${k}', this.checked)"> ${simbolo} ${testo} <b>${n[k]}</b></label>`;
      return intest + `<div class="cl-legenda">
          ${voce('amministratori', '<i class="sim-amm"></i>', 'Amministratori')}
          ${voce('condomini', '<i class="sim-cond"></i>', 'Condomini')}
          ${voce('cantieri', '<i class="sim-cant">✕</i>', 'Cantieri aperti')}
          <span><i class="linea"></i> amministratore → condominio</span></div>
        ${this.barraOrigini(true)}
        <div class="campo" style="margin:10px 0"><label>🔎 Cerca sulla mappa</label>
          <input type="text" id="cl-cerca-mappa" value="${U.esc(this.cerca)}"
            placeholder="parole chiave: nome, studio, via, zona, telefono, note… (es. «vomero rossi»)" oninput="Clienti.setCercaMappa(this.value)">
          <small class="cl-origine" id="cl-cerca-mappa-n"></small></div>
        <div class="cl-giro-barra">
          <button class="b" onclick="Clienti.miaPosizione(this)">🎯 La mia posizione</button>
          <span id="cl-pos-info" class="cl-origine">${this.posizione ? 'Posizione rilevata (±' + this.posizione.precisione + ' m)' : 'Per partire da dove sei, rileva la tua posizione.'}</span>
        </div>
        <div class="cl-mappa-e-giro">
          <div id="cl-mappa" class="cl-mappa"></div>
          <div id="cl-giro" class="cl-giro">${this.pannelloGiro()}</div>
        </div>
        <p class="cl-origine">Sulla mappa ci sono solo gli indirizzi localizzati («📍 Localizza indirizzi»).
          Un cantiere si segna dalla scheda del cliente: «Modifica» → «Cantiere aperto».</p>`;
    }
    return intest + `
      <div class="griglia g4" style="margin-bottom:10px">
        <div class="campo"><label>Cerca</label>
          <input type="text" id="cl-cerca" value="${U.esc(this.cerca)}"
            placeholder="nome, studio, via, zona, telefono…" oninput="Clienti.setCerca(this.value)"></div>
        <div class="campo"><label>Zona</label><select onchange="Clienti.filtroZona=this.value;vaiA('clienti',true)">
          ${[['', 'Tutte'], ['napoli', '🔵 Comune di Napoli'], ['fuori', '🟡 Fuori Napoli']].map(([k, t]) => `<option value="${k}" ${this.filtroZona === k ? 'selected' : ''}>${t}</option>`).join('')}</select></div>
        <div class="campo"><label>Tipo</label><select onchange="Clienti.filtroTipo=this.value;vaiA('clienti',true)"><option value="">Tutti</option>
          ${Object.entries(this.CATEGORIE).map(([k, t]) => `<option value="${k}" ${this.filtroTipo === k ? 'selected' : ''}>${t}</option>`).join('')}</select></div>
        <div class="campo"><label>Stato</label>
          <select id="cl-stato" onchange="Clienti.filtra(this.value)">
            <option value="">Tutti gli stati</option>
            ${REGOLE.ordineStati.map(k =>
              `<option value="${k}" ${this.filtroStato===k?'selected':''}>${REGOLE.etichettaStato[k]}</option>`).join('')}
            <option value="seguiti" ${this.filtroStato==='seguiti'?'selected':''}>⏰ Da seguire oggi e in ritardo</option>
          </select></div>
      </div>
      <details class="cl-avanzati" ${this.listaLavoro || this.filtroFid || this.filtroSem || this.soloContattati || this.soloOttimi || this.soloVergini || this.soloTelefonare || this.livelloMin || (this.escluse || []).length ? 'open' : ''}>
        <summary style="cursor:pointer;font-weight:600;margin-bottom:8px">Filtri avanzati ▾ <small class="cl-origine">lista di lavoro, fidelizzazione, semaforo, livello, ordine, file di origine</small></summary>
        <div class="griglia g2">${this.selectListaLavoro()}${this.selectFid()}${this.selectSem()}</div>
        ${this.barraOrigini()}
        ${a ? `<div class="cl-base"><b>Base dati:</b> ${U.esc(a.file)} · importata il ${U.data(a.importataIl)} · ${a.righe} righe · ${this.luoghi.length} luoghi (${this.luoghi.length - daLoc} sulla mappa)</div>` : ''}
      </details>

      <div id="cl-barra-sel">${SelezioneEA.barra()}</div>
      ${cl.length ? `<div class="tab-scroll"><table class="tabdati"><thead><tr>
        <th></th>${[['nome', 'Cliente'], ['contatti', 'Contatti'], ['indirizzo', 'Indirizzo'], ['stato', 'Stato'], ['inserito', 'Inserito'],
          ['contatto', 'Ultimo contatto'], ['delibera', 'Ultima delibera'], ['deliberato', 'Deliberato']].map(([k, t]) => this.thOrd(k, t)).join('')}${this.conAlbert(cl) ? this.COL_ALBERT.map(([k, t]) => this.thOrd(k, t)).join('') : ''}<th></th></tr></thead><tbody>
        ${this.corpo(cl)}
      </tbody></table></div>` :
      (STATO.clienti.length ? this.perchéVuoto() : `<div class="vuoto-msg">Nessun cliente. Aggiungine uno a mano oppure usa «Trova uffici ed enti per zona».</div>`)}
    `;
  },

  elenco(){
    const q = this.cerca.toLowerCase().trim();
    return STATO.clienti.filter(c => {
      if((c.cestino || c.disattivato) && this.listaLavoro !== this.LISTA_DISATTIVATI) return false;   // v3.30.0: il cestino non si vede
      if((typeof Intercetta !== 'undefined' && Intercetta.parcheggiato(c) && ![Intercetta.LISTA, Intercetta.MAILING].includes(this.listaLavoro))) return false;   // v3.33.0: «da intercettare» e «solo mailing» si vedono solo aprendo la loro lista
      if(this.filtroStato === 'seguiti'){ const p = this.prossimo(c); if(!p || p.prossimaData > U.oggi()) return false; }
      else if(this.filtroStato && REGOLE.statoCliente(c) !== this.filtroStato) return false;
      // con una lista di lavoro scelta valgono le sue schede, qualunque sia il file di origine
      if(this.listaLavoro){ if(!(c.listeLavoro || []).includes(this.listaLavoro)) return false; }
      else if(this.escluse.includes(this.origine(c))) return false;
      if(this.soloTelefonare && !Urgenti.ha('cliente', c.id)) return false;
      if(this.filtroFid && !this.passaFid(c)) return false;
      if(this.filtroSem && this.semaforo(c).col !== this.filtroSem) return false;
      if(this.livelloMin && ((c.livelloEA || {}).n || 0) < this.livelloMin) return false;   // v1.181.0
      if(!this.passaProp(c) || !this.passaZona(c) || (this.filtroTipo && this.categoria(c) !== this.filtroTipo)) return false;   // v3.19.2
      if(!q) return true;
      // v1.136.0 — ricerca per parole chiave: tutte le parole devono trovarsi (in qualsiasi campo e ordine),
      // senza badare ad accenti e maiuscole; i numeri si confrontano solo per cifre (081 552… = +390815527…)
      const testo = this.testoRicerca(c), cifre = testo.replace(/\D/g, '');
      return this.paroleRicerca(q).every(w => testo.includes(w) || (/^\+?[\d\s.\/-]{3,}$/.test(w) && cifre.includes(w.replace(/\D/g, '').replace(/^39/, ''))));
    }).sort((a, b) => this.confronta(a, b));
  },

  /* ---- data di inserimento, file di origine, ultimo contatto ---- */
  dataInserimento(c){
    return (c.creato || (c.origine && c.origine.importatoIl) || '').slice(0, 10);
  },
  origine(c){
    const o = c.origine;
    if(o && typeof o === 'object' && o.base) return o.base === 'comunicazioni' ? 'Da WhatsApp / mail' : o.base;
    if(typeof o === 'string' && o) return o;
    return 'Inserito a mano';
  },
  /* il contatto più recente tra mail/WhatsApp archiviati e note del diario: {q:'AAAA-MM-GGTHH:MM', t} */
  ultimoContatto(c){
    const cand = [], m = (this.ultime || {})[c.id];
    if(m && m.quando) cand.push({q:m.quando, t:m.canale === 'email' ? 'mail' : 'WhatsApp', k:m.canale === 'email' ? 'email' : 'whatsapp',
      testo:m.testo || '', da:m.da || ''});
    (c.seguiti || []).forEach(n => { if(n.data) cand.push({q:n.data + 'T' + (n.ora || '00:00'), t:(n.tipo || 'nota').toLowerCase(),
      k:(n.tipo || 'nota').toLowerCase(), testo:(n.testo || '').trim(), esito:n.esito || ''}); });
    return cand.sort((a, b) => b.q.localeCompare(a.q))[0] || null;
  },
  /* v3.18.0 (15/10/2026) — colonne dei dati gestionale importati con la lista (es. «VinS Capasso Ott 2026»): si vedono e si ordinano */
  COL_ALBERT: [['alb_ultimoIncontro', 'Ultimo incontro'], ['alb_numCond', 'NumCond'], ['alb_livello', 'Livello'], ['alb_condAlbert', 'Cond. in gestionale'], ['alb_condAmministrati', 'Cond. amministrati'], ['alb_preventivato', 'Preventivato'],
    ['alb_deliberato', 'Deliberato (gestionale)'], ['alb_fatturato', 'Fatturato'], ['alb_incassato', 'Incassato']],
  conAlbert(cl){ this._conAlb = cl.some(c => c.datiAlbert); return this._conAlb; },
  /* ordinamento per colonna: clic sull'intestazione, di nuovo per invertire, la terza volta si toglie */
  thOrd(k, t){
    const o = this.colOrd || {}, att = o.k === k;
    return `<th class="${k === 'deliberato' ? 'num ' : ''}th-ord ${att ? 'attivo' : ''}" title="Ordina per ${t.toLowerCase()}"
      onclick="Clienti.ordinaCol('${k}')">${t} <span class="freccia">${att ? (o.dir > 0 ? '▲' : '▼') : '↕'}</span></th>`;
  },
  ordinaCol(k){
    const o = this.colOrd || {};
    this.colOrd = o.k !== k ? {k, dir:1} : o.dir > 0 ? {k, dir:-1} : null;
    this.salvaPreferenze(); vaiA('clienti');
  },
  valoreCol(c, k){
    const del = (c.delibere || []).map(d => d.data || '').sort();
    switch(k){
      case 'nome': return (c.nome || '').toLowerCase();
      case 'contatti': return (c.telefono || c.email || '').toLowerCase();
      case 'indirizzo': return (c.indirizzo || c.citta || '').toLowerCase();
      case 'stato': return REGOLE.ordineStati.indexOf(REGOLE.statoCliente(c));
      case 'inserito': return this.dataInserimento(c);
      case 'contatto': return (this.ultimoContatto(c) || {}).q || '';
      case 'delibera': return del.length ? del[del.length - 1] : '';
      case 'deliberato': return (c.delibere || []).reduce((t, d) => t + (Number(d.importo) || 0), 0);
    }
    if(k.startsWith('alb_')){ const v = (c.datiAlbert || {})[k.slice(4)]; return v == null || v === '' ? '' : (typeof v === 'number' ? v : String(v)); }
    return '';
  },
  // v1.136.0 — ordine alfabetico «umano»: senza simboli iniziali (es. «-GIOVANNI»), maiuscole e accenti indifferenti
  chiaveNome(c){ return (c.nome || '').replace(/^[^\p{L}\p{N}]+/u, '').trim(); },
  confronta(a, b){
    const nome = this.chiaveNome(a).localeCompare(this.chiaveNome(b), 'it', {sensitivity:'base', numeric:true});
    const o = this.colOrd;
    if(o){
      const x = this.valoreCol(a, o.k), y = this.valoreCol(b, o.k);
      const vx = x === '' || x == null, vy = y === '' || y == null;
      if(vx !== vy) return vx ? 1 : -1;                  // i vuoti sempre in fondo
      const r = typeof x === 'number' ? x - y : String(x).localeCompare(String(y), 'it');
      return r * o.dir || nome;
    }
    const uc = c => (this.ultimoContatto(c) || {}).q || '';
    if(this.ordina === 'inserito') return this.dataInserimento(b).localeCompare(this.dataInserimento(a)) || nome;
    if(this.ordina === 'contatto-vecchio') return uc(a).localeCompare(uc(b)) || nome;      // mai contattati per primi
    if(this.ordina === 'contatto-recente') return uc(b).localeCompare(uc(a)) || nome;
    return nome;
  },
  leggiPreferenze(){
    if(this._pref) return; this._pref = true;
    try { Object.assign(this, JSON.parse(localStorage.getItem('guida-tc-clienti-vista') || '{}')); } catch(e){}
    // v1.136.0 — una volta sola: l'elenco riparte in ordine alfabetico (le scelte successive restano)
    try { if(!localStorage.getItem('guida-tc-clienti-alfa')){ this.ordina = 'nome'; this.colOrd = null; this.raggruppa = '';
      localStorage.setItem('guida-tc-clienti-alfa', '1'); this.salvaPreferenze(); } } catch(e){}
    if(!Array.isArray(this.escluse)) this.escluse = [];
    if(!Array.isArray(this.tipiEsclusi)) this.tipiEsclusi = [];
  },
  salvaPreferenze(){
    try { localStorage.setItem('guida-tc-clienti-vista', JSON.stringify({raggruppa:this.raggruppa, ordina:this.ordina, escluse:this.escluse, tipiEsclusi:this.tipiEsclusi, listaLavoro:this.listaLavoro || '', iconePer:this.iconePer || 'file', colOrd:this.colOrd || null})); } catch(e){}
  },
  imposta(k, v){ this[k] = v; this.salvaPreferenze(); vaiA('clienti', true); },
  commutaOrigine(o, dentro){
    this.escluse = dentro ? this.escluse.filter(x => x !== o) : [...new Set([...this.escluse, o])];
    this.salvaPreferenze(); vaiA('clienti', true);
  },
  /* ---- icone dei file di origine: 5 forme x 4 colori, scelte da Vincenzo ---- */
  FORME:['cerchio', 'quadrato', 'triangolo', 'rombo', 'stella'],
  COLORI:{giallo:'#f5d000', blu:'#1d4ed8', verde:'#16a34a', rosso:'#dc2626'},
  icone:null,
  async caricaIcone(){
    try { this.icone = (await API.get('/origini-icone')).icone || {}; } catch(e){ this.icone = {}; }
  },
  svgIcona(id, px){
    px = px || 18;
    const [forma, col] = (id || '').split('-'), c = this.COLORI[col];
    if(!c) return '';
    const s = 'fill="' + c + '" stroke="#1f2937" stroke-width="1.4"';
    const f = {cerchio:`<circle cx="10" cy="10" r="7.5" ${s}/>`, quadrato:`<rect x="3" y="3" width="14" height="14" rx="1.5" ${s}/>`,
      triangolo:`<polygon points="10,2.5 18,17 2,17" ${s}/>`, rombo:`<polygon points="10,1.5 18.5,10 10,18.5 1.5,10" ${s}/>`,
      stella:`<polygon points="10,1.5 12.4,7.3 18.6,7.6 13.8,11.6 15.4,17.8 10,14.3 4.6,17.8 6.2,11.6 1.4,7.6 7.6,7.3" ${s}/>`}[forma];
    return f ? `<svg class="ic-orig" width="${px}" height="${px}" viewBox="0 0 20 20" aria-hidden="true">${f}</svg>` : '';
  },
  iconaDi(c){ return (this.icone || {})[this.origine(c)] || ''; },
  /* v1.125.0 — icona per tipo di soggetto (chiave «tipo:<categoria>» nello stesso archivio delle icone);
     sulla mappa si sceglie se distinguere i punti per file di origine o per tipo di soggetto */
  iconePer: 'file',
  iconaTipo(c){ return (this.icone || {})['tipo:' + this.categoria(c)] || ''; },
  iconaMappa(c){ return this.iconePer === 'tipo' ? (this.iconaTipo(c) || this.iconaDi(c)) : (this.iconaDi(c) || this.iconaTipo(c)); },
  scegliIcona(el, o){
    document.querySelectorAll('.ic-pop').forEach(x => x.remove());
    const att = (this.icone || {})[o] || '';
    const pop = document.createElement('div');
    pop.className = 'ic-pop';
    pop.innerHTML = `<div class="ic-pop-tit">Icona per «${U.esc(o.startsWith('tipo:') ? (this.CATEGORIE[o.slice(5)] || o.slice(5)) : o)}»</div><div class="ic-griglia">${Object.keys(this.COLORI).map(col => this.FORME.map(f =>
      `<button title="${f} ${col}" class="${att === f + '-' + col ? 'si' : ''}" data-v="${f}-${col}">${this.svgIcona(f + '-' + col, 22)}</button>`).join('')).join('')}</div>
      <button class="b piccolo fantasma" data-v="">Nessuna icona</button>`;
    pop.addEventListener('click', async e => {
      const b = e.target.closest('button'); if(!b) return;
      e.preventDefault(); e.stopPropagation();
      const r = await API.post('/origini-icone', {origine:o, icona:b.dataset.v}).catch(() => null);
      if(!r || r.errore) return avviso('Icona non salvata', 'err');
      this.icone = r.icone; pop.remove(); vaiA('clienti', true);
    });
    el.closest('.cl-origini').appendChild(pop);
    const chiudi = e => { if(!pop.contains(e.target)){ pop.remove(); document.removeEventListener('click', chiudi, true); } };
    setTimeout(() => document.addEventListener('click', chiudi, true), 0);
  },

  /* clienti dei file di origine inclusi: servono alla mappa e ai suoi contatori */
  /* v1.117.1 — elenco vuoto: dice quale filtro nasconde i clienti e lo toglie con un clic */
  perchéVuoto(){
    const tot = STATO.clienti.length, f = [];
    if(this.escluse.length) f.push(['🗂 File di origine esclusi: ' + this.escluse.length, 'Clienti.escluse=[];Clienti.salvaPreferenze()', 'Includi tutti i file']);
    if(this.filtroSem) f.push(['Semaforo: ' + this.SEM[this.filtroSem][1], 'Clienti.filtroSem=""', 'Togli']);
    if(this.filtroFid) f.push(['Fidelizzazione: ' + this.filtroFid, 'Clienti.filtroFid=""', 'Togli']);
    if(this.listaLavoro) f.push(['📋 Lista di lavoro: ' + this.listaLavoro, 'Clienti.listaLavoro="";Clienti.salvaPreferenze()', 'Tutti i clienti']);
    if(this.soloContattati) f.push(['Solo i contattati nel periodo scelto', 'Clienti.soloContattati=false', 'Togli']);
    if(this.soloOttimi) f.push(['⭐ Solo ottimo potenziale', 'Clienti.soloOttimi=false', 'Togli']);
    if(this.soloVergini) f.push(['🆕 Vergini da chiamare · Capasso · ', 'Clienti.soloVergini=false', 'Togli']);
    if(this.soloTelefonare) f.push(['📞 Solo da telefonare', 'Clienti.soloTelefonare=false', 'Togli']);
    if((this.tipiEsclusi || []).length) f.push(['Tipi di soggetto nascosti: ' + this.tipiEsclusi.length, 'Clienti.tipiEsclusi=[];Clienti.salvaPreferenze()', 'Mostra tutti i tipi']);
    if(this.filtroStato) f.push(['Stato: ' + (REGOLE.etichettaStato[this.filtroStato] || this.filtroStato), 'Clienti.filtroStato=""', 'Tutti gli stati']);
    if(this.cerca) f.push(['Ricerca: «' + this.cerca + '»', 'Clienti.cerca=""', 'Cancella']);
    if(this.filtroProp) f.push(['Proprietà: ' + this.filtroProp, 'Clienti.filtroProp=""', 'Togli']);
    return `<div class="box giallo cl-vuoto"><div class="tit">Nessun cliente con questi filtri (su ${tot})</div>
      <p>I filtri si sommano: basta che uno non corrisponda e il cliente sparisce. Attivi adesso:</p>
      ${f.map(([t, az, b]) => `<p>• ${U.esc(t)} <button class="b piccolo" onclick="${az};vaiA('clienti',true)">${b}</button></p>`).join('')}
      <button class="b primario" onclick="Clienti.escluse=[];Clienti.tipiEsclusi=[];Clienti.listaLavoro='';Clienti.soloContattati=false;Clienti.soloOttimi=false;Clienti.soloTelefonare=false;Clienti.filtroStato='';Clienti.cerca='';Clienti.salvaPreferenze();vaiA('clienti',true)">Togli tutti i filtri</button></div>`;
  },

  visibili(){ return STATO.clienti.filter(c => (!(c.cestino || c.disattivato) || this.listaLavoro === this.LISTA_DISATTIVATI) && !(typeof Intercetta !== 'undefined' && Intercetta.parcheggiato(c) && ![Intercetta.LISTA, Intercetta.MAILING].includes(this.listaLavoro)) && (this.listaLavoro ? (c.listeLavoro || []).includes(this.listaLavoro) : !this.escluse.includes(this.origine(c))) && (!this.soloContattati || this.contattato(c))
    && (this.mostraFuori || !c.fuoriTarget) && (!this.soloOttimi || c.ottimoPotenziale) && (!this.soloVergini || (this.vergine(c) && (c.listeLavoro || []).includes(this.LISTA_VERGINI))) && (!this.livelloMin || ((c.livelloEA || {}).n || 0) >= this.livelloMin) && (!this.soloTelefonare || Urgenti.ha('cliente', c.id)) && !this.tipiEsclusi.includes(this.categoria(c)) && this.passaProp(c) && this.passaZona(c) && (!this.filtroTipo || this.categoria(c) === this.filtroTipo)); },
  /* tipo di soggetto (v1.104.0): divide le liste per amministratori, privati, aziende…
     la scelta fatta a mano (tipoSoggetto) vince sul ruolo scritto nella lista */
  tipiEsclusi: [],
  CATEGORIE:{ente:'Comuni ed enti', tecnico:'Uffici tecnici', amministratore:'Ragionerie e servizi finanziari', pubblico:'Sindaci e amministratori locali',
             azienda:'Fornitori e distributori', privato:'Altri contatti', avvocato:'Consulenti', retail:'Società partecipate',
             condominio:'Scuole ed edifici pubblici', altro:'Altro'},
  categoria(c){
    if(c.settore === 'retail' || c.settore === 'pubblico' || c.settore === 'privato') return c.settore;
    if(c.tipoSoggetto && this.CATEGORIE[c.tipoSoggetto]) return c.tipoSoggetto;
    const r = (c.ruolo || '').toLowerCase();
    if(['azienda', 'società', 'societa', 'hotel', 'impresa'].includes(r)) return 'azienda';
    return this.CATEGORIE[r] ? r : 'altro';
  },
  /* v1.141.0 (02/10/2026) — SETTORE del cliente: i 4 mercati. Si cambia con un clic nella scheda
     (es. un privato salvato per errore come amministratore) e si allineano ruolo, tipo e ramo della fidelizzazione. */
  SETTORI:{amministratore:['🏢', 'Amministratore'], privato:['🏠', 'Privato'], retail:['🏪', 'Retail / imprese'],
           pubblico:['🏛', 'Pubblico · curia · terzo settore']},
  settoreDi(c){
    if(this.SETTORI[c.settore]) return c.settore;
    const k = this.categoria(c);
    return k === 'privato' ? 'privato' : k === 'azienda' ? 'retail' : k === 'ente' ? 'pubblico' : 'amministratore';
  },
  allineaSettore(c){
    const s = c.settore;
    if(!this.SETTORI[s]) return;
    c.tipoSoggetto = s === 'privato' ? 'privato' : s === 'amministratore' ? (['tecnico', 'avvocato'].includes(c.tipoSoggetto) ? c.tipoSoggetto : 'amministratore') : 'altro';
    if(s === 'privato') c.ruolo = 'privato';
    else if(s === 'retail') c.ruolo = 'azienda';
    else if(s === 'pubblico') c.ruolo = 'ente';
    else if(!['amministratore', 'condominio', 'tecnico'].includes(c.ruolo)) c.ruolo = 'amministratore';
    // il ramo della fidelizzazione segue il settore: privati -> Privati, gli altri -> Amministratori
    if(c.fidelizzazione) c.fidelizzazione.ramo = s === 'privato' ? 'privati' : 'amministratori';
  },
  barraSettore(c){
    const s = this.settoreDi(c);
    const lv = c.livelloEA;
    return `<div class="azioni" style="margin:6px 0"><button class="b piccolo primario" title="Apre «Nuovo Soggetto» su gestionale (EDAC) e lo compila con questo cliente: salvi tu"
        onclick="Clienti.creaSuAlbert('${U.esc(c.id)}')">🆕 Crea su gestionale (EDAC)</button>
      <a class="b piccolo giallo" title="Trascinalo nella barra dei preferiti; su gestionale, in «Nuovo Soggetto», cliccalo"
        href="javascript:fetch('http://127.0.0.1:9900/api/albert/script-cliente',{cache:'no-store'}).then(r=>r.text()).then(s=>(0,eval)(s))"
        onclick="avviso('Non cliccarlo qui: trascinalo nella barra dei preferiti e usalo dentro gestionale','err');return false">📌 VinS → Crea cliente</a>
      ${c.tipoAlbert ? `<small class="cl-origine">gestionale: ${U.esc(c.tipoAlbert)}</small>` : ''}</div>` + (lv ? `<div class="box" style="border-left:6px solid ${this.LIV_COLORI[lv.n]}">${this.livello(c, true)} <b>Livello ${lv.n} · ${U.esc(lv.nome)}</b>
      <small class="cl-origine">punteggio ${lv.punteggio}/100 · ricalcolato a ogni lista importata (${U.esc(lv.calcolato)})</small><br><small>${U.esc(lv.perche)}</small><br><small>➡ ${U.esc(lv.azione)}</small></div>` : '')
      + `<div class="cl-settore"><b>Settore</b>${Object.entries(this.SETTORI).map(([k, [ic, n]]) =>
      `<button class="b piccolo ${k === s ? 'primario' : ''}" onclick="Clienti.impostaSettore('${c.id}','${k}')">${ic} ${n}</button>`).join('')}
      ${c.settore ? '' : '<small class="cl-origine">dedotto dal ruolo: cliccane uno per confermarlo</small>'}</div>`;
  },
  async impostaSettore(cid, s){
    const c = STATO.clienti.find(x => x.id === cid); if(!c || !this.SETTORI[s]) return;
    c.settore = s; this.allineaSettore(c);
    await API.post('/clienti', {clienti: STATO.clienti});
    avviso(c.nome + ': settore ' + this.SETTORI[s][1], 'ok');
    this.apri(cid);
  },
  commutaTipo(t, dentro){
    this.tipiEsclusi = dentro ? this.tipiEsclusi.filter(x => x !== t) : [...new Set([...this.tipiEsclusi, t])];
    this.salvaPreferenze(); vaiA('clienti', true);
  },
  barraTipi(){
    const conti = {};
    STATO.clienti.filter(c => !this.escluse.includes(this.origine(c)) && (this.mostraFuori || !c.fuoriTarget))
      .forEach(c => { const k = this.categoria(c); conti[k] = (conti[k] || 0) + 1; });
    return `<div class="cl-origini"><b>Tipo di soggetto</b> <small class="cl-origine">nelle liste spuntate · togli la spunta per nascondere</small><br>
      ${Object.entries(this.CATEGORIE).filter(([k]) => conti[k]).map(([k, n]) => `<label class="cl-filtro ${this.tipiEsclusi.includes(k) ? 'escluso' : ''}">
        <input type="checkbox" ${this.tipiEsclusi.includes(k) ? '' : 'checked'} onchange="Clienti.commutaTipo('${k}', this.checked)">
        <span class="ic-scelta" title="Scegli l’icona di questo tipo di soggetto" onclick="event.preventDefault();event.stopPropagation();Clienti.scegliIcona(this, 'tipo:${k}')">${this.svgIcona((this.icone || {})['tipo:' + k]) || '<span class=ic-vuota>+</span>'}</span>
        ${n} <b>${conti[k]}</b></label>`).join('')}
      <span class="cl-icone-per">Icone sulla mappa per
        <button class="b piccolo ${this.iconePer !== 'tipo' ? 'primario' : 'fantasma'}" onclick="Clienti.imposta('iconePer','file')">file di origine</button>
        <button class="b piccolo ${this.iconePer === 'tipo' ? 'primario' : 'fantasma'}" onclick="Clienti.imposta('iconePer','tipo')">tipo di soggetto</button></span>
      <button class="b piccolo fantasma" onclick="Clienti.tipiEsclusi=Object.keys(Clienti.CATEGORIE).filter(k=>k!=='amministratore'&&k!=='avvocato');Clienti.salvaPreferenze();vaiA('clienti',true)">Solo amministratori e avvocati</button>
      ${this.tipiEsclusi.length ? `<button class="b piccolo fantasma" onclick="Clienti.tipiEsclusi=[];Clienti.salvaPreferenze();vaiA('clienti',true)">Tutti i tipi</button>` : ''}</div>`;
  },
  /* ottimo potenziale: lista dei migliori da ricontattare per primi (v1.117.2: dal popup della mappa la stella si toglie con un clic) */
  soloOttimi: false,
  /* v3.23.0 (15/10/2026) — «vergini»: mai contattati (nessuna nota/telefonata/mail, non segnati contattati, nessuna spunta di lista),
     non fuori zona e non da girare. Per vedere sulla mappa solo chi si può ancora chiamare */
  soloVergini: false,
  LISTA_VERGINI: 'VinS Capasso Ott 2026',   // i vergini si cercano solo qui, e solo in zona  (fuoriZona esclusi)
  vergine(c){ return !(c.seguiti || []).length && !Object.keys(c.contattati || {}).length && !((c.spuntaLista || {}).stato) && !c.fuoriZona && !c.daGirare && !c.fuoriTarget && !c.intercettare && !c.soloMailing && !c.cestino && !c.palazzo; },
  livelloMin: 0,
  /* v1.181.0 — livello 1–6 del cliente (6 sfumature di blu EA): chiede preventivi e fa deliberare */
  LIV_COLORI:{0:'#C9CED8', 1:'#E3EAF8', 2:'#A9BEEA', 3:'#6E8FD6', 4:'#3D63B8', 5:'#1D3F8F', 6:'#0B1F4D'},
  LIV_NOMI:{0:'Escluso', 1:'Freddo', 2:'Tiepido', 3:'Collezionista', 4:'Promettente', 5:'Fedele', 6:'Partner'},
  livello(c, grande){
    const l = c && c.livelloEA; if(!l) return '';
    const fr = l.prima == null || l.prima === l.n ? '' : l.n > l.prima ? '<i class="liv-su">↑</i>' : '<i class="liv-giu">↓</i>';
    return `<span class="liv liv-${l.n}${grande ? ' liv-grande' : ''}" style="background:${this.LIV_COLORI[l.n]}" title="Livello ${l.n} · ${U.esc(l.nome)} (punteggio ${l.punteggio})\n${U.esc(l.perche)}\n➡ ${U.esc(l.azione)}">${l.n || '–'}</span>${fr}`;
  },
  soloTelefonare: false,   // v1.118.1: solo quelli nella lista «Da telefonare»
  async segnaOttimo(id, si){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    if(si){
      const n = prompt('⭐ Ottimo potenziale: perché? (facoltativo)\n(es. gestisce 40 condomini in centro, interessato alle facciate)', (c.ottimoPotenziale || {}).nota || '');
      if(n === null) return;
      c.ottimoPotenziale = {data:(c.ottimoPotenziale || {}).data || U.oggi(), nota:n.trim(), ricontattare:true};
    } else {
      if(!confirm('Togliere «ottimo potenziale» da ' + c.nome + '?')) return;
      delete c.ottimoPotenziale;
    }
    await API.post('/clienti', {clienti: STATO.clienti});
    avviso(si ? '⭐ ' + c.nome + ': ottimo potenziale, da ricontattare' : 'Tolto', 'ok');
    if(this.mappa) try { this.mappa.closePopup(); } catch(e){}
    vaiA('clienti', true);
  },
  /* v3.20.0 (15/10/2026) — «Da girare»: il cliente va passato ad altri (collega, RA…). Nota nel diario,
     lista di lavoro «Clienti da girare» e sparisce dalla mappa (resta visibile aprendo quella lista) */
  LISTA_GIRARE: 'Clienti da girare',
  LISTA_DISATTIVATI: '🗑 Cestino · da disattivare',
  /* v3.30.0 (16/10/2026) — CESTINO: il contatto esce da tutte le liste e da mappa/elenco (si vede solo aprendo la lista Cestino),
     con il motivo (numero errato, deceduto, non è amministratore…) e le liste da cui è uscito, per poterlo riattivare */
  /* v3.31.0 — le altre schede della STESSA persona (stesso telefono, stessa mail o stesso nome): la pulizia vale su tutte */
  gemelli(c){
    const tel = x => [x.telefono, ...((x.telefoni || []).map(t => t.numero))].map(n => (n || '').replace(/\D/g, '').slice(-9)).filter(n => n.length >= 8);
    const nome = x => (x.nome || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/\b(amm|avv|dott|dottssa|ing|arch|geom|studio)\b\.?/g, '').replace(/[^a-z]+/g, ' ').trim().split(' ').sort().join(' ');
    const T = new Set(tel(c)), E = (c.email || '').toLowerCase().trim(), N = nome(c);
    return STATO.clienti.filter(x => x.id !== c.id && !(x.cestino || x.disattivato) &&
      (tel(x).some(n => T.has(n)) || (E && (x.email || '').toLowerCase().trim() === E) ||
       // stesso nome vale solo se non ci sono recapiti diversi (gli omonimi con altro telefono/mail restano fuori)
       (N.length > 5 && nome(x) === N && !(tel(x).length && T.size && !tel(x).some(n => T.has(n))) && !(E && x.email && x.email.toLowerCase().trim() !== E))));
  },
  async cestina(id, motivo, nota){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    const gem = this.gemelli(c);
    if(!motivo){ motivo = prompt('🗑 Mettere ' + c.nome + ' nel cestino: motivo?\n(es. deceduto · non è amministratore · cessata attività · chiede di non essere contattato)', ''); if(motivo === null) return; motivo = motivo.trim() || 'senza motivo'; }
    let tutti = [c];
    if(gem.length && confirm('Ho trovato ' + gem.length + ' altre schede della stessa persona:\n\n' + gem.map(x => '• ' + x.nome + ' · ' + (x.telefono || x.email || '') + ' · liste: ' + ((x.listeLavoro || []).join(', ') || '—')).join('\n')
      + '\n\nMetto nel cestino anche queste (stesso motivo)?')) tutti = tutti.concat(gem);
    const liste = new Set();
    tutti.forEach(x => {
      const pr = (x.listeLavoro || []).filter(l => l !== this.LISTA_DISATTIVATI); pr.forEach(l => liste.add(l));
      x.cestino = {data:U.oggi(), motivo, dalleListe:[...new Set([...((x.cestino || x.disattivato || {}).dalleListe || []), ...pr])], numero:x.telefono || '', insiemeA:tutti.filter(y => y !== x).map(y => y.id)};
      delete x.disattivato; x.listeLavoro = [this.LISTA_DISATTIVATI]; x.modificato = new Date().toISOString();
      if(x !== c || !nota) (x.seguiti = x.seguiti || []).push({id:U.id(), data:U.oggi(), ora:new Date().toTimeString().slice(0, 5), tipo:'nota', testo:'🗑 Nel cestino: ' + motivo + (x !== c ? ' (stessa persona di «' + c.nome + '»)' : '')});
    });
    await API.post('/clienti', {clienti: STATO.clienti});
    avviso('🗑 ' + tutti.length + (tutti.length > 1 ? ' schede' : ' scheda') + ' nel cestino (' + motivo + ')' + (liste.size ? ' · tolte da «' + [...liste].join('», «') + '»' : ''), 'ok');
    try { chiudiModale(); } catch(e){}
    if(this.mappa) try { this.mappa.closePopup(); } catch(e){}
    vaiA('clienti', true);
  },
  /* rimette il contatto nelle liste da cui era uscito (numero giusto trovato) */
  async riattiva(id){
    const c = STATO.clienti.find(x => x.id === id); const k = c && (c.cestino || c.disattivato); if(!k) return;
    c.listeLavoro = [...new Set([...(c.listeLavoro || []).filter(x => x !== this.LISTA_DISATTIVATI), ...(k.dalleListe || [])])];
    (c.seguiti = c.seguiti || []).push({data:U.oggi(), ora:new Date().toTimeString().slice(0, 5), tipo:'nota', testo:'↺ Tolto dal cestino, rimesso in ' + (k.dalleListe || []).join(', ')});
    const ins = (k.insiemeA || []).map(i => STATO.clienti.find(x => x.id === i)).filter(x => x && x.cestino);
    if(ins.length && confirm('Tolgo dal cestino anche le altre ' + ins.length + ' schede della stessa persona?')) ins.forEach(x => {
      x.listeLavoro = [...new Set([...(x.listeLavoro || []).filter(l => l !== this.LISTA_DISATTIVATI), ...(x.cestino.dalleListe || [])])]; delete x.cestino; x.modificato = new Date().toISOString(); });
    delete c.disattivato; delete c.cestino; c.modificato = new Date().toISOString();
    await API.post('/clienti', {clienti: STATO.clienti}); avviso('↺ ' + c.nome + ' riattivato', 'ok'); this.apri(id);
  },
  async segnaGirare(id, si){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    const L = this.LISTA_GIRARE;
    if(si){
      const n = prompt('↪ Da girare: a chi e perché? (es. «a Scherillo, zona Vomero» · «all\'RA, cliente in contenzioso»)', (c.daGirare || {}).nota || '');
      if(n === null) return;
      c.daGirare = {data:U.oggi(), nota:n.trim()};
      c.listeLavoro = [...new Set([...(c.listeLavoro || []), L])];
      (c.seguiti = c.seguiti || []).push({data:U.oggi(), ora:new Date().toTimeString().slice(0, 5), tipo:'nota', testo:'↪ Da girare' + (n.trim() ? ': ' + n.trim() : '')});
    } else {
      if(!confirm('Togliere «da girare» da ' + c.nome + '? Torna sulla mappa.')) return;
      delete c.daGirare;
      c.listeLavoro = (c.listeLavoro || []).filter(x => x !== L);
      (c.seguiti = c.seguiti || []).push({data:U.oggi(), ora:new Date().toTimeString().slice(0, 5), tipo:'nota', testo:'↺ Non più da girare: torna in lavorazione'});
    }
    await API.post('/clienti', {clienti: STATO.clienti});
    avviso(si ? '↪ ' + c.nome + ': da girare (lista «' + L + '», tolto dalla mappa)' : 'Tolto da «da girare»', 'ok');
    if(this.mappa) try { this.mappa.closePopup(); } catch(e){}
    vaiA('clienti', true);
  },
  bottoneGirare(c){
    return c.daGirare ? `<button class="b piccolo fantasma" title="${U.esc(c.daGirare.nota || '')}" onclick="Clienti.segnaGirare('${c.id}', false)">↪ Da girare (${U.data(c.daGirare.data)}) ✕</button>`
      : `<button class="b piccolo" onclick="Clienti.segnaGirare('${c.id}', true)">↪ Da girare</button>`;
  },
  /* dall'elenco: un clic mette o toglie la stella, senza domande (la nota si scrive nella scheda) */
  /* v1.184.0 — crea il cliente su gestionale (EDAC): scegli il tipo di soggetto, poi gestionale si apre su «Nuovo Soggetto»
     e il segnalibro «📌 VinS → Crea cliente» compila indirizzo (Google), sede Napoli 01, tipo, anagrafica,
     canale e origine «Ricerca attiva», consenso Sì. Il salvataggio resta un tuo clic. */
  TIPI_ALBERT:['Privato', 'Condominio', 'Amministratore', 'Azienda', 'Studio Tecnico', 'Struttura Religiosa', 'Altro'],
  async creaSuAlbert(id){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    if(!(c.indirizzo || '').trim() || !c.placeId){   // v3.64.6: indirizzo della sede confermato da Google Maps prima di gestionale
      let q = prompt('Indirizzo della sede di «' + c.nome + '» (lo verifico con Google Maps):\nes. Via Toledo 3, 80134 Napoli', c.indirizzo || '');
      if(!q || !q.trim()) return avviso('Senza indirizzo gestionale non può localizzare il soggetto', 'err');
      const g = await API.get('/geocodifica?q=' + encodeURIComponent(q.trim())).catch(() => ({errore:'server non raggiungibile'}));
      if(g.errore || g.stato === 'non_trovato') return avviso('Google non trova «' + q + '»' + (g.errore ? ': ' + g.errore : '') + '. Riprova con via, civico e città', 'err');
      const ok = confirm('Google Maps ha trovato:\n\n📍 ' + g.indirizzoGoogle + '\n(precisione: ' + (g.precisione || '?') + (g.stato === 'da_verificare' ? ' · DA VERIFICARE' : '') + ')'
        + (g.altri && g.altri.length ? '\n\nAltri risultati:\n• ' + g.altri.join('\n• ') : '') + '\n\nOK = è la sede giusta · Annulla = riscrivo l’indirizzo');
      if(!ok) return avviso('Indirizzo non confermato: riprova con «Crea su gestionale»', 'err');
      c.indirizzo = g.indirizzoGoogle; c.lat = g.lat; c.lng = g.lng; c.placeId = g.placeId; c.indirizzoConfermatoIl = U.oggi();
      const m = c.indirizzo.match(/\b(\d{5})\s+([^,]+?)(?:\s+[A-Z]{2})?,/);
      if(m){ c.cap = m[1]; c.citta = m[2].trim(); }
      c.modificato = new Date().toISOString();
      await API.post('/clienti', {clienti: STATO.clienti});
      avviso('📍 Sede confermata da Google: ' + c.indirizzo, 'ok');
    }
    const base = c.tipoAlbert || ({privato:'Privato', condominio:'Condominio', amministratore:'Amministratore', azienda:'Azienda', tecnico:'Studio Tecnico'}[(c.settore || c.tipoSoggetto || c.ruolo || '').toLowerCase()] || 'Privato');
    const scelta = prompt('Tipo di soggetto su gestionale per «' + c.nome + '»:\n' + this.TIPI_ALBERT.map((t, i) => (i + 1) + ' = ' + t).join('\n') + '\n\nScrivi il numero (o il nome):', String(this.TIPI_ALBERT.indexOf(base) + 1));
    if(scelta == null) return;
    const tipo = this.TIPI_ALBERT[+scelta - 1] || this.TIPI_ALBERT.find(t => t.toLowerCase() === scelta.trim().toLowerCase());
    if(!tipo) return avviso('Tipo non valido', 'err');
    const r = await API.post('/albert/cliente-corrente', {clienteId:id, tipo});
    if(r.errore) return avviso(r.errore, 'err');
    c.tipoAlbert = tipo;
    // v1.184.2: prima si controlla che non sia già in anagrafica su gestionale
    const d = await API.get('/albert/cliente-corrente');
    if(d.albertId){
      if(confirm('«' + c.nome + '» è già su gestionale (ID ' + d.albertId + ').\n\nOK = apro la sua scheda su gestionale · Annulla = non faccio nulla'))
        window.open('https://albert.non-usato.invalid/subjects/' + d.albertId + ';type=Soggetto', 'vins-albert');
      return;
    }
    if((d.simili || []).length && !confirm('Su gestionale ci sono soggetti simili:\n\n' + d.simili.map(s => '• ' + s.nome + ' (ID ' + s.albertId + ') — ' + s.perche + (s.indirizzo ? ' — ' + s.indirizzo : '')).join('\n')
        + '\n\nOK = continuo con la creazione · Annulla = mi fermo')) return;
    window.open('https://albert.non-usato.invalid/subjects/0;type=Soggetto', 'vins-albert');
    avviso('gestionale aperto su «Nuovo Soggetto»: conferma la verifica in anagrafica nell’avviso, poi la scheda si compila da sola', 'ok');
    // v1.184.4: se dopo 15 s gestionale non ha chiesto il cliente, lo script automatico 2.0.0 non è installato
    setTimeout(async () => {
      const v = await API.get('/albert/visto').catch(() => ({}));
      if(v.secondiFa != null && v.secondiFa < 20) return;
      modale(`<h3>Su gestionale non è partito nulla</h3>
        <p>Manca l’aggiornamento dello script automatico <b>VinS gestionale 2.0.0</b> (Tampermonkey): quello installato si attiva solo su «Nuova Attività».</p>
        <ol><li>Apri <a href="http://127.0.0.1:9900/albert-vins.user.js" target="_blank"><b>questo link</b></a> e premi <b>Aggiorna</b> (o Installa) in Tampermonkey.</li>
        <li>Torna su gestionale e ricarica la pagina (⌘R): parte da solo.</li></ol>
        <p class="cl-origine">In alternativa, su gestionale clicca il preferito «📌 VinS → Crea cliente».</p>`);
    }, 15000);
  },
  async stellaRapida(id){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    if(c.ottimoPotenziale) delete c.ottimoPotenziale;
    else c.ottimoPotenziale = {data:U.oggi(), nota:'', ricontattare:true};
    await API.post('/clienti', {clienti: STATO.clienti});
    const b = document.querySelector(`button.cl-stella-btn[onclick*="'${id}'"]`);
    if(b){ b.textContent = c.ottimoPotenziale ? '★' : '☆'; b.classList.toggle('si', !!c.ottimoPotenziale); }
    avviso(c.ottimoPotenziale ? '⭐ ' + c.nome + ' tra gli ottimo potenziale' : c.nome + ' tolto dagli ottimo potenziale', 'ok');
  },
  async percorsoWa(id){
    const c = STATO.clienti.find(x => x.id === id);
    if(!confirm('Mando al tuo WhatsApp il percorso per ' + (c ? c.nome : 'il cliente') + '?')) return;
    const r = await API.post('/percorso/invia', {id}).catch(() => ({errore:'Server non raggiungibile'}));
    avviso(r.errore ? r.errore : '📲 Percorso inviato al tuo WhatsApp', r.errore ? 'err' : 'ok');
  },
  async esportaXlsx(cosa){
    const sel = cosa === 'ottimi' ? STATO.clienti.filter(c => c.ottimoPotenziale && !c.fuoriTarget) : this.visibili();
    if(!sel.length) return avviso('Nessun contatto da esportare', 'err');
    const titolo = cosa === 'ottimi' ? 'Ottimo potenziale' : 'Contatti filtrati';
    let r;
    try { r = await fetch('/api/clienti/esporta-xlsx', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({ids:sel.map(c => c.id), titolo})}); }
    catch(e){ return avviso('Server non raggiungibile', 'err'); }
    if(!r.ok) return avviso('Esportazione non riuscita', 'err');
    const nome = decodeURIComponent(((r.headers.get('Content-Disposition') || '').split("''")[1]) || 'contatti.xlsx');
    const a = document.createElement('a'); a.href = URL.createObjectURL(await r.blob()); a.download = nome;
    document.body.appendChild(a); a.click(); a.remove();
    avviso('⬇ ' + sel.length + ' contatti in ' + nome, 'ok');
  },
  /* v1.119.0 — ultimo commerciale e deliberato: due valori della scheda e l'elenco «Deliberati e commerciali» */
  leggiCommDel(c, v){
    if(!document.getElementById('f-ultimoCommerciale')) return;
    const uc = v('ultimoCommerciale').trim(), d = v('deliberato').trim();
    if(uc) c.ultimoCommerciale = uc; else delete c.ultimoCommerciale;
    const dc = v('dataUltimoCommerciale').trim();
    if(dc) c.dataUltimoCommerciale = dc; else delete c.dataUltimoCommerciale;
    if(d !== '' && !isNaN(Number(d))) c.deliberato = Number(d); else delete c.deliberato;
  },
  /* «s.panella@realized-service.it» → «S. Panella»; i nomi scritti a mano restano come sono */
  nomeCommerciale(s){
    s = (s || '').trim(); if(!s.includes('@')) return s;
    return s.split('@')[0].split(/[._-]+/).filter(Boolean).map(p => p[0].toUpperCase() + p.slice(1) + (p.length === 1 ? '.' : '')).join(' ');
  },
  commercialeDi(c){ return this.nomeCommerciale(c.ultimoCommerciale || c.commercialePrecedente || ''); },
  commerciali(){ return [...new Set(STATO.clienti.map(c => this.commercialeDi(c)).filter(Boolean))].sort(); },
  filtroComm: '', soloDeliberati: false, ordineDel: 'deliberato',
  elencoDeliberati(){
    const el = STATO.clienti.filter(c => !c.fuoriTarget && (!this.filtroComm || (this.commercialeDi(c) || '—') === this.filtroComm)
      && (!this.soloDeliberati || Number(c.deliberato) > 0));
    const o = this.ordineDel;
    return el.sort((a, b) => o === 'data' ? (b.dataUltimoCommerciale || '').localeCompare(a.dataUltimoCommerciale || '') || (a.nome || '').localeCompare(b.nome || '') : o === 'nome' ? (a.nome || '').localeCompare(b.nome || '')
      : o === 'commerciale' ? (this.commercialeDi(a) || '~').localeCompare(this.commercialeDi(b) || '~') || (Number(b.deliberato) || 0) - (Number(a.deliberato) || 0)
      : (Number(b.deliberato) || 0) - (Number(a.deliberato) || 0) || (a.nome || '').localeCompare(b.nome || ''));
  },
  apriDeliberati(){ modale(`<div id="cl-del">${this.htmlDeliberati()}</div>`); },
  aggiornaDeliberati(){ const el = document.getElementById('cl-del'); if(el) el.innerHTML = this.htmlDeliberati(); },
  htmlDeliberati(){
    const el = this.elencoDeliberati(), tot = el.reduce((t, c) => t + (Number(c.deliberato) || 0), 0);
    const perComm = {};
    STATO.clienti.filter(c => !c.fuoriTarget).forEach(c => { const k = this.commercialeDi(c) || '—';
      const x = perComm[k] = perComm[k] || {n:0, del:0, nd:0, ult:''}; x.n++;
      if((c.dataUltimoCommerciale || '') > x.ult) x.ult = c.dataUltimoCommerciale; if(Number(c.deliberato) > 0){ x.nd++; x.del += Number(c.deliberato); } });
    const righeComm = Object.entries(perComm).sort((a, b) => b[1].del - a[1].del || b[1].n - a[1].n);
    return `<h3>📋 Deliberati e commerciali</h3>
      <p class="cl-origine">Il commerciale è l’ultimo che ha contattato il cliente: quello scritto a mano, altrimenti quello del CRM.
        I valori si cambiano direttamente qui: si salvano da soli.</p>
      <div class="tab-scroll"><table class="tabdati"><thead><tr><th>Commerciale</th><th>Ultimo contatto</th><th class="num">Clienti</th><th class="num">Con delibera</th><th class="num">Deliberato</th></tr></thead>
        <tbody>${righeComm.map(([k, x]) => `<tr class="${this.filtroComm === k ? 'cl-del-sel' : ''}"><td><a href="#" onclick="Clienti.filtroComm=${U.esc(JSON.stringify(this.filtroComm === k ? '' : k))};Clienti.aggiornaDeliberati();return false">${U.esc(k)}</a></td>
          <td>${x.ult ? U.data(x.ult) : '—'}</td><td class="num">${x.n}</td><td class="num">${x.nd}</td><td class="num">${U.euro(x.del)}</td></tr>`).join('')}</tbody></table></div>
      <div class="cl-del-filtri">
        <select onchange="Clienti.filtroComm=this.value;Clienti.aggiornaDeliberati()"><option value="">Tutti i commerciali</option>
          ${righeComm.map(([k]) => `<option value="${U.esc(k)}" ${this.filtroComm === k ? 'selected' : ''}>${U.esc(k)}</option>`).join('')}</select>
        <label><input type="checkbox" ${this.soloDeliberati ? 'checked' : ''} onchange="Clienti.soloDeliberati=this.checked;Clienti.aggiornaDeliberati()"> Solo con deliberato</label>
        <select onchange="Clienti.ordineDel=this.value;Clienti.aggiornaDeliberati()">${[['deliberato','Ordina per deliberato'],['commerciale','Ordina per commerciale'],['data','Ordina per ultimo contatto'],['nome','Ordina per nome']]
          .map(([k, t]) => `<option value="${k}" ${this.ordineDel === k ? 'selected' : ''}>${t}</option>`).join('')}</select>
        <b>${el.length} clienti · ${U.euro(tot)}</b></div>
      <datalist id="dl-commerciali-del">${this.commerciali().map(n => `<option value="${U.esc(n)}">`).join('')}</datalist>
      <div class="tab-scroll"><table class="tabdati"><thead><tr><th>Cliente</th><th>Ultimo commerciale</th><th>Data ultimo contatto</th><th class="num">Deliberato €</th></tr></thead>
        <tbody>${el.slice(0, 300).map(c => `<tr><td><a href="#" onclick="Clienti.apri('${c.id}');return false"><b>${U.esc(c.nome)}</b></a>
            ${c.zona || c.citta ? `<br><small style="color:var(--tenue)">${U.esc(c.zona || c.citta)}</small>` : ''}</td>
          <td><input type="text" class="cl-del-in" list="dl-commerciali-del" value="${U.esc(c.ultimoCommerciale || '')}"
            placeholder="${U.esc(this.nomeCommerciale(c.commercialePrecedente) || '—')}" onchange="Clienti.salvaCommDel('${c.id}','ultimoCommerciale',this.value)"></td>
          <td><input type="date" class="cl-del-in" style="min-width:130px" value="${U.esc(c.dataUltimoCommerciale || '')}"
            onchange="Clienti.salvaCommDel('${c.id}','dataUltimoCommerciale',this.value)"></td>
          <td class="num"><input type="number" class="cl-del-in num" min="0" step="100" value="${c.deliberato != null ? U.esc(c.deliberato) : ''}"
            onchange="Clienti.salvaCommDel('${c.id}','deliberato',this.value)"></td></tr>`).join('')}</tbody></table></div>
      ${el.length > 300 ? `<p class="cl-origine">Ne mostro 300 su ${el.length}: scegli un commerciale o «Solo con deliberato» per restringere.</p>` : ''}`;
  },
  async salvaCommDel(id, campo, val){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    val = (val || '').trim();
    if(campo === 'deliberato'){ if(val !== '' && !isNaN(Number(val))) c.deliberato = Number(val); else delete c.deliberato; }
    else if(val) c[campo] = val; else delete c[campo];
    try { await API.post('/clienti', {clienti: STATO.clienti}); avviso('Salvato: ' + c.nome, 'ok'); }
    catch(e){ return avviso('Non salvato: ' + e.message, 'err'); }
    this.aggiornaDeliberati();
  },
  /* v1.169.0 — diniego alle informative (croce rossa) e link personale per fissare una telefonata */
  boxDiniego(c){
    const n = c.nienteInformative || {}, ex = (c.fidelizzazione || {}).esclusoConsenso;
    // v3.17.6 — tolto da «Da contattare per il consenso» (Fidelizzazione › Liste): si vede qui come il diniego
    const esc = ex ? `<div class="box giallo"><div class="tit">🚫 Tolto dalle liste di invio (consenso da non chiedere)</div>
        <p>${ex.motivo ? U.esc(ex.motivo) + ' · ' : ''}<small>dal ${U.data(ex.il)}</small><br><small class="cl-origine">Non compare in Fidelizzazione › «Da contattare per il consenso».</small></p>
        <button class="b piccolo fantasma" onclick="Clienti.rimettiConsenso('${c.id}')">Rimetti nell'elenco</button></div>` : '';
    return esc + (n.attivo ? `<div class="box rosso"><div class="tit">❌ Niente comunicazioni informative</div>
        <p>${U.esc(n.riassunto || '')} · <small>${U.esc(n.data || '')} ${U.esc(n.ora || '')}${n.canale ? ' · ' + U.esc(n.canale) : ''}</small>
        ${n.testo ? '<br><small>Messaggio: «' + U.esc(n.testo) + '»</small>' : ''}<br><small class="cl-origine">Riceve solo messaggi di servizio (appuntamenti, preventivi, fatture).</small></p>
        <button class="b piccolo fantasma" onclick="Clienti.diniego('${c.id}', false)">Togli il diniego</button></div>`
      : `<p><button class="b piccolo" style="color:#c0392b;border-color:#f3c6c0" onclick="Clienti.diniego('${c.id}', true)">❌ Niente informative</button>
         ${c.daStimolare ? '<small class="cl-origine">· da stimolare dal ' + U.data(c.daStimolare) + ' (informativa ogni 15 giorni)</small>' : ''}</p>`);
  },
  async rimettiConsenso(cid){
    const c = STATO.clienti.find(x => x.id === cid); if(!c) return;
    const f = c.fidelizzazione = Object.assign({}, c.fidelizzazione); delete f.esclusoConsenso;
    const ora = new Date();
    (c.seguiti = c.seguiti || []).push({id:U.id(), creato:ora.toISOString(), data:U.oggi(), ora:ora.toTimeString().slice(0, 5), durata:0, tipo:'nota', esito:'',
      argomenti:[], testo:'📋 Rimesso in «Da contattare per il consenso»', azioni:[], fasePiramide:'', sottoprodotti:[], modificato:ora.toISOString()});
    c.modificato = ora.toISOString();
    try { await API.post('/clienti', {clienti:STATO.clienti}); } catch(e){ return avviso('Non salvato: ' + e.message, 'err'); }
    this.apri(cid); avviso('Rimesso nell\'elenco da contattare', 'ok');
  },
  async diniego(cid, attivo){
    if(attivo && !confirm('Da ora questo cliente non riceverà più comunicazioni informative (scontistiche, novità). Confermi?')) return;
    const r = await API.post('/clienti/diniego', {clienteId:cid, attivo});
    if(r.errore) return avviso(r.errore, 'err');
    await caricaDati(); this.apri(cid); avviso(attivo ? '❌ Niente informative: segnato' : 'Diniego tolto', 'ok');
  },
  boxTelefonata(c){
    return `<p><button class="b piccolo" onclick="Clienti.linkTelefonata('${c.id}')">📞 Link per fissare una telefonata</button>
      <button class="b piccolo" onclick="Clienti.benvenuto('${c.id}')" title="Messaggio di benvenuto + la tua scheda contatto da aggiungere in rubrica">👋 Benvenuto WhatsApp + mio contatto</button>
      ${c.benvenutoWa ? '<small class="cl-origine">inviato il ' + U.data(c.benvenutoWa) + '</small>' : ''}</p>
      ${this.boxModelliWa(c)}
      <p class="cl-origine">🏷 Proprietà: <b>${(c.proprieta || 'mio') === 'mio' ? 'mia (ricerca mia)' : 'girato da ' + U.esc((c.proprieta || '').slice(7))}</b>${(c.provenienze || []).length ? ' · provenienze: ' + c.provenienze.map(p => p === 'mio' ? 'ricerca mia' : p.slice(7)).join(', ') : ''}${c.palazzo ? ' · 🏢 palazzo' : ''}${c.daArricchire ? ' · 🧩 da arricchire' : ''}${(c.uniti || []).length ? ' · 🔗 uniti ' + c.uniti.length + ' doppioni' : ''}</p>`;
  },
  /* v3.18.3 — quali modelli WhatsApp ha già ricevuto (Messaggi › Modelli, Campagna, Benvenuto) */
  boxModelliWa(c){
    const r = Object.assign({}, c.modelliWa || {});
    if(c.benvenutoWa && !r['presentazione-contatto']) r['presentazione-contatto'] = {il:c.benvenutoWa, titolo:'👋 Presentazione + mio contatto'};
    const pres = r['presentazione-contatto'], altri = Object.entries(r).filter(([k]) => k !== 'presentazione-contatto');
    return `<div class="box ${pres ? 'verde' : 'giallo'}" style="padding:8px 12px"><b>📲 Messaggi WhatsApp</b><br>
      ${pres ? '✅ Presentazione + mio contatto inviata il <b>' + U.data(pres.il) + '</b>' : '❌ Presentazione + mio contatto <b>non ancora inviata</b>'}
      ${altri.map(([k, v]) => '<br>✅ ' + U.esc(v.titolo || k) + ' · ' + U.data(v.il)).join('')}</div>`;
  },
  /* v3.18.1 — 👋 benvenuto ai nuovi clienti: testo modificabile + scheda contatto (vCard) di Vincenzo, prova al 377 */
  BENVENUTO:'Buongiorno{nome}, sono l\'*Arch. Vincenzo Vignola*, il suo tecnico di riferimento *Realized S.r.l.* per i ripristini dei sistemi realized.\n\nLe invio qui sotto la mia *scheda contatto*: tocchi «Aggiungi» e mi salvi in rubrica, così mi trova subito e riceve i nostri aggiornamenti.\n\n- 🧗 lavori su fune, senza ponteggi\n- 🏢 facciate, balconi, coperture e infiltrazioni\n- 💶 lavori anche a rate\n\n> 🚨 Per un\'emergenza mi scriva qui su WhatsApp.\n\n— *Arch. Vincenzo Vignola*\nin collaborazione con Realized S.r.l.\n📞 [cellulare]\n✉️ vgdvignola@gmail.com\n\n_Per non ricevere altri messaggi risponda NO._',
  benvenuto(cid){
    const c = STATO.clienti.find(x => x.id === cid); if(!c) return;
    const nome = c.rivolgersi ? ' ' + c.rivolgersi : '';          // v3.67.0: «Amm. Cognome» / «Dott. Cognome»
    modale(`<h3>👋 Benvenuto WhatsApp · ${U.esc(c.nome)}</h3>
      <p class="cl-origine">Parte dal 348 541 1306: prima il messaggio, poi la tua <b>scheda contatto</b> (il cliente tocca «Aggiungi»). Al numero ${U.esc(c.telefono || '—')}.</p>
      <textarea id="bv-testo" rows="16" style="width:100%">${U.esc(this.BENVENUTO.replace('{nome}', nome))}</textarea>
      <div class="azioni"><button class="b giallo" onclick="Clienti.inviaBenvenuto('${cid}', true)">🧪 Prova solo al 377 961 0657</button>
        <button class="b primario" onclick="Clienti.inviaBenvenuto('${cid}', false)">📲 Invia al cliente</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
  },
  async inviaBenvenuto(cid, test){
    const testo = document.getElementById('bv-testo').value;
    if(!test && !confirm('Invio il benvenuto con la tua scheda contatto al cliente?')) return;
    const r = await API.post('/benvenuto-wa', {clienteId:cid, testo, test});
    if(r.errore) return avviso(r.errore, 'err');
    avviso(r.avviso || (test ? '🧪 Prova inviata al 377' : '👋 Benvenuto inviato'), r.avviso ? 'err' : 'ok');
    if(!test){ chiudiModale(); await caricaDati(); this.apri(cid); }
  },
  async linkTelefonata(cid){
    const r = await API.get('/telefonate/link?cliente=' + encodeURIComponent(cid));
    if(r.errore) return avviso(r.errore, 'err');
    modale(`<h3>📞 Telefonata prenotabile</h3>
      ${r.attivo ? '' : '<div class="box giallo">Accendi «Telefonate prenotabili» e la pagina beta in Comunicazioni → ⚙︎ Quando prepararli.</div>'}
      <p class="cl-origine">Il cliente sceglie un orario da 15 minuti nelle tue fasce telefoniche libere; entra subito in agenda.</p>
      <div class="campo"><label>Messaggio</label><textarea id="tl-testo" style="min-height:110px">${U.esc(r.testo)}</textarea></div>
      <div class="azioni">${r.telefono ? `<a class="b primario" target="_blank" href="https://wa.me/${U.telPulito(r.telefono)}?text=" onclick="this.href='https://wa.me/${U.telPulito(r.telefono)}?text='+encodeURIComponent(document.getElementById('tl-testo').value)">📱 Apri in WhatsApp</a>` : ''}
        <button class="b" onclick="navigator.clipboard.writeText(document.getElementById('tl-testo').value);avviso('Copiato','ok')">Copia</button>
        <button class="b fantasma" onclick="chiudiModale()">Chiudi</button></div>`);
  },
  boxOttimo(c){
    return (c.ottimoPotenziale ? `<div class="box cl-ottimo"><div class="tit">⭐ Ottimo potenziale · <span class="cl-ric-si">da ricontattare</span></div>
      <p>${c.ottimoPotenziale.nota ? U.esc(c.ottimoPotenziale.nota) + ' · ' : ''}<small>segnato il ${U.data(c.ottimoPotenziale.data)}</small></p>
      <button class="b piccolo" onclick="Clienti.segnaOttimo('${c.id}', true)">✎ Nota</button>
      <button class="b piccolo fantasma" onclick="Clienti.segnaOttimo('${c.id}', false)">✕ Togli</button></div>`
      : `<p><button class="b piccolo" onclick="Clienti.segnaOttimo('${c.id}', true)">⭐ Segna ottimo potenziale</button></p>`)
      + `<p>${this.bottoneGirare(c)}${c.daGirare && c.daGirare.nota ? ' <small>' + U.esc(c.daGirare.nota) + '</small>' : ''}</p>`
      + ((c.cestino || c.disattivato) ? `<p class="of-err">🗑 Nel cestino dal ${U.data((c.cestino || c.disattivato).data)} · ${U.esc((c.cestino || {}).motivo || 'numero errato')} · era in: ${U.esc(((c.cestino || c.disattivato).dalleListe || []).join(', ') || '—')}
          <button class="b piccolo" onclick="Clienti.riattiva('${c.id}')">↺ Togli dal cestino</button>
          <button class="b piccolo ${(c.cestino || c.disattivato).albert ? 'primario' : ''}" onclick="Pulizia.albertFatto('${c.id}')">${(c.cestino || c.disattivato).albert ? '✓ disattivato su gestionale il ' + U.data((c.cestino || c.disattivato).albert) : '☐ disattivato su gestionale'}</button></p>` : '')
      + (!(c.cestino || c.disattivato) ? `<p><button class="b piccolo fantasma" onclick="Clienti.cestina('${c.id}')">🗑 Metti nel cestino</button></p>` : '')
      + (typeof Intercetta !== 'undefined' && !(c.cestino || c.disattivato) ? Intercetta.box(c) : '');
  },
  /* liste sporche (v1.104.0): chi non è studio legale né amministrazione condomini si segna e si nasconde */
  mostraFuori: false,
  async segnaFuori(id, si){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    if(si){
      const m = prompt('Perché ' + c.nome + ' non è pertinente?\n(es. studio dentistico, commercialista, negozio)', (c.fuoriTarget || {}).motivo || '');
      if(m === null) return;
      c.fuoriTarget = {motivo:m.trim() || 'non risulta studio legale né amministrazione condomini', data:U.oggi()};
    } else {
      if(!confirm('Rimettere ' + c.nome + ' tra i soggetti pertinenti?')) return;
      delete c.fuoriTarget;
    }
    await API.post('/clienti', {clienti: STATO.clienti});
    avviso(si ? c.nome + ': segnato non pertinente e nascosto' : c.nome + ': di nuovo pertinente', 'ok');
    if(this.mappa) try { this.mappa.closePopup(); } catch(e){}
    vaiA('clienti', true);
  },
  avvisoFuori(c){
    return c.fuoriTarget ? `<div class="box rosso cl-fuori"><div class="tit">⚠ Non pertinente</div>
      <p>Non risulta studio legale né amministrazione condomini: <b>${U.esc(c.fuoriTarget.motivo)}</b> <small>(verificato il ${U.data(c.fuoriTarget.data)})</small></p>
      <button class="b piccolo" onclick="Clienti.segnaFuori('${c.id}', false)">↺ È pertinente</button></div>` : '';
  },
  /* contattati per anno (v1.104.0): c.contattati = {"2026": {data, nota}} */
  annoContatti: String(new Date().getFullYear()),
  soloContattati: false,
  contattato(c, anno){ return !!((c.contattati || {})[anno || this.annoContatti]); },
  /* chi è il soggetto: amministratore e avvocato si ricontattano, il privato no */
  TIPI_SOGGETTO:{amministratore:['Amministratore', true], avvocato:['Avvocato', true], tecnico:['Tecnico', true], privato:['Privato', false], altro:['Altro', true]},
  tipoSoggetto(c){
    if(c.tipoSoggetto && this.TIPI_SOGGETTO[c.tipoSoggetto]) return c.tipoSoggetto;
    return {amministratore:'amministratore', condominio:'amministratore', privato:'privato', tecnico:'tecnico', avvocato:'avvocato'}[c.ruolo] || 'altro';
  },
  // la scelta fatta al contatto vince; senza scelta decide il tipo (il privato no)
  daRicontattare(c){
    const e = (c.contattati || {})[this.annoContatti];
    return e && typeof e.ricontattare === 'boolean' ? e.ricontattare : this.TIPI_SOGGETTO[this.tipoSoggetto(c)][1];
  },
  etichettaContatto(c){
    const t = this.TIPI_SOGGETTO[this.tipoSoggetto(c)];
    return `${t[0]} · ${this.daRicontattare(c) ? '<span class="cl-ric-si">da ricontattare</span>' : '<span class="cl-ric-no">contattato, non ricontattare</span>'}`;
  },
  async segnaContattato(id, si){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    const a = this.annoContatti, prima = (c.contattati || {})[a];
    if(si){
      const t0 = this.tipoSoggetto(c), ric0 = this.daRicontattare(c);
      modale(`<h3>✓ Contattato nel ${a}</h3><p><b>${U.esc(c.nome)}</b></p>
        <div class="campo"><label>Chi è</label><div class="cl-tipi">${Object.entries(this.TIPI_SOGGETTO).map(([k, [n, r]]) =>
          `<label class="interruttore"><input type="radio" name="cl-tipo" value="${k}" ${k === t0 ? 'checked' : ''}
            onchange="document.getElementById('cl-es-${r ? 'ric' : 'fatto'}').checked=true"> ${n}</label>`).join('')}</div></div>
        <div class="campo"><label>Esito</label><div class="cl-tipi">
          <label class="interruttore"><input type="radio" name="cl-esito" id="cl-es-fatto" value="fatto" ${ric0 ? '' : 'checked'}> ✓ Contattato <small class="cl-origine">non ricontattare</small></label>
          <label class="interruttore"><input type="radio" name="cl-esito" id="cl-es-ric" value="ric" ${ric0 ? 'checked' : ''}> ↻ Da ricontattare</label></div>
          <small class="cl-origine">Si propone da solo in base a chi è (privato = contattato; amministratore e avvocato = da ricontattare): puoi cambiarlo.</small></div>
        <div class="campo"><label>Nota <small>(facoltativa)</small></label><input id="cl-cont-nota" value="${U.esc((prima || {}).nota || '')}" placeholder="es. telefonato, richiamare a gennaio"></div>
        <div class="azioni"><button class="b primario" id="cl-cont-ok">Salva</button><button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
      const scelta = await new Promise(ok => document.getElementById('cl-cont-ok').onclick = () =>
        ok({tipo:(document.querySelector('input[name=cl-tipo]:checked') || {}).value || t0, nota:document.getElementById('cl-cont-nota').value.trim(),
            ric:(document.querySelector('input[name=cl-esito]:checked') || {}).value === 'ric'}));
      chiudiModale();
      c.tipoSoggetto = scelta.tipo;
      c.contattati = Object.assign({}, c.contattati, {[a]:{data:(prima || {}).data || U.oggi(), nota:scelta.nota, tipo:scelta.tipo, ricontattare:scelta.ric}});
    } else {
      if(!confirm('Togliere «contattato nel ' + a + '» da ' + c.nome + '?')) return;
      c.contattati = Object.assign({}, c.contattati); delete c.contattati[a];
    }
    await API.post('/clienti', {clienti: STATO.clienti});
    avviso(si ? c.nome + ': contattato nel ' + a : 'Tolto', 'ok');
    if(this.mappa) try { this.mappa.closePopup(); } catch(e){}
    vaiA('clienti', true);
  },
  boxContatti(c){
    const anni = Object.keys(c.contattati || {}).sort().reverse(), a = this.annoContatti, si = this.contattato(c);
    return `<div class="scheda cl-contatti"><strong>Contattato per anno</strong> <small>${this.etichettaContatto(c)}</small>
      ${anni.length ? `<ul>${anni.map(y => `<li><b>${y}</b> · dal ${U.data(c.contattati[y].data)}${c.contattati[y].tipo ? ' · ' + U.esc((this.TIPI_SOGGETTO[c.contattati[y].tipo] || [c.contattati[y].tipo])[0]) : ''}${typeof c.contattati[y].ricontattare === 'boolean' ? (c.contattati[y].ricontattare ? ' · <span class="cl-ric-si">da ricontattare</span>' : ' · <span class="cl-ric-no">contattato</span>') : ''}${c.contattati[y].nota ? ' — ' + U.esc(c.contattati[y].nota) : ''}</li>`).join('')}</ul>`
        : '<p class="cl-origine">Mai segnato come contattato.</p>'}
      <button class="b piccolo ${si ? '' : 'primario'}" onclick="Clienti.segnaContattato('${c.id}', ${!si})">${si ? '✕ Togli contattato ' + a : '✓ Segna contattato nel ' + a}</button>
      ${si ? `<button class="b piccolo fantasma" onclick="Clienti.segnaContattato('${c.id}', true)">✎ Modifica nota</button>` : ''}</div>`;
  },
  barraOrigini(soloFile){
    if(this.icone === null){ this.icone = {}; this.caricaIcone().then(() => { if(vistaCorrente === 'clienti') vaiA('clienti', true); }); }
    const conti = {};
    STATO.clienti.forEach(c => { const o = this.origine(c); conti[o] = (conti[o] || 0) + 1; });
    const orig = Object.keys(conti).sort();
    return `${soloFile ? '' : `<div class="cl-ordina">
        <label>Raggruppa per <select onchange="Clienti.imposta('raggruppa', this.value)">
          ${[['', 'nessuno'], ['inserito', 'data di inserimento'], ['mese', 'mese di inserimento'], ['origine', 'file di origine'], ['contatto', 'ultimo contatto']]
            .map(([k, t]) => `<option value="${k}" ${this.raggruppa === k ? 'selected' : ''}>${t}</option>`).join('')}</select></label>
        <label>Ordina per <select onchange="Clienti.colOrd=null;Clienti.imposta('ordina', this.value)">
          ${[['nome', 'nome'], ['inserito', 'inseriti di recente'], ['contatto-vecchio', 'contattati da più tempo'], ['contatto-recente', 'contattati di recente']]
            .map(([k, t]) => `<option value="${k}" ${this.ordina === k ? 'selected' : ''}>${t}</option>`).join('')}</select></label>
      </div>`}
      <div class="cl-contatti-filtro"><label class="cl-filtro"><input type="checkbox" ${this.soloContattati ? 'checked' : ''}
          onchange="Clienti.soloContattati=this.checked;vaiA('clienti',true)"> <i class="sim-contattato"></i> Solo contattati nel
          <select onclick="event.stopPropagation()" onchange="Clienti.annoContatti=this.value;vaiA('clienti',true)">${[...new Set([String(new Date().getFullYear()), ...STATO.clienti.flatMap(c => Object.keys(c.contattati || {}))])].sort().reverse()
            .map(y => `<option ${y === this.annoContatti ? 'selected' : ''}>${y}</option>`).join('')}</select>
          <b>${STATO.clienti.filter(c => this.contattato(c)).length}</b></label>
        <label class="cl-filtro" title="Livello del cliente: preventivi chiesti e delibere">Livello
          <select onclick="event.stopPropagation()" onchange="Clienti.livelloMin=+this.value;vaiA('clienti',true)">
            <option value="0">tutti</option>${[6,5,4,3,2,1].map(n => `<option value="${n}" ${this.livelloMin === n ? 'selected' : ''}>${n === 6 ? '6 · Partner' : '≥ ' + n + ' · ' + this.LIV_NOMI[n]}</option>`).join('')}</select>
          <span class="liv-legenda">${[1,2,3,4,5,6].map(n => `<span class="liv" style="background:${this.LIV_COLORI[n]}" title="${n} · ${this.LIV_NOMI[n]}">${n}</span>`).join('')}</span></label>
        <label class="cl-filtro"><input type="checkbox" ${this.soloOttimi ? 'checked' : ''}
          onchange="Clienti.soloOttimi=this.checked;vaiA('clienti',true)"> ⭐ Solo ottimo potenziale <b>${STATO.clienti.filter(c => c.ottimoPotenziale && !c.fuoriTarget).length}</b></label>
        <label class="cl-filtro" title="Mai contattati, in zona, non da girare"><input type="checkbox" ${this.soloVergini ? 'checked' : ''}
          onchange="Clienti.soloVergini=this.checked;if(this.checked)Clienti.listaLavoro=Clienti.LISTA_VERGINI;Clienti.salvaPreferenze();vaiA('clienti',true)"> 🆕 Vergini da chiamare · Capasso ·  <b>${STATO.clienti.filter(c => (c.listeLavoro || []).includes(this.LISTA_VERGINI) && this.vergine(c)).length}</b></label>
        <label class="cl-filtro"><input type="checkbox" ${this.soloTelefonare ? 'checked' : ''}
          onchange="Clienti.soloTelefonare=this.checked;vaiA('clienti',true)"> 📞 Solo da telefonare <b>${Urgenti.ids('cliente').length}</b></label>
        <button class="b piccolo" onclick="Clienti.apriDeliberati()" title="Elenco dei clienti con ultimo commerciale e deliberato, con i totali per commerciale">📋 Deliberati e commerciali</button>
        <button class="b piccolo" onclick="Clienti.esportaXlsx('ottimi')" title="Tutti gli ottimo potenziale, ordinati per zona e nome">⬇ Esporta ottimi .xlsx</button>
        <button class="b piccolo fantasma" onclick="Clienti.esportaXlsx('visibili')" title="Quelli che vedi adesso, con i filtri attivi">⬇ Esporta visibili .xlsx</button>
        <button class="b piccolo giallo" onclick="Clienti.rubricaTelefono()" title="Contatti per Google Contatti / rubrica del telefono, col nome «EA …»">⬇ Esporta rubrica EA .csv</button>
        <label class="cl-filtro ${this.mostraFuori ? '' : 'escluso'}"><input type="checkbox" ${this.mostraFuori ? 'checked' : ''}
          onchange="Clienti.mostraFuori=this.checked;vaiA('clienti',true)"> ⚠ Mostra i non pertinenti <b>${STATO.clienti.filter(c => c.fuoriTarget).length}</b></label>
        <small class="cl-origine">anello verde = da ricontattare (amministratori, avvocati) · grigio = privato, non ricontattare</small></div>
      ${this.listeLavoroTutte().length ? `<div class="cl-origini"><b>📋 Liste di lavoro</b> <small class="cl-origine">clic per vedere solo quella lista (vale anche con i file esclusi)</small><br>
        ${this.listeLavoroTutte().map(l => `<button class="b piccolo ${this.listaLavoro === l ? 'primario' : ''}" onclick="Clienti.imposta('listaLavoro', Clienti.listaLavoro === ${U.esc(JSON.stringify(l))} ? '' : ${U.esc(JSON.stringify(l))})">📋 ${U.esc(l)} ${STATO.clienti.filter(c => (c.listeLavoro || []).includes(l)).length}</button>`).join(' ')}
        ${this.listaLavoro ? `<button class="b piccolo fantasma" onclick="Clienti.imposta('listaLavoro', '')">Tutti i clienti</button>` : ''}</div>` : ''}
      <div class="cl-origini"><b>File di origine</b> <small class="cl-origine">togli la spunta per escludere</small><br>
        ${orig.map(o => `<label class="cl-filtro ${this.escluse.includes(o) ? 'escluso' : ''}"><input type="checkbox" ${this.escluse.includes(o) ? '' : 'checked'}
          onchange="Clienti.commutaOrigine(this.dataset.o, this.checked)" data-o="${U.esc(o)}">
          <span class="ic-scelta" title="Scegli l’icona di questo file" data-o="${U.esc(o)}" onclick="event.preventDefault();event.stopPropagation();Clienti.scegliIcona(this, this.dataset.o)">${this.svgIcona((this.icone || {})[o]) || '<span class=ic-vuota>+</span>'}</span>
          ${U.esc(o.replace(/\s*\.(xlsx|xlsm|csv)$/i, ''))} <b>${conti[o]}</b>${soloFile ? '' :
          `<button class="cl-x" title="Rimuovi questa lista dai clienti (va in archivio, ripristinabile)" data-o="${U.esc(o)}"
            onclick="event.preventDefault();event.stopPropagation();Clienti.rimuoviLista(this.dataset.o)">×</button>`}</label>`).join('')}
        ${this.escluse.length ? `<button class="b piccolo fantasma" onclick="Clienti.escluse=[];Clienti.salvaPreferenze();vaiA('clienti',true)">Includi tutti</button>` : ''}
        ${soloFile ? '' : `<button class="b piccolo" onclick="Clienti.uniforma()" title="Studia un file di origine e lo riscrive nello standard">🧹 Uniforma un file</button>
          <button class="b piccolo" onclick="Clienti.libreria()" title="I file originali delle liste, archiviati">📚 Libreria liste</button>`}
      </div>
      ${this.barraTipi()}`;
  },

  /* rimuovere una lista: le schede vanno in dati/liste-rimosse e si ripristinano dalla libreria (v1.102.0) */
  async rimuoviLista(o){
    const via = STATO.clienti.filter(c => this.origine(c) === o);
    const lavoro = via.filter(c => (c.delibere || []).length || (c.seguiti || []).length || (c.note || '').trim()).length;
    if(!confirm(`Rimuovere la lista «${o}» dai clienti?\n\n${via.length} contatti escono dalla lista` +
      (lavoro ? `, di cui ${lavoro} con note, delibere o diario` : '') +
      `.\nNon si cancella niente: vanno nell’archivio e li ripristini dalla 📚 Libreria liste.`)) return;
    const r = await API.post('/liste/rimuovi', {lista:o}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    this.escluse = this.escluse.filter(x => x !== o); this.salvaPreferenze();
    avviso(`«${o}» rimossa: ${r.rimossi} contatti in archivio`, 'ok');
    await avviaStato(); vaiA('clienti', true);
  },

  /* libreria delle liste: file originali archiviati, contatti in Clienti, versioni standard, rimozioni */
  async libreria(){
    const r = await API.get('/liste/libreria').catch(() => ({liste:[]}));
    const kb = n => n ? (n > 1048576 ? (n / 1048576).toFixed(1) + ' MB' : Math.round(n / 1024) + ' KB') : '';
    const apri = (p, rivela) => `API.post('/apri',{percorso:${U.esc(JSON.stringify(p))}${rivela ? ',rivela:true' : ''}})`;
    modale(`<h3>📚 Libreria delle liste clienti</h3>
      <p class="cl-origine">Qui restano i file originali da cui sono estratti nomi e recapiti, anche dopo aver rimosso la lista dai clienti.
        Gli originali non si modificano mai; le versioni uniformate stanno accanto.</p>
      <label class="sp-box" style="margin:8px 0" ondragover="event.preventDefault()" ondrop="event.preventDefault();Clienti.archivia(event.dataTransfer.files)">
        <input type="file" accept=".xlsx,.xlsm,.xls,.csv" multiple hidden onchange="Clienti.archivia(this.files)">
        <b>📥 Archivia un file originale</b><span>trascinalo qui o tocca per sceglierlo: resta in libreria senza entrare nei clienti</span></label>
      <div class="tab-scroll"><table class="tabdati"><thead><tr><th>Lista</th><th>Originale</th><th class="num">In clienti</th><th>Uniformata</th><th>Rimozioni</th></tr></thead><tbody>
      ${(r.liste || []).map(l => `<tr>
        <td><b>${U.esc(l.lista.replace(/\s*\.(xlsx|xlsm|csv)$/i, ''))}</b><br><small class="cl-origine">${l.importi.map(i => (i.soloArchivio ? 'archiviato ' : 'importato ') + U.data((i.il || '').slice(0, 10)) + (i.righe ? ' · ' + i.righe + ' righe' : '')).join('<br>')}</small></td>
        <td>${l.originale ? `<button class="b piccolo" onclick="${apri(l.originale)}">Apri</button> <button class="b piccolo fantasma" onclick="${apri(l.originale, 1)}">Finder</button><br><small class="cl-origine">${kb(l.dimensione)}</small>` : '<small class="cl-origine">nessun file (contatti inseriti dalla dashboard)</small>'}</td>
        <td class="num">${l.inClienti}</td>
        <td>${l.standard.map(f => `<button class="b piccolo fantasma" onclick="${apri(f)}">${U.esc(f.split('/').pop().slice(0, 10))}</button>`).join(' ') || '—'}</td>
        <td>${l.rimozioni.map(x => `<small>${U.data(x.il.slice(0, 10))} · ${x.contatti} contatti</small> ${x.ripristinata ? '<small class="cl-origine">ripristinata</small>' :
          `<button class="b piccolo" onclick="Clienti.ripristina(this.dataset.f)" data-f="${U.esc(x.file)}">↩ Ripristina</button>`}`).join('<br>') || '—'}</td>
      </tr>`).join('')}</tbody></table></div>`);
  },
  async archivia(files){
    for(const f of files){
      const b64 = await new Promise(ok => { const rd = new FileReader(); rd.onload = () => ok(String(rd.result).split(',')[1]); rd.readAsDataURL(f); });
      const r = await API.post('/liste/archivia', {nome:f.name, base64:b64}).catch(() => ({errore:'Server non raggiungibile'}));
      avviso(r.errore || ('«' + f.name + '» archiviato in libreria'), r.errore ? 'err' : 'ok');
    }
    this.libreria();
  },
  async ripristina(file){
    if(!confirm('Rimettere nei clienti i contatti di questa lista?')) return;
    const r = await API.post('/liste/ripristina', {file}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    avviso(r.ripristinati + ' contatti ripristinati', 'ok');
    chiudiModale(); await avviaStato(); vaiA('clienti', true);
  },

  /* uniforma un file di origine allo standard e lo ricarica nella lista (v1.101.0) */
  async uniforma(){
    const r = await API.get('/clienti/uniforma/liste').catch(() => ({liste:[]}));
    modale(`<h3>🧹 Uniforma un file di origine</h3>
      <p class="cl-origine">Il file viene studiato colonna per colonna e riscritto nello standard (nome con titolo, maiuscole, telefoni +39,
        email minuscole, indirizzo diviso in via, CAP e città, stato CRM, canale, fascia, livello). L’originale non si tocca:
        nasce un nuovo «…_standard.xlsx» con i fogli Contatti, Controllo (prima → dopo) e Colonne.</p>
      <div class="azioni" style="flex-wrap:wrap">${(r.liste || []).map(l => `<button class="b" onclick="Clienti.uniformaFile(this.dataset.f)" data-f="${U.esc(l.file)}">${U.esc(l.file.replace(/\.(xlsx|csv)$/i, ''))}</button>`).join('') || '<i>Nessuna lista importata</i>'}</div>
      <div id="unif-esito"></div>`);
  },
  async uniformaFile(file){
    const el = document.getElementById('unif-esito');
    el.innerHTML = '<p><span class="filo"></span> Studio il file…</p>';
    const r = await API.post('/clienti/uniforma', {file}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore){ el.innerHTML = '<div class="box rosso">' + U.esc(r.errore) + '</div>'; return; }
    this._unif = r;
    el.innerHTML = `<h4>${U.esc(r.nome)}</h4>
      <p><b>${r.contatti}</b> contatti · <b>${r.cambi}</b> valori sistemati · <b>${r.verificare.length}</b> da verificare</p>
      <details><summary>Come ha letto le colonne</summary><table class="tabdati"><tbody>${r.colonne.map(c =>
        `<tr><td>${U.esc(c.titolo)}</td><td><small>${U.esc((c.esempi || []).join(', '))}</small></td><td><b>${U.esc(c.campo || '— non usata')}</b></td></tr>`).join('')}</tbody></table></details>
      ${r.verificare.length ? '<div class="box giallo"><div class="tit">Da verificare</div><ul>' + r.verificare.map(v => '<li>riga ' + v.riga + ' · ' + U.esc(v.nome) + ': ' + U.esc(v.nota) + '</li>').join('') + '</ul></div>' : ''}
      <div class="tab-scroll"><table class="tabdati"><thead><tr><th>Riga</th><th>Nome</th><th>Telefono</th><th>Email</th><th>Indirizzo</th><th>Canale</th></tr></thead><tbody>${r.anteprima.map(x =>
        `<tr><td>${x.rigaOrigine}</td><td>${U.esc(x.nome)}</td><td>${U.esc(x.telefono)}</td><td>${U.esc(x.email)}</td><td>${U.esc([x.indirizzo, x.cap, x.citta].filter(Boolean).join(', '))}</td><td>${U.esc(x.canale)}</td></tr>`).join('')}</tbody></table></div>
      <div class="azioni"><button class="b" onclick="API.post('/apri',{percorso:Clienti._unif.percorso})">Apri in Excel</button>
        <button class="b primario" onclick="Clienti.ricaricaStandard(this)">⤴ Ricarica nella lista clienti</button></div>
      <p class="cl-origine">Ricaricare aggiorna le schede che vengono da questo file (stessa riga): delibere, note e cronologia restano.
        I contatti già presenti da un’altra lista si completano solo nei campi vuoti. Prima si salva una copia di sicurezza.</p>`;
  },
  async ricaricaStandard(b){
    if(!confirm('Ricaricare «' + this._unif.nome + '» nella lista clienti?')) return;
    b.disabled = true;
    const r = await API.post('/clienti/uniforma/ricarica', {percorso:this._unif.percorso}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore){ b.disabled = false; return avviso(r.errore, 'err'); }
    avviso(`Ricaricata: ${r.conti.aggiornati} aggiornati, ${r.conti.nuovi} nuovi, ${r.conti.completatiDoppioni || 0} già presenti completati`, 'ok');
    chiudiModale(); await avviaStato(); vaiA('clienti', true);
  },
  gruppo(c){
    if(this.raggruppa === 'inserito') return this.dataInserimento(c) || '0';
    if(this.raggruppa === 'mese') return (this.dataInserimento(c) || '0').slice(0, 7);
    if(this.raggruppa === 'origine') return this.origine(c);
    if(this.raggruppa === 'contatto'){
      const u = this.ultimoContatto(c); if(!u) return '9 mai contattati';
      const g = U.giorniDa(u.q.slice(0, 10));
      return g <= 7 ? '1 ultima settimana' : g <= 30 ? '2 ultimo mese' : g <= 90 ? '3 da 1 a 3 mesi' : '4 oltre 3 mesi';
    }
    return '';
  },
  etichettaGruppo(k){
    if(this.raggruppa === 'inserito') return k === '0' ? 'Senza data' : 'Inseriti il ' + U.data(k);
    if(this.raggruppa === 'mese'){ if(k === '0') return 'Senza data'; const [a, m] = k.split('-');
      return 'Inseriti a ' + new Date(+a, +m - 1, 1).toLocaleDateString('it-IT', {month:'long', year:'numeric'}); }
    if(this.raggruppa === 'contatto') return 'Ultimo contatto: ' + k.slice(2);
    return k;
  },
  corpo(cl){
    cl = cl || this.elenco();
    if(!this.raggruppa) return cl.map(c => this.riga(c)).join('');
    const gruppi = new Map();
    cl.forEach(c => { const k = this.gruppo(c); if(!gruppi.has(k)) gruppi.set(k, []); gruppi.get(k).push(c); });
    const chiavi = [...gruppi.keys()].sort((a, b) => ['inserito', 'mese'].includes(this.raggruppa) ? b.localeCompare(a) : a.localeCompare(b));
    return chiavi.map(k => `<tr class="cl-gruppo"><td colspan="10">${U.esc(this.etichettaGruppo(k))} <small>(${gruppi.get(k).length})</small></td></tr>`
      + gruppi.get(k).map(c => this.riga(c)).join('')).join('');
  },

  riga(c){
    const st = REGOLE.statoCliente(c);
    const del = (c.delibere || []).slice().sort((a,b) => new Date(b.data) - new Date(a.data));
    const tot = (c.delibere || []).reduce((t,d) => t + (Number(d.importo) || 0), 0);
    const g = del.length ? U.giorniDa(del[0].data) : null;
    return `<tr>
      <td><input type="checkbox" title="Seleziona per la rubrica" ${SelezioneEA.ha('cliente', c.id) ? 'checked' : ''}
        onchange="SelezioneEA.toggle('cliente','${c.id}',this.checked)"></td>
      <td><button class="cl-stella-btn ${c.ottimoPotenziale ? 'si' : ''}" title="${c.ottimoPotenziale ? 'Ottimo potenziale: clicca per togliere' : 'Aggiungi a ottimo potenziale'}"
          onclick="Clienti.stellaRapida('${c.id}')">${c.ottimoPotenziale ? '★' : '☆'}</button>${Urgenti.bottone('cliente', c.id)} ${this.livello(c)}
        <a href="#" class="cl-nome" title="Apri la scheda cliente" onclick="Clienti.apri('${c.id}');return false"><strong><span class="sem-pall sem-${this.semaforo(c).col}"></span> ${this.segnoLista(c)}${U.esc(c.nome || '—')}</strong></a>${(c.listeLavoro || []).length ? ` <button class="b piccolo giallo" title="Appunto, spunta e verifica gestionale" onclick="Clienti.apriAppunto('${c.id}')">📝 Appunto</button>` : ''}
        ${c.ruolo ? ' <span class="tag ruolo-' + U.esc(c.ruolo) + '">' + this.svgIcona(this.iconaTipo(c), 12) + ' ' + U.esc(c.ruolo) + '</span>' : ''}
        ${SelezioneEA.inRubrica('cliente', c.id) ? ' <span class="cl-sel-ea" title="Già spostato in rubrica">✓ in rubrica</span>' : ''}
        ${c.studio ? '<br><small style="color:var(--tenue)">' + U.esc(c.studio) + '</small>' : ''}
        ${c.codiceCliente ? '<br><small style="color:var(--tenue)">CRM ' + U.esc(c.codiceCliente) +
          (c.fonte ? ' · ' + U.esc(c.fonte) : '') + '</small>' : ''}
        ${(c.avvisi||[]).length ? '<br><small class="cl-avv" title="' + U.esc(c.avvisi.join('\n')) + '">⚠ ' +
          c.avvisi.length + ' da sistemare · scheda ' + this.completezza(c) + '%</small>' : ''}</td>
      <td><small>${c.telefono ? Urgenti.telefono('cliente', c.id, c.telefono) + '<br>' : ''}
        ${c.email ? '<a href="mailto:' + U.esc(c.email) + '">' + U.esc(c.email) + '</a>' : ''}
        </small></td>
      <td><small>${this.pin(this.luogo(c))} ${this.segnoAlbert(c)}${c.indirizzo ? `<a href="#" class="cl-ind-wa" title="Manda il percorso al mio WhatsApp" onclick="Clienti.percorsoWa('${c.id}');return false">${U.esc(c.indirizzo)} 📲</a>` : U.esc(c.citta || '—')}
        ${this.luogo(c) && this.luogo(c).zona ? '<br><span style="color:var(--tenue)">' + U.esc(this.luogo(c).zona) + '</span>' : ''}</small></td>
      <td><span class="tag ${st} cliccabile" title="Cambia lo stato" onclick="Clienti.cambiaStato('${c.id}')">${REGOLE.etichettaStato[st]}${c.statoManuale ? ' ✎' : ''}</span>${c.statoNota ? ' <small class="cl-origine">' + U.esc(c.statoNota) + '</small>' : ''}
        ${this.badgeProssimo(c)}</td>
      <td><small>${this.dataInserimento(c) ? U.data(this.dataInserimento(c)) : '—'}<br><span style="color:var(--tenue)">${this.svgIcona(this.iconaDi(c), 13)} ${U.esc(this.origine(c))}${c.origine && c.origine.riga ? ', riga ' + c.origine.riga : ''}</span></small></td>
      <td>${this.ultimaCom(c)}</td>
      <td><small>${del.length ? U.data(del[0].data) + '<br>' + g + ' giorni fa' : '—'}</small></td>
      <td class="num">${tot ? U.euro(tot) : '—'}</td>
      ${this._conAlb ? this.COL_ALBERT.map(([k]) => { const v = (c.datiAlbert || {})[k.slice(4)];
        return `<td class="num">${v == null || v === '' ? '—' : (k === 'alb_ultimoIncontro' ? U.data(v) : typeof v === 'number' && !k.includes('cond') ? U.euro(v) : U.esc(v))}</td>`; }).join('') : ''}
      <td style="white-space:nowrap">
        <button class="b piccolo" onclick="Clienti.apri('${c.id}')">Apri</button></td>
    </tr>`;
  },

  /* ultima comunicazione: la più recente tra mail e WhatsApp archiviati e note del diario */
  ultimaCom(c){
    if(this.ultime === undefined && !this._ultimeInCorso){
      this._ultimeInCorso = true;
      API.get('/conversazioni/ultime').then(r => {
        this.ultime = r.ultime || {};
        const corpo = document.getElementById('cl-cerca') && document.querySelector('.tabdati tbody');
        if(corpo) corpo.innerHTML = this.corpo();
      }).catch(() => { this.ultime = {}; });
    }
    const u = this.ultimoContatto(c), sm = this.semaforo(c);
    const pall = `<span class="sem-pall sem-${sm.col}" title="${U.esc(this.SEM[sm.col][1] + ': ' + sm.motivo)}"></span>`;
    if(!u) return `<small class="ultima-com vecchia">${pall} nessuna comunicazione</small>`;
    const g = U.giorniDa(u.q.slice(0, 10));
    const sint = this.sintesi(u.testo);
    return `<small class="ultima-com sem-txt-${sm.col}" title="${U.esc(this.SEM[sm.col][1] + ': ' + sm.motivo)}">${pall} ${this.ICONE_COM[u.k] || '💬'} <b>${U.esc(this.NOMI_COM[u.k] || u.t)}</b> · ${U.data(u.q.slice(0, 10))} (${g <= 0 ? 'oggi' : g === 1 ? 'ieri' : g + ' gg fa'})${sint ? ' — «' + U.esc(sint) + '»' : ''}</small>`;
  },

  /* v1.191.0 (08/10/2026) — SEMAFORO del cliente. Priorità: rosso (problema o fuori) > giallo (ricontattare con
     urgenza) > verde (contatto riuscito entro 15 giorni, 7 per attivi e fidelizzati) > bianco (fermo da più giorni o mai).
     Un colore scelto a mano (coloreManuale, con nota e scadenza) scavalca il calcolo finché non scade. */
  SEM:{rosso:['🔴', 'Problema / fuori'], giallo:['🟡', 'Ricontattare con urgenza'], verde:['🟢', 'Seguito'], bianco:['⚪', 'Fermo']},
  ICONE_COM:{telefonata:'📞', incontro:'🤝', sopralluogo:'🏢', whatsapp:'📱', email:'✉️', mail:'✉️', nota:'📝'},
  NOMI_COM:{telefonata:'Telefonata', incontro:'Incontro', sopralluogo:'Sopralluogo', whatsapp:'WhatsApp', email:'Mail', nota:'Nota'},
  RE_FALLITO:/non rispond|nn rispond|non raggiungibil|segreteria|occupato|richiamare/i,
  RE_ROSSO:/inesistent|disattivat|cancellare|non è più amministrator|non e' più amministrator/i,
  sintesi(t){
    const r = String(t || '').split(/\n/).map(x => x.trim()).find(x => x && !/^(telefonata|nota|incontro|sopralluogo|mail|whatsapp)\W*$/i.test(x)) || '';   // salta le righe che ripetono solo il tipo
    return r.length > 80 ? r.slice(0, 78).trim() + '…' : r;
  },
  sogliaVerde(c){
    const st = REGOLE.statoCliente(c), lv = typeof Fidelizzazione !== 'undefined' ? Fidelizzazione.livelloDi(c) : '';
    return st === 'attivo' || st === 'fidelizzato' || lv === 'attivo' || lv === 'fidelizzato' ? 7 : 15;
  },
  semaforo(c){
    const oggi = U.oggi(), man = c.coloreManuale;
    if(man && this.SEM[man.col] && (!man.fino || man.fino >= oggi)) return {col:man.col, motivo:'scelto a mano' + (man.nota ? ': ' + man.nota : '') + (man.fino ? ' (fino al ' + U.data(man.fino) + ')' : '')};
    const st = REGOLE.statoCliente(c), sp = (c.spuntaLista || {}).stato;
    if(st === 'perso' || st === 'non_valutabile') return {col:'rosso', motivo:REGOLE.etichettaStato[st] + (c.statoNota ? ': ' + c.statoNota : '')};
    if(sp === 'escluso') return {col:'rosso', motivo:'escluso dalla lista' + ((c.spuntaLista || {}).nota ? ': ' + c.spuntaLista.nota : '')};
    if(c.fuoriTarget) return {col:'rosso', motivo:'non pertinente'};
    const note = (c.seguiti || []).filter(n => n.data).sort((a, b) => ((b.data || '') + (b.ora || '')).localeCompare((a.data || '') + (a.ora || '')));
    const ult = note[0];
    if(ult && this.RE_ROSSO.test(ult.testo || '')) return {col:'rosso', motivo:this.sintesi(ult.testo)};
    const scad = this.azioniNote(c).filter(a => !a.fatto && a.data && a.data <= oggi);
    if(scad.length) return {col:'giallo', motivo:'richiamo ' + (scad[0].data < oggi ? 'scaduto il ' : 'di oggi ') + U.data(scad[0].data) + ': ' + scad[0].testo};
    if(sp === 'ricontattare') return {col:'giallo', motivo:'spunta «da ricontattare»'};
    if(typeof Urgenti !== 'undefined' && Urgenti.ha('cliente', c.id)) return {col:'giallo', motivo:'nei «Da telefonare»'};
    const u = this.ultimoContatto(c);
    if(u && u.k === 'telefonata' && (u.esito === 'non_risponde' || u.esito === 'segreteria' || this.RE_FALLITO.test(u.testo || '')))
      return {col:'giallo', motivo:'ultimo tentativo non riuscito (' + U.data(u.q.slice(0, 10)) + ')'};
    if(!u) return {col:'bianco', motivo:'nessuna comunicazione registrata'};
    const g = U.giorniDa(u.q.slice(0, 10)), lim = this.sogliaVerde(c);
    return g <= lim ? {col:'verde', motivo:'ultima comunicazione ' + g + ' gg fa (verde fino a ' + lim + ')'}
                    : {col:'bianco', motivo:'nessun contatto da ' + g + ' giorni (soglia ' + lim + ')'};
  },
  /* colore a mano: scavalca il calcolo, con nota e scadenza */
  coloreAMano(id){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    const m = c.coloreManuale || {}, sm = this.semaforo(c);
    modale(`<h3>Colore di ${U.esc(c.nome)}</h3>
      <p class="cl-origine">Adesso: ${this.SEM[sm.col][0]} ${this.SEM[sm.col][1]} — ${U.esc(sm.motivo)}</p>
      <div class="azioni">${Object.entries(this.SEM).map(([k, [i, t]]) => `<label><input type="radio" name="cm-col" value="${k}" ${m.col === k ? 'checked' : ''}> ${i} ${t}</label>`).join(' ')}</div>
      <div class="griglia g2"><div class="campo"><label>Nota</label><input type="text" id="cm-nota" value="${U.esc(m.nota || '')}" placeholder="es. fattura scaduta, reclamo aperto…"></div>
        <div class="campo"><label>Vale fino al (vuoto = sempre)</label><input type="date" id="cm-fino" value="${U.esc(m.fino || '')}"></div></div>
      <div class="azioni"><button class="b primario" onclick="Clienti.salvaColore('${id}', true)">Salva</button>
        ${m.col ? `<button class="b" onclick="Clienti.salvaColore('${id}', false)">↺ Torna automatico</button>` : ''}
        <button class="b fantasma" onclick="Clienti.apri('${id}')">Annulla</button></div>`);
  },
  async salvaColore(id, tieni){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    const col = (document.querySelector('input[name=cm-col]:checked') || {}).value;
    if(tieni && !col) return avviso('Scegli un colore', 'err');
    if(tieni) c.coloreManuale = {col, nota:document.getElementById('cm-nota').value.trim(), fino:document.getElementById('cm-fino').value, il:U.oggi()};
    else delete c.coloreManuale;
    c.modificato = new Date().toISOString();
    const r = await API.post('/clienti', {clienti:STATO.clienti});
    if(r && r.errore) return avviso(r.errore, 'err');
    avviso(tieni ? 'Colore: ' + this.SEM[col][1] : 'Colore di nuovo automatico', 'ok');
    this.apri(id);
  },
  filtroSem:'',
  selectSem(){
    const n = {}; STATO.clienti.forEach(c => { const k = this.semaforo(c).col; n[k] = (n[k] || 0) + 1; });
    return `<div class="campo"><label>Semaforo</label><select onchange="Clienti.filtroSem=this.value;vaiA('clienti',true)">
      <option value="">Tutti</option>${Object.entries(this.SEM).map(([k, [i, t]]) => `<option value="${k}" ${this.filtroSem === k ? 'selected' : ''}>${i} ${t} (${n[k] || 0})</option>`).join('')}</select></div>`;
  },

  cambiaStato(id){
    const c = STATO.clienti.find(x => x.id === id);
    if(!c) return;
    const auto = REGOLE.statoDaDelibere(c), att = c.statoManuale || '';
    modale(`<h3>Stato di ${U.esc(c.nome)}</h3>
      <p class="cl-origine">In automatico lo stato viene dalle delibere (oggi: <b>${REGOLE.etichettaStato[auto]}</b>).
        Sceglilo a mano per segnare un passo che le delibere non vedono: contattato, incontrato, non interessato.
        ${c.statoDal ? 'Impostato a mano il ' + U.data(c.statoDal) + '.' : ''}</p>
      <div class="stati-scelta">
        <label><input type="radio" name="st" value="" ${att ? '' : 'checked'}> <b>Automatico</b> <small>dalle delibere · ${REGOLE.etichettaStato[auto]}</small></label>
        ${REGOLE.ordineStati.map(k => `<label><input type="radio" name="st" value="${k}" ${att === k ? 'checked' : ''}>
          <span class="tag ${k}">${REGOLE.etichettaStato[k]}</span> <small>${U.esc(REGOLE.azioneStato[k])}</small></label>`).join('')}
      </div>
      <div class="campo"><label>Nota sullo stato</label>
        <input type="text" id="st-nota" value="${U.esc(c.statoNota || '')}" placeholder="es. fuori area (Calabria), studio chiuso, dati da verificare…"></div>
      <p>${this.ultimaCom(c)}</p>
      <div class="azioni"><button class="b primario" onclick="Clienti.salvaStato('${id}')">Salva</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
  },

  async salvaStato(id){
    const c = STATO.clienti.find(x => x.id === id);
    const v = (document.querySelector('input[name=st]:checked') || {}).value || '';
    const nota = ((document.getElementById('st-nota') || {}).value || '').trim();
    if(v === 'non_valutabile' && !nota) return avviso('Scrivi nella nota perché non è valutabile (es. fuori area)', 'err');
    if(v){ c.statoManuale = v; c.statoDal = U.oggi(); } else { delete c.statoManuale; delete c.statoDal; }
    if(nota) c.statoNota = nota; else delete c.statoNota;
    await API.post('/clienti', {clienti: STATO.clienti});
    chiudiModale(); avviso('Stato: ' + REGOLE.etichettaStato[REGOLE.statoCliente(c)], 'ok'); vaiA('clienti', true);
  },

  normalizza(t){ return String(t || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); },
  paroleRicerca(q){ return this.normalizza(q).split(/\s+/).filter(Boolean); },
  testoRicerca(c){
    return this.normalizza([c.nome, c.studio, c.citta, c.cap, c.zona, c.ruolo, c.telefono, ...(c.telefoni || []).map(t => t.numero),
      c.email, c.pec, c.note, c.indirizzo, c.codiceCliente, c.codiceFiscale, c.fonte, this.origine(c), this.commercialeDi(c),
      ...(c.seguiti || []).map(s => s.testo)].join(' · '));
  },

  /* v3.19.0 (15/10/2026) — ricerca per parole chiave anche in Mappa (stessi criteri dell'elenco) e popup a due schede */
  passaCerca(c){
    const q = (this.cerca || '').toLowerCase().trim(); if(!q) return true;
    const testo = this.testoRicerca(c), cifre = testo.replace(/\D/g, '');
    return this.paroleRicerca(q).every(w => testo.includes(w) || (/^\+?[\d\s.\/-]{3,}$/.test(w) && cifre.includes(w.replace(/\D/g, '').replace(/^39/, ''))));
  },
  setCercaMappa(v){
    this.cerca = v; clearTimeout(this._tCercaMappa);
    this._tCercaMappa = setTimeout(() => this.disegnaMappa(), 350);
  },
  tabPop(b, i){
    const box = b.parentElement, dati = box.nextElementSibling, scheda = dati.nextElementSibling;
    dati.style.display = i ? '' : 'none'; scheda.style.display = i ? 'none' : '';
    box.querySelectorAll('button').forEach((x, k) => x.classList.toggle('primario', k === i));
  },
  datiPop(c){
    const a = c.datiAlbert || {}, eu = v => v == null || v === '' ? '—' : U.euro(Number(v)), r = (k, v) => `<tr><td>${k}</td><td class="num"><b>${v}</b></td></tr>`;
    const del = (c.delibere || []).slice().sort((x, y) => (y.data || '').localeCompare(x.data || ''));
    const tot = del.reduce((t, d) => t + (Number(d.importo) || 0), 0);
    return `<table style="width:100%;font-size:12px">
        ${r('Stato gestionale', U.esc(a.stax || '—'))}${r('Ultimo incontro', a.ultimoIncontro ? U.data(a.ultimoIncontro) : '—')}
        ${r('NumCond · Livello', U.esc((a.numCond || '—') + ' · ' + (a.livello || '—')))}
        ${r('Condomìni in gestionale', a.condAlbert ?? '—')}${r('Condomìni amministrati', a.condAmministrati ?? '—')}
        ${r('Preventivato', eu(a.preventivato))}${r('Deliberato', eu(a.deliberato))}${r('Fatturato', eu(a.fatturato))}${r('Incassato', eu(a.incassato))}
        ${a.preventivato ? r('Deliberato / preventivato', Math.round((a.deliberato || 0) / a.preventivato * 1000) / 10 + ' %') : ''}
        ${a.fatturato ? r('Incassato / fatturato', Math.round((a.incassato || 0) / a.fatturato * 1000) / 10 + ' %') : ''}
      </table>${a.fonte ? `<small class="cl-origine">Fonte: ${U.esc(a.fonte)}</small>` : '<small class="cl-origine">Nessun dato gestionale importato per questo cliente.</small>'}
      <div style="margin-top:6px"><b>Delibere in VinS</b> ${del.length ? '(' + del.length + ' · ' + U.euro(tot) + ')' : ''}</div>
      ${del.length ? del.slice(0, 8).map(d => `<div><small>${d.data ? U.data(d.data) : '—'} · ${U.euro(Number(d.importo) || 0)}${d.descrizione || d.nome ? ' · ' + U.esc(d.descrizione || d.nome) : ''}</small></div>`).join('') : '<small class="cl-origine">nessuna delibera registrata</small>'}`;
  },
  setCerca(v){
    this.cerca = v;
    const corpo = document.querySelector('.tabdati tbody');
    if(corpo) corpo.innerHTML = this.corpo();
  },
  filtra(v){ this.filtroStato = v; vaiA('clienti'); },

  /* v2 — LISTE DI LAVORO (08/10/2026): un gruppo di schede scelte (es. «Lista 16 amministratori») su cui
     lavorare: filtro in Clienti, note raccolte dalle liste vecchie e verifica dell'indirizzo con Albert.
     Note, telefonate e contatti si scrivono nel diario della scheda, come per ogni cliente. */
  /* v1.190.0 — filtro per livello di fidelizzazione o canale con consenso */
  passaFid(c){
    if(typeof Fidelizzazione === 'undefined') return true;
    const [k, v] = this.filtroFid.split(':');
    return k === 'livello' ? Fidelizzazione.livelloDi(c) === v : !!Fidelizzazione.canaliDi(c)[v];
  },
  selectFid(){
    if(typeof Fidelizzazione === 'undefined') return '';
    const conta = f => { const s = this.filtroFid; this.filtroFid = f; const n = STATO.clienti.filter(c => this.passaFid(c)).length; this.filtroFid = s; return n; };
    const op = [...Object.entries(Fidelizzazione.LIVELLI).filter(([k]) => k).map(([k, [i, t]]) => ['livello:' + k, i + ' ' + t]),
                ...Object.entries(Fidelizzazione.CANALI_MULTI).map(([k, t]) => ['canale:' + k, 'Canale ' + t])];
    return `<div class="campo"><label>Fidelizzazione</label>
      <select onchange="Clienti.filtroFid=this.value;vaiA('clienti',true)"><option value="">Tutti</option>
        ${op.map(([k, t]) => `<option value="${k}" ${this.filtroFid === k ? 'selected' : ''}>${t} (${conta(k)})</option>`).join('')}</select>
      <button class="b piccolo fantasma" style="margin-top:4px" onclick="Clienti.esportaMailing()" title="Chi ha il consenso alla mailing list: nome, email, tipo, consenso">⬇ Mailing list per marketing .xlsx</button></div>
      ${this.selectProp()}`;
  },
  /* v3.19.0 (18/10/2026) — pulizia liste: proprietà (mio / girato da collega; regola: se è anche in una lista di un collega è suo),
     palazzi (ex «condominio») e schede da arricchire (senza telefono né mail) */
  filtroProp:'',
  filtroZona:'', filtroTipo:'',
  /* v3.19.2 — 4 schede in testa all'elenco e alla mappa: Miei · Girati · Clienti attivi · Tutti */
  schedeProp(){
    const n = k => STATO.clienti.filter(c => !(c.cestino || c.disattivato) && this.passaProp(c, k)).length;
    return `<div class="azioni cl-schede" style="margin:8px 0">${[['mio', '👤 Miei'], ['girati', '🤝 Girati'], ['attivi', '⭐ Clienti attivi'], ['', 'Tutti']].map(([k, t]) =>
      `<button class="b ${this.filtroProp === k ? 'primario' : ''}" onclick="Clienti.filtroProp='${k}';Clienti.listaLavoro='';Clienti.soloVergini=false;Clienti.salvaPreferenze();vaiA('clienti',true)">${t} <b>${n(k)}</b></button>`).join('')}</div>`;
  },
  attivo(c){ return (c.delibere || []).length > 0 || !!c.cantiereAperto || ((c.livelloEA || {}).n || 0) >= 4; },
  passaZona(c){ if(!this.filtroZona) return true; const na = /^\s*napoli\s*$/i.test(c.citta || ''); return this.filtroZona === 'napoli' ? na : !na; },
  /* ⚙ Strumenti contatti: tutti gli strumenti rari in un menu solo */
  strumenti(){
    const daLoc = this.luoghi.filter(l => !l.lat).length;
    const v = [['📥 Importa contatti', 'Excel o CSV, con controllo doppioni', 'ImportaContatti.apri()'],
      ['🔎 Trova uffici ed enti per zona', 'ricerca sul web per comune o quartiere', 'Clienti.pannelloRicerca()'],
      ['🌐 Estrai contatti da un sito', 'legge un sito e propone i contatti', 'Clienti.pannelloSito()'],
      ['🧹 Pulisci doppioni', 'schede doppie, unione senza perdere dati', 'Clienti._dopLista=undefined;Clienti.pulisciDoppioni()'],
      ['🗑 Pulizia liste', 'numeri inesistenti, deceduti, non più amministratori', 'Pulizia.apri()'],
      ['📍 Localizza indirizzi' + (daLoc ? ' (' + daLoc + ')' : ''), 'mette sulla mappa gli indirizzi mancanti', 'Clienti.localizza(this)'],
      ['🅰 Automazioni gestionale', 'controlli e compilazioni su gestionale', 'Clienti.pannelloAutomazioniAlbert()'],
      ['📱 Rubrica sul telefono', 'file .vcf per la rubrica', 'Clienti.rubricaTelefono()'],
      ['📊 Tabella clienti (Excel)', 'tutti i clienti in un foglio', 'Clienti.esporta()'],
      ['🎯 Da intercettare / Solo mailing', 'chi si raggiunge tramite altri o solo per mail', 'Intercetta.apri()']];
    modale(`<h3>⚙ Strumenti contatti</h3><div class="griglia g2">${v.map(([t, d, f]) =>
      `<button class="b" style="text-align:left;padding:10px" onclick="chiudiModale();${f}"><b>${t}</b><br><small class="cl-origine">${d}</small></button>`).join('')}</div>
      <div class="azioni"><button class="b fantasma" onclick="chiudiModale()">Chiudi</button></div>`);
  },
  passaProp(c, forza){
    const f = forza !== undefined ? forza : this.filtroProp; if(!f) return true;
    if(f === 'girati') return (c.proprieta || '').startsWith('girato:');
    if(f === 'attivi') return this.attivo(c);
    if(f === 'palazzi') return !!c.palazzo;
    if(f === 'arricchire') return !!c.daArricchire;
    if(f === 'persone') return !c.palazzo;
    return (c.proprieta || 'mio') === f;
  },
  selectProp(){
    const n = {}; STATO.clienti.forEach(c => { const k = c.proprieta || 'mio'; n[k] = (n[k] || 0) + 1; });
    const op = Object.keys(n).sort((a, b) => a === 'mio' ? -1 : b === 'mio' ? 1 : a.localeCompare(b)).map(k => [k, (k === 'mio' ? '👤 Miei (ricerca mia)' : '🤝 Girati da ' + k.slice(7)) + ' (' + n[k] + ')']);
    op.push(['persone', '🧑 Solo persone, senza palazzi (' + STATO.clienti.filter(c => !c.palazzo).length + ')'],
            ['palazzi', '🏢 Palazzi (' + STATO.clienti.filter(c => c.palazzo).length + ')'],
            ['arricchire', '🧩 Da arricchire, senza recapiti (' + STATO.clienti.filter(c => c.daArricchire).length + ')']);
    return `<div class="campo"><label>Proprietà</label><select onchange="Clienti.filtroProp=this.value;vaiA('clienti',true)"><option value="">Tutti</option>
      ${op.map(([k, t]) => `<option value="${k}" ${this.filtroProp === k ? 'selected' : ''}>${t}</option>`).join('')}</select></div>`;
  },
  async esportaMailing(){
    const sel = STATO.clienti.filter(c => Fidelizzazione.canaliDi(c).mailing && c.email);
    if(!sel.length) return avviso('Nessuno con consenso alla mailing list ed email', 'err');
    let r;
    try { r = await fetch('/api/clienti/mailing-xlsx', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({ids:sel.map(c => c.id)})}); }
    catch(e){ return avviso('Server non raggiungibile', 'err'); }
    if(!r.ok) return avviso('Esportazione non riuscita (riavvia il server se è appena stato aggiornato)', 'err');
    const nome = decodeURIComponent(((r.headers.get('Content-Disposition') || '').split("''")[1]) || 'mailing-list.xlsx');
    const a = document.createElement('a'); a.href = URL.createObjectURL(await r.blob()); a.download = nome;
    document.body.appendChild(a); a.click(); a.remove();
    avviso('⬇ ' + sel.length + ' contatti per il marketing in ' + nome, 'ok');
  },
  listeLavoroTutte(){ return [...new Set(STATO.clienti.flatMap(c => c.listeLavoro || []))].sort(); },
  selectListaLavoro(){
    const el = this.listeLavoroTutte();
    if(!el.length) return '';
    return `<div class="campo"><label>Lista di lavoro</label>
      <select id="cl-lista-lavoro" onchange="Clienti.imposta('listaLavoro', this.value)">
        <option value="">Tutti i clienti</option>
        ${el.map(l => { const sc = STATO.clienti.filter(c => (c.listeLavoro || []).includes(l)), ok = sc.filter(c => (c.verificaAlbert || {}).esito === 'coerente').length;
          return `<option value="${U.esc(l)}" ${this.listaLavoro === l ? 'selected' : ''}>📋 ${U.esc(l)} (${sc.length} · ${ok} verificati su gestionale)</option>`; }).join('')}
      </select></div>`;
  },
  /* segno accanto all'indirizzo: ✅ coerente con gestionale · ❗ diverso · ❔ da verificare (solo schede in una lista di lavoro) */
  segnoAlbert(c){
    if(!(c.listeLavoro || []).length) return '';
    const v = c.verificaAlbert || {};
    return v.esito === 'coerente' ? '<span title="Indirizzo verificato su gestionale il ' + U.data(v.il) + '">✅</span> '
         : v.esito === 'diverso' ? '<span title="Su gestionale risulta: ' + U.esc(v.indirizzoAlbert || '') + '">❗</span> '
         : '<span title="Indirizzo da verificare su gestionale">❔</span> ';
  },
  boxListaLavoro(c){
    if(!(c.listeLavoro || []).length) return '';
    const v = c.verificaAlbert || {};
    const stato = v.esito === 'coerente' ? `<span class="tag attivo">✅ Coerente con gestionale · ${U.data(v.il)}</span>`
                : v.esito === 'diverso' ? `<span class="tag inattivo">❗ Diverso da gestionale · ${U.data(v.il)}</span>`
                : '<span class="tag">❔ Da verificare su gestionale</span>';
    return `<div class="box ${v.esito === 'coerente' ? 'verde' : 'giallo'}" id="cl-lista-box">
      <div class="tit">📋 ${c.listeLavoro.map(U.esc).join(' · ')} ${stato}</div>
      <div class="griglia g2">
        <div><strong>Indirizzo in VinS</strong><br>${U.esc(c.indirizzo || '—')}${c.codiceCliente ? '<br><small class="cl-origine">codice gestionale ' + U.esc(c.codiceCliente) + '</small>' : ''}</div>
        <div class="campo"><label>Indirizzo su gestionale</label>
          <input type="text" id="cl-ind-albert" value="${U.esc(v.indirizzoAlbert || '')}" placeholder="copialo dalla scheda gestionale"></div>
      </div>
      <div class="campo"><label>Appunti della verifica</label>
        <input type="text" id="cl-ver-note" value="${U.esc(v.note || '')}" placeholder="es. studio trasferito, civico corretto…"></div>
      <div class="azioni" style="margin:6px 0">
        <button class="b piccolo primario" onclick="Clienti.verificaAlbert('${c.id}', 'coerente')">✅ Coerente con gestionale</button>
        <button class="b piccolo" onclick="Clienti.verificaAlbert('${c.id}', 'diverso')">❗ Diverso</button>
        <button class="b piccolo fantasma" onclick="Clienti.correggiDaAlbert('${c.id}')" title="Apre la modifica con l'indirizzo di gestionale: la posizione sulla mappa si aggiorna">✏️ Correggi l'indirizzo</button>
        ${v.esito ? `<button class="b piccolo fantasma" onclick="Clienti.verificaAlbert('${c.id}', '')">↺ Da rifare</button>` : ''}
      </div>
      ${c.noteLista ? `<details><summary><strong>Note dalle liste vecchie</strong></summary><p><small>${U.esc(c.noteLista).replace(/\n/g, '<br>')}</small></p></details>` : ''}
      ${this.barraSpunta(c)}
      <div class="scheda" style="margin-top:8px"><strong>📝 Appunto veloce</strong>
        <div class="griglia g2">
          <div class="campo"><label>Tipo</label><select id="lv-tipo">${Object.entries(this.TIPI_NOTA).map(([k, t]) => `<option value="${k}">${t}</option>`).join('')}</select></div>
          <div class="campo"><label>Esito</label><select id="lv-esito"><option value="">—</option>${Object.entries(this.ESITI_TEL).map(([k, t]) => `<option value="${k}">${t}</option>`).join('')}</select></div>
        </div>
        <div class="azioni" style="margin:4px 0"><button type="button" class="b piccolo giallo" onclick="Clienti.nonRisponde()"
          title="Compila: telefonata, esito «Non risponde», nota, ricontatto il prossimo giorno di telefonate (mar–ven)">📵 Non risponde · richiamare</button>
          <button type="button" class="b piccolo" style="background:#fdeceb;color:#c0392b;border-color:#c0392b" onclick="Clienti.numeroErrato('${c.id}')"
            title="Salva subito la telefonata (esito «Numero errato / disattivato») e sposta il contatto nel Cestino: sparisce da liste e mappa">☎️✕ Numero errato · disattivato</button>
          <button type="button" class="b piccolo fantasma" onclick="Intercetta.metti('${c.id}')" title="Barriera, filtro o irraggiungibile: esce dalle liste e va in «Da intercettare tramite altri» (o «Solo mailing list»)">🎯 Da intercettare</button>
          <button type="button" class="b piccolo fantasma" onclick="Intercetta.metti('${c.id}','mailing')" title="Vuole solo la mailing list: niente più telefonate">📧 Solo mailing</button>
          <button type="button" class="b piccolo fantasma" onclick="Clienti.cestina('${c.id}')" title="Sposta nel Cestino con un motivo (deceduto, non è amministratore, non vuole essere contattato…)">🗑 Cestino</button>
          <button type="button" class="b piccolo primario" onclick="SlotApp.mostra('lv-slot')" title="Slot liberi e impegni dei prossimi 10 giorni lavorativi, con la prima data disponibile">📅 Slot per appuntamento</button></div>
        <div id="lv-slot"></div>
        <div class="campo"><label>Note, info, appunti</label><textarea id="lv-testo" rows="3" placeholder="cosa vi siete detti, informazioni nuove, da sapere per la prossima volta…"></textarea></div>
        <div class="griglia g2">
          <div class="campo"><label>Ricontattare il</label><input type="date" id="lv-data"></div>
          <div class="campo"><label>Per</label><input type="text" id="lv-azione" placeholder="es. richiamare per appuntamento"></div>
        </div>
        <div class="campo"><label>💬 Messaggio WhatsApp da mandare (bozza: parte solo quando la approvi)</label>
          <textarea id="lv-wa" rows="3" placeholder="vuoto = nessun messaggio · «✨ Abbozza» lo scrive dall'appunto"></textarea>
          <div class="azioni" style="margin:4px 0">
            <button type="button" class="b piccolo giallo" onclick="Clienti.abbozzaWa('${c.id}')">✨ Abbozza dall'appunto</button>
            <label style="margin-left:8px">Da inviare <select id="lv-wa-quando"><option value="subito">subito (in «Da inviare»)</option>
              <option value="data">alla data di ricontatto</option></select></label>
            ${c.telefono ? '' : '<small style="color:#b91c1c;margin-left:8px">manca il cellulare: aggiungilo prima di inviare</small>'}</div></div>
        ${typeof Fidelizzazione !== 'undefined' ? `<div class="campo"><label>Fidelizzazione e consensi (si salvano con l'appunto)</label>
          <div>${Object.entries(Fidelizzazione.LIVELLI).filter(([k]) => k).map(([k, [i, t]]) => `<label><input type="radio" name="lv-liv" value="${k}" ${Fidelizzazione.livelloDi(c) === k ? 'checked' : ''}> ${i} ${t}</label>`).join(' ')}</div>
          <div>${Object.entries(Fidelizzazione.CANALI_MULTI).map(([k, t]) => `<label><input type="checkbox" class="lv-canale" value="${k}" ${Fidelizzazione.canaliDi(c)[k] ? 'checked' : ''}> ${t}</label>`).join(' ')}</div>
          <div><label>Consenso informato <select id="lv-modo">${Fidelizzazione.MODI_CONSENSO.map(m => `<option>${m}</option>`).join('')}</select></label>
            <label>Tipo <select id="lv-ramo">${Object.entries(Fidelizzazione.RAMI).map(([k, [ic, n]]) => `<option value="${k}" ${Fidelizzazione.ramoDi(c) === k ? 'selected' : ''}>${ic} ${n}</option>`).join('')}</select></label></div></div>` : ''}
        <div class="azioni" style="margin:6px 0">
          <button class="b piccolo primario" onclick="Clienti.salvaAppuntoLista('${c.id}')">Salva appunto</button>
          <button class="b piccolo" onclick="Clienti.recapiti('${c.id}')">📞 Aggiorna telefoni ed email</button>
          <button class="b piccolo" onclick="Clienti.modifica('${c.id}')">✏️ Aggiorna dati del contatto</button>
        </div>
        <small class="cl-origine">L'appunto va nel diario della scheda; la data di ricontatto finisce in agenda e tra i «Da fare».</small></div>
    </div>`;
  },
  /* spunta della lista di lavoro: ✓ fatto · ✕ escluso · ↻ da ricontattare · ✎ altre note */
  SPUNTE:{fatto:['✓', 'Fatto', 'attivo'], escluso:['✕', 'Escludi', 'inattivo'], ricontattare:['↻', 'Da ricontattare', 'semiattivo'], altro:['✎', 'Altre note', '']},
  segnoLista(c){
    const sp = c.spuntaLista;
    if(!sp || !this.SPUNTE[sp.stato]) return (c.listeLavoro || []).length ? '<span title="Da lavorare">☐</span> ' : '';
    const [i, t] = this.SPUNTE[sp.stato];
    return `<span title="${U.esc(t + (sp.nota ? ': ' + sp.nota : '') + ' · ' + U.data(sp.il))}">${i}</span> `;
  },
  barraSpunta(c){
    const sp = c.spuntaLista || {};
    return `<div class="scheda" style="margin-top:8px"><strong>Spunta</strong>
      <div class="azioni" style="margin:6px 0">${Object.entries(this.SPUNTE).map(([k, [i, t]]) =>
        `<button class="b piccolo ${sp.stato === k ? 'primario' : ''}" onclick="Clienti.spunta('${c.id}', '${k}')">${i} ${t}</button>`).join('')}
        ${sp.stato ? `<button class="b piccolo fantasma" onclick="Clienti.spunta('${c.id}', '')">Togli</button>` : ''}</div>
      <div class="campo"><label>Motivo / nota della spunta</label>
        <input type="text" id="lv-spunta-nota" value="${U.esc(sp.nota || '')}" placeholder="es. non gestisce più condomini, richiamare dopo il 20…"></div>
      ${sp.stato ? `<small class="cl-origine">${this.SPUNTE[sp.stato][0]} ${this.SPUNTE[sp.stato][1]} dal ${U.data(sp.il)}</small>` : ''}</div>`;
  },
  async spunta(id, stato){
    const c = STATO.clienti.find(x => x.id === id);
    if(!c) return;
    const nota = ((document.getElementById('lv-spunta-nota') || {}).value || '').trim();
    if(stato === 'altro' && !nota) return avviso('Scrivi la nota nel campo «Motivo / nota della spunta»', 'err');
    if(stato) c.spuntaLista = {stato, il:U.oggi(), nota};
    else delete c.spuntaLista;
    c.modificato = new Date().toISOString();
    const r = await API.post('/clienti', {clienti:STATO.clienti});
    if(r && r.errore) return avviso(r.errore, 'err');
    avviso(stato ? 'Spunta: ' + this.SPUNTE[stato][1] : 'Spunta tolta', 'ok');
    this.apri(id);
  },
  apriAppunto(id){
    this.apri(id);
    setTimeout(() => { const b = document.getElementById('cl-lista-box'); if(b){ b.scrollIntoView({behavior:'smooth', block:'start'}); const t = document.getElementById('lv-testo'); if(t) t.focus({preventScroll:true}); } }, 150);
  },
  /* v1.197.1 — compilazione rapida «Non risponde, richiamare»: il ricontatto cade sul prossimo giorno di telefonate
     agli amministratori (mar–ven: niente lunedì né weekend, regola del mansionario). Poi premi «Salva appunto». */
  /* v3.28.0 (16/10/2026) — numero errato o disattivato: vale come telefonata fatta (tipo telefonata → contattato),
     con il compito di trovare il numero giusto il prossimo giorno lavorativo. Poi «Salva appunto». */
  numeroErrato(id){
    const g = id => document.getElementById(id);
    const d = new Date(); do { d.setDate(d.getDate() + 1); } while([0, 6].includes(d.getDay()));
    const iso = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
    if(g('lv-tipo')) g('lv-tipo').value = 'telefonata';
    if(g('lv-esito')) g('lv-esito').value = 'numero_errato';
    if(g('lv-testo')) g('lv-testo').value = 'Chiamata: numero errato o disattivato.' + (g('lv-testo').value.trim() ? '\n' + g('lv-testo').value.trim() : '');
    if(g('lv-data')) g('lv-data').value = iso;
    if(g('lv-azione')) g('lv-azione').value = 'cercare il numero giusto (gestionale, sito, Google, PEC) e aggiornare la scheda';
    if(id) return this.salvaAppuntoLista(id);       // salva subito: telefonata registrata e contatto nel cestino
    avviso('☎️✕ Compilato: numero errato · conta come telefonata · premi «Salva appunto»', 'ok');
  },
  nonRisponde(){
    const g = id => document.getElementById(id);
    const d = new Date(); do { d.setDate(d.getDate() + 1); } while([0, 1, 6].includes(d.getDay()));
    const iso = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
    if(g('lv-tipo')) g('lv-tipo').value = 'telefonata';
    if(g('lv-esito')) g('lv-esito').value = 'non_risponde';
    if(g('lv-testo')) g('lv-testo').value = 'Chiamata: non risponde. Richiamare.' + (g('lv-testo').value.trim() ? '\n' + g('lv-testo').value.trim() : '');
    if(g('lv-data')) g('lv-data').value = iso;
    if(g('lv-azione')) g('lv-azione').value = 'richiamare';
    avviso('📵 Compilato: ricontatto ' + d.toLocaleDateString('it-IT', {weekday:'short', day:'2-digit', month:'2-digit'}) + ' · premi «Salva appunto»', 'ok');
  },

  /* v3.15.2 — bozza del WhatsApp dall'appunto (AI): la correggi qui, poi «Salva appunto» la mette in «Da inviare» */
  async abbozzaWa(id){
    const v = k => ((document.getElementById('lv-' + k) || {}).value || '').trim();
    if(!v('testo')) return avviso('Scrivi prima l’appunto: il messaggio parte da lì', 'err');
    avviso('✨ Preparo la bozza…', 'ok');
    const r = await API.post('/bozze/abbozza', {clienteId:id, nota:v('testo'), per:v('azione'), data:v('data')});
    if(r.errore) return avviso(r.errore, 'err');
    const el = document.getElementById('lv-wa'); if(el){ el.value = r.testo; el.focus(); }
    avviso('Bozza pronta (' + r.modo + '): controllala; con «Salva appunto» va in «Da inviare»', 'ok');
  },
  async accodaWa(c){
    const testo = ((document.getElementById('lv-wa') || {}).value || '').trim();
    if(!testo) return '';
    const quando = (document.getElementById('lv-wa-quando') || {}).value, data = ((document.getElementById('lv-data') || {}).value || '');
    const r = await API.post('/bozze/nuova', {clienteId:c.id, testo, mostraDal: quando === 'data' ? data : ''});
    if(r.errore){ avviso('Messaggio non preparato: ' + r.errore, 'err'); return ''; }
    return quando === 'data' && data ? ' · WhatsApp in «Da inviare» dal ' + U.data(data) : ' · WhatsApp in «Da inviare»';
  },

  async salvaAppuntoLista(id){
    const c = STATO.clienti.find(x => x.id === id);
    if(!c) return;
    const v = k => ((document.getElementById('lv-' + k) || {}).value || '').trim();
    let fdCambiata = false;
    if(typeof Fidelizzazione !== 'undefined' && document.getElementById('lv-modo')){
      const liv = (document.querySelector('input[name=lv-liv]:checked') || {}).value || Fidelizzazione.livelloDi(c);
      const canali = {}; document.querySelectorAll('.lv-canale').forEach(x => { canali[x.value] = x.checked; });
      const prima = JSON.stringify([Fidelizzazione.livelloDi(c), Fidelizzazione.canaliDi(c), Fidelizzazione.ramoDi(c)]);
      const ramo = v('ramo');
      if(JSON.stringify([liv, Object.fromEntries(Object.entries(canali).filter(([, x]) => x)), ramo]) !== JSON.stringify([JSON.parse(prima)[0], Object.fromEntries(Object.entries(JSON.parse(prima)[1]).filter(([, x]) => x)), JSON.parse(prima)[2]])){
        Fidelizzazione.applica(c, {livello:liv, canali, modo:v('modo'), ramo}); fdCambiata = true; }
    }
    if(!v('testo') && !v('esito') && !v('data')){
      if(!fdCambiata) return avviso('Scrivi un appunto, un esito, una data di ricontatto o cambia la fidelizzazione', 'err');
      c.modificato = new Date().toISOString();
      const r0 = await API.post('/clienti', {clienti:STATO.clienti});
      if(r0 && r0.errore) return avviso(r0.errore, 'err');
      avviso('Fidelizzazione e consensi salvati', 'ok'); return this.apri(id);
    }
    const ora = new Date();
    const azioni = v('data') ? [{id:U.id(), testo:v('azione') || 'Ricontattare', data:v('data'), ora:'', fatto:false, fattoIl:''}] : [];
    c.seguiti = c.seguiti || [];
    c.seguiti.push({id:U.id(), creato:ora.toISOString(), data:U.oggi(), ora:ora.toTimeString().slice(0, 5), durata:0, tipo:v('tipo'),
      esito:v('esito'), argomenti:[], testo:v('testo'), azioni, fasePiramide:'', sottoprodotti:[], modificato:ora.toISOString()});
    // v3.25.0 (15/10/2026) — un contatto vero (telefonata, mail, WhatsApp, incontro…) segna da solo «contattato» nell'anno,
    // con data ed esito: anello verde sulla mappa, «✓ contattato» nel riquadro, fuori dai «vergini»
    if(v('tipo') && v('tipo') !== 'nota'){
      const a = String(ora.getFullYear()), es = (this.ESITI_TEL || {})[v('esito')] || v('esito');
      c.contattati = c.contattati || {};
      c.contattati[a] = Object.assign({}, c.contattati[a] || {}, {data:U.oggi(), nota:[(this.TIPI_NOTA || {})[v('tipo')] || v('tipo'), es, v('testo').slice(0, 80)].filter(Boolean).join(' · ')});
    }
    // v3.30.0 — numero errato/disattivato: dopo il salvataggio il contatto va nel CESTINO (fuori da liste, mappa, elenco)
    const vaCestino = v('esito') === 'numero_errato';
    let extra = '';
    if(typeof Intercetta !== 'undefined'){
      // punto 6: ci hai parlato davvero → torna nelle sue liste
      if(Intercetta.parcheggiato(c) && c.intercettare && v('esito') === 'parlato' && Intercetta.togli(c, 'raggiunto il ' + U.oggi())) extra += ' · rientrato nelle sue liste';
      // punto 5: incontro riuscito → «conosce qualcuno di questi?»
      if(v('tipo') === 'incontro'){
        const ch = Intercetta.daChiedere(c);
        if(ch.length){ c.seguiti[c.seguiti.length - 1].azioni.push({id:U.id(), testo:'Chiedere a ' + c.nome + ' se conosce: ' + ch.map(x => x.nome).join(', ') + ' (lista «da intercettare»)', data:U.oggi(), ora:'', fatto:false, fattoIl:''});
          extra += ' · chiedi se conosce: ' + ch.map(x => x.nome).join(', '); }
      }
    }
    c.modificato = ora.toISOString();
    const r = await API.post('/clienti', {clienti:STATO.clienti});
    if(r && r.errore) return avviso(r.errore, 'err');
    if(vaCestino) return this.cestina(c.id, 'Numero errato / disattivato', true);
    // v3.32.0 — idea 1: la nota dice «deceduto», «non più amministratore», «numero inesistente»… → proposta di cestino
    const kp = typeof Pulizia !== 'undefined' ? Pulizia.motivoDa(v('testo')) : '';
    if(kp){
      const alt = kp === 'numero' ? Pulizia.altriNumeri(c, v('testo')) : [];
      if(alt.length && confirm('Nella nota c’è un altro numero (' + alt[0].n + '). Aggiorno il telefono di ' + c.nome + ' invece di cestinarlo?')){
        c.telefoni = [...(c.telefoni || []), ...(c.telefono ? [{numero:c.telefono, nota:'vecchio, errato'}] : [])]; c.telefono = alt[0].n;
        await API.post('/clienti', {clienti:STATO.clienti}); avviso('📞 Numero aggiornato a ' + alt[0].n + ' · aggiornalo anche su gestionale', 'ok');
      } else if(confirm('La nota dice: «' + Pulizia.REGOLE[kp].motivo + '». Metto ' + c.nome + ' (e le sue schede gemelle) nel 🗑 Cestino?'))
        return this.cestina(c.id, Pulizia.REGOLE[kp].motivo + ' (nota del ' + U.oggi() + ')', true);
    }
    const inAgenda = azioni.length ? await this.sincronizzaAgenda(c) : false;
    const wa = await this.accodaWa(c);
    avviso('Appunto salvato' + extra + (fdCambiata ? ' · fidelizzazione aggiornata' : '') + (inAgenda ? ' · ricontatto in agenda' : '') + wa, 'ok');
    this.apri(id);
  },
  async verificaAlbert(id, esito){
    const c = STATO.clienti.find(x => x.id === id);
    if(!c) return;
    const ia = (document.getElementById('cl-ind-albert') || {}).value, nt = (document.getElementById('cl-ver-note') || {}).value;
    if(esito === 'diverso' && !(ia || '').trim()) return avviso('Scrivi l’indirizzo che risulta su gestionale', 'err');
    if(esito) c.verificaAlbert = {esito, il:U.oggi(), indirizzoAlbert:(ia || '').trim() || c.indirizzo || '', indirizzoVins:c.indirizzo || '', note:(nt || '').trim()};
    else delete c.verificaAlbert;
    c.modificato = new Date().toISOString();
    const r = await API.post('/clienti', {clienti:STATO.clienti});
    if(r && r.errore) return avviso(r.errore, 'err');
    avviso(esito === 'coerente' ? 'Indirizzo verificato su gestionale' : esito === 'diverso' ? 'Segnato diverso da gestionale: correggi l’indirizzo' : 'Verifica da rifare', 'ok');
    this.apri(id);
  },
  correggiDaAlbert(id){
    const ia = ((document.getElementById('cl-ind-albert') || {}).value || '').trim();
    this.modifica(id);
    if(ia){ const f = document.getElementById('f-indirizzo'); if(f){ f.value = ia; f.focus(); } }
  },

  apri(id){
    const c = STATO.clienti.find(x => x.id === id);
    if(!c) return;
    const st = REGOLE.statoCliente(c);
    const del = (c.delibere || []).slice().sort((a,b) => new Date(b.data) - new Date(a.data));
    /* v3.19.2 — scheda riordinata: 1 testata e 5 tasti · 2 prossimo passo · 3 diario · 4 pratiche · 5 palazzi · 6 comunicazioni · 7 dati */
    const l = this.luogo(c), tel = c.telefono || ((c.telefoni || [])[0] || {}).numero || '';
    const maps = l && l.maps ? l.maps : (c.indirizzo ? 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(c.indirizzo + ' ' + (c.citta || '')) : '');
    const sez = (t, corpo, aperta) => `<details class="cl-sez" ${aperta ? 'open' : ''} style="margin:10px 0;border-top:1px solid #E3E7EF;padding-top:6px"><summary style="cursor:pointer;font-weight:700;font-size:1.05em">${t}</summary>${corpo}</details>`;
    modale(`
      <h3>${U.esc(c.nome)} <span class="tag ${st} cliccabile" title="Cambia lo stato" onclick="Clienti.cambiaStato('${c.id}')">${REGOLE.etichettaStato[st]}${c.statoManuale ? ' ✎' : ''}</span>${c.statoNota ? ' <small class="cl-origine">' + U.esc(c.statoNota) + '</small>' : ''}
        <button class="b piccolo fantasma" title="Scegli il colore a mano" onclick="Clienti.coloreAMano('${c.id}')">🎨</button>
        <br>${this.ultimaCom(c)}</h3>
      <p class="cl-origine">${U.esc(c.studio || '')}${c.studio ? ' · ' : ''}${U.esc(this.CATEGORIE[this.categoria(c)] || '')} · ${U.esc(c.citta || '')} · 🏷 ${(c.proprieta || 'mio') === 'mio' ? 'mio' : 'girato da ' + U.esc((c.proprieta || '').slice(7))}${c.palazzo ? ' · 🏢 palazzo' : ''}</p>
      <div class="azioni cl-tasti" style="margin:6px 0 10px">
        ${tel ? `<a class="b primario" href="tel:${U.esc(tel.replace(/\s/g, ''))}">📞 Chiama</a>` : `<button class="b giallo" onclick="Clienti.recapiti('${c.id}')">+ Telefono</button>`}
        ${tel ? `<button class="b" onclick="Clienti.whatsapp('${c.id}')">💬 WhatsApp</button>` : ''}
        ${c.email ? `<a class="b" href="mailto:${U.esc(c.email)}">✉️ Mail</a>` : ''}
        ${maps ? `<a class="b" href="${U.esc(maps)}" target="_blank" rel="noopener">🧭 Naviga</a>` : ''}
        <button class="b giallo" onclick="chiudiModale();Attivita.apri('${c.id}')">＋ Attività</button>
        ${Urgenti.bottone('cliente', c.id, true)}
      </div>
      <div class="box ${st === 'inattivo' || st === 'semiattivo' ? 'giallo' : 'blu'}"><div class="tit">➡ Prossimo passo</div>
        ${typeof CTA !== 'undefined' ? CTA.perCliente(c.id) : ''}
        <p><small>Dal mansionario: ${REGOLE.azioneStato[st]}</small></p>
        <div class="azioni"><button class="b giallo piccolo" onclick="chiudiModale();Conflitti.trovaData('${c.id}')">📅 Trova data per un appuntamento</button>
          <button class="b piccolo" onclick="Clienti.nuovaNota('${c.id}')">📝 Nota / esito</button></div></div>
      ${this.avvisoFuori(c)}${c.cantiereAperto ? '<div class="box rosso"><div class="tit">✕ Cantiere aperto</div></div>' : ''}
      ${this.mappaStudio(c, sez)}
      ${sez('🗒 Diario', this.diario(c), true)}
      ${sez('🏢 Pratiche · delibere (' + del.length + ')', `
        ${del.length ? `<table class="tabdati"><tbody>${del.map(d => `<tr><td>${U.data(d.data)}</td><td>${U.esc(d.oggetto || '')}</td><td class="num">${U.euro(d.importo)}</td></tr>`).join('')}</tbody></table>`
          : '<p style="color:var(--tenue)">Nessuna delibera registrata: il cliente è <strong>potenziale</strong>.</p>'}
        <p><strong>Deliberato</strong> ${Number(c.deliberato) > 0 ? U.euro(c.deliberato) : '—'} · <strong>Ultimo commerciale</strong> ${U.esc(this.commercialeDi(c) || '—')}</p>
        <div class="azioni"><button class="b primario" onclick="chiudiModale();Proposte.nuova('${c.id}')">Nuova proposta</button>
          <button class="b" onclick="Clienti.aggiungiDelibera('${c.id}')">+ Delibera</button></div>`, del.length > 0)}
      ${sez('🏘 Palazzi e collegamenti', `${this.relazioni(c)}${c.ruolo !== 'tecnico' ? '<div id="cl-fab" class="scheda"><strong>Fabbricati</strong> <small class="cl-origine">caricamento…</small></div>' : ''}`, false)}
      ${sez('✉ Comunicazioni e consensi', `${this.boxTelefonata(c)}${typeof Fidelizzazione !== 'undefined' ? Fidelizzazione.riquadro(c) : ''}${this.boxDiniego(c)}${this.boxListaLavoro(c)}
        <div id="cl-com" class="scheda cl-com"><strong>Messaggi scambiati</strong> <small class="cl-origine">caricamento…</small></div>
        <div class="azioni"><button class="b" onclick="ContattoEA.apri('cliente', '${c.id}')">📇 Contatto EA</button>
          <button class="b" onclick="FidListe.firmaTelefono('${c.id}')">📱 Privacy: firma sul telefono</button></div>
        ${((c.fidelizzazione || {}).schede || []).map(x => `<p class="cl-origine">📎 M-PRIV-01 firmata il ${U.data(x.il)} <a href="/api/privacy/file?p=${encodeURIComponent(x.file)}" target="_blank">apri</a>
          <button class="b piccolo giallo" onclick='Condividi.apri({percorso:${U.esc(JSON.stringify(x.file))}, titolo:"Scheda privacy M-PRIV-01", clienteId:"${c.id}"})'>📤</button></p>`).join('')}
        ${(c.condivisi || []).slice(-5).reverse().map(x => `<p class="cl-origine">📤 ${U.data(x.il.slice(0, 10))} · ${U.esc(x.cosa)}</p>`).join('')}`, false)}
      ${sez('📋 Dati della scheda', `
      ${this.barraSettore(c)}
      <div class="griglia g2">
        <div><strong>Telefono</strong><br>${c.telefono ? Urgenti.telefono('cliente', c.id, c.telefono) : '—'}
          <br><button class="b piccolo ${this.haCellulare(c) ? 'fantasma' : 'giallo'}" onclick="Clienti.recapiti('${c.id}')">${this.haCellulare(c) ? '✏️ Recapiti' : '+ Aggiungi cellulare'}</button></div>
        <div><strong>Email</strong><br>${c.email ? '<a href="mailto:' + U.esc(c.email) + '">' + U.esc(c.email) + '</a>' + (c.emailPec ? ' <span class="tag">PEC</span>' : '') : '—'}</div>
        ${(c.telefoni||[]).length > 1 ? `<div><strong>Altri telefoni</strong><br>${c.telefoni.filter(t => t.numero !== c.telefono)
          .map(t => '<a href="tel:' + U.esc(t.numero) + '">' + U.esc(t.numero) + '</a> <small>(' + U.esc(t.tipo || '?') + ')</small>').join('<br>')}</div>` : ''}
        <div><strong>Indirizzo</strong><br>${this.pin(l)} ${c.indirizzo ? `<a href="#" class="cl-ind-wa" title="Manda il percorso al mio WhatsApp" onclick="Clienti.percorsoWa('${c.id}');return false">${U.esc(c.indirizzo)} 📲</a>` : '—'}
          <br>${this.azioniLuogo(l)}</div>
        ${c.codiceCliente ? `<div><strong>Dati CRM</strong><br><small>codice ${U.esc(c.codiceCliente)} · ${U.esc(c.ruolo || '')}${c.fonte ? ' · fonte: ' + U.esc(c.fonte) : ''}${c.dataCrm ? ' · dal ' + U.data(c.dataCrm) : ''}
          ${c.commercialePrecedente ? '<br>seguito prima da ' + U.esc(c.commercialePrecedente) : ''}</small></div>` : ''}
      </div>
      ${this.boxMiniMappa(c)}
      ${this.boxOttimo(c)}${this.boxContatti(c)}
      ${(c.avvisi||[]).length ? `<div class="box giallo"><div class="tit">Da sistemare · scheda completa al ${this.completezza(c)}%</div><ul>${c.avvisi.map(x => '<li>' + U.esc(x) + '</li>').join('')}</ul></div>` : ''}
      ${c.note ? '<div class="scheda"><strong>Note</strong><p>' + U.esc(c.note).replace(/\n/g,'<br>') + '</p></div>' : ''}
      ${c.origine ? '<p class="cl-origine">Origine: ' + U.esc(c.origine.base) + ', riga ' + c.origine.riga + ', importata il ' + U.data(c.origine.importatoIl) + '</p>' : ''}
      <div class="azioni">
        <button class="b giallo" onclick="Intervista.scegli({clienteId:'${c.id}', luogoId:'${c.ruolo === 'condominio' ? (c.luogoId || '') : ''}'})">🎤 Intervista</button>
        <button class="b" onclick="NoteVocali.nuova({clienteId:'${c.id}', luogoId:'${c.ruolo === 'condominio' ? (c.luogoId || '') : ''}'})">🎙 Nota vocale</button>
        ${l && l.lat ? `<button class="b" onclick="Clienti.aggiungiGiro('${c.luogoId}')">🧭 Aggiungi al giro</button>` : ''}
        ${c.fuoriTarget ? '' : `<button class="b fantasma" onclick="Clienti.segnaFuori('${c.id}', true)">⚠ Non pertinente</button>`}
        <button class="b" onclick="Clienti.modifica('${c.id}')">✏️ Modifica</button>
        <button class="b pericolo" onclick="Clienti.elimina('${c.id}')">Elimina</button>
      </div>`, false)}`);
    this.caricaComunicazioni(c.id);
    this.miniMappa(c);
    if(typeof SchedaFab !== 'undefined') SchedaFab.elencoCliente(c);
  },

  /* v1.133.0 — recapiti veloci: cellulare, altri telefoni, email e PEC senza aprire tutta la scheda.
     Il cellulare diventa il numero principale (WhatsApp e promemoria); il fisso resta tra gli altri telefoni. */
  haCellulare(c){
    return [c.telefono, ...(c.telefoni || []).filter(t => t.tipo !== 'fisso').map(t => t.numero)]
      .some(n => { let d = String(n || '').replace(/\D/g, ''); if(d.startsWith('39')) d = d.slice(2); return d.startsWith('3') && d.length >= 9; });
  },
  recapiti(id){
    const c = STATO.clienti.find(x => x.id === id);
    if(!c) return;
    const tel = (c.telefoni || []).length ? c.telefoni.map(t => Object.assign({}, t))
              : c.telefono ? [{numero:c.telefono, tipo:'fisso'}] : [];
    if(!this.haCellulare(c)) tel.push({numero:'', tipo:'cellulare'});
    const riga = (t, i) => `<div class="rc-tel" style="display:flex;gap:6px;margin:4px 0">
        <input type="tel" class="rc-num" value="${U.esc(t.numero || '')}" placeholder="+39 3…" style="flex:1">
        <select class="rc-tipo">${['cellulare','fisso','whatsapp','ufficio'].map(k => `<option ${t.tipo === k ? 'selected' : ''}>${k}</option>`).join('')}</select>
        <label title="Numero principale: chiamate, WhatsApp e promemoria"><input type="radio" name="rc-princ" value="${i}"
          ${(c.telefono && t.numero === c.telefono && this.haCellulare({telefono:t.numero})) || (!this.haCellulare(c) && t.tipo === 'cellulare') ? 'checked' : ''}> principale</label></div>`;
    modale(`<h3>Recapiti · ${U.esc(c.nome)}</h3>
      <p class="cl-origine">Il numero «principale» si usa per chiamate, WhatsApp e promemoria: meglio un cellulare. Gli altri restano in scheda.</p>
      <div id="rc-tels">${tel.map(riga).join('')}</div>
      <button class="b piccolo" onclick="document.getElementById('rc-tels').insertAdjacentHTML('beforeend', Clienti._rigaTel(document.querySelectorAll('.rc-tel').length))">+ Altro numero</button>
      <div class="griglia g2" style="margin-top:10px">
        <div class="campo"><label>Email</label><input type="email" id="rc-email" value="${U.esc(c.email || '')}"></div>
        <div class="campo"><label>PEC</label><input type="email" id="rc-pec" value="${U.esc(c.pec || '')}"></div>
      </div>
      <div class="azioni"><button class="b primario" onclick="Clienti.salvaRecapiti('${c.id}')">Salva</button>
        <button class="b fantasma" onclick="Clienti.apri('${c.id}')">Annulla</button></div>`);
    this._rigaTel = i => riga({numero:'', tipo:'cellulare'}, i);
  },
  async salvaRecapiti(id){
    const c = STATO.clienti.find(x => x.id === id);
    const righe = [...document.querySelectorAll('.rc-tel')].map((r, i) => ({i, numero:r.querySelector('.rc-num').value.trim().replace(/\s+/g, ' '),
      tipo:r.querySelector('.rc-tipo').value})).filter(t => t.numero);
    const email = document.getElementById('rc-email').value.trim(), pec = document.getElementById('rc-pec').value.trim();
    if(email && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return avviso('Email non valida', 'err');
    const scelto = Number((document.querySelector('input[name=rc-princ]:checked') || {}).value);
    const princ = righe.find(t => t.i === scelto) || righe.find(t => t.tipo === 'cellulare' || t.tipo === 'whatsapp') || righe[0];
    c.telefoni = righe.map(({numero, tipo}) => ({numero, tipo}));
    c.telefono = princ ? princ.numero : '';
    c.email = email; c.pec = pec;
    c.avvisi = (c.avvisi || []).filter(a => !(this.haCellulare(c) && /cellulare|whatsapp/i.test(a)) && !(email && /email mancante/i.test(a)));
    c.modificato = new Date().toISOString();
    const r = await API.post('/clienti', {clienti:STATO.clienti});
    if(r && r.errore) return avviso(r.errore, 'err');
    avviso('Recapiti salvati' + (this.haCellulare(c) ? ': WhatsApp e promemoria attivi' : ''), 'ok');
    if(typeof PromemoriaWA !== 'undefined') PromemoriaWA.aggiornaBadge();
    this.apri(id);
  },

  modifica(id){
    const c = id ? STATO.clienti.find(x => x.id === id) : {};
    this._idModifica = id || '';
    modale(`
      <h3>${id ? 'Modifica cliente' : 'Nuovo cliente'} <small id="f-stato" style="color:var(--tenue);font-weight:400">si salva da solo</small></h3>
      <div class="pm-drop" id="f-drop" onclick="document.getElementById('f-file').click()">
        <span>📇 Incolla (⌘V) o trascina qui <b>una o più immagini</b> dello stesso contatto — bigliettino, screenshot della
          scheda gestionale, notifica della richiesta, Google Maps — e compilo i campi da solo leggendole tutte insieme.
          Oppure clicca per scegliere i file (anche più di uno).</span>
        <input type="file" id="f-file" accept="image/*" multiple style="display:none" onchange="Clienti.immagineScelta([...this.files])">
      </div>
      <div class="f-testo-incolla">
        <textarea id="f-testo-incolla" rows="3" placeholder="…oppure incolla qui del TESTO (una mail, un elenco «Nome: … Telefono: …», appunti): lo rielaboro insieme alle immagini"></textarea>
        <button class="b" onclick="Clienti.immagineScelta(Clienti._ultimaImmagine || [])">📇 Rielabora testo e immagini</button>
      </div>
      <div id="f-drop-esito"></div>
      <div id="f-cliente" oninput="Clienti.autosalva(false)" onchange="Clienti.autosalva(true)">
      <div class="griglia g2">
        <div class="campo"><label>Nome e cognome *</label>
          <input type="text" id="f-nome" value="${U.esc(c.nome || '')}"></div>
        <div class="campo"><label>Studio</label>
          <input type="text" id="f-studio" value="${U.esc(c.studio || '')}"></div>
        <div class="campo"><label>Come rivolgersi nei messaggi</label>
          <input type="text" id="f-comeRivolgersi" value="${U.esc(c.comeRivolgersi || '')}" placeholder="${U.esc(c.rivolgersi || 'es. Amm. Rossi, Avv. Bianchi, Dott.ssa Verdi')}">
          <small class="cl-origine">${c.comeRivolgersi ? 'scelto a mano' : 'vuoto = automatico: ' + U.esc(c.rivolgersi || '—') + (c.rivolgersiIncerto ? ' ⚠️ da controllare' : '')}</small></div>
        <div class="campo"><label>Telefono</label>
          <input type="tel" id="f-telefono" value="${U.esc(c.telefono || '')}"></div>
        <div class="campo"><label>Email</label>
          <input type="email" id="f-email" value="${U.esc(c.email || '')}"></div>
        <div class="campo"><label>Città</label>
          <input type="text" id="f-citta" value="${U.esc(c.citta || '')}"></div>
        <div class="campo"><label>Sito</label>
          <input type="text" id="f-sito" value="${U.esc(c.sito || '')}"></div>
        <div class="campo"><label>Indirizzo (via, civico, CAP, comune)</label>
          <input type="text" id="f-indirizzo" value="${U.esc(c.indirizzo || '')}" placeholder="Via Toledo 3, 80134 Napoli"></div>
        <div class="campo"><label>Settore</label>
          <select id="f-settore">${Object.entries(this.SETTORI).map(([k, [ic, n]]) =>
            `<option value="${k}" ${this.settoreDi(c) === k ? 'selected' : ''}>${ic} ${n}</option>`).join('')}</select></div>
        <div class="campo"><label>Ruolo</label>
          <select id="f-ruolo">${['amministratore','condominio','privato','azienda','tecnico','avvocato','ente'].map(r =>
            `<option value="${r}" ${(c.ruolo || 'amministratore') === r ? 'selected' : ''}>${r}</option>`).join('')}</select></div>
        <div class="campo"><label>Amministratore (se è un condominio)</label>
          <select id="f-amministratoreId"><option value="">—</option>${STATO.clienti.filter(x => x.ruolo === 'amministratore' && x.id !== id)
            .sort((a,b) => (a.nome||'').localeCompare(b.nome||''))
            .map(x => `<option value="${x.id}" ${c.amministratoreId === x.id ? 'selected' : ''}>${U.esc(x.nome)}</option>`).join('')}</select></div>
        <div class="campo"><label>Lista (gruppo) in cui archiviarlo</label>
          <select id="f-lista" onchange="document.getElementById('f-lista-nuova').style.display=this.value==='__nuova'?'':'none'">${(() => {
            const cur = id ? this.origine(c) : 'Inserito a mano';
            const liste = [...new Set(['Inserito a mano', ...STATO.clienti.map(x => this.origine(x))])].sort();
            return liste.map(o => `<option value="${U.esc(o)}" ${o === cur ? 'selected' : ''}>${U.esc(o.replace(/\.(xlsx|xlsm|csv)$/i, ''))}</option>`).join('')
              + '<option value="__nuova">+ Nuova lista…</option>'; })()}</select>
          <input type="text" id="f-lista-nuova" style="display:none;margin-top:6px" placeholder="Nome della nuova lista"></div>
        <div class="campo"><label>Cantiere</label>
          <label class="interruttore"><input type="checkbox" id="f-cantiere" ${c.cantiereAperto ? 'checked' : ''}> Cantiere aperto a questo indirizzo</label></div>
        <div class="campo"><label>Recap degli appuntamenti</label>
          <select id="f-canaleRecap">${[['entrambi','WhatsApp e mail'],['whatsapp','Solo WhatsApp'],['email','Solo mail'],['nessuno','Non inviare recap']]
            .map(([k, t]) => `<option value="${k}" ${(c.canaleRecap || 'entrambi') === k ? 'selected' : ''}>${t}</option>`).join('')}</select></div>
        <div class="campo"><label>Tono di base dei messaggi</label>
          <select id="f-tono" title="Vale per tutti i messaggi preparati per questo cliente: WhatsApp, SMS e mail">${[['','— non scelto (testo standard) —'],['formale','🎩 Formale tecnico (Lei, titolo e cognome)'],['consuetudine','🤝 Cordiale, con consuetudine (Lei, caldo)'],['tu','👋 Tu, per nome'],['amico','🍻 Amico stretto']]
            .map(([k, t]) => `<option value="${k}" ${(c.tono || '') === k ? 'selected' : ''}>${t}</option>`).join('')}</select></div>
        <div class="campo"><label>Ultimo commerciale che l’ha contattato</label>
          <input type="text" id="f-ultimoCommerciale" list="dl-commerciali" value="${U.esc(c.ultimoCommerciale || '')}"
            placeholder="${U.esc(c.commercialePrecedente ? 'dal CRM: ' + this.nomeCommerciale(c.commercialePrecedente) : 'es. Vincenzo Vignola')}">
          <datalist id="dl-commerciali">${this.commerciali().map(n => `<option value="${U.esc(n)}">`).join('')}</datalist></div>
        <div class="campo"><label>Data dell’ultimo contatto del commerciale</label>
          <input type="date" id="f-dataUltimoCommerciale" value="${U.esc(c.dataUltimoCommerciale || '')}"></div>
        <div class="campo"><label>Deliberato (€)</label>
          <input type="number" id="f-deliberato" min="0" step="100" value="${c.deliberato != null ? U.esc(c.deliberato) : ''}" placeholder="importo deliberato"></div>
      </div>
      <div class="campo" style="margin-top:14px"><label>Note</label>
        <textarea id="f-note" placeholder="Cosa ho scoperto in approccio: figli, passioni, zona, come ragiona…">${U.esc(c.note || '')}</textarea></div>
      </div>
      <div class="azioni">
        <button class="b primario" onclick="Clienti.chiudiModifica()">Chiudi</button>
        <button class="b" onclick="Clienti.salvaEMostra()" title="Salva, localizza l’indirizzo su Google Maps e apre la mappa sul cliente">📍 Mostra sulla mappa</button>
      </div>`);
    window._alChiudereModale = () => Clienti.chiudiModifica(true);
    this.attivaIncollaImmagine();
  },

  /* --------------- immagine -> campi (bigliettino da visita, screenshot) ---------------
     Si incolla o trascina l'immagine nella finestra e Gemini legge nome, telefono, email,
     città, indirizzo, sito. I campi già scritti a mano non vengono toccati, a meno di
     scegliere "Sovrascrivi anche i campi già compilati". Stesso motore di estrazione usato
     in Possibili clienti (API.post('/prospetti/estrai-immagine')): non è specifico dei
     prospetti, legge qualunque bigliettino/screenshot di contatto. */
  attivaIncollaImmagine(){
    this._imIncolla = e => {
      const files = [...(e.clipboardData ? e.clipboardData.items : [])]
        .filter(x => x.type && x.type.startsWith('image/')).map(x => x.getAsFile()).filter(Boolean);
      if(files.length) this.immagineScelta(files);
    };
    this._imDrop = e => { e.preventDefault(); e.currentTarget.classList.remove('pm-drop-sopra');
      const fs = [...e.dataTransfer.files].filter(f => f.type.startsWith('image/')); if(fs.length) this.immagineScelta(fs); };
    this._imDragOver = e => { e.preventDefault(); e.currentTarget.classList.add('pm-drop-sopra'); };
    this._imDragLeave = e => e.currentTarget.classList.remove('pm-drop-sopra');
    document.addEventListener('paste', this._imIncolla);
    const z = document.getElementById('f-drop');
    if(z){ z.addEventListener('drop', this._imDrop); z.addEventListener('dragover', this._imDragOver); z.addEventListener('dragleave', this._imDragLeave); }
    const chiusuraPrecedente = window._alChiudereModale;
    window._alChiudereModale = () => {
      document.removeEventListener('paste', this._imIncolla);
      if(chiusuraPrecedente) chiusuraPrecedente();
    };
  },

  /* v1.140.0: una o più immagini (array di File); più immagini si leggono insieme in una sola chiamata */
  async immagineScelta(file){
    const files = (Array.isArray(file) ? file : [file]).filter(Boolean).slice(0, 8);
    const testo = ((document.getElementById('f-testo-incolla') || {}).value || '').trim();
    if(!files.length && !testo) return avviso('Incolla del testo o almeno un’immagine', 'err');
    this._ultimaImmagine = files;
    const esito = document.getElementById('f-drop-esito');
    const leggi = f => new Promise((ris, rej) => { const r = new FileReader(); r.onload = () => ris(r.result); r.onerror = rej; r.readAsDataURL(f); });
    const b64s = await Promise.all(files.map(leggi));
    if(esito) esito.innerHTML = `<div class="f-anteprime">${b64s.map(s => `<img src="${s}" alt="">`).join('')}</div>
      <p class="cl-origine">📇 Leggo ${[files.length ? (files.length > 1 ? files.length + ' immagini' : 'l’immagine') : '', testo ? 'il testo incollato' : ''].filter(Boolean).join(' e ')}…</p>`;
    let r;
    try { r = await API.post('/prospetti/estrai-immagine', (files.length > 1 || testo)
            ? {immagini: files.map((f, i) => ({dati:b64s[i], tipo:f.type || 'image/jpeg'})), testo}
            : {dati:b64s[0], tipo:files[0].type || 'image/jpeg'}); }
    catch(e){ if(esito) esito.innerHTML = '<p class="cl-origine">Server non raggiungibile. <button class="b piccolo" onclick="Clienti.immagineScelta(Clienti._ultimaImmagine)">🔁 Riprova</button></p>'; return; }
    if(r.errore){ if(esito) esito.innerHTML = `<div class="box giallo"><p>${U.esc(r.errore)}
        <button class="b piccolo" onclick="Clienti.immagineScelta(Clienti._ultimaImmagine)">🔁 Riprova</button></p></div>`; return; }
    const dt = r.dati, v = k => (document.getElementById('f-' + k) || {}).value || '';
    const mappa = {nome:'nome', studio:'studio', telefono:'telefono', email:'email', citta:'citta', indirizzo:'indirizzo', sito:'sito'};
    const sovrascritti = [], riempiti = [];
    Object.entries(mappa).forEach(([kCampo, kDati]) => {
      const el = document.getElementById('f-' + kCampo);
      if(!el || !dt[kDati]) return;
      if(v(kCampo).trim()) sovrascritti.push(kCampo); else { el.value = dt[kDati]; riempiti.push(kCampo); }
    });
    // in nota resta sempre traccia che il contatto viene da un'immagine incollata (con data e
    // ora), anche quando Gemini non ha trovato altro da aggiungere oltre ai campi già riempiti
    {
      const n = document.getElementById('f-note');
      if(n) n.value = (n.value ? n.value + '\n' : '') + (files.length ? '📇 Da immagine' + (testo ? ' e testo' : '') : '📇 Da testo') + ' incollato il ' + U.adesso() + (dt.note ? ' — ' + dt.note : '');
    }
    this.autosalva(true);   // i campi riempiti da JS non fanno scattare oninput da soli; la nota è comunque sempre cambiata
    if(esito) esito.innerHTML = dt.confidenza < 0.35
      ? `<div class="box giallo"><p>Immagine poco chiara (affidabilità bassa): controlla e completa a mano.
          ${dt.note ? U.esc(dt.note) : ''}</p></div>`
      : `<p class="cl-origine">✓ Letti dall’immagine: ${riempiti.length ? riempiti.join(', ') : 'nessun campo vuoto da riempire'}.
          ${sovrascritti.length ? `<button class="b piccolo" onclick="Clienti.sovrascriviDaImmagine(${JSON.stringify(dt).replace(/"/g, '&quot;')})">Sovrascrivi anche ${sovrascritti.join(', ')}</button>` : ''}</p>`;
  },

  sovrascriviDaImmagine(dt){
    const mappa = {nome:'nome', studio:'studio', telefono:'telefono', email:'email', citta:'citta', indirizzo:'indirizzo', sito:'sito'};
    Object.entries(mappa).forEach(([kCampo, kDati]) => {
      const el = document.getElementById('f-' + kCampo);
      if(el && dt[kDati]) el.value = dt[kDati];
    });
    this.autosalva(true);
    avviso('Campi sovrascritti dall’immagine', 'ok');
  },

  // salvataggio in diretta: nessun tasto Salva. Il testo digitato parte dopo una pausa,
  // le scelte e l'uscita dal campo salvano subito (e localizzano il nuovo indirizzo).
  autosalva(subito){
    clearTimeout(this._tSalva);
    const el = document.getElementById('f-stato');
    if(el) el.textContent = 'salvo…';
    this._tSalva = setTimeout(() => this._salvaLive(subito), subito ? 0 : 700);
  },

  async _salvaLive(conLuogo){
    if(this._inSalvataggio){ this._daRifare = conLuogo || this._daRifare; return; }
    const v = k => (document.getElementById('f-' + k) || {}).value || '';
    if(!document.getElementById('f-nome')) return;
    if(!v('nome').trim()){
      const el = document.getElementById('f-stato'); if(el) el.textContent = 'serve il nome per salvare';
      return;
    }
    this._inSalvataggio = true;
    try {
      let c = this._idModifica ? STATO.clienti.find(x => x.id === this._idModifica) : null;
      if(!c){ c = {id:U.id(), delibere:[], creato:U.oggi()}; STATO.clienti.push(c); this._idModifica = c.id; }
      const indirizzoPrima = c.indirizzo || '';
      ['nome','studio','comeRivolgersi','telefono','email','citta','sito','note','indirizzo','ruolo','amministratoreId','canaleRecap','tono'].forEach(k => c[k] = v(k).trim());
      this.leggiCommDel(c, v);
      if(v('settore') && v('settore') !== c.settore){ c.settore = v('settore'); this.allineaSettore(c); }
      c.cantiereAperto = !!(document.getElementById('f-cantiere') || {}).checked;
      const sel = v('lista'), nuova = v('lista-nuova').trim();
      const lista = sel === '__nuova' ? nuova : sel;
      if(lista && lista !== this.origine(c)){
        const base = lista === 'Da WhatsApp / mail' ? 'comunicazioni' : (STATO.clienti.map(x => x.origine && x.origine.base).find(b => b === lista) || lista);
        c.origine = lista === 'Inserito a mano' ? undefined : Object.assign({}, typeof c.origine === 'object' ? c.origine : {}, {base, manuale:true, inseritoIl:U.adesso()});
        if(!c.origine) delete c.origine;
        if(this.escluse.includes(lista)){ this.escluse = this.escluse.filter(x => x !== lista); this.salvaPreferenze(); }
      }
      await API.post('/clienti', {clienti: STATO.clienti});
      this._sporco = true;
      if(conLuogo && c.indirizzo !== indirizzoPrima){
        const r = await API.post('/anagrafica/luogo-cliente', {id: c.id});
        if(r.avviso) avviso(r.avviso, 'err');
        await this.ricarica();
      }
      const el = document.getElementById('f-stato'); if(el) el.textContent = 'salvato ✓';
    } catch(e){
      const el = document.getElementById('f-stato'); if(el) el.textContent = 'NON salvato: ' + e.message;
    }
    this._inSalvataggio = false;
    if(this._daRifare){ const g = this._daRifare; this._daRifare = false; this._salvaLive(g); }
  },

  async chiudiModifica(giaChiusa){
    window._alChiudereModale = null;
    clearTimeout(this._tSalva);
    if(document.getElementById('f-nome')) await this._salvaLive(true);
    if(!giaChiusa) chiudiModale();
    if(this._sporco){ this._sporco = false; if(vistaCorrente === 'clienti') vaiA('clienti', true); }
  },

  async salva(id){
    const v = k => (document.getElementById('f-' + k) || {}).value || '';
    if(!v('nome').trim()) return avviso('Il nome è obbligatorio', 'err');
    let c = id ? STATO.clienti.find(x => x.id === id) : null;
    if(!c){ c = {id:U.id(), delibere:[], creato:U.oggi()}; STATO.clienti.push(c); }
    const indirizzoPrima = c.indirizzo || '';
    ['nome','studio','comeRivolgersi','telefono','email','citta','sito','note','indirizzo','ruolo','amministratoreId','canaleRecap'].forEach(k => c[k] = v(k).trim());
    this.leggiCommDel(c, v);
    c.cantiereAperto = !!(document.getElementById('f-cantiere') || {}).checked;
    await API.post('/clienti', {clienti: STATO.clienti});
    if(c.indirizzo !== indirizzoPrima){
      const r = await API.post('/anagrafica/luogo-cliente', {id: c.id});
      if(r.avviso) avviso(r.avviso, 'err');
      await this.ricarica();
    }
    chiudiModale(); avviso('Cliente salvato', 'ok'); vaiA('clienti', true);
  },

  relazioni(c){
    // i condomini dell'amministratore sono nel blocco «Fabbricati amministrati» (scheda-fabbricato.js)
    if(c.ruolo === 'condominio'){
      const a = STATO.clienti.find(x => x.id === c.amministratoreId);
      return `<div class="scheda"><strong>Amministratore</strong><p>${a ?
        `<a href="#" onclick="Clienti.apri('${a.id}');return false">${U.esc(a.nome)}</a> <small>${U.esc(a.indirizzo || '')}</small> ${this.azioniLuogo(this.luogo(a))}` :
        '<span style="color:var(--tenue)">Non ancora collegato: scegli l’amministratore in «Modifica».</span>'}</p></div>`;
    }
    return '';
  },

  cambiaVista(v){ this.vista = v; vaiA('clienti'); },

  /* dal modulo del cliente: salva, localizza subito l'indirizzo e porta la mappa sul palazzo,
     togliendo i filtri che lo nasconderebbero */
  async salvaEMostra(){
    if(!(document.getElementById('f-indirizzo') || {}).value) return avviso('Scrivi prima l’indirizzo', 'err');
    const st = document.getElementById('f-stato'); if(st) st.textContent = 'localizzo…';
    clearTimeout(this._tSalva);
    await this._salvaLive(true);
    const id = this._idModifica; await this.ricarica();
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    let l = this.luogo(c);
    if(!l || !l.lat){ await API.post('/anagrafica/luogo-cliente', {id}); await this.ricarica(); l = this.luogo(STATO.clienti.find(x => x.id === id)); }
    if(!l || !l.lat) return avviso('Google Maps non ha trovato l’indirizzo: controlla via, civico e comune', 'err');
    this.escluse = this.escluse.filter(x => x !== this.origine(c));
    this.tipiEsclusi = this.tipiEsclusi.filter(x => x !== this.categoria(c));
    this.soloContattati = false; this.soloOttimi = false; this.soloTelefonare = false; if(c.fuoriTarget) this.mostraFuori = true;
    if(l.tipo === 'condominio') this.filtriMappa.condomini = true; else this.filtriMappa.amministratori = true;
    if(c.cantiereAperto) this.filtriMappa.cantieri = true;
    this.salvaPreferenze();
    this._vaiA = l.id; this.vista = 'mappa';
    window._alChiudereModale = null; chiudiModale(); this._sporco = false;
    vaiA('clienti', true);
    avviso('📍 ' + c.nome + (l.stato === 'da_verificare' ? ' · posizione approssimata (manca il civico)' : ''), l.stato === 'da_verificare' ? 'err' : 'ok');
  },

  /* mail e WhatsApp del cliente, archiviati nella sua cartella */
  async caricaComunicazioni(id){
    const el = document.getElementById('cl-com');
    if(!el) return;
    let r;
    try { r = await API.get('/conversazioni/cliente?id=' + encodeURIComponent(id)); } catch(e){ el.remove(); return; }
    el.innerHTML = `<strong>Comunicazioni (${r.totale})</strong>
      ${r.totale ? `<ul class="cl-com-lista">${r.messaggi.slice(0, 6).map(m => `<li><small>${m.canale === 'email' ? '✉️' : '📱'}
          ${U.data(m.quando)} · ${m.da === 'io' ? 'tu' : 'cliente'}</small> ${m.oggetto ? '<b>' + U.esc(m.oggetto) + '</b> — ' : ''}${U.esc(m.testo.slice(0, 140))}</li>`).join('')}</ul>`
        : '<p class="cl-origine">Nessuna mail o messaggio WhatsApp ancora.</p>'}
      ${r.cartella ? `<p class="cl-origine">Cartella: <code>${U.esc(r.cartella)}</code>${r.archivioPronto ? '' : ' (in locale finché non crei l’Archivio su Drive)'}</p>` : ''}`;
  },

  /* v1.193.0 — posizione del cliente in scheda: mappa piccola col segnalino colorato dal semaforo */
  boxMiniMappa(c){
    const l = this.luogo(c);
    if(!l || l.lat == null) return `<div class="box giallo"><div class="tit">📍 Posizione sulla mappa</div>
      <p>${c.indirizzo ? 'Indirizzo non ancora localizzato: usa «📍 Localizza indirizzi» in Clienti, oppure «Modifica» e salva l’indirizzo.' : 'Manca l’indirizzo.'}</p></div>`;
    return `<div class="scheda cl-minimappa-box"><strong>📍 Posizione</strong> ${this.pin(l)}
      <small class="cl-origine">${U.esc(l.indirizzoGoogle || l.indirizzo || c.indirizzo || '')}${l.zona ? ' · ' + U.esc(l.zona) : ''}${l.stato === 'da_verificare' ? ' · ⚠️ posizione approssimata (' + U.esc(l.precisione || '') + ')' : ''}</small>
      <div id="cl-minimappa" style="height:220px;border-radius:9px;margin:6px 0"></div>
      ${l.maps ? `<a class="b piccolo" href="${U.esc(l.maps)}" target="_blank" rel="noopener">Apri in Google Maps</a> ` : ''}${this.azioniLuogo(l)}</div>`;
  },
  async miniMappa(c){
    const el = document.getElementById('cl-minimappa'), l = this.luogo(c);
    if(!el || !l || l.lat == null) return;
    try { await this.caricaLeaflet(); } catch(e){ el.innerHTML = '<p class="vuoto-msg">Mappa non disponibile: serve la connessione a internet.</p>'; return; }
    if(!document.body.contains(el)) return;
    const m = L.map(el, {scrollWheelZoom:false}).setView([l.lat, l.lng], 16);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {maxZoom:19, attribution:'© OpenStreetMap'}).addTo(m);
    const col = {rosso:'#dc2626', giallo:'#facc15', verde:'#16a34a', bianco:'#9aa3b5'}[this.semaforo(c).col];
    L.circleMarker([l.lat, l.lng], {radius:10, color:'#0A2A66', weight:2, fillColor:col, fillOpacity:.9}).addTo(m)
      .bindTooltip(U.esc(c.nome), {permanent:false});
    setTimeout(() => m.invalidateSize(), 150);
  },

  async caricaLeaflet(){
    if(window.L) return;
    const css = document.createElement('link');
    css.rel = 'stylesheet'; css.href = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';
    document.head.appendChild(css);
    await new Promise((ok, ko) => { const js = document.createElement('script');
      js.src = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js'; js.onload = ok; js.onerror = ko;
      document.head.appendChild(js); });
  },

  async disegnaMappa(){
    const el = document.getElementById('cl-mappa');
    if(!el) return;
    try { await this.caricaLeaflet(); } catch(e){ el.innerHTML = '<p class="vuoto-msg">Mappa non disponibile: serve la connessione a internet.</p>'; return; }
    // v1.119.5: dopo un'operazione (togli, stella, contattato…) la mappa si ridisegna ma resta dove eri
    let vistaPrima = null;
    if(this.mappa){ try { vistaPrima = {c:this.mappa.getCenter(), z:this.mappa.getZoom()}; this.mappa.remove(); } catch(e){} }
    if(!this._tieniVista) vistaPrima = null;
    this._tieniVista = false;
    const m = L.map(el).setView([40.85, 14.25], 11);
    if(typeof mappaDueDita === 'function') mappaDueDita(m);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
      {maxZoom:19, attribution:'© OpenStreetMap'}).addTo(m);
    const perId = Object.fromEntries(this.luoghi.map(l => [l.id, l]));
    const punti = [];
    const nCerca = document.getElementById('cl-cerca-mappa-n');
    if(nCerca) nCerca.textContent = this.cerca ? this.visibili().filter(c => this.passaCerca(c)).length + ' clienti trovati (sulla mappa solo quelli localizzati)' : '';
    // prima le linee, sotto ai punti: dallo studio dell'amministratore ai suoi condomini
    const vis = this.visibili().filter(c => this.passaCerca(c) && (!c.daGirare || this.listaLavoro === this.LISTA_GIRARE)), filtrati = vis.length < STATO.clienti.length;
    if(this.filtriMappa.amministratori && this.filtriMappa.condomini) vis.filter(c => c.ruolo === 'condominio' && c.amministratoreId).forEach(c => {
      const a = vis.find(x => x.id === c.amministratoreId);
      const lc = perId[c.luogoId], la = a && perId[a.luogoId];
      if(lc && la && lc.lat && la.lat)
        L.polyline([[la.lat, la.lng], [lc.lat, lc.lng]], {color:'#0A2A66', weight:2, dashArray:'4 6', opacity:.6}).addTo(m);
    });
    const icona = (classe, testo) => L.divIcon({className:'cl-icona ' + classe, html:testo || '',
      iconSize:[18, 18], iconAnchor:[9, 9], popupAnchor:[0, -10]});
    this.luoghi.filter(l => l.lat).forEach(l => {
      const cl = vis.filter(c => c.luogoId === l.id || (l.collegati || []).includes(c.id));
      if(filtrati && !cl.length) return;          // luogo che appartiene solo a file esclusi
      const cantiere = cl.some(c => c.cantiereAperto);
      const cond = l.tipo === 'condominio';
      // il cantiere aperto vince sul tipo: X rossa sopra agli altri simboli
      const tipo = cantiere ? 'cantieri' : cond ? 'condomini' : 'amministratori';
      if(!this.filtriMappa[tipo]) return;
      const icOrig = cl.map(c => this.iconaMappa(c)).find(Boolean);
      const contc = cl.filter(c => this.contattato(c));
      const fuori = cl.length && cl.every(c => c.fuoriTarget) ? ' cl-fuori-ic' : '';
      const ottimo = cl.some(c => c.ottimoPotenziale && !c.fuoriTarget);   // la stella prende il posto dell'icona
      const cont = (fuori ? fuori : !contc.length ? '' : contc.some(c => this.daRicontattare(c)) ? ' cl-contattato' : ' cl-contattato cl-non-ric')
        + (cl.some(c => Urgenti.ha('cliente', c.id)) ? ' cl-tel' : '')   // v1.118.2: aura verde per i «Da telefonare»
        + ' liv-anello-' + Math.max(0, ...cl.map(c => (c.livelloEA || {}).n || 0))   // v1.181.0: anello col colore del livello
        + ' sem-anello-' + (['rosso', 'giallo', 'verde', 'bianco'].find(k => cl.some(c => this.semaforo(c).col === k)) || 'bianco');   // v1.191.0: semaforo
      (this._clientiLuogo = this._clientiLuogo || {})[l.id] = cl.map(c => c.id);
      (this._marker = this._marker || {})[l.id] = L.marker([l.lat, l.lng], {icon: cantiere ? icona('sim-cant' + cont, '✕') : ottimo ? L.divIcon({className:'cl-stella' + cont, html:'★',
          iconSize:[26, 26], iconAnchor:[13, 13], popupAnchor:[0, -12]}) : icOrig ? L.divIcon({className:'cl-icona-orig' + cont, html:this.svgIcona(icOrig, cond ? 22 : 18),
          iconSize:[22, 22], iconAnchor:[11, 11], popupAnchor:[0, -10]}) : icona((cond ? 'sim-cond' : 'sim-amm') + cont),
          zIndexOffset: cantiere ? 1000 : ottimo ? 800 : cond ? 500 : 0}).addTo(m)
        .bindPopup((cantiere ? '<b style="color:#c0392b">Cantiere aperto</b><br>' : '') + `<b>${U.esc(l.nome)}</b><br><small>${U.esc(l.indirizzoGoogle || l.indirizzo)}${l.zona ? ' · ' + U.esc(l.zona) : ''}</small><br>
          ${cl.map(c => `<div class="cl-pop-tab"><button class="b piccolo primario" onclick="Clienti.tabPop(this,0)">👤 Scheda</button> <button class="b piccolo" onclick="Clienti.tabPop(this,1)">📊 Delibere e dati</button></div>
            <div class="cl-pop-dati" style="display:none">${this.datiPop(c)}</div><div class="cl-pop-scheda">${c.fuoriTarget ? `<div class="cl-fuori-pop">⚠ Non pertinente: ${U.esc(c.fuoriTarget.motivo)}</div>` : ''}${this.livello(c)} <a href="#" onclick="Clienti.apri('${c.id}');return false">${U.esc(c.nome)}</a>${c.telefono ? ' · ' + Urgenti.telefono('cliente', c.id, c.telefono) : ''}
            <br>${this.ultimaCom(c)}
            <br><small class="cl-lista-pop" title="Lista d’origine">📂 ${U.esc(this.origine(c).replace(/\.(xlsx|xlsm|csv)$/i, '').trim())}</small>
            ${Urgenti.htmlNote(c.note, (c.seguiti || []).slice().sort((a, b) => ((b.data || '') + (b.ora || '')).localeCompare((a.data || '') + (a.ora || ''))).slice(0, 3)
              .map(n => ({data:n.data, tipo:n.tipo, testo:(n.testo || '').trim(), azioni:(n.azioni || []).filter(a => !a.fatto).map(a => a.testo)})))}
            ${(Urgenti.voci.find(v => v.tipo === 'cliente' && v.id === c.id) || {}).nota ? `<div class="cl-note-pop tel">📞 ${U.esc(Urgenti.voci.find(v => v.tipo === 'cliente' && v.id === c.id).nota)}</div>` : ''}
            ${this.contattato(c) ? `<br><small class="cl-cont-si">✓ contattato${c.contattati[this.annoContatti].data ? ' il ' + U.data(c.contattati[this.annoContatti].data) : ' ' + this.annoContatti}</small> <small>${this.etichettaContatto(c)}${c.contattati[this.annoContatti].nota ? ' — ' + U.esc(c.contattati[this.annoContatti].nota) : ''}</small>`
              : `<br><button class="b piccolo" onclick="Clienti.segnaContattato('${c.id}', true)">✓ Segna contattato ${this.annoContatti}</button> <small class="cl-origine">${this.TIPI_SOGGETTO[this.tipoSoggetto(c)][0]}</small>`}
            <br><button class="b piccolo" onclick="Clienti.percorsoWa('${c.id}')">📲 Percorso sul mio WhatsApp</button>
            <br>${Urgenti.bottone('cliente', c.id, true)}
            <br>${c.ottimoPotenziale ? `<button class="cl-ottimo-pop" title="Clicca per togliere la stella" onclick="Clienti.segnaOttimo('${c.id}', false)">⭐ Ottimo potenziale · da ricontattare${c.ottimoPotenziale.nota ? ' — ' + U.esc(c.ottimoPotenziale.nota) : ''} ✕</button>`
              : `<button class="b piccolo" onclick="Clienti.segnaOttimo('${c.id}', true)">⭐ Ottimo potenziale</button>`}
            ${c.fuoriTarget ? `<button class="b piccolo fantasma" onclick="Clienti.segnaFuori('${c.id}', false)">↺ È pertinente</button>`
              : `<button class="b piccolo fantasma" onclick="Clienti.segnaFuori('${c.id}', true)">⚠ Non pertinente</button>`} ${this.bottoneGirare(c)}</div>`).join('<hr style="margin:6px 0">')}
          <br>${l.stato === 'da_verificare' ? '⚠️ posizione approssimata<br>' : ''}<a href="${U.esc(l.maps)}" target="_blank" rel="noopener">Apri in Google Maps</a>
          <br>${this.azioniLuogo(l)}
          <br><button class="b piccolo" style="margin-top:6px" onclick="Clienti.aggiungiGiro('${l.id}')">${this.giro.includes(l.id) ? '✓ nel giro' : '+ Aggiungi al giro'}</button>`);
      punti.push([l.lat, l.lng]);
    });
    if(vistaPrima) m.setView(vistaPrima.c, vistaPrima.z, {animate:false});
    else if(punti.length) m.fitBounds(punti, {padding:[30, 30], maxZoom:15});
    this.mappa = m;
    if(this._vaiA){ const k = this._marker && this._marker[this._vaiA]; this._vaiA = null;
      if(k){ m.setView(k.getLatLng(), 17); setTimeout(() => k.openPopup(), 300); } }
    this.disegnaPosizione();
    this.disegnaGiro();
  },

  contaMappa(){
    const n = {amministratori:0, condomini:0, cantieri:0};
    const vis = this.visibili().filter(c => this.passaCerca(c) && (!c.daGirare || this.listaLavoro === this.LISTA_GIRARE)), filtrati = vis.length < STATO.clienti.length;
    this.luoghi.filter(l => l.lat).forEach(l => {
      const cl = vis.filter(c => c.luogoId === l.id || (l.collegati || []).includes(c.id));
      if(filtrati && !cl.length) return;
      n[cl.some(c => c.cantiereAperto) ? 'cantieri' : l.tipo === 'condominio' ? 'condomini' : 'amministratori']++;
    });
    return n;
  },

  /* v1.118.2: accende o spegne l'aura verde «Da telefonare» senza ridisegnare la mappa */
  ridisegnaMarker(){
    Object.entries(this._clientiLuogo || {}).forEach(([lid, ids]) => {
      const k = (this._marker || {})[lid], el = k && k.getElement && k.getElement();
      if(el) el.classList.toggle('cl-tel', ids.some(id => Urgenti.ha('cliente', id)));
    });
  },
  filtraMappa(k, v){ this.filtriMappa[k] = v; this.disegnaMappa(); },

  /* ---------------- la mia posizione ---------------- */
  miaPosizione(bt){
    if(!navigator.geolocation) return avviso('Questo browser non può rilevare la posizione', 'err');
    if(bt) bt.disabled = true;
    navigator.geolocation.getCurrentPosition(p => {
      if(bt) bt.disabled = false;
      this.posizione = {lat:p.coords.latitude, lng:p.coords.longitude, precisione:Math.round(p.coords.accuracy)};
      const info = document.getElementById('cl-pos-info');
      if(info) info.textContent = 'Posizione rilevata (±' + this.posizione.precisione + ' m) · la usa il giro come partenza';
      this.disegnaPosizione(true);
      this.aggiornaPannelloGiro();
    }, e => {
      if(bt) bt.disabled = false;
      avviso(e.code === 1 ? 'Permesso di posizione negato: abilitalo per questa pagina nel browser' :
             'Posizione non disponibile: ' + e.message, 'err');
    }, {enableHighAccuracy:true, timeout:15000, maximumAge:60000});
  },

  disegnaPosizione(centra){
    if(!this.mappa || !this.posizione || !window.L) return;
    if(this._livPos) try { this._livPos.remove(); } catch(e){}
    const p = [this.posizione.lat, this.posizione.lng];
    this._livPos = L.layerGroup([
      L.circle(p, {radius:this.posizione.precisione, color:'#1c4a9e', weight:1, fillOpacity:.08}),
      L.marker(p, {icon:L.divIcon({className:'cl-io', iconSize:[16,16], iconAnchor:[8,8]}), zIndexOffset:2000})
        .bindPopup('<b>Sei qui</b>')]).addTo(this.mappa);
    if(centra) this.mappa.setView(p, Math.max(this.mappa.getZoom(), 14));
  },

  /* ---------------- giro ottimizzato ---------------- */
  aggiungiGiro(lid){
    if(this.giro.includes(lid)) return avviso('Già nel giro');
    if(this.giro.length >= 9) return avviso('Al massimo 9 tappe per giro', 'err');
    this.giro.push(lid); this.itin = null;
    if(this.mappa) this.mappa.closePopup();
    this.aggiornaPannelloGiro(); this.disegnaGiro();
    avviso('Aggiunto al giro (' + this.giro.length + ' tappe)', 'ok');
  },
  togliGiro(lid){ this.giro = this.giro.filter(x => x !== lid); this.itin = null; this.aggiornaPannelloGiro(); this.disegnaGiro(); },
  svuotaGiro(){ this.giro = []; this.itin = null; this.aggiornaPannelloGiro(); this.disegnaGiro(); },
  aggiornaPannelloGiro(){ const el = document.getElementById('cl-giro'); if(el) el.innerHTML = this.pannelloGiro(); },

  nomeTappa(lid){
    const l = this.luoghi.find(x => x.id === lid);
    const c = STATO.clienti.find(x => x.luogoId === lid);
    return {nome: c ? c.nome : (l ? l.nome : lid), indirizzo: l ? l.indirizzo : ''};
  },

  pannelloGiro(){
    const it = this.itin;
    const modi = [['DRIVE','🚗 Auto'], ['TWO_WHEELER','🛵 Scooter'], ['WALK','🚶 A piedi'], ['TRANSIT','🚇 Mezzi']];
    let h = `<h3>🧭 Giro (${this.giro.length} tappe)</h3>`;
    if(!this.giro.length) return h + `<p class="cl-origine">Clicca un punto sulla mappa → «+ Aggiungi al giro».
      Oppure dalla scheda del cliente. Poi calcola l’ordine migliore.</p>`;
    if(it) h += `<div class="box verde cl-itin"><div class="tit">Ordine migliore · ${it.minutiTotali}′ · ${it.kmTotali} km</div>
        <ol>${it.tappe.map((t, i) => `<li>${i === 0 && t.id === 'partenza' ? '🎯 ' : ''}<b>${U.esc(this.nomeTappa(t.id).nome !== t.id ? this.nomeTappa(t.id).nome : t.nome)}</b>
          ${it.tratti[i] ? `<br><small>↓ ${it.tratti[i].minuti}′ · ${it.tratti[i].km} km</small>` : ''}</li>`).join('')}
          ${it.ritorno ? '<li>↩ ritorno alla partenza</li>' : ''}</ol>
        ${it.minutiOrdineInserito > it.minutiTotali ? `<p>Risparmi <b>${it.minutiOrdineInserito - it.minutiTotali}′</b> rispetto all’ordine in cui hai aggiunto le tappe.</p>` : ''}
        <p class="cl-origine">Tempi: ${U.esc(it.fonte)}.</p>
        <a class="b primario" href="${U.esc(it.link)}" target="_blank" rel="noopener">Apri il giro in Google Maps</a></div>`;
    else h += `<ol class="cl-tappe">${this.giro.map(lid => `<li><b>${U.esc(this.nomeTappa(lid).nome)}</b>
        <small>${U.esc(this.nomeTappa(lid).indirizzo)}</small>
        <button class="b piccolo" title="Togli" onclick="Clienti.togliGiro('${lid}')">✕</button></li>`).join('')}</ol>`;
    h += `<div class="campo"><label>Partenza</label><p class="cl-origine" style="margin:0">${this.posizione ?
          '🎯 dalla tua posizione' : 'dalla prima tappa (rileva la posizione per partire da dove sei)'}</p></div>
      <div class="campo"><label>Come ti muovi</label><select onchange="Clienti.giroModo=this.value; Clienti.itin=null; Clienti.aggiornaPannelloGiro()">
        ${modi.map(([k, e]) => `<option value="${k}" ${this.giroModo === k ? 'selected' : ''}>${e}</option>`).join('')}</select></div>
      <label class="interruttore"><input type="checkbox" ${this.giroRitorno ? 'checked' : ''}
        onchange="Clienti.giroRitorno=this.checked; Clienti.itin=null; Clienti.aggiornaPannelloGiro()"> Ritorno alla partenza</label>
      <div class="azioni">
        <button class="b giallo" onclick="Clienti.calcolaGiro(this)">Calcola il giro migliore</button>
        ${it ? '<button class="b" onclick="Clienti.itin=null;Clienti.aggiornaPannelloGiro();Clienti.disegnaGiro()">Modifica tappe</button>' : ''}
        <button class="b fantasma" onclick="Clienti.svuotaGiro()">Svuota</button></div>`;
    return h;
  },

  async calcolaGiro(bt){
    if(bt){ bt.disabled = true; bt.textContent = 'Calcolo…'; }
    const r = await API.post('/itinerario', {tappe:this.giro, modo:this.giroModo, ritorno:this.giroRitorno,
      partenza: this.posizione ? {lat:this.posizione.lat, lng:this.posizione.lng, nome:'La tua posizione'} : null});
    if(r.errore){ if(bt){ bt.disabled = false; bt.textContent = 'Calcola il giro migliore'; } return avviso(r.errore, 'err'); }
    this.itin = r;
    this.aggiornaPannelloGiro(); this.disegnaGiro(true);
  },

  disegnaGiro(adatta){
    if(!this.mappa || !window.L) return;
    if(this._livGiro) try { this._livGiro.remove(); } catch(e){}
    const liv = L.layerGroup();
    const tappe = this.itin ? this.itin.tappe : this.giro.map(lid => this.luoghi.find(l => l.id === lid)).filter(Boolean);
    let n = 0;
    tappe.forEach(t => {
      if(t.id === 'partenza') return;
      n++;
      L.marker([t.lat, t.lng], {icon:L.divIcon({className:'cl-num', html:String(n), iconSize:[22,22], iconAnchor:[11,28]}),
        zIndexOffset:1500}).addTo(liv);
    });
    if(this.itin){
      const linea = this.itin.tappe.map(t => [t.lat, t.lng]);
      if(this.itin.ritorno) linea.push(linea[0]);
      L.polyline(linea, {color:'#c0392b', weight:3, opacity:.8}).addTo(liv);
      if(adatta) this.mappa.fitBounds(linea, {padding:[40, 40], maxZoom:15});
    }
    this._livGiro = liv.addTo(this.mappa);
  },

  /* ------------------------ la rubrica sul telefono ------------------------
     Il telefono non si popola contatto per contatto: si importa un file. Il
     .vcf lo legge tutto (iPhone, Android, Google Contacts, Outlook desktop);
     il .csv serve a Outlook sul web e porta con se' l'etichetta EA. In rubrica
     ogni nome comincia per «EA», cosi' cercando «EA» vengono fuori tutti e
     solo questi, e se qualcosa va storto si cancellano tutti insieme. */
  async rubricaTelefono(){
    const nEl = this.elenco().length, nSel = SelezioneEA.set.size;
    const filtrato = !!(this.cerca || this.filtroStato);
    modale(`<h3>📱 Porta la rubrica sul telefono</h3>
      <p>Scarica il file dei contatti e importalo nell’account che il telefono già sincronizza.
        In rubrica i nomi cominciano tutti per <b>EA</b>: cercando «EA» trovi solo questi.</p>
      <div class="campo"><label>Chi esportare</label>
        <select id="rb-quali" onchange="Clienti.rubricaConta()">
          <option value="elenco">L’elenco che vedo adesso (${nEl})${filtrato ? ' — con i filtri attivi' : ''}</option>
          ${nSel ? `<option value="selezionati">Solo i ${nSel} spuntati nella tabella</option>` : ''}
          <option value="clienti" ${nEl === STATO.clienti.length && !nSel ? 'selected' : ''}>Tutti i clienti (${STATO.clienti.length})</option>
          <option value="prospetti">Solo i possibili clienti (esclusi gli scartati)</option>
          <option value="tutti">Tutti</option>
        </select></div>
      <p id="rb-conta" class="cl-origine">Conto i contatti…</p>
      <div class="azioni">
        <button class="b primario" onclick="Clienti.rubricaScarica('vcf')">⬇︎ Scarica .vcf (iPhone, Android, Google)</button>
        <button class="b" onclick="Clienti.rubricaScarica('csv')">⬇︎ Scarica .csv (Google Contatti, Outlook)</button>
      </div>
      <div class="box">
        <div class="tit">Come importarli</div>
        <p><b>Account Google</b> (la strada più semplice): apri <code>contacts.google.com</code> dal computer →
          <i>Importa</i> → scegli il file → i contatti compaiono sul telefono da soli, perché l’account è già sincronizzato.
          Col .csv arrivano già nell’etichetta <b>EA</b>.</p>
        <p><b>Account Outlook</b>: <code>outlook.com/people</code> → <i>Gestisci</i> → <i>Importa contatti</i>: qui serve il <b>.csv</b>.</p>
        <p><b>Direttamente sul telefono</b>: mandati il .vcf via mail o WhatsApp e aprilo — la rubrica chiede di
          importare tutti i contatti in una volta.</p>
        <p class="cl-origine">Prima di importare scegli l’account giusto: se importi sull’account sbagliato i contatti
          restano solo su quel telefono. E fai l’importazione una volta sola per non creare doppioni —
          se succede, Google Contacts ha <i>Unisci e correggi</i>.</p>
      </div>`);
    this.rubricaConta();
  },

  /* ---------------- doppioni dentro l'anagrafica ----------------
     Due schede per la stessa persona nascono da import ripetuti, da un bigliettino
     letto due volte o da una scheda creata a mano quando ce n'era gia' una. Unire
     non perde niente: i campi vuoti si riempiono con l'altra scheda, telefoni,
     delibere e diario si sommano, le note si accodano; una copia di clienti.json
     viene archiviata prima di ogni unione. Nomi diversi non si uniscono mai da
     soli: un fisso di studio e' spesso condiviso fra amministratori diversi. */
  LIV_DOPPIONE:{certo:['Doppione certo', 'ok'], probabile:['Probabile doppione', 'giallo'],
                da_controllare:['Da controllare', 'giallo']},

  /* prima si sceglie la lista da cui eliminare: il doppione di quella lista si fonde
     nella scheda dell'altra lista (niente si perde) e sparisce */
  async pulisciDoppioni(lista){
    if(lista === undefined && this._dopLista === undefined){
      const conti = {};
      STATO.clienti.forEach(c => { const o = this.origine(c); conti[o] = (conti[o] || 0) + 1; });
      return modale(`<h3>🧹 Pulisci doppioni</h3>
        <p>Da <b>quale lista</b> vuoi eliminare i contatti doppi? Il doppione di quella lista viene fuso nella scheda dell’altra lista
          (telefoni, note e diario si sommano) e poi eliminato. Le altre liste non si toccano.</p>
        <div class="cl-tipi">${Object.keys(conti).sort().map(o => `<label class="interruttore"><input type="radio" name="dop-lista" value="${U.esc(o)}"> ${U.esc(o)} <b>${conti[o]}</b></label>`).join('')}</div>
        <div class="azioni"><button class="b primario" onclick="const x=document.querySelector('input[name=dop-lista]:checked');if(!x)return avviso('Scegli la lista','err');Clienti.pulisciDoppioni(x.value)">Cerca i doppioni in questa lista</button>
          <button class="b" onclick="Clienti.pulisciDoppioni('')">Tutte le liste (scelgo coppia per coppia)</button>
          <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
    }
    if(lista !== undefined) this._dopLista = lista;
    modale('<h3>🧹 Pulisci doppioni</h3><p class="cl-origine">Confronto le schede…</p>');
    let r;
    try { r = await API.get('/clienti/doppioni'); } catch(e){ return avviso('Server non raggiungibile', 'err'); }
    if(r.errore) return modale('<h3>🧹 Pulisci doppioni</h3><div class="vuoto-msg">' + U.esc(r.errore) + '</div>');
    const L = this._dopLista, orig = id => this.origine(STATO.clienti.find(c => c.id === id) || {});
    if(L){
      // solo le coppie con una scheda nella lista scelta; quella da eliminare è sempre la sua
      r.coppie = r.coppie.filter(c => (orig(c.a.id) === L) !== (orig(c.b.id) === L) || (orig(c.a.id) === L && orig(c.b.id) === L));
      r.coppie.forEach(c => { const aIn = orig(c.a.id) === L, bIn = orig(c.b.id) === L;
        if(aIn !== bIn) c.consigliaTenere = aIn ? c.b.id : c.a.id; c.eliminaDaLista = aIn !== bIn; });
    }
    r.coppie.forEach(c => { c.a.lista = orig(c.a.id); c.b.lista = orig(c.b.id); });
    this._dop = r; this.disegnaDoppioni();
  },

  disegnaDoppioni(){
    const r = this._dop, certi = r.coppie.filter(c => c.livello === 'certo');
    if(!r.coppie.length) return modale(`<h3>🧹 Pulisci doppioni${this._dopLista ? ' · «' + U.esc(this._dopLista) + '»' : ''}</h3>
      <div class="vuoto-msg">Nessun doppione fra i ${r.totaleClienti} clienti.
        ${r.ignorate ? `<br><small>${r.ignorate} coppia/e segnate da te come persone diverse.</small>` : ''}</div>
      <div class="azioni"><button class="b fantasma" onclick="chiudiModale()">Chiudi</button></div>`);
    modale(`<h3>🧹 Pulisci doppioni${this._dopLista ? ' · elimino da «' + U.esc(this._dopLista) + '»' : ''}</h3>
      <p><a href="#" onclick="Clienti._dopLista=undefined;Clienti.pulisciDoppioni();return false">↺ Cambia lista</a></p>
      <p class="cl-origine">${r.coppie.length} coppia/e su ${r.totaleClienti} clienti.
        <b>Unire non perde niente</b>: i campi vuoti si riempiono con l’altra scheda, telefoni, delibere e
        diario si sommano, le note si accodano. Prima di ogni unione viene archiviata una copia di
        <code>clienti.json</code>.</p>
      ${certi.length > 1 ? `<div class="box"><p><b>${certi.length} doppioni certi</b> (stesso nome e stesso recapito):
        <button class="b piccolo primario" onclick="Clienti.unisciTuttiCerti(this)">Unisci tutti i certi</button>
        <small class="cl-origine">${this._dopLista ? 'elimina ogni volta il doppione della lista «' + U.esc(this._dopLista) + '»' : 'tiene ogni volta la scheda più completa'}</small></p></div>` : ''}
      ${r.coppie.map(c => this.coppiaDoppione(c)).join('')}
      <div class="azioni"><button class="b fantasma" onclick="chiudiModale()">Chiudi</button></div>`);
  },

  schedaDoppione(s, altro, chiave, consigliata){
    return `<div class="dop-scheda ${consigliata ? 'dop-consigliata' : ''}">
      <b>${U.esc(s.nome || '—')}</b>${consigliata ? ' <span class="tag attivo">' + (this._dopLista ? 'resta' : 'più completa') + '</span>' : ''}
      <small>📋 lista: <b>${U.esc(s.lista || '')}</b></small>
      <small>${U.esc(s.studio || '')}${s.codiceCliente ? ' · CRM ' + U.esc(s.codiceCliente) : ''}</small>
      <small>${U.esc(s.telefono || '—')} · ${U.esc(s.email || '—')}</small>
      <small>${U.esc(s.indirizzo || s.citta || '—')}</small>
      <small>${s.delibere} delibere · ${s.note} note nel diario · creata ${U.data(s.creato)}</small>
      <button class="b piccolo primario" onclick="Clienti.unisciDoppione('${chiave}','${s.id}','${altro.id}')"
        title="Tiene questa scheda e vi fonde dentro l’altra">${this._dopLista && altro.lista === this._dopLista && s.lista !== this._dopLista ? 'Elimina il doppione di «' + U.esc(altro.lista) + '»' : 'Tieni questa'}</button></div>`;
  },

  coppiaDoppione(c){
    const [nome, colore] = this.LIV_DOPPIONE[c.livello] || ['?', ''];
    return `<section class="scheda dop-coppia" id="dop-${c.chiave.replace('|','_')}">
      <div class="nt-testa"><span class="tag ${colore === 'ok' ? 'attivo' : 'inattivo'}">${nome}</span>
        <span class="cl-origine">${U.esc(c.motivi.join(' · '))}</span>
        <span class="rc-spazio"></span>
        <button class="b piccolo fantasma" onclick="Clienti.ignoraDoppione('${c.chiave}')"
          title="Non proporre più questa coppia">Sono persone diverse</button></div>
      ${c.livello === 'da_controllare' ? `<p class="cl-origine">⚠ Nomi diversi con lo stesso numero fisso:
        spesso è il centralino di uno studio condiviso, non la stessa persona. Controlla prima di unire.</p>` : ''}
      <div class="dop-coppia-griglia">
        ${this.schedaDoppione(c.a, c.b, c.chiave, c.consigliaTenere === c.a.id)}
        ${this.schedaDoppione(c.b, c.a, c.chiave, c.consigliaTenere === c.b.id)}
      </div></section>`;
  },

  async unisciDoppione(chiave, tenere, assorbire, silenzioso){
    if(!silenzioso && !confirm('Unire le due schede in una sola?\n\nLa scheda scelta assorbe l’altra '
        + '(telefoni, delibere, diario e note). L’altra sparisce. Una copia di clienti.json viene archiviata prima.')) return;
    let r;
    try { r = await API.post('/clienti/unisci', {tenere, assorbire}); }
    catch(e){ return avviso('Server non raggiungibile', 'err'); }
    if(r.errore){ avviso(r.errore, 'err'); return r; }
    await this.ricarica();
    if(!silenzioso){
      avviso('Schede unite · copia di sicurezza: ' + r.copia, 'ok');
      await this.pulisciDoppioni();
    }
    return r;
  },

  /* le unioni si fanno una alla volta: dopo ognuna la lista cambia (tre schede uguali
     diventano prima due, poi una) e le coppie vecchie non esistono piu' */
  async unisciTuttiCerti(bt){
    if(!confirm('Unire tutti i doppioni certi?\n\nOgni volta viene tenuta la scheda più completa. '
        + 'Una copia di clienti.json viene archiviata prima di ogni unione.')) return;
    bt.disabled = true;
    let fatte = 0;
    for(let giro = 0; giro < 20; giro++){
      let r;
      try { r = await API.get('/clienti/doppioni'); } catch(e){ break; }
      const L = this._dopLista, orig = id => this.origine(STATO.clienti.find(x => x.id === id) || {});
      const c = r.coppie.find(x => x.livello === 'certo' && (!L || (orig(x.a.id) === L) !== (orig(x.b.id) === L) || (orig(x.a.id) === L && orig(x.b.id) === L)));
      if(!c) break;
      if(L && (orig(c.a.id) === L) !== (orig(c.b.id) === L)) c.consigliaTenere = orig(c.a.id) === L ? c.b.id : c.a.id;
      const tenere = c.consigliaTenere, assorbire = tenere === c.a.id ? c.b.id : c.a.id;
      const esito = await this.unisciDoppione(c.chiave, tenere, assorbire, true);
      if(!esito || esito.errore) break;
      fatte++;
    }
    avviso(fatte ? fatte + ' unione/i fatte' : 'Nessuna unione eseguita', fatte ? 'ok' : 'err');
    await this.pulisciDoppioni(this._dopLista);
  },

  async ignoraDoppione(chiave){
    try { await API.post('/clienti/doppioni/ignora', {chiave}); }
    catch(e){ return avviso('Server non raggiungibile', 'err'); }
    avviso('Segnate come persone diverse: non te le ripropongo più', 'ok');
    await this.pulisciDoppioni();
  },

  /* le tre scelte che partono da questa schermata (elenco filtrato e spuntati)
     viaggiano come lista di {tipo, id}: il file che esce e' lo stesso degli altri */
  rubricaVoci(quali){
    if(quali === 'selezionati') return SelezioneEA.voci();
    if(quali === 'elenco') return this.elenco().map(c => ({tipo:'cliente', id:c.id}));
    return null;
  },
  rubricaCoda(){
    const quali = document.getElementById('rb-quali').value;
    const voci = this.rubricaVoci(quali);
    return 'quali=' + (voci ? 'scelti' : quali)
      + (voci ? '&voci=' + encodeURIComponent(JSON.stringify(voci)) : '');
  },

  async rubricaConta(){
    const el = document.getElementById('rb-conta');
    if(!el) return;
    el.textContent = 'Conto i contatti…';
    try {
      const r = await API.get('/rubrica-ea/conteggio?' + this.rubricaCoda());
      el.innerHTML = `<b>${r.contatti}</b> contatti nel file`
        + (r.saltati ? ` · ${r.saltati} saltati perché senza telefono né email` : '');
    } catch(e){ el.textContent = 'Server non raggiungibile.'; }
  },

  rubricaScarica(formato){
    window.location = '/api/rubrica-ea/' + formato + '?' + this.rubricaCoda();
    avviso('File in download: importalo nell’account che il telefono sincronizza', 'ok');
  },

  /* ---------------- diario e seguiti per ogni cliente ---------------- */
  TIPI_NOTA:{incontro:'🤝 Incontro', telefonata:'📞 Telefonata', sopralluogo:'🏢 Sopralluogo',
             whatsapp:'💬 WhatsApp', mail:'✉️ Mail', nota:'📝 Nota'},
  ARGOMENTI:['Presentazione Realized', 'Condomini gestiti', 'Sopralluogo', 'Preventivo', 'Delibera / assemblea',
             'Lavori in corso', 'Pagamenti', 'Obiezioni', 'Segnalazioni / referral', 'Concorrenza', 'Ricorrenze'],
  _tutteNote:{},

  /* Esito di una telefonata. Stesso vocabolario dei possibili clienti
     (prospetti.py), perche' il lavoro e' lo stesso: qui pero' il cliente
     esiste gia' e cio' che conta e' non perdere il richiamo. */
  ESITI_TEL:{parlato:'Parlato', non_risponde:'Non risponde',
             segreteria:'Segreteria / collaboratore', numero_errato:'Numero errato / disattivato'},

  /* Le fasce in cui ha senso ritentare: se non risponde alle 11 non serve
     richiamare ancora alle 11, serve provarlo a un'ora in cui e' libero. */
  FASCE_CHIAMATA:['09:30', '11:00', '12:00', '15:30', '17:30'],
  TENTATIVI_A_VUOTO:3,     // poi si mette in pausa invece di insistere
  GIORNI_PAUSA:30,

  /* azioni da fare di tutte le note di un cliente; le note vecchie con un solo
     "prossimo passo" valgono come una nota con un'azione */
  azioniNote(c){
    const out = [];
    (c.seguiti || []).forEach(n => {
      const az = n.azioni || (n.prossimaAzione || n.prossimaData ? [{id:n.id + '-a', testo:n.prossimaAzione || 'Seguito',
        data:n.prossimaData, fatto:n.fatto, fattoIl:n.fattoIl}] : []);
      az.forEach(a => out.push(Object.assign({notaId:n.id}, a)));
    });
    return out;
  },

  prossimo(c){
    const a = this.azioniNote(c).filter(x => !x.fatto && x.data)
      .sort((x, y) => (x.data + (x.ora || '99:99')).localeCompare(y.data + (y.ora || '99:99')))[0];
    return a ? {prossimaData:a.data, prossimaOra:a.ora || '', prossimaAzione:a.testo, notaId:a.notaId, id:a.id} : null;
  },

  badgeProssimo(c){
    const p = this.prossimo(c);
    if(!p) return '';
    const oggi = U.oggi(), cl = p.prossimaData < oggi ? 'scaduto' : p.prossimaData === oggi ? 'oggi' : '';
    return `<br><small class="cl-prossimo ${cl}" title="${U.esc(p.prossimaAzione || '')}">⏰ ${U.data(p.prossimaData)}${p.prossimaOra ? ' ' + U.esc(p.prossimaOra) : ''}
      ${U.esc((p.prossimaAzione || '').slice(0, 38))}</small>`;
  },

  durataTesto(m){
    m = Number(m) || 0;
    if(!m) return '';
    return m < 60 ? m + ' min' : Math.floor(m / 60) + ' h' + (m % 60 ? ' ' + (m % 60) + ' min' : '');
  },

  diario(c){
    const note = (c.seguiti || []).slice().sort((a, b) =>
      ((b.data || '') + (b.ora || '') + (b.creato || '')).localeCompare((a.data || '') + (a.ora || '') + (a.creato || '')));
    const oggi = U.oggi();
    const aperte = this.azioniNote(c).filter(a => !a.fatto)
      .sort((a, b) => ((a.data || '9') + (a.ora || '99:99')).localeCompare((b.data || '9') + (b.ora || '99:99')));
    const tutte = this._tutteNote[c.id], mostrate = tutte ? note : note.slice(0, 5);
    const statoAz = a => !a.data ? '' : a.data < oggi ? 'scaduto' : a.data === oggi ? 'oggi' : '';
    return `<div class="scheda cl-diario">
      <div class="nt-testa"><strong>Note (${note.length})</strong>
        <button class="b piccolo primario" onclick="Clienti.nuovaNota('${c.id}')">+ Nuova nota</button></div>
      ${aperte.length ? `<div class="cl-aperti"><div class="nt-sotto">Da fare (${aperte.length})</div>
        ${aperte.map(a => `<div class="cl-aperto ${statoAz(a)}">
          <span>⏰ <b>${a.data ? U.data(a.data) + (a.ora ? ' ' + U.esc(a.ora) : '') : 'senza data'}</b> — ${U.esc(a.testo)}</span>
          <button class="b piccolo" onclick="Clienti.segnaFatto('${c.id}','${a.notaId}','${a.id}')">✓ Fatto</button></div>`).join('')}</div>` : ''}
      ${note.length ? mostrate.map(n => this.cartaNota(c, n)).join('') +
        (note.length > 5 ? `<button class="b piccolo fantasma" onclick="Clienti._tutteNote['${c.id}']=${!tutte};Clienti.apri('${c.id}')">
          ${tutte ? 'Mostra solo le ultime 5' : 'Mostra tutte le ' + note.length + ' note'}</button>` : '')
        : '<p style="color:var(--tenue)">Nessuna nota. Dopo ogni incontro o telefonata scrivi argomenti, recap e cosa fare: resta la traccia di come muoverti.</p>'}
    </div>`;
  },

  cartaNota(c, n){
    const az = n.azioni || (n.prossimaAzione ? [{id:n.id + '-a', testo:n.prossimaAzione, data:n.prossimaData, fatto:n.fatto, fattoIl:n.fattoIl}] : []);
    return `<div class="nt-carta">
      <div class="nt-meta"><b>${U.data(n.data)}</b>${n.ora ? ' · ore ' + U.esc(n.ora) : ''}${n.durata ? ' · ' + this.durataTesto(n.durata) : ''}
        · ${this.TIPI_NOTA[n.tipo] || U.esc(n.tipo || '')}${n.esito ? ' · ' + U.esc(this.ESITI_TEL[n.esito] || n.esito) : ''}
        ${n.suAlbert ? `<span class="tag" style="background:#e7f6ec;color:#0f6b3a" title="Caricata su gestionale: archiviata nello storico">🅰 su gestionale il ${U.data(n.suAlbert)}</span>` : ''}${n.senzaSeguito ? ` <span class="tag" title="Archiviata senza prossimo passo">🚫 senza seguito: ${U.esc(n.senzaSeguito)}</span>` : ''}
        <span class="nt-comandi"><button class="b piccolo fantasma" title="Modifica" onclick="Clienti.nuovaNota('${c.id}','${n.id}')">✎</button>
          <button class="b piccolo fantasma" title="Elimina" onclick="Clienti.eliminaNota('${c.id}','${n.id}')">🗑</button></span></div>
      ${n.fasePiramide || (n.sottoprodotti || []).length ? `<div class="nt-pir">${n.fasePiramide ?
        '<span class="nt-fase">▽ ' + U.esc(((window.PIRAMIDE || []).find(f => f.k === n.fasePiramide) || {nome:n.fasePiramide}).nome) + '</span>' : ''}
        ${(n.sottoprodotti || []).map(k => '<span class="nt-spt">+1 ' + U.esc((REGOLE.obiettivi[k] || {nome:k}).nome) + '</span>').join('')}</div>` : ''}
      ${(n.argomenti || []).length ? `<div class="nt-arg">${n.argomenti.map(x => '<span>' + U.esc(x) + '</span>').join('')}</div>` : ''}
      ${n.testo ? `<div class="nt-recap">${U.esc(n.testo).replace(/\n/g, '<br>')}</div>` : ''}
      ${az.length ? `<ul class="nt-azioni">${az.map(a => `<li class="${a.fatto ? 'cl-fatto' : ''}">→ ${U.esc(a.testo)}
        ${a.data ? '<small>entro il ' + U.data(a.data) + (a.ora ? ' alle ' + U.esc(a.ora) : '') + '</small>' : ''}${a.fatto ? ' <small>✓ ' + U.data(a.fattoIl) + '</small>' : ''}</li>`).join('')}</ul>` : ''}
    </div>`;
  },

  piuGiorni(g){ const d = new Date(); d.setDate(d.getDate() + g); return d.toISOString().slice(0, 10); },

  /* Giorni feriali: un richiamo messo di sabato non lo fa nessuno. Con
     senzaLunedi salta anche il lunedi', che per le telefonate il mansionario
     esclude (cap. 4: chiamare 9:00-12:30, mai il lunedi'). */
  piuGiorniUtili(g, senzaLunedi){
    const d = new Date();
    for(let n = 0; n < g; ){
      d.setDate(d.getDate() + 1);
      const w = d.getDay();
      if(w === 0 || w === 6 || (senzaLunedi && w === 1)) continue;
      n++;
    }
    return d.toISOString().slice(0, 10);
  },

  /* le fasce successive a quella gia' provata, a giro, esclusa quella */
  fasceDiverse(ora, quante){
    const f = this.FASCE_CHIAMATA;
    let i = f.findIndex(x => x > (ora || ''));
    if(i < 0) i = 0;
    return f.slice(i).concat(f.slice(0, i)).filter(x => x !== ora).slice(0, quante);
  },

  /* quante volte di fila non ha risposto: si azzera appena ci parli */
  tentativiAVuoto(c){
    const note = (c.seguiti || []).filter(n => n.tipo === 'telefonata' && n.esito)
      .sort((a, b) => ((b.data || '') + (b.ora || '')).localeCompare((a.data || '') + (a.ora || '')));
    let n = 0;
    for(const x of note){
      if(x.esito === 'non_risponde' || x.esito === 'segreteria') n++; else break;
    }
    return n;
  },

  /* Non risponde: l'esito non e' "niente", e' "riprovare a un'altra ora".
     Propone le righe da fare gia' compilate, che poi finiscono in agenda. */
  proponiRichiami(cid){
    const esito = (document.getElementById('n-esito') || {}).value;
    if(esito !== 'non_risponde' && esito !== 'segreteria') return;
    const c = STATO.clienti.find(x => x.id === cid);
    const righe = document.getElementById('nt-righe');
    if(!righe) return;
    [...righe.querySelectorAll('.nt-riga')].forEach(r => {
      if(!r.querySelector('.nt-a-testo').value.trim()) r.remove();
    });
    const fatti = this.tentativiAVuoto(c) + 1;
    const ora = (document.getElementById('n-ora') || {}).value;
    const nuove = fatti >= this.TENTATIVI_A_VUOTO
      ? [{testo:`Riprovare dopo la pausa (${fatti} tentativi a vuoto)`,
          data:this.piuGiorni(this.GIORNI_PAUSA), ora:this.FASCE_CHIAMATA[0]}]
      : this.fasceDiverse(ora, 2).map((h, i) => ({
          testo:`Richiamare ${U.esc(c.nome)} in fascia diversa (tentativo ${fatti + i + 1})`,
          data:this.piuGiorniUtili(i + 1, true), ora:h}));
    nuove.forEach(a => righe.insertAdjacentHTML('beforeend', this.rigaAzione(a)));
    avviso(fatti >= this.TENTATIVI_A_VUOTO
      ? `${fatti} tentativi a vuoto: meglio una pausa di ${this.GIORNI_PAUSA} giorni che insistere`
      : 'Richiami proposti in fasce orarie diverse: correggili se serve, finiscono in agenda', 'ok');
  },

  cambiaTipo(cid, nid){
    if(!nid) this.suggerisciSp(cid);
    this.mostraEsito(cid);
  },

  mostraEsito(cid){
    const campo = document.getElementById('n-esito-campo');
    if(!campo) return;
    campo.style.display = (document.getElementById('n-tipo') || {}).value === 'telefonata' ? '' : 'none';
  },

  /* ------------------- i richiami finiscono in agenda -------------------
     Un'azione da fare senza un posto nella giornata non la fa nessuno: ogni
     azione aperta con una data diventa una voce d'agenda (e quindi un evento
     su Calendar). Quando e' fatta o cancellata, la voce sparisce. */
  vocePerAzione(c, n, a){
    const rec = [c.telefono, c.cellulare].filter(Boolean).join(' · ');
    const testo = (a.testo || '').trim(), nome = c.nome || '';
    const rip = a.riporti ? '↪' + (a.riporti > 1 ? a.riporti + ' ' : ' ') : '', rif = a.daRifissare ? '⚠ da ri-fissare · ' : '';   // v3.16.0
    return {id:'az-' + a.id, t:rif + rip + testo + (nome && !testo.includes(nome) ? ' — ' + nome : ''),
            area:'Commerciale', q:2, tipo:'una', data:a.data, ora:a.ora || '',
            durata:15, avviso:a.ora ? 30 : 0,
            nota:'Dalla nota del ' + U.data(n.data) + (a.riporti ? ' · riportata da ' + U.data(a.riportoDa) + ' (' + a.riporti + 'ª volta)' : '') + (rec ? ' · ' + rec : ''),
            origine:{clienteId:c.id, notaId:n.id, azioneId:a.id}};
  },

  async sincronizzaAgenda(c){
    if(typeof Agenda === 'undefined') return false;
    try { await Agenda.carica(); } catch(e){ return false; }
    const d = Agenda.dati;
    if(!d) return false;
    d.voci = d.voci || []; d.fatte = d.fatte || {}; d.chiusure = d.chiusure || {};
    const aperte = new Map();
    (c.seguiti || []).forEach(n => (n.azioni || []).forEach(a => {
      if(!a.fatto && a.data && (a.testo || '').trim())
        aperte.set('az-' + a.id, this.vocePerAzione(c, n, a));
    }));
    let cambiato = false;
    d.voci = d.voci.filter(v => {
      if(!v.origine || v.origine.clienteId !== c.id || aperte.has(v.id)) return true;
      Object.keys(d.fatte).forEach(k => { if(k.split('|')[0] === v.id) delete d.fatte[k]; });
      Object.keys(d.chiusure).forEach(k => { if(k.split('|')[0] === v.id) delete d.chiusure[k]; });
      cambiato = true; return false;
    });
    aperte.forEach((nuova, id) => {
      const i = d.voci.findIndex(v => v.id === id);
      if(i < 0){ d.voci.push(nuova); cambiato = true; return; }
      const uguale = ['t', 'data', 'ora', 'nota', 'q', 'area', 'durata']
        .every(k => (d.voci[i][k] || '') === (nuova[k] || ''));
      if(!uguale){ d.voci[i] = Object.assign({}, d.voci[i], nuova); cambiato = true; }
    });
    if(cambiato) await Agenda.salva();
    return cambiato;
  },

  rigaAzione(a){
    a = a || {};
    return `<div class="nt-riga" data-id="${U.esc(a.id || '')}" data-fatto="${a.fatto ? '1' : ''}" data-fattoil="${U.esc(a.fattoIl || '')}">
      <input type="text" class="nt-a-testo" value="${U.esc(a.testo || '')}" placeholder="Cosa fare (es. mandare il preventivo del cornicione)">
      <input type="date" class="nt-a-data" value="${U.esc(a.data || '')}">
      <input type="time" class="nt-a-ora" value="${U.esc(a.ora || '')}" title="Ora (facoltativa)">
      <select class="nt-a-rapido" onchange="if(this.value){this.closest('.nt-riga').querySelector('.nt-a-data').value=Clienti.piuGiorni(+this.value);this.value=''}">
        <option value="">rapido…</option><option value="1">domani</option><option value="3">+3 giorni</option>
        <option value="7">+1 settimana</option><option value="14">+2 settimane</option><option value="30">+1 mese</option></select>
      <button class="b piccolo fantasma" title="Togli" onclick="this.parentElement.remove()">✕</button></div>`;
  },

  nuovaNota(cid, nid){
    const c = STATO.clienti.find(x => x.id === cid);
    const n = nid ? (c.seguiti || []).find(x => x.id === nid) || {} : {};
    const az = n.azioni || (n.prossimaAzione ? [{id:n.id + '-a', testo:n.prossimaAzione, data:n.prossimaData, fatto:n.fatto, fattoIl:n.fattoIl}] : []);
    const arg = n.argomenti || [];
    const altri = arg.filter(x => !this.ARGOMENTI.includes(x));
    const ora = n.ora || new Date().toTimeString().slice(0, 5);
    modale(`<h3>${nid ? 'Modifica nota' : 'Nuova nota'} — ${U.esc(c.nome)}</h3>
      <div class="griglia g4 nt-griglia">
        <div class="campo"><label>Data</label><input type="date" id="n-data" value="${U.esc(n.data || U.oggi())}"></div>
        <div class="campo"><label>Ora</label><input type="time" id="n-ora" value="${U.esc(ora)}"></div>
        <div class="campo"><label>Durata (minuti)</label><input type="number" id="n-durata" min="0" step="5" list="nt-durate"
          value="${U.esc(n.durata || (!nid && (typeof Piramide !== 'undefined') ? Piramide.durataRecente() : '') || '')}" placeholder="60"><datalist id="nt-durate">${[5,10,15,30,45,60,90,120].map(m => `<option value="${m}">`).join('')}</datalist></div>
        <div class="campo"><label>Tipo</label><select id="n-tipo" onchange="Clienti.cambiaTipo('${cid}','${nid || ''}')">${Object.entries(this.TIPI_NOTA)
          .map(([k, v]) => `<option value="${k}" ${(n.tipo || 'telefonata') === k ? 'selected' : ''}>${v}</option>`).join('')}</select></div>
      </div>
      <div class="campo" id="n-esito-campo" style="display:none"><label>Esito della telefonata</label>
        <select id="n-esito" onchange="Clienti.proponiRichiami('${cid}')">
          <option value="">— non indicato —</option>${Object.entries(this.ESITI_TEL)
          .map(([k, v]) => `<option value="${k}" ${n.esito === k ? 'selected' : ''}>${v}</option>`).join('')}</select>
        <small class="cl-origine">Se non risponde, la dashboard propone il richiamo in una fascia oraria diversa.</small></div>
      <div class="campo"><label>Argomenti trattati</label>
        <div class="nt-scelte">${this.ARGOMENTI.map(x => `<label class="interruttore"><input type="checkbox" class="nt-arg-k"
          value="${U.esc(x)}" ${arg.includes(x) ? 'checked' : ''}> ${U.esc(x)}</label>`).join('')}</div>
        <input type="text" id="n-altri" value="${U.esc(altri.join(', '))}" placeholder="Altri argomenti, separati da virgola"></div>
      <div class="campo"><label>Recap</label>
        <textarea id="n-testo" rows="5" placeholder="Cosa vi siete detti, cosa ha chiesto, come ragiona, chi decide, tempi…">${U.esc(n.testo || '')}</textarea></div>
      <div class="griglia g2">
        <div class="campo"><label>Fase della piramide raggiunta</label>
          <select id="n-fase" onchange="Clienti.aiutoFase(this.value)"><option value="">— non indicata —</option>${(window.PIRAMIDE || []).map((f, i) =>
            `<option value="${f.k}" ${n.fasePiramide === f.k ? 'selected' : ''}>${i + 1}. ${f.nome}</option>`).join('')}</select>
          <small id="n-fase-aiuto" class="cl-origine"></small></div>
        <div class="campo"><label>Sottoprodotti ottenuti <small>(si sommano alla settimana della nota)</small></label>
          <div class="nt-scelte">${Object.entries(REGOLE.obiettivi).map(([k, o]) => `<label class="interruttore"><input type="checkbox"
            class="nt-sp" value="${k}" ${(n.sottoprodotti || []).includes(k) ? 'checked' : ''}> ${o.nome}</label>`).join('')}</div></div>
      </div>
      <div class="campo"><label>Da fare (call to action)</label>
        <div id="nt-righe">${(az.length ? az : [{}]).map(a => this.rigaAzione(a)).join('')}</div>
        <button class="b piccolo" onclick="document.getElementById('nt-righe').insertAdjacentHTML('beforeend', Clienti.rigaAzione())">+ Aggiungi azione</button></div>
      <div class="azioni"><button class="b primario" onclick="Clienti.salvaNota('${cid}','${nid || ''}')">Salva nota</button>
        <button class="b fantasma" onclick="Clienti.apri('${cid}')">Annulla</button></div>`);
    if(!nid) this.suggerisciSp(cid);
    this.mostraEsito(cid);
    this.aiutoFase(n.fasePiramide || '');
    document.getElementById('n-testo').focus();
  },

  /* sottoprodotti proposti dal tipo di contatto: su un cliente ancora potenziale
     telefonate e incontri contano "su nuovi", altrimenti "su clienti" */
  suggerisciSp(cid){
    const c = STATO.clienti.find(x => x.id === cid);
    const nuovo = REGOLE.statoCliente(c) === 'potenziale';
    const tipo = (document.getElementById('n-tipo') || {}).value;
    const scelti = {telefonata:[nuovo ? 'telefonateNuovi' : 'telefonateClienti'],
                    incontro:[nuovo ? 'incontriNuovi' : 'incontriClienti'], sopralluogo:['ispezioni']}[tipo] || [];
    document.querySelectorAll('.nt-sp').forEach(x => x.checked = scelti.includes(x.value));
  },

  aiutoFase(k){
    const el = document.getElementById('n-fase-aiuto');
    const f = (window.PIRAMIDE || []).find(x => x.k === k);
    if(el) el.textContent = f ? 'Passo successivo: ' + f.prossimo : '';
  },

  /* toglie i sottoprodotti della versione precedente della nota e somma i nuovi,
     ciascuno nella settimana della propria data */
  async aggiornaContatori(prima, dopo){
    const sett = STATO.attivita.settimane;
    const cambia = (w, elenco, segno) => (elenco || []).forEach(k => {
      sett[w] = sett[w] || {};
      sett[w][k] = Math.max(0, (Number(sett[w][k]) || 0) + segno);
    });
    if(prima) cambia(prima.sett, prima.sp, -1);
    if(dopo) cambia(dopo.sett, dopo.sp, +1);
    const cambiato = (prima && prima.sp.length) || (dopo && dopo.sp.length);
    if(cambiato) await API.post('/attivita', STATO.attivita);
  },

  async salvaNota(cid, nid){
    const c = STATO.clienti.find(x => x.id === cid);
    const v = k => (document.getElementById('n-' + k) || {}).value || '';
    const argomenti = [...document.querySelectorAll('.nt-arg-k:checked')].map(x => x.value)
      .concat(v('altri').split(',').map(x => x.trim()).filter(Boolean));
    const azioni = [...document.querySelectorAll('#nt-righe .nt-riga')].map(r => ({
      id: r.dataset.id || U.id(), testo: r.querySelector('.nt-a-testo').value.trim(),
      data: r.querySelector('.nt-a-data').value, ora: r.querySelector('.nt-a-ora').value,
      fatto: r.dataset.fatto === '1', fattoIl: r.dataset.fattoil || ''}))
      .filter(a => a.testo);
    if(!v('testo').trim() && !argomenti.length && !azioni.length) return avviso('Scrivi almeno argomenti, recap o un’azione', 'err');
    if(azioni.some(a => !a.data && !a.fatto)) return avviso('Dai una data a ogni azione da fare: serve a ricordartela', 'err');
    c.seguiti = c.seguiti || [];
    let n = nid ? c.seguiti.find(x => x.id === nid) : null;
    const spPrima = n ? {sett:U.settimana(n.data), sp:n.sottoprodotti || []} : null;
    const sottoprodotti = [...document.querySelectorAll('.nt-sp:checked')].map(x => x.value);
    if(!n){ n = {id:U.id(), creato:new Date().toISOString()}; c.seguiti.push(n); }
    Object.assign(n, {data:v('data') || U.oggi(), ora:v('ora'), durata:Number(v('durata')) || 0, tipo:v('tipo'), esito:v('esito'),
      argomenti, testo:v('testo').trim(), azioni, fasePiramide:v('fase'), sottoprodotti,
      modificato:new Date().toISOString()});
    delete n.prossimaAzione; delete n.prossimaData; delete n.fatto; delete n.fattoIl;   // formato vecchio assorbito in azioni
    await API.post('/clienti', {clienti: STATO.clienti});
    await this.aggiornaContatori(spPrima, {sett:U.settimana(n.data), sp:sottoprodotti});
    const inAgenda = await this.sincronizzaAgenda(c);
    avviso('Nota salvata' + (sottoprodotti.length ? ' · sottoprodotti aggiornati' : '')
           + (inAgenda ? ' · richiami messi in agenda' : ''), 'ok'); this.apri(cid);
    if((typeof Piramide !== 'undefined') && Piramide.aperto) Piramide.disegna();
  },

  async eliminaNota(cid, nid){
    if(!confirm('Eliminare questa nota e le sue azioni da fare?')) return;
    const c = STATO.clienti.find(x => x.id === cid);
    const vecchia = (c.seguiti || []).find(x => x.id === nid);
    if(vecchia) await this.aggiornaContatori({sett:U.settimana(vecchia.data), sp:vecchia.sottoprodotti || []}, null);
    c.seguiti = (c.seguiti || []).filter(x => x.id !== nid);
    await API.post('/clienti', {clienti: STATO.clienti});
    await this.sincronizzaAgenda(c);
    this.apri(cid);
  },

  async segnaFatto(cid, notaId, azioneId){
    const c = STATO.clienti.find(x => x.id === cid);
    const n = (c.seguiti || []).find(x => x.id === notaId);
    if(!n) return;
    if(n.azioni){ const a = n.azioni.find(x => x.id === azioneId); if(a){ a.fatto = true; a.fattoIl = U.oggi(); } }
    else { n.fatto = true; n.fattoIl = U.oggi(); }
    await API.post('/clienti', {clienti: STATO.clienti});
    await this.sincronizzaAgenda(c);
    this.apri(cid);
    if(confirm('Fatto. Vuoi scrivere una nota su com’è andata e cosa fare dopo?')) this.nuovaNota(cid);
  },

  pannelloImporta(){
    const a = this.anag && this.anag.ultimaBase;
    modale(`<h3>Importa la lista clienti di base</h3>
      <p>La lista fornita dall’azienda diventa la base dell’anagrafica. Ogni import:</p>
      <ul><li>archivia una <b>copia datata e non modificabile</b> del file in <code>dati/basi/</code>;</li>
        <li>crea le schede nuove e, per quelle già presenti (stesso codice CRM), <b>riempie solo i campi vuoti</b>:
          note, delibere e correzioni fatte a mano non vengono toccate;</li>
        <li>crea un <b>luogo</b> per ogni indirizzo (studio o condominio), da localizzare su Google Maps.</li></ul>
      ${a ? '<p class="cl-origine">Ultimo import: ' + U.esc(a.file) + ' il ' + U.data(a.importataIl) + '</p>' : ''}
      <div class="campo"><label>File .xlsx</label>
        <input type="text" id="imp-percorso" value="${U.esc(this.baseDefault)}"></div>
      <div class="azioni"><button class="b primario" onclick="Clienti.importa(this)">Importa</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>
      <div id="imp-esito"></div>`);
  },

  async importa(bt){
    bt.disabled = true;
    const r = await API.post('/anagrafica/importa', {percorso: document.getElementById('imp-percorso').value});
    bt.disabled = false;
    if(r.errore) return avviso(r.errore, 'err');
    await this.ricarica();
    const rp = r.report, k = r.conti;
    document.getElementById('imp-esito').innerHTML = `<div class="box verde"><div class="tit">Import completato</div>
      <p><b>${k.nuovi}</b> schede nuove · <b>${k.aggiornati}</b> completate · <b>${k.invariati}</b> invariate ·
        <b>${r.luoghi}</b> luoghi. Copia archiviata: <code>${U.esc(r.copia)}</code></p></div>
      <div class="box giallo"><div class="tit">Qualità della lista · schede complete in media al ${rp.completezzaMedia}%</div><ul>
        <li>${Object.entries(rp.perRuolo).map(([k,v]) => v + ' ' + k).join(' · ')}</li>
        <li>${rp.senzaEmail} senza email · ${rp.soloPec} solo con PEC · ${rp.senzaTelefono} senza telefono · ${rp.senzaCellulare} senza cellulare</li>
        ${rp.senzaNome ? '<li>' + rp.senzaNome + ' senza nome</li>' : ''}
        ${rp.telefoniCondivisi.map(t => '<li>Stesso telefono ' + U.esc(t.numero) + ': ' + U.esc(t.clienti.join(', ')) + ' — forse stesso studio</li>').join('')}
        <li>Fonti: ${Object.entries(rp.perFonte).map(([k,v]) => U.esc(k) + ' ' + v).join(' · ')}</li></ul></div>
      <div class="azioni"><button class="b giallo" onclick="Clienti.localizza(this)">📍 Localizza ora gli indirizzi</button>
        <button class="b" onclick="chiudiModale();vaiA('clienti')">Vai all’elenco</button></div>`;
  },

  async localizza(bt){
    if(bt){ bt.disabled = true; bt.textContent = 'Localizzo…'; }
    // solo le liste spuntate (se ne hai escluse qualcuna): la base del file, non il nome mostrato
    const liste = this.escluse.length ? [...new Set(STATO.clienti.filter(c => !this.escluse.includes(this.origine(c)))
      .map(c => (c.origine && typeof c.origine === 'object') ? c.origine.base : c.origine).filter(Boolean))] : null;
    const r = await API.post('/anagrafica/geocodifica', liste ? {liste, limite:200} : {});
    if(bt) bt.disabled = false;
    if(r.errore) avviso('Localizzazione interrotta: ' + r.errore, 'err');
    const k = r.conti || {};
    avviso(`Localizzati ${k.ok || 0} · da verificare ${k.da_verificare || 0} · non trovati ${k.non_trovato || 0}` +
           (r.restanti ? ' · restano ' + r.restanti : ''), r.errore ? 'err' : 'ok');
    await this.carica();
    if(document.getElementById('imp-esito')) chiudiModale();
    vaiA('clienti', true);
  },

  aggiungiDelibera(id){
    modale(`<h3>Nuova delibera</h3>
      <div class="griglia g3">
        <div class="campo"><label>Data</label><input type="date" id="d-data" value="${U.oggi()}"></div>
        <div class="campo"><label>Importo €</label><input type="number" id="d-importo" min="0" step="100"></div>
        <div class="campo"><label>Oggetto</label><input type="text" id="d-oggetto" placeholder="Via Libertà 120 — cornicione"></div>
      </div>
      <div class="azioni"><button class="b primario" onclick="Clienti.salvaDelibera('${id}')">Salva</button></div>`);
  },

  async salvaDelibera(id){
    const c = STATO.clienti.find(x => x.id === id);
    c.delibere = c.delibere || [];
    c.delibere.push({data: document.getElementById('d-data').value,
      importo: Number(document.getElementById('d-importo').value) || 0,
      oggetto: document.getElementById('d-oggetto').value});
    await API.post('/clienti', {clienti: STATO.clienti});
    chiudiModale(); avviso('Delibera registrata — stato aggiornato', 'ok'); vaiA('clienti', true);
  },

  async elimina(id){
    if(!confirm('Eliminare definitivamente questo cliente?')) return;
    STATO.clienti = STATO.clienti.filter(x => x.id !== id);
    await API.post('/clienti', {clienti: STATO.clienti});
    chiudiModale(); avviso('Cliente eliminato'); vaiA('clienti', true);
  },

  whatsapp(id){
    const c = STATO.clienti.find(x => x.id === id);
    const prof = STATO.config.profilo || {};
    // messaggio breve: solo chi sono e la proposta di appuntamento, niente promesse tecniche
    const testo = `Buongiorno ${c.rivolgersi || c.nome},\nsono ${prof.nome || '[nome]'} di Realized. ` +
      `Le scrivo per fissare un breve incontro di presentazione.\n` +
      `Le andrebbe bene martedì mattina? In alternativa mi indichi lei il giorno più comodo.`;
    window.open('https://wa.me/' + U.telPulito(c.telefono) + '?text=' + encodeURIComponent(testo), '_blank');
  },

  /* ---------------- Automazioni gestionale: la sezione che raggruppa i passi -- */
  pannelloAutomazioniAlbert(){
    modale(`<h3>Automazioni gestionale</h3>
      <p style="color:var(--tenue);font-size:14px">Le operazioni su gestionale in ordine.
        Oggi gestionale resta in <b>sola lettura</b>: la scrittura (passo 2) è pianificata ma non attiva.</p>

      <div class="cl-base" style="margin:10px 0">
        <div style="display:flex;align-items:center;gap:8px">
          <b>1 · Estrazione dati clienti</b>
          <span style="background:var(--blu);color:#fff;border-radius:10px;padding:1px 9px;font-size:12px">Attivo</span>
        </div>
        <p style="margin:6px 0;font-size:13px">Legge da gestionale le schede dei clienti individuati (sola lettura)
          e crea le schede Excel, archiviate per responsabile.</p>
        <button class="b primario" onclick="Clienti.pannelloEstrazioneAlbert()">Apri l'estrazione</button>
      </div>

      <div class="cl-base" style="margin:10px 0">
        <div style="display:flex;align-items:center;gap:8px">
          <b>2 · Caricamento attività (sottoprodotti)</b>
          <span style="background:var(--giallo);color:var(--blu);border-radius:10px;padding:1px 9px;font-size:12px;font-weight:700">Prossimamente</span>
        </div>
        <p style="margin:6px 0;font-size:13px">Ti aiuterà a caricare su gestionale i <b>sottoprodotti</b>
          (telefonate, appuntamenti, incontri, sopralluoghi…) dei clienti individuati.
          Per ora le attività restano <b>in sospeso — da fare</b>: le prepari qui in bozza,
          il caricamento automatico su gestionale arriverà a breve.</p>
        <button class="b" onclick="Clienti.pannelloAttivitaAlbert()">Prepara le attività (bozza)</button>
      </div>`);
  },

  /* ---------------- passo 2: coda attività da caricare (in sospeso) ------ */
  async pannelloAttivitaAlbert(){
    modale(`<h3>Attività da caricare su gestionale <span style="background:var(--giallo);color:var(--blu);border-radius:10px;padding:1px 9px;font-size:12px;font-weight:700">Prossimamente</span></h3>
      <p style="color:var(--tenue);font-size:14px">Prepara qui i sottoprodotti da registrare su gestionale per i clienti individuati.
        <b>Ora è solo una lista da fare</b>: nulla viene scritto su Albert. Il caricamento automatico
        (compilazione della «Nuovo Attività» su gestionale) sarà il prossimo passo.</p>

      <div class="griglia g2">
        <div class="campo"><label>Cliente</label>
          <input type="text" id="at-cliente" placeholder="Nome del cliente individuato"></div>
        <div class="campo"><label>Tipo di sottoprodotto</label>
          <select id="at-tipo"></select></div>
      </div>
      <div class="griglia g2">
        <div class="campo"><label>Data prevista (facoltativa)</label>
          <input type="date" id="at-data"></div>
        <div class="campo"><label>Motivo (facoltativo)</label>
          <input type="text" id="at-motivo" placeholder="es. Sopralluogo per preventivo"></div>
      </div>
      <div class="campo"><label>Note</label>
        <input type="text" id="at-note" placeholder="Cosa fare / cosa dire"></div>
      <div class="azioni">
        <button class="b primario" onclick="Clienti.aggiungiAttivitaAlbert()">Aggiungi alla lista «da fare»</button>
      </div>
      <div id="at-esito" style="margin-top:6px"></div>
      <hr style="margin:14px 0;border:0;border-top:1px solid var(--bordo)">
      <div id="at-lista"><p style="color:var(--tenue)">Carico la lista…</p></div>`);
    const r = await fetch('/api/albert/attivita').then(x=>x.json()).catch(()=>({tipi:[],attivita:[]}));
    const sel = document.getElementById('at-tipo');
    sel.innerHTML = (r.tipi||[]).map(t=>`<option>${U.esc(t)}</option>`).join('');
    this._renderAttivita(r.attivita||[]);
  },

  _renderAttivita(lista){
    const el = document.getElementById('at-lista');
    if(!el) return;
    if(!lista.length){ el.innerHTML = '<p style="color:var(--tenue)">Ancora nessuna attività in sospeso.</p>'; return; }
    const badge = s => s==='programmata'
      ? '<span style="background:#DBEAFE;color:#1E3A8A;border-radius:9px;padding:1px 8px;font-size:11px">programmata</span>'
      : '<span style="background:#FEF9C3;color:#854D0E;border-radius:9px;padding:1px 8px;font-size:11px">in sospeso</span>';
    el.innerHTML = `<p><b>${lista.length} attività da fare</b> (in sospeso):</p>`
      + '<table class="tab" style="width:100%;font-size:13px"><thead><tr>'
      + '<th>Cliente</th><th>Tipo</th><th>Quando</th><th>Note</th><th>Stato</th><th></th></tr></thead><tbody>'
      + lista.map(a=>`<tr>
          <td>${U.esc(a.clienteNome)}</td><td>${U.esc(a.tipo)}</td>
          <td>${a.data ? U.esc(a.data) : '<i style="color:var(--tenue)">prossimamente</i>'}</td>
          <td>${U.esc(a.note||'')}</td><td>${badge(a.stato)}</td>
          <td style="white-space:nowrap">
            <button class="b fantasma piccolo" onclick="Clienti.statoAttivitaAlbert('${a.id}','${a.stato==='programmata'?'in sospeso':'programmata'}')">${a.stato==='programmata'?'↩︎':'📌'}</button>
            <button class="b fantasma piccolo" onclick="Clienti.statoAttivitaAlbert('${a.id}','elimina')">✕</button>
          </td></tr>`).join('')
      + '</tbody></table>';
  },

  async aggiungiAttivitaAlbert(){
    const esito = document.getElementById('at-esito');
    const corpo = {
      clienteNome: document.getElementById('at-cliente').value,
      tipo: document.getElementById('at-tipo').value,
      data: document.getElementById('at-data').value,
      motivo: document.getElementById('at-motivo').value,
      note: document.getElementById('at-note').value,
    };
    if(!corpo.clienteNome.trim()){ esito.innerHTML='<span style="color:var(--rosso)">Scrivi il cliente.</span>'; return; }
    const r = await fetch('/api/albert/attivita',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(corpo)})
      .then(x=>x.json()).catch(()=>({errore:'errore di rete'}));
    if(r.errore){ esito.innerHTML=`<span style="color:var(--rosso)">${U.esc(r.errore)}</span>`; return; }
    esito.innerHTML='<span style="color:var(--verde)">Aggiunta alla lista «da fare».</span>';
    document.getElementById('at-cliente').value=''; document.getElementById('at-note').value=''; document.getElementById('at-motivo').value='';
    this._renderAttivita(r.attivita);
  },

  async statoAttivitaAlbert(id, azione){
    const corpo = azione==='elimina' ? {id,azione:'elimina'} : {id,azione:'stato',stato:azione};
    const r = await fetch('/api/albert/attivita/modifica',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(corpo)})
      .then(x=>x.json()).catch(()=>({}));
    if(r.attivita) this._renderAttivita(r.attivita);
  },

  /* ---------------- estrazione dati clienti da gestionale (sola lettura) ---- */
  async pannelloEstrazioneAlbert(){
    modale(`<h3>Estrazione dati clienti</h3>
      <p style="color:var(--tenue);font-size:14px">Legge da <b>gestionale</b> le schede
        degli amministratori/proprietari e ne ricava, per ogni soggetto, un file
        Excel con più fogli (anagrafica, sottoprodotti con le date, cronologia,
        relazioni, documenti, pratiche). <b>Solo lettura</b>: non salva, non modifica
        e non carica nulla su Albert. Nessun token o credenziale viene usato:
        il tuo accesso resta nel browser.</p>

      <div class="cl-base" style="margin:6px 0 12px"><b>A · Prepara i nomi</b> —
        scrivi un nome, incolla una colonna da Excel, oppure carica un xlsx/csv.</div>
      <div class="campo">
        <label>Un nome, o incolla qui una colonna (uno per riga)</label>
        <textarea id="ea-nomi" rows="5" placeholder="Sergio Allegretto
Pasquale Cerino
Antonio Mancinelli"></textarea>
      </div>
      <div class="campo">
        <label>…oppure un file Excel (.xlsx) o CSV con i nomi nella prima colonna</label>
        <input type="file" id="ea-nomi-file" accept=".xlsx,.csv,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet">
      </div>
      <div class="azioni">
        <button class="b primario" onclick="Clienti.preparaNomiAlbert()">Prepara l'elenco</button>
        <button class="b" id="ea-copia" hidden onclick="Clienti.copiaNomiAlbert()">Copia i nomi</button>
      </div>
      <div id="ea-nomi-esito" style="margin:6px 0 14px"></div>

      <div class="cl-base" style="margin:6px 0 8px"><b>B · Leggi da gestionale</b> (una volta sola: trascina il preferito)</div>
      <ol style="font-size:14px;line-height:1.7;padding-left:20px">
        <li>Trascina questo pulsante nella <b>barra dei preferiti</b> di Chrome:<br>
          <a id="ea-book" href="#" style="display:inline-block;margin:6px 0;padding:6px 12px;
             background:var(--giallo);color:#14285E;border-radius:8px;font-weight:700;
             text-decoration:none;cursor:grab">⭐ Estrai da gestionale</a>
          <span id="ea-book-stato" style="color:var(--tenue)"></span></li>
        <li>Apri <b>gestionale</b> e fai «Accedi con AD».</li>
        <li>Clicca il preferito, <b>incolla</b> i nomi copiati (⌘V) e attendi.
            Alla fine scarica <code>lotto_&lt;data&gt;.json</code>.</li>
      </ol>

      <div class="cl-base" style="margin:6px 0 8px"><b>C · Genera gli Excel</b></div>
      <div class="campo">
        <label>Carica il file <code>lotto_*.json</code> scaricato da gestionale</label>
        <input type="file" id="ea-file" accept="application/json,.json">
        <label style="display:block;margin-top:6px;font-weight:normal">
          <input type="checkbox" id="ea-non-assegnati"> Soggetti <b>non ancora assegnati</b> (da studiare):
          riepilogo con foglio «Da studiare», archivio in <code>00_NON_ANCORA_ASSEGNATI</code></label>
      </div>
      <div class="azioni">
        <button class="b primario" onclick="Clienti.importaLottoAlbert()">Genera le schede Excel</button>
        <button class="b" onclick="Clienti.archivioAlbert()">Clienti da lavorare (archivio)</button>
        <button class="b" onclick="Clienti.elencoSchedeAlbert()">Schede già prodotte</button>
        <button class="b" onclick="Clienti.schedaTipoAlbert()">Scheda tipo (modello)</button>
      </div>
      <div id="ea-esito" style="margin-top:10px"></div>`);

    // carica il bookmarklet e mettilo nell'href del preferito
    try{
      const r = await fetch('/api/albert/bookmarklet').then(x=>x.json());
      const a = document.getElementById('ea-book');
      if(r.js){ a.setAttribute('href', r.js);
        document.getElementById('ea-book-stato').textContent = '← trascinalo tra i preferiti'; }
      else { document.getElementById('ea-book-stato').textContent = r.errore || 'bookmarklet non disponibile'; }
      a.addEventListener('click', e => { e.preventDefault();
        alert('Trascina questo pulsante nella barra dei preferiti di Chrome. '
          + 'Poi, dentro gestionale, cliccalo da lì.'); });
    }catch(e){ document.getElementById('ea-book-stato').textContent = 'server non raggiungibile'; }
  },

  async preparaNomiAlbert(){
    const esito = document.getElementById('ea-nomi-esito');
    const testo = (document.getElementById('ea-nomi').value || '').trim();
    const f = document.getElementById('ea-nomi-file').files[0];
    const corpo = { testo };
    if(f){
      if(/\.csv$/i.test(f.name) || f.type === 'text/csv'){
        corpo.csv = await f.text();
      } else {
        const buf = await f.arrayBuffer();
        let bin = ''; const b = new Uint8Array(buf);
        for(let i=0;i<b.length;i++) bin += String.fromCharCode(b[i]);
        corpo.xlsxBase64 = btoa(bin);
      }
    }
    if(!corpo.testo && !corpo.csv && !corpo.xlsxBase64){
      esito.innerHTML = '<span style="color:var(--rosso)">Scrivi un nome, incolla una colonna o scegli un file.</span>'; return;
    }
    esito.innerHTML = '<span style="color:var(--tenue)"><span class="filo"></span> Leggo i nomi…</span>';
    const r = await fetch('/api/albert/nomi', {method:'POST',
      headers:{'content-type':'application/json'}, body: JSON.stringify(corpo)})
      .then(x=>x.json()).catch(()=>({errore:'errore di rete'}));
    if(r.errore){ esito.innerHTML = `<span style="color:var(--rosso)">${U.esc(r.errore)}</span>`; return; }
    this._nomiAlbert = r.nomi || [];
    document.getElementById('ea-copia').hidden = !this._nomiAlbert.length;
    if(!this._nomiAlbert.length){ esito.innerHTML = '<span style="color:var(--tenue)">Nessun nome trovato.</span>'; return; }
    esito.innerHTML = `<b>${this._nomiAlbert.length} nomi pronti.</b> Premi «Copia i nomi», poi incollali nel bookmarklet.
      <details style="margin-top:4px"><summary style="cursor:pointer;color:var(--tenue)">mostra l'elenco</summary>
        <div style="max-height:160px;overflow:auto;font-size:13px;white-space:pre-wrap">${U.esc(this._nomiAlbert.join('\n'))}</div></details>`;
  },

  copiaNomiAlbert(){
    const esito = document.getElementById('ea-nomi-esito');
    if(!this._nomiAlbert || !this._nomiAlbert.length){ return; }
    navigator.clipboard.writeText(this._nomiAlbert.join('\n')).then(()=>{
      esito.insertAdjacentHTML('afterbegin',
        `<div style="color:var(--verde)">${this._nomiAlbert.length} nomi copiati: ora clicca il preferito «Estrai da gestionale» e incolla (⌘V).</div>`);
    });
  },

  importaLottoAlbert(){
    const esito = document.getElementById('ea-esito');
    const f = document.getElementById('ea-file').files[0];
    if(!f){ esito.innerHTML = '<p style="color:var(--rosso)">Scegli prima il file lotto_*.json.</p>'; return; }
    const reader = new FileReader();
    reader.onload = async () => {
      let lotto;
      try{ lotto = JSON.parse(reader.result); }
      catch(e){ esito.innerHTML = '<p style="color:var(--rosso)">Il file non è un JSON valido.</p>'; return; }
      esito.innerHTML = '<p style="color:var(--tenue)"><span class="filo"></span> Genero le schede…</p>';
      const r = await fetch('/api/albert/importa', {method:'POST',
        headers:{'content-type':'application/json'},
        body: JSON.stringify({lotto, nome: f.name,
          non_assegnati: document.getElementById('ea-non-assegnati').checked})}).then(x=>x.json()).catch(()=>({errore:'errore di rete'}));
      if(r.errore){ esito.innerHTML = `<p style="color:var(--rosso)">${U.esc(r.errore)}</p>`; return; }
      esito.innerHTML = `<p style="color:var(--verde)">Fatte ${r.prodotti.length} schede in
        <code>${U.esc(r.cartella)}</code>.</p>
        <ul style="font-size:13px">${r.prodotti.map(n=>`<li>${U.esc(n)}</li>`).join('')}</ul>`;
    };
    reader.readAsText(f);
  },

  async archivioAlbert(){
    const esito = document.getElementById('ea-esito');
    esito.innerHTML = '<span style="color:var(--tenue)"><span class="filo"></span> Leggo l\'archivio…</span>';
    const r = await fetch('/api/albert/archivio').then(x=>x.json()).catch(()=>({errore:'errore di rete'}));
    if(r.errore){ esito.innerHTML = `<span style="color:var(--rosso)">${U.esc(r.errore)}</span>`; return; }
    if(!r.gruppi || !r.gruppi.length){ esito.innerHTML = '<span style="color:var(--tenue)">Archivio ancora vuoto: genera prima delle schede.</span>'; return; }
    const nomeCart = c => c.startsWith('00_MIEI') ? '⭐ Miei (v.vignola)' : (c.startsWith('00_') ? c.replace(/^00_/,'').replace(/_/g,' ') : 'Collega · ' + c);
    esito.innerHTML = `<p><b>${r.totale} clienti</b> in <code>albert-monitor/clienti-da-lavorare/</code>, divisi per responsabile:</p>`
      + r.gruppi.map(g=>`<details${g.cartella.startsWith('00_MIEI')?' open':''} style="margin:4px 0">
          <summary style="cursor:pointer"><b>${U.esc(nomeCart(g.cartella))}</b> — ${g.n} clienti</summary>
          <ul style="font-size:13px;max-height:200px;overflow:auto">${g.file.map(f=>`<li>${U.esc(f)}</li>`).join('')}</ul>
        </details>`).join('');
  },

  async schedaTipoAlbert(){
    const esito = document.getElementById('ea-esito');
    esito.innerHTML = '<span style="color:var(--tenue)"><span class="filo"></span> Genero la scheda tipo…</span>';
    const r = await fetch('/api/albert/scheda-tipo', {method:'POST', headers:{'content-type':'application/json'}, body:'{}'})
      .then(x=>x.json()).catch(()=>({errore:'errore di rete'}));
    if(r.errore){ esito.innerHTML = `<span style="color:var(--rosso)">${U.esc(r.errore)}</span>`; return; }
    esito.innerHTML = `<span style="color:var(--verde)">Scheda tipo pronta: <code>${U.esc(r.file)}</code> in <code>albert-monitor/schede/</code>.
      È il modello di riferimento, con il foglio «Log modello» delle versioni del formato.</span>`;
  },

  async elencoSchedeAlbert(){
    const esito = document.getElementById('ea-esito');
    const r = await fetch('/api/albert/schede').then(x=>x.json()).catch(()=>({file:[]}));
    if(!r.file || !r.file.length){ esito.innerHTML = '<p style="color:var(--tenue)">Ancora nessuna scheda prodotta.</p>'; return; }
    esito.innerHTML = `<p style="color:var(--tenue)">${r.file.length} schede in
      <code>albert-monitor/schede/</code> (più recenti prima):</p>
      <ul style="font-size:13px;max-height:260px;overflow:auto">
        ${r.file.map(f=>`<li>${U.esc(f.nome)} · ${(f.byte/1024).toFixed(0)} KB</li>`).join('')}</ul>`;
  },

  /* ---------------- ricerca per zona (Apify / Google Maps) ------------- */
  pannelloRicerca(){
    modale(`<h3>Trova uffici ed enti per zona</h3>
      <p style="color:var(--tenue);font-size:14px">Ricerca su Google Maps tramite Apify.
        Richiede il token Apify in Impostazioni. Risultati: nome studio, indirizzo,
        telefono e sito — da cui poi estrarre la mail.</p>
      <div class="griglia g2">
        <div class="campo"><label>Cosa cercare</label>
          <input type="text" id="r-query" value="amministratore di condominio Napoli"
            placeholder="amministratore di condominio + città o quartiere"></div>
        <div class="campo"><label>Quanti risultati</label>
          <input type="number" id="r-quanti" value="20" min="1" max="120"></div>
      </div>
      <div class="azioni">
        <button class="b primario" id="r-avvia" onclick="Clienti.eseguiRicerca()">Cerca</button>
      </div>
      <div id="r-esito"></div>`);
  },

  async eseguiRicerca(){
    const b = document.getElementById('r-avvia');
    const esito = document.getElementById('r-esito');
    b.disabled = true; b.innerHTML = '<span class="filo"></span> Ricerca in corso…';
    esito.innerHTML = '<p style="color:var(--tenue)">Apify può impiegare 1-3 minuti.</p>';
    const r = await API.post('/scrape', {tipo:'mappe',
      query: document.getElementById('r-query').value,
      quanti: Number(document.getElementById('r-quanti').value) || 20});
    b.disabled = false; b.textContent = 'Cerca';
    if(r.errore){
      esito.innerHTML = `<div class="box rosso"><div class="tit">Ricerca non riuscita</div>
        <p>${U.esc(r.errore)}</p>${r.dettaglio ? '<p class="mono" style="font-size:12px">' +
        U.esc(r.dettaglio) + '</p>' : ''}</div>`;
      return;
    }
    this.risultati = r.risultati || [];
    if(!this.risultati.length){ esito.innerHTML = '<div class="vuoto-msg">Nessun risultato.</div>'; return; }
    const gia = new Set(STATO.clienti.map(c => (c.telefono || '').replace(/\D/g,'')));
    esito.innerHTML = `<h3>${this.risultati.length} risultati</h3>
      <div class="azioni"><button class="b giallo" onclick="Clienti.importaSelezionati()">
        Importa i selezionati come clienti potenziali</button></div>
      <div class="tab-scroll" style="max-height:420px;overflow-y:auto">
      <table class="tabdati"><thead><tr><th></th><th>Studio</th><th>Contatti</th><th>Indirizzo</th></tr></thead>
      <tbody>${this.risultati.map((x,i) => {
        const dup = x.telefono && gia.has(x.telefono.replace(/\D/g,''));
        return `<tr><td><input type="checkbox" data-imp="${i}" ${dup?'':'checked'}></td>
        <td><strong>${U.esc(x.nome)}</strong>${dup?' <span class="tag inattivo">già presente</span>':''}
          ${x.sito?'<br><small><a href="'+U.esc(x.sito)+'" target="_blank">sito</a></small>':''}</td>
        <td><small>${U.esc(x.telefono || '—')}</small></td>
        <td><small>${U.esc(x.indirizzo || '')}</small></td></tr>`;
      }).join('')}</tbody></table></div>`;
  },

  async importaSelezionati(){
    let n = 0;
    document.querySelectorAll('[data-imp]:checked').forEach(cb => {
      const x = this.risultati[Number(cb.dataset.imp)];
      STATO.clienti.push({id:U.id(), nome:x.nome, studio:x.nome, telefono:x.telefono,
        citta:x.citta, sito:x.sito, note:'Da Google Maps · ' + (x.indirizzo || ''),
        delibere:[], creato:U.oggi()});
      n++;
    });
    await API.post('/clienti', {clienti: STATO.clienti});
    chiudiModale(); avviso(n + ' clienti potenziali importati', 'ok'); vaiA('clienti');
  },

  /* ---------------- estrazione contatti da un sito -------------------- */
  pannelloSito(){
    modale(`<h3>Estrai contatti da un sito</h3>
      <p style="color:var(--tenue);font-size:14px">Il backend scarica la pagina e ne estrae
        email e telefoni. Utile sui siti degli studi e sugli elenchi delle associazioni
        (ANACI, UNAI) citati nel capitolo 4.</p>
      <div class="campo"><label>Indirizzo della pagina</label>
        <input type="text" id="s-url" placeholder="https://www.studiorossi.it/contatti"></div>
      <div class="azioni"><button class="b primario" id="s-avvia" onclick="Clienti.eseguiSito()">Estrai</button></div>
      <div id="s-esito"></div>`);
  },

  async eseguiSito(){
    const b = document.getElementById('s-avvia'), esito = document.getElementById('s-esito');
    b.disabled = true; b.innerHTML = '<span class="filo"></span> Lettura…';
    const r = await API.post('/scrape', {url: document.getElementById('s-url').value.trim()});
    b.disabled = false; b.textContent = 'Estrai';
    if(r.errore) return esito.innerHTML = `<div class="box rosso"><p>${U.esc(r.errore)}</p></div>`;
    this.ultimoSito = r;
    esito.innerHTML = `
      <div class="scheda"><h3 style="margin-top:0">${U.esc(r.titolo || 'Pagina')}</h3>
      <div class="griglia g2">
        <div><strong>Email trovate</strong>${r.email.length ?
          '<ul>' + r.email.map(e => '<li class="mono">' + U.esc(e) + '</li>').join('') + '</ul>' :
          '<p style="color:var(--tenue)">nessuna</p>'}</div>
        <div><strong>Telefoni trovati</strong>${r.telefoni.length ?
          '<ul>' + r.telefoni.map(t => '<li class="mono">' + U.esc(t) + '</li>').join('') + '</ul>' :
          '<p style="color:var(--tenue)">nessuno</p>'}</div>
      </div>
      <div class="azioni">
        <button class="b" onclick="U.copia(Clienti.ultimoSito.email.concat(Clienti.ultimoSito.telefoni).join('\\n'))">Copia tutto</button>
        <button class="b giallo" onclick="Clienti.daSito()">Crea cliente con questi dati</button>
      </div></div>`;
  },

  daSito(){
    const r = this.ultimoSito;
    if(!r) return;
    chiudiModale();
    setTimeout(() => {
      this.modifica();
      setTimeout(() => {
        document.getElementById('f-nome').value = (r.titolo || '').slice(0, 60);
        document.getElementById('f-email').value = r.email[0] || '';
        document.getElementById('f-telefono').value = r.telefoni[0] || '';
        document.getElementById('f-sito').value = r.url || '';
        document.getElementById('f-note').value = 'Contatti estratti da ' + (r.url || '');
      }, 60);
    }, 60);
  },

  esporta(){
    const righe = [['Nome','Studio','Telefono','Email','Città','Stato','Ultima delibera','Totale deliberato']];
    STATO.clienti.forEach(c => {
      const del = (c.delibere || []).slice().sort((a,b) => new Date(b.data) - new Date(a.data));
      righe.push([c.nome, c.studio, c.telefono, c.email, c.citta,
        REGOLE.etichettaStato[REGOLE.statoCliente(c)],
        del.length ? del[0].data : '',
        (c.delibere || []).reduce((t,d) => t + (Number(d.importo) || 0), 0)]);
    });
    const csv = righe.map(r => r.map(v =>
      '"' + String(v == null ? '' : v).replace(/"/g,'""') + '"').join(';')).join('\n');
    U.scarica('clienti-' + U.oggi() + '.csv', '﻿' + csv, 'text/csv;charset=utf-8');
  }
};
