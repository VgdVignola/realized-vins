/* Archivio lavori — cartella dedicata (Google Drive): ingresso, pratiche per anno,
   proposte del modello, approvazione */

const jsq = v => JSON.stringify(v).replace(/"/g, '&quot;');

const Archivio = {
  stato:{}, proposte:[], soglia:0.35, log:[], vista:'ingresso', soloAperte:true,

  async render(){
    const s = await API.get('/archivio/stato');
    this.stato = s;
    if(!s.esiste) return this.paginaAvvio();
    const aperte = s.pratiche.filter(p => p.stato === 'aperta').length;
    return `
      <h1>Archivio</h1>
      <p class="occhiello">Ogni lavoro ha la sua pratica, nell'anno in cui si apre. I file
        entrano dall'ingresso, il modello propone nome e destinazione, tu approvi: niente
        si sposta senza il tuo assenso, e ogni spostamento si annulla.</p>

      <div class="kpi">
        <div class="k"><div class="v">${s.inAttesa}</div><div class="l">File in attesa</div></div>
        <div class="k"><div class="v">${aperte}</div><div class="l">Pratiche aperte</div></div>
        <div class="k"><div class="v">${s.pratiche.length - aperte}</div><div class="l">Pratiche chiuse</div></div>
        <div class="k"><div class="v">${s.anni.length}</div><div class="l">Anni</div></div>
      </div>

      <div class="azioni">
        <button class="b ${this.vista==='ingresso'?'primario':''}" onclick="Archivio.vaiA('ingresso')">Ingresso</button>
        <button class="b ${this.vista==='pratiche'?'primario':''}" onclick="Archivio.vaiA('pratiche')">Pratiche</button>
        <button class="b ${this.vista==='foto'?'primario':''}" onclick="Archivio.vaiA('foto')">Foto</button>
        <button class="b ${this.vista==='rinomina'?'primario':''}" onclick="Archivio.vaiA('rinomina')">Rinomina</button>
        <button class="b ${this.vista==='regole'?'primario':''}" onclick="Archivio.vaiA('regole')">Regole</button>
        <button class="b ${this.vista==='registro'?'primario':''}" onclick="Archivio.vaiA('registro')">Registro</button>
        <button class="b giallo" onclick="Archivio.nuovaPratica()">+ Apri pratica</button>
        <button class="b" onclick="Archivio.apri('')">Apri l'archivio</button>
        <button class="b" onclick="Archivio.apri('GUIDA-ARCHIVIO.md')">Leggi la guida</button>
      </div>

      <div id="arch-corpo">${await this.corpo()}</div>`;
  },

  async vaiA(v){ this.vista = v; vaiA('archivio'); },

  apri(relativo){
    const base = this.stato.cartella;
    API.post('/apri', {percorso: relativo ? base + '/' + relativo : base});
  },

  nomiClienti(){
    return [...new Set([...(STATO.clienti || []).map(c => c.nome), ...(this.stato.clienti || [])])]
      .filter(Boolean).sort();
  },

  async corpo(){
    if(this.vista === 'pratiche') return this.corpoPratiche();
    if(this.vista === 'foto') return await this.corpoFoto();
    if(this.vista === 'rinomina') return await this.corpoRinomina();
    if(this.vista === 'regole') return await this.corpoRegole();
    if(this.vista === 'registro') return await this.corpoRegistro();
    return this.corpoIngresso();
  },

  /* ---------------------- prima configurazione ---------------------- */
  paginaAvvio(){
    const s = this.stato;
    const proposta = s.cartella || s.suggerito || '';
    return `
      <h1>Archivio</h1>
      <p class="occhiello">L'archivio dei lavori vive in una cartella dedicata. Una volta
        creata, ogni pratica ha il suo posto: anno di apertura, cliente, cantiere.</p>
      ${s.configurato ? `
        <div class="box rosso"><div class="tit">Cartella non raggiungibile</div>
          <p>L'archivio è impostato su <code>${U.esc(s.cartella)}</code>, ma la cartella non
          risponde. Google Drive per desktop è acceso?</p></div>` : ''}
      ${s.driveCollegato ? `
        <div class="box verde"><div class="tit">Google Drive collegato a ${U.esc(s.emailDrive)}</div>
          <p>La cartella verrà creata dentro «Il mio Drive» e sincronizzata da Drive per
          desktop: la vedi anche dal telefono.</p></div>` : `
        <div class="box giallo"><div class="tit">Google Drive non ancora collegato</div>
          <p>Apri <b>Google Drive per desktop</b> dalla barra dei menu → ⚙ <b>Preferenze</b> →
          <b>Aggiungi un altro account</b> e accedi con <code>${U.esc(s.emailDrive)}</code>.
          Poi torna qui: il percorso si compila da solo.</p></div>`}
      <div class="scheda">
        <div class="campo"><label>Cartella dell'archivio</label>
          <input type="text" id="arch-percorso" class="mono" value="${U.esc(proposta)}"
            placeholder="…/Il mio Drive/Realized S.r.l. TC" style="font-size:12.5px"></div>
        <p style="font-size:13px;color:var(--tenue)">Vengono create <code>00_INGRESSO</code>,
          <code>01_CLIENTI</code>, <code>02_LAVORI</code>, <code>03_LIBRERIA_TECNICA</code> e
          <code>99_SISTEMA</code>, con le regole e la guida. Se la cartella esiste già non
          viene sovrascritto nulla.</p>
        <div class="azioni"><button class="b primario" onclick="Archivio.inizializza()">
          Crea l'archivio qui</button></div>
      </div>`;
  },

  async inizializza(){
    const percorso = document.getElementById('arch-percorso').value.trim();
    if(!percorso) return avviso('Indica la cartella', 'err');
    const r = await API.post('/archivio/inizializza', {percorso});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Archivio creato', 'ok'); vaiA('archivio');
  },

  /* ------------------------- ingresso ------------------------- */
  corpoIngresso(){
    const s = this.stato;
    if(!s.inAttesa) return `
      <div class="vuoto-msg">Nessun file in attesa.<br><br>
        <small>Metti i file in <code>00_INGRESSO/_da_classificare/</code> oppure nel
        <code>_RAW</code> del cliente in <code>01_CLIENTI/</code>, poi torna qui.</small></div>
      ${this.pannelloRegole()}`;

    return `
      <h2>File in attesa</h2>
      <p style="color:var(--tenue);font-size:14px;margin-top:-6px">
        ${s.inAttesa} file. Il modello legge il contenuto e propone nome e destinazione;
        sotto il ${Math.round(this.soglia*100)}% di confidenza non propone nulla.</p>
      <div class="azioni">
        <button class="b giallo" id="arch-analizza" onclick="Archivio.analizza()">
          Analizza i file</button>
        <button class="b" onclick="Archivio.scartaSelezionati()">Scarta i selezionati</button>
      </div>
      <div class="tab-scroll"><table class="tabdati"><thead><tr>
        <th style="width:34px"></th><th>File</th><th>Provenienza</th>
        <th class="num">Dimensione</th></tr></thead><tbody>
        ${s.file.map(f => `<tr>
          <td><input type="checkbox" data-raw="${U.esc(f.percorso)}"></td>
          <td><strong>${U.esc(f.nome)}</strong>
            <br><small style="color:var(--tenue)">${U.esc(f.estensione || 'senza estensione')}</small></td>
          <td><small>${f.cliente_ipotesi ?
            '<span class="tag attivo">' + U.esc(f.cliente_ipotesi) + '</span>' :
            '<span class="tag potenziale">ingresso generale</span>'}</small></td>
          <td class="num"><small>${(f.byte/1024).toFixed(0)} kB</small></td>
        </tr>`).join('')}
      </tbody></table></div>
      <div id="arch-proposte"></div>
      ${this.pannelloRegole()}`;
  },

  pannelloRegole(){
    return `<h2>Le regole</h2>
      <div class="box blu"><ol style="margin-bottom:0">
        ${(this.stato.regole||[]).map(r => '<li>' + U.esc(r) + '</li>').join('')}
      </ol></div>`;
  },

  async analizza(){
    const scelti = [...document.querySelectorAll('[data-raw]:checked')]
      .map(i => i.dataset.raw);
    const b = document.getElementById('arch-analizza');
    const d = document.getElementById('arch-proposte');
    b.disabled = true; b.innerHTML = '<span class="filo"></span> Leggo i file…';
    d.innerHTML = '<p style="color:var(--tenue)">Estraggo il contenuto e chiedo al modello. ' +
      'Su molti file può volerci qualche minuto.</p>';
    const r = await API.post('/archivio/analizza', {percorsi: scelti});
    b.disabled = false; b.textContent = 'Analizza i file';
    this.proposte = r.proposte || [];
    this.soglia = r.soglia || 0.35;
    d.innerHTML = this.corpoProposte();
    d.scrollIntoView({behavior:'smooth'});
  },

  corpoProposte(){
    if(!this.proposte.length) return '';
    const buone = this.proposte.filter(p => p.proposta &&
      p.proposta.confidenza >= this.soglia && p.proposta.cartella);
    const incerte = this.proposte.filter(p => !p.proposta ||
      p.proposta.confidenza < this.soglia);
    const nomi = this.nomiClienti();
    return `
      <datalist id="arch-nomi">${nomi.map(n => `<option value="${U.esc(n)}">`).join('')}</datalist>
      <h2>Proposte</h2>
      ${buone.length ? `<div class="azioni">
        <button class="b primario" onclick="Archivio.applicaTutte()">
          Approva e sposta i ${buone.length} file proposti</button></div>` : ''}
      ${this.proposte.map((p,i) => this.scheda(p,i)).join('')}
      ${incerte.length ? `<div class="box giallo"><div class="tit">${incerte.length} file senza proposta</div>
        <p>Restano dove sono. Assegnali a mano correggendo i campi, oppure spostali tu
        nella cartella giusta: la struttura è descritta nella guida.</p></div>` : ''}`;
  },

  scheda(p, i){
    const pr = p.proposta;
    const conf = pr ? Math.round(pr.confidenza * 100) : 0;
    const sotto = pr && pr.confidenza < this.soglia;
    const cartellaBreve = pr && pr.cartella ? pr.cartella.replace(this.stato.cartella, '…') : '—';
    const bloccata = pr && !pr.cartella;
    return `
      <div class="scheda" style="${p.errore ? 'border-color:#f0c4bc' : (sotto ? 'border-color:#f0dd7a' : '')}">
        <div style="display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap">
          <div><strong class="mono">${U.esc(p.nome)}</strong>
            ${p.cliente_ipotesi ? '<br><small style="color:var(--tenue)">da _RAW di ' + U.esc(p.cliente_ipotesi) + '</small>' : ''}</div>
          ${pr ? `<span class="tag ${conf>=80?'attivo':(conf>=Math.round(this.soglia*100)?'semiattivo':'inattivo')}">
            confidenza ${conf}%</span>` : ''}
        </div>
        ${p.estratto ? `<div class="box" style="margin:10px 0;font-size:12.5px;
          background:#f7f9fd;max-height:74px;overflow:hidden">
          <em>${U.esc(p.estratto.slice(0,260))}…</em></div>` : ''}
        ${p.errore ? `<p style="color:var(--err)">${U.esc(p.errore)}</p>` : ''}
        ${pr ? `
          <div class="griglia g4" style="margin-top:10px">
            <div class="campo"><label>Tipo</label>
              <select data-p="${i}" data-campo="tipo" onchange="Archivio.modifica(${i})">
                ${Object.keys(this.stato.tipi).map(k =>
                  `<option value="${k}" ${pr.tipo===k?'selected':''}>${k} — ${U.esc(this.stato.tipi[k].nome)}</option>`).join('')}
              </select></div>
            <div class="campo"><label>Cliente</label>
              <input type="text" data-p="${i}" data-campo="cliente" value="${U.esc(pr.cliente)}"
                onchange="Archivio.modifica(${i})" list="arch-nomi"></div>
            <div class="campo"><label>Cantiere</label>
              <input type="text" data-p="${i}" data-campo="cantiere" value="${U.esc(pr.cantiere)}"
                onchange="Archivio.modifica(${i})"></div>
            <div class="campo"><label>Nome nuovo</label>
              <input type="text" class="mono" data-p="${i}" data-campo="nome" value="${U.esc(pr.nome)}"
                onchange="Archivio.modifica(${i})" style="font-size:12.5px"></div>
          </div>
          <p style="font-size:12.5px;color:var(--tenue);margin:8px 0 0">
            <strong>Va in:</strong> <span class="mono">${U.esc(cartellaBreve)}</span>
            ${pr.motivo ? '<br><strong>Perché:</strong> ' + U.esc(pr.motivo) : ''}</p>
          ${pr.ambito === 'non collocato' ? `<div class="box giallo" style="margin:10px 0 0">
            <div class="tit">Manca il cliente</div>
            <p>Il modello non ha capito a chi appartiene: indica cliente e cantiere qui sopra.
            Senza, il file resta dov'è.</p></div>` : ''}
          ${pr.ambito === 'cantiere ambiguo' ? `<div class="box giallo" style="margin:10px 0 0">
            <div class="tit">Più pratiche aperte per ${U.esc(pr.cliente)}</div>
            <p>Indica il cantiere qui sopra per scegliere quella giusta.</p></div>` : ''}
          ${pr.ambito === 'senza pratica' ? `<div class="box giallo" style="margin:10px 0 0">
            <div class="tit">Nessuna pratica aperta per ${U.esc(pr.cliente)}</div>
            <p>Il file è di un lavoro, ma quel lavoro non ha ancora una pratica.</p>
            <button class="b piccolo" onclick="Archivio.nuovaPratica(${jsq({cliente:pr.cliente, cantiere:pr.cantiere})})">
              Apri la pratica</button></div>` : ''}
          <div class="azioni" style="margin:12px 0 0">
            <button class="b primario piccolo" onclick="Archivio.applica(${i})"
              ${bloccata ? 'disabled' : ''}>Approva e sposta</button>
            <button class="b piccolo" onclick="Archivio.scarta(${i})">Scarta</button>
          </div>` : ''}
      </div>`;
  },

  /* la destinazione la ricalcola il server: una sola regola, niente copie in JS */
  async modifica(i){
    const p = this.proposte[i];
    document.querySelectorAll(`[data-p="${i}"]`).forEach(el => {
      p.proposta[el.dataset.campo] = el.value;
    });
    const r = await API.post('/archivio/destinazione', {
      voce:{nome:p.nome, percorso:p.percorso, cliente_ipotesi:p.cliente_ipotesi},
      proposta:p.proposta});
    if(r.errore) return avviso(r.errore, 'err');
    Object.assign(p.proposta, {cartella:r.proposta.cartella, ambito:r.proposta.ambito});
    document.getElementById('arch-proposte').innerHTML = this.corpoProposte();
  },

  async applica(i){
    const p = this.proposte[i];
    const r = await API.post('/archivio/applica', {voci:[{origine:p.percorso,
      cartella:p.proposta.cartella, nome:p.proposta.nome}]});
    if(r.errori && r.errori.length) return avviso(r.errori[0].errore, 'err');
    avviso('Archiviato', 'ok');
    this.proposte.splice(i,1);
    vaiA('archivio');
  },

  async applicaTutte(){
    const voci = this.proposte
      .filter(p => p.proposta && p.proposta.confidenza >= this.soglia && p.proposta.cartella)
      .map(p => ({origine:p.percorso, cartella:p.proposta.cartella, nome:p.proposta.nome}));
    if(!voci.length) return;
    if(!confirm('Spostare e rinominare ' + voci.length + ' file?')) return;
    const r = await API.post('/archivio/applica', {voci});
    avviso(r.spostati + ' file archiviati' +
      (r.errori.length ? ', ' + r.errori.length + ' errori' : ''), 'ok');
    this.proposte = []; vaiA('archivio');
  },

  async scarta(i){
    const p = this.proposte[i];
    await API.post('/archivio/scarta', {percorsi:[p.percorso]});
    this.proposte.splice(i,1);
    avviso('Spostato in _scartati'); vaiA('archivio');
  },

  async scartaSelezionati(){
    const scelti = [...document.querySelectorAll('[data-raw]:checked')].map(i => i.dataset.raw);
    if(!scelti.length) return avviso('Nessun file selezionato', 'err');
    if(!confirm('Spostare ' + scelti.length + ' file in _scartati?')) return;
    const r = await API.post('/archivio/scarta', {percorsi:scelti});
    avviso(r.scartati + ' file scartati'); vaiA('archivio');
  },

  /* ------------------------- pratiche ------------------------- */
  corpoPratiche(){
    const s = this.stato;
    const elenco = s.pratiche.filter(p => !this.soloAperte || p.stato === 'aperta');
    return `
      <div class="azioni" style="margin-top:0">
        <label class="interruttore"><input type="checkbox" ${this.soloAperte?'checked':''}
          onchange="Archivio.soloAperte=this.checked; Archivio.vaiA('pratiche')">
          <span>Solo aperte</span></label>
        <button class="b piccolo" onclick="Archivio.nuovoCliente()">+ Cartelle cliente</button>
      </div>
      ${elenco.length ? elenco.map(p => this.schedaPratica(p)).join('') :
        '<div class="vuoto-msg">' + (this.soloAperte ? 'Nessuna pratica aperta.' : 'Nessuna pratica.') +
        '<br><br><small>Una pratica si apre con «+ Apri pratica» quando arriva una ' +
        'richiesta di preventivo.</small></div>'}
      <details style="margin-top:18px"><summary style="cursor:pointer;color:var(--tenue)">
        Come è organizzato l'archivio</summary>
        <div class="scheda" style="margin-top:8px"><pre class="mono" style="font-size:12.5px;line-height:1.65;margin:0;white-space:pre-wrap">00_INGRESSO/                ingresso generale
  _da_classificare/         ci metti i file, anche le foto dal telefono
  _scartati/                rifiutati, mai cancellati
01_CLIENTI/&lt;Cliente&gt;/       quello che è del cliente, per sempre
  _RAW/  Anagrafica/  Comunicazioni/
02_LAVORI/&lt;anno&gt;/&lt;mese&gt;/&lt;Cliente&gt;/   diviso mese per mese
  &lt;AAAA-MM-GG&gt; &lt;Cantiere&gt;/  una pratica
    0_Scheda/           SCHEDA-LAVORO.md
    1_Sopralluogo/      verbale M-COM-2
    2_Preventivo/       offerta M-COM-4 v01, v02…
    3_Contratto/        delibera, conferma d'ordine / M-COM-5, EDXMCOM6
    4_Cantiere/         POS, relazioni · Foto_Ante/ Foto_Durante/ Foto_Post/
    5_Chiusura/         EDXMCOM8 fine lavori, reclami
    6_Amministrativo/   fatture, solleciti
03_LIBRERIA_TECNICA/        sapere riutilizzabile
99_SISTEMA/                 regole, indice pratiche, registro</pre></div></details>`;
  },

  schedaPratica(p){
    const euro = n => Number(n).toLocaleString('it-IT') + ' €';
    return `
      <div class="scheda">
        <div style="display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap">
          <div><strong>${U.esc(p.cliente)}</strong> · ${U.esc(p.cantiere)}
            <br><small style="color:var(--tenue)">${p.anno} · aperta il ${U.esc(p.dataApertura)}
            · ${p.albert ? 'pratica gestionale ' + U.esc(p.albert) : 'n° gestionale da assegnare'}
            ${p.importo ? ' · ' + euro(p.importo) : ''}</small></div>
          <span class="tag ${p.stato==='aperta'?'attivo':'neutro'}">
            ${p.stato==='aperta' ? U.esc(p.fase) : 'chiusa'}</span>
        </div>
        <div style="margin-top:10px;display:flex;flex-wrap:wrap;gap:5px">
          ${p.checklist.map(c => `<span class="tag ${c.presente?'attivo':(c.facoltativo?'neutro':'potenziale')}"
            title="${U.esc(c.nota||'')}">${c.presente?'✓':'·'} ${U.esc(c.voce)}</span>`).join('')}</div>
        ${p.stato==='aperta' && p.prossimo ? `<p style="font-size:13px;margin:8px 0 0">
          <strong>Prossimo documento:</strong> ${U.esc(p.prossimo)}</p>` : ''}
        <div class="azioni" style="margin:10px 0 0">
          <button class="b piccolo" onclick="Archivio.apri(${jsq(p.cartellaRel)})">Apri cartella</button>
          <button class="b piccolo" onclick="Archivio.apri(${jsq(p.cartellaRel + '/0_Scheda/SCHEDA-LAVORO.md')})">Scheda</button>
          <button class="b piccolo" onclick="Archivio.aggiornaPratica('${p.id}','albert')">N° gestionale</button>
          <button class="b piccolo" onclick="Archivio.aggiornaPratica('${p.id}','importo')">Importo</button>
          <button class="b piccolo" onclick="Archivio.aggiornaPratica('${p.id}','stato')">
            ${p.stato==='aperta' ? 'Chiudi pratica' : 'Riapri'}</button>
        </div>
      </div>`;
  },

  async aggiornaPratica(id, campo){
    const p = this.stato.pratiche.find(x => x.id === id);
    if(!p) return;
    const dati = {id};
    if(campo === 'stato'){
      const chiudere = p.stato === 'aperta';
      if(!confirm(chiudere ? 'Chiudere la pratica? Resta nella sua cartella: cambia solo lo stato.'
                           : 'Riaprire la pratica?')) return;
      dati.stato = chiudere ? 'chiusa' : 'aperta';
    } else if(campo === 'albert'){
      const v = prompt('Numero di pratica su gestionale', p.albert || '');
      if(v === null) return;
      dati.albert = v.trim();
    } else {
      const v = prompt('Importo in euro: decide se basta la conferma d’ordine o serve il contratto M-COM-5',
                       p.importo || '');
      if(v === null) return;
      const n = Number(String(v).replace(/\./g, '').replace(',', '.'));
      if(v.trim() && isNaN(n)) return avviso('Importo non valido', 'err');
      dati.importo = v.trim() ? n : null;
    }
    const r = await API.post('/archivio/pratica/aggiorna', dati);
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Pratica aggiornata', 'ok'); vaiA('archivio');
  },

  nuovaPratica(pre){
    pre = pre || {};
    this.luogoScelto = null; this.risultatiLuoghi = [];
    const nomi = this.nomiClienti();
    modale(`<h3>Apri una pratica</h3>
      <p style="font-size:14px;color:var(--tenue)">Il lavoro fa riferimento a un <b>palazzo con il suo
        indirizzo</b>: nasce <code>02_LAVORI/&lt;anno&gt;/&lt;cliente&gt;/&lt;data&gt; &lt;palazzo&gt; -
        &lt;indirizzo&gt;/</code> con le sette cartelle, la scheda del lavoro e la checklist dei documenti.</p>
      <datalist id="arch-nomi-m">${nomi.map(n => `<option value="${U.esc(n)}">`).join('')}</datalist>
      <div class="griglia g2">
        <div class="campo"><label>Cliente</label>
          <input type="text" id="ap-cliente" list="arch-nomi-m" value="${U.esc(pre.cliente||'')}"
            placeholder="Studio Rossi Amministrazioni"></div>
        <div class="campo"><label>Palazzo (facoltativo)</label>
          <input type="text" id="ap-palazzo" value="${U.esc(pre.palazzo||'')}"
            placeholder="Cond. Parco Margherita"></div>
      </div>
      <div class="campo"><label>Indirizzo del palazzo</label>
        <input type="text" id="ap-indirizzo" autocomplete="off" value="${U.esc(pre.indirizzo || pre.cantiere || '')}"
          placeholder="Cerca su Google Maps: via, civico e comune" oninput="Archivio.cercaIndirizzo(this.value)">
        <div id="ap-risultati"></div>
        <span class="aiuto" id="ap-scelto">Scegli il risultato giusto: l’indirizzo verificato dà il nome
          alla cartella e alle foto senza GPS.</span></div>
      <div class="griglia g2">
        <div class="campo"><label>Data della richiesta</label>
          <input type="date" id="ap-data" value="${pre.data || U.oggi()}"></div>
        <div class="campo"><label>Importo stimato (facoltativo)</label>
          <input type="text" id="ap-importo" placeholder="es. 18000"></div>
      </div>
      <div class="azioni"><button class="b primario" onclick="Archivio.creaPratica()">Apri la pratica</button></div>`);
  },

  cercaIndirizzo(testo){
    this.luogoScelto = null;
    const q = testo.trim(), box = document.getElementById('ap-risultati');
    clearTimeout(this.attesaRicerca);
    if(q.length < 4){ box.innerHTML = ''; return; }
    this.attesaRicerca = setTimeout(async () => {
      const r = await API.get('/luoghi/cerca?q=' + encodeURIComponent(q));
      const campo = document.getElementById('ap-indirizzo');
      if(!campo || campo.value.trim() !== q) return;
      this.risultatiLuoghi = (r.luoghi || []).slice(0, 5);
      box.innerHTML = this.risultatiLuoghi.map((l, i) => `
        <div class="ap-risultato" onclick="Archivio.scegliIndirizzo(${i})">
          <b>${U.esc(l.nome || '')}</b><br><small>${U.esc(l.indirizzo || '')}</small></div>`).join('') ||
        '<small style="color:var(--tenue)">Nessun risultato su Google Maps</small>';
    }, 350);
  },

  scegliIndirizzo(i){
    const l = this.risultatiLuoghi[i];
    this.luogoScelto = l;
    document.getElementById('ap-indirizzo').value = l.indirizzo || l.nome;
    document.getElementById('ap-risultati').innerHTML = '';
    document.getElementById('ap-scelto').textContent = '📍 Indirizzo verificato su Google Maps';
  },

  async creaPratica(){
    const v = id => document.getElementById(id).value.trim();
    const cliente = v('ap-cliente'), palazzo = v('ap-palazzo'), indirizzo = v('ap-indirizzo');
    if(!cliente || !indirizzo) return avviso('Servono il cliente e l’indirizzo del palazzo', 'err');
    if(!this.luogoScelto &&
       !confirm('L’indirizzo non è stato scelto da Google Maps: aprire comunque la pratica?')) return;
    const imp = v('ap-importo');
    const importo = imp ? Number(imp.replace(/\./g, '').replace(',', '.')) : null;
    if(imp && isNaN(importo)) return avviso('Importo non valido', 'err');
    const cl = (STATO.clienti || []).find(c => c.nome === cliente);
    const l = this.luogoScelto;
    const r = await API.post('/archivio/pratica', {cliente, palazzo, indirizzo, data: v('ap-data'),
      importo, clienteId: cl ? cl.id : null,
      luogo: l ? {indirizzo: l.indirizzo, lat: l.lat, lng: l.lng, placeId: l.placeId} : null});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale();
    avviso(r.esistente ? 'La pratica esisteva già' : 'Pratica aperta', 'ok');
    this.vista = 'pratiche'; vaiA('archivio');
  },

  nuovoCliente(){
    const nomi = this.nomiClienti();
    modale(`<h3>Crea le cartelle di un cliente</h3>
      <p style="font-size:14px;color:var(--tenue)">Crea <code>01_CLIENTI/&lt;nome&gt;/</code>
        con <code>_RAW/</code>, <code>Anagrafica/</code> e <code>Comunicazioni/</code>. Le
        pratiche si aprono a parte, quando arriva una richiesta.</p>
      <datalist id="arch-nomi-c">${nomi.map(n => `<option value="${U.esc(n)}">`).join('')}</datalist>
      <div class="campo"><label>Nome del cliente</label>
        <input type="text" id="ac-nome" list="arch-nomi-c" placeholder="Studio Rossi Amministrazioni"></div>
      <div class="azioni"><button class="b primario" onclick="Archivio.creaCliente()">Crea</button></div>`);
  },

  async creaCliente(){
    const nome = document.getElementById('ac-nome').value.trim();
    if(!nome) return avviso('Nome mancante', 'err');
    const r = await API.post('/archivio/cliente', {nome});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); avviso('Cartelle create', 'ok'); vaiA('archivio');
  },

  /* -------------------------- registro ------------------------ */
  async corpoRegistro(){
    const r = await API.get('/archivio/log?limite=150');
    this.log = r.voci || [];
    if(!this.log.length) return '<div class="vuoto-msg">Nessuno spostamento registrato.</div>';
    const base = this.stato.cartella;
    return `
      <h2>Registro degli spostamenti</h2>
      <p style="color:var(--tenue);font-size:14px;margin-top:-6px">
        Ogni riga dice da dove veniva il file e dove è finito. «Annulla» lo riporta
        esattamente dov'era, con il nome che aveva.</p>
      <div class="tab-scroll"><table class="tabdati"><thead><tr>
        <th>Quando</th><th>File</th><th>Destinazione</th><th></th></tr></thead><tbody>
        ${this.log.map(v => `<tr>
          <td><small>${U.esc((v.quando||'').replace('T',' ').slice(0,16))}</small></td>
          <td><small>${U.esc(v.nome_originale || '')}
            ${v.annullato ? '<br><span class="tag semiattivo">annullamento</span>' : ''}
            ${v.tipo === 'pratica' || v.tipo === 'ottimizzazione' ?
              '<br><span class="tag neutro">' + v.tipo + '</span>' : ''}</small></td>
          <td><small class="mono" style="font-size:11.5px">${U.esc((v.a||'').replace(base,'…'))}</small></td>
          <td>${!v.annullato && v.da ? `<button class="b piccolo"
            onclick="Archivio.annulla(${jsq(v.a)})">Annulla</button>` : ''}</td>
        </tr>`).join('')}
      </tbody></table></div>`;
  },

  async annulla(percorso){
    if(!confirm('Riportare il file dov’era?')) return;
    const r = await API.post('/archivio/annulla', {percorso});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Ripristinato', 'ok'); vaiA('archivio');
  }
};
