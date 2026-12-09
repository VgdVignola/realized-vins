/* Moduli di creazione: Proposte, Locandine, Note markdown, Impostazioni */

/* ---------- foglio di stile condiviso dai documenti stampabili ---------- */
const STILE_DOC = `
<style>
@page{size:A4;margin:14mm 15mm}
*{box-sizing:border-box}
body{font-family:-apple-system,"Helvetica Neue",Arial,sans-serif;color:#16233d;
  font-size:11pt;line-height:1.55;margin:0}
.testata{background:#0A2A66;color:#fff;padding:16px 20px;border-radius:8px;
  display:flex;justify-content:space-between;align-items:flex-start;gap:16px}
.testata .marchio{font-size:19pt;font-weight:800;letter-spacing:2px;color:#F2E33C}
.testata .claim{font-size:8.5pt;color:#b9c6e0;letter-spacing:.5px;margin-top:2px}
.testata .rif{font-size:9pt;text-align:right;color:#dbe4f5}
h1{font-size:16pt;color:#0A2A66;margin:22px 0 4px}
h2{font-size:12pt;color:#0A2A66;margin:20px 0 8px;padding-left:9px;border-left:4px solid #F2E33C}
h3{font-size:10.5pt;color:#071c45;margin:14px 0 5px}
p{margin:0 0 8px}
table{width:100%;border-collapse:collapse;margin:10px 0;font-size:9.5pt}
th,td{border:1px solid #dfe4ee;padding:6px 9px;text-align:left;vertical-align:top}
th{background:#0A2A66;color:#fff;font-size:8.5pt;text-transform:uppercase;letter-spacing:.4px}
tbody tr:nth-child(even){background:#f8fafd}
.num{text-align:right}
.riquadro{border:1px solid #dfe4ee;border-radius:7px;padding:11px 14px;margin:11px 0;background:#f8fafd}
.riquadro.giallo{background:#fffceb;border-color:#f0dd7a}
.riquadro .tit{font-size:8pt;font-weight:800;text-transform:uppercase;letter-spacing:1px;
  color:#0A2A66;margin-bottom:5px}
ol,ul{margin:0 0 9px;padding-left:19px}
li{margin-bottom:3px}
.totale{background:#0A2A66;color:#fff;padding:12px 16px;border-radius:8px;
  display:flex;justify-content:space-between;align-items:center;margin:14px 0;font-size:13pt}
.totale b{font-size:17pt;color:#F2E33C}
.firme{display:flex;gap:30px;margin-top:26px}
.firme div{flex:1;border-top:1px solid #16233d;padding-top:5px;font-size:8.5pt;color:#5b6880}
.pie{margin-top:22px;padding-top:9px;border-top:1px solid #dfe4ee;font-size:8pt;color:#5b6880;
  display:flex;justify-content:space-between}
.vantaggi li{margin-bottom:4px}
</style>`;

/* ==================================================================
   PROPOSTE COMMERCIALI
   ================================================================== */
const Proposte = {
  bozza:null,

  render(){
    const p = STATO.proposte.slice().sort((a,b) =>
      new Date(b.creata || 0) - new Date(a.creata || 0));
    const stati = {bozza:'Bozza', inviata:'Inviata', trattativa:'In trattativa',
                   chiusa:'Chiusa', persa:'Persa'};
    return `
      <h1>Proposte commerciali</h1>
      <p class="occhiello">Costruisci l’offerta, poi mandala su WhatsApp, per mail o
        generane il PDF. Le condizioni di pagamento si compilano da sole in base alla fascia
        di importo del capitolo 6.</p>
      <div class="azioni">
        <button class="b primario" onclick="Proposte.nuova()">+ Nuova proposta</button>
        <button class="b" onclick="Locandine.render&&vaiA('locandine')">Materiale promozionale</button>
      </div>
      ${p.length ? `<div class="tab-scroll"><table class="tabdati"><thead><tr>
        <th>Cliente / cantiere</th><th>Lavorazione</th><th class="num">Importo</th>
        <th>Stato</th><th>Creata</th><th></th></tr></thead><tbody>
        ${p.map(x => `<tr>
          <td><strong>${U.esc(x.cliente || '—')}</strong>
            ${x.condominio ? '<br><small style="color:var(--tenue)">' + U.esc(x.condominio) + '</small>' : ''}</td>
          <td><small>${U.esc(x.lavorazioneNome || '')}</small></td>
          <td class="num">${U.euro(x.importo)}</td>
          <td><select class="mono" style="font-size:12px;padding:4px"
                onchange="Proposte.cambiaStato('${x.id}',this.value)">
              ${Object.keys(stati).map(k => `<option value="${k}" ${x.stato===k?'selected':''}>${stati[k]}</option>`).join('')}
            </select></td>
          <td><small>${U.data(x.creata)}</small></td>
          <td style="white-space:nowrap">
            <button class="b piccolo" onclick="Proposte.apri('${x.id}')">Apri</button></td>
        </tr>`).join('')}</tbody></table></div>` :
      '<div class="vuoto-msg">Nessuna proposta. Creane una: serve un cliente, un cantiere e un importo.</div>'}
    `;
  },

  async cambiaStato(id, stato){
    const p = STATO.proposte.find(x => x.id === id);
    p.stato = stato;
    if(stato === 'chiusa' && !p.dataChiusura) p.dataChiusura = U.oggi();
    await API.post('/proposte', {proposte: STATO.proposte});
    avviso('Stato aggiornato', 'ok');
  },

  nuova(idCliente){
    const c = idCliente ? STATO.clienti.find(x => x.id === idCliente) : null;
    this.bozza = {id:U.id(), stato:'bozza', creata:U.oggi(), dataRichiesta:U.oggi(),
      clienteId: idCliente || '', cliente: c ? c.nome : '', condominio:'',
      lavorazione:'ripristino-tinteggio', misure:'', importo:0, costi:0,
      problematica:'', note:'', vantaggi: REGOLE.vantaggi.slice(0,5), tappe:{}};
    vaiA('proposta-editor');
  },

  apri(id){
    this.bozza = JSON.parse(JSON.stringify(STATO.proposte.find(x => x.id === id)));
    vaiA('proposta-editor');
  },

  editor(){
    const b = this.bozza;
    if(!b){ this.nuova(); return ''; }
    const pag = REGOLE.pagamento(b.importo);
    const liv = (STATO.config.profilo || {}).livello || 'junior';
    const comp = REGOLE.compenso(b.importo, b.costi, liv);
    return `
      <h1>${b.cliente ? 'Proposta · ' + U.esc(b.cliente) : 'Nuova proposta'}</h1>
      <p class="occhiello">I campi a sinistra costruiscono il documento. Le condizioni di
        pagamento e il compenso si aggiornano da soli.</p>

      <div class="scheda">
        <h3>Destinatario e cantiere</h3>
        <div class="griglia g2">
          <div class="campo"><label>Cliente</label>
            <select id="p-clienteId" onchange="Proposte.scegliCliente(this.value)">
              <option value="">— scrivi il nome a mano —</option>
              ${STATO.clienti.map(c => `<option value="${c.id}" ${b.clienteId===c.id?'selected':''}>${U.esc(c.nome)}</option>`).join('')}
            </select></div>
          <div class="campo"><label>Nome sul documento</label>
            <input type="text" id="p-cliente" value="${U.esc(b.cliente)}" oninput="Proposte.campo('cliente',this.value)"></div>
          <div class="campo"><label>Condominio / indirizzo cantiere</label>
            <input type="text" id="p-condominio" value="${U.esc(b.condominio)}"
              placeholder="Cond. Via Libertà 120" oninput="Proposte.campo('condominio',this.value)"></div>
          <div class="campo"><label>Data della richiesta</label>
            <input type="date" id="p-dataRichiesta" value="${b.dataRichiesta}"
              onchange="Proposte.campo('dataRichiesta',this.value)">
            <span class="aiuto">da qui partono le scadenze: 12 ore, 3 giorni, 7 giorni</span></div>
        </div>
      </div>

      <div class="scheda">
        <h3>Lavorazione</h3>
        <div class="campo"><label>Ciclo di lavorazione</label>
          <select id="p-lavorazione" onchange="Proposte.campo('lavorazione',this.value)">
            ${REGOLE.lavorazioni.map(l => `<option value="${l.id}" ${b.lavorazione===l.id?'selected':''}>${l.nome}</option>`).join('')}
          </select></div>
        <div class="griglia g2" style="margin-top:12px">
          <div class="campo"><label>Problematica riscontrata</label>
            <textarea id="p-problematica" placeholder="Infiltrazioni negli appartamenti dell’ultimo piano dovute a impermeabilizzazione ammalorata del cornicione…"
              oninput="Proposte.campo('problematica',this.value)">${U.esc(b.problematica)}</textarea>
            <span class="aiuto">è la parte che il cliente riconosce come <em>sua</em>: scrivila con le sue parole</span></div>
          <div class="campo"><label>Misure e quantità</label>
            <textarea id="p-misure" placeholder="30 ml di cornicione lato strada, altezza 18 m, 6 piani…"
              oninput="Proposte.campo('misure',this.value)">${U.esc(b.misure)}</textarea></div>
        </div>
      </div>

      <div class="scheda">
        <h3>Economia della commessa</h3>
        <div class="griglia g3">
          <div class="campo"><label>Importo offerto €</label>
            <input type="number" id="p-importo" min="0" step="100" value="${b.importo}"
              oninput="Proposte.campo('importo',Number(this.value))"></div>
          <div class="campo"><label>Costi stimati €</label>
            <input type="number" id="p-costi" min="0" step="100" value="${b.costi}"
              oninput="Proposte.campo('costi',Number(this.value))">
            <span class="aiuto">serve solo a te, non finisce nel documento</span></div>
          <div class="campo"><label>Livello</label>
            <input type="text" value="${liv === 'senior' ? 'Senior' : 'Junior'}" disabled>
            <span class="aiuto">si cambia in Impostazioni</span></div>
        </div>
        <div class="box ${comp.sopraSoglia ? 'verde' : 'rosso'}" style="margin-top:14px">
          <div class="tit">Marginalità e compenso</div>
          <p>MLC <strong>${U.euro(comp.mlc)}</strong> — pari al
            <strong>${(comp.pctMlc*100).toFixed(1)}%</strong>.
            ${comp.sopraSoglia ?
              'Sopra la soglia del 55%: quota ' + (comp.quota*100) + '%.' :
              '<strong>Sotto la soglia del 55%</strong> richiesta dal mansionario: quota ridotta al ' + (comp.quota*100) + '%. Rivedi il prezzo o i costi.'}
            Compenso a incasso pieno: <strong>${U.euro2(comp.premio)}</strong>.</p>
        </div>
        <div class="box blu">
          <div class="tit">Condizioni di pagamento — ${U.esc(pag.documento)}</div>
          <table class="tabdati" style="margin:8px 0"><tbody>
            ${pag.rate.map(r => `<tr><td>${U.esc(r.voce)}</td>
              <td class="num">${r.pct}%</td>
              <td class="num">${U.euro(b.importo * r.pct / 100)}</td></tr>`).join('')}
          </tbody></table>
          <p style="font-size:13.5px">${U.esc(pag.nota)}</p>
        </div>
      </div>

      <div class="scheda">
        <h3>Vantaggi da evidenziare</h3>
        <p style="font-size:14px;color:var(--tenue)">Scegli quelli che rispondono alla
          problematica di <em>questo</em> cliente, non tutti.</p>
        ${REGOLE.vantaggi.map((v,i) => `<label style="display:flex;gap:9px;padding:5px 0;font-size:14.5px">
          <input type="checkbox" ${b.vantaggi.includes(v)?'checked':''}
            onchange="Proposte.vantaggio(${i},this.checked)"><span>${U.esc(v)}</span></label>`).join('')}
      </div>

      ${IA.pannello('proposta', 'Fai scrivere all’IA la descrizione tecnica e la lettera di accompagnamento, partendo dai dati qui sopra')}

      <div class="azioni">
        <button class="b primario" onclick="Proposte.salva()">Salva proposta</button>
        <button class="b giallo" onclick="Proposte.anteprima()">Anteprima documento</button>
        <button class="b" onclick="Proposte.pdf()">Genera PDF</button>
        <button class="b" onclick="Proposte.whatsapp()">Invia su WhatsApp</button>
        <button class="b" onclick="Proposte.mail()">Invia per mail</button>
        <button class="b fantasma" onclick="vaiA('proposte')">← Torna all’elenco</button>
      </div>
      <div id="p-anteprima"></div>
    `;
  },

  campo(k, v){
    this.bozza[k] = v;
    if(k === 'importo' || k === 'costi'){
      clearTimeout(this._t);
      this._t = setTimeout(() => {
        const foc = document.activeElement && document.activeElement.id;
        vaiA('proposta-editor');
        if(foc){ const e = document.getElementById(foc); if(e){ e.focus(); e.selectionStart = e.value.length; } }
      }, 600);
    }
  },
  vantaggio(i, on){
    const v = REGOLE.vantaggi[i];
    if(on){ if(!this.bozza.vantaggi.includes(v)) this.bozza.vantaggi.push(v); }
    else this.bozza.vantaggi = this.bozza.vantaggi.filter(x => x !== v);
  },
  scegliCliente(id){
    const c = STATO.clienti.find(x => x.id === id);
    this.bozza.clienteId = id;
    if(c){ this.bozza.cliente = c.nome; document.getElementById('p-cliente').value = c.nome; }
  },

  async salva(){
    const b = this.bozza;
    b.lavorazioneNome = (REGOLE.lavorazioni.find(l => l.id === b.lavorazione) || {}).nome || '';
    const i = STATO.proposte.findIndex(x => x.id === b.id);
    if(i >= 0) STATO.proposte[i] = b; else STATO.proposte.push(b);
    await API.post('/proposte', {proposte: STATO.proposte});
    avviso('Proposta salvata', 'ok');
  },

  /* ------------------------ documento ------------------------ */
  documento(){
    const b = this.bozza;
    const lav = REGOLE.lavorazioni.find(l => l.id === b.lavorazione) || {nome:'', fasi:[]};
    const pag = REGOLE.pagamento(b.importo);
    const prof = STATO.config.profilo || {};
    const prot = 'ACR-' + new Date().getFullYear() + '-' + b.id.slice(-5).toUpperCase();
    const fasi = (b.fasiIA && b.fasiIA.length) ? b.fasiIA : lav.fasi;

    return `<!doctype html><html lang="it"><head><meta charset="utf-8">
      <title>Offerta ${U.esc(b.condominio || b.cliente)}</title>${STILE_DOC}</head><body>
      <div class="testata">
        <div><div class="marchio">REALIZED</div>
          <div class="claim">RIPRISTINO SISTEMI REALIZED · ISO 9001 · ISO 45001</div></div>
        <div class="rif">Protocollo ${prot}<br>${U.data(U.oggi())}</div>
      </div>

      <h1>Offerta economica</h1>
      <table><tbody>
        <tr><th style="width:32%">Spett.le</th><td>${U.esc(b.cliente || '')}</td></tr>
        <tr><th>Cantiere</th><td>${U.esc(b.condominio || '')}</td></tr>
        <tr><th>Oggetto</th><td>${U.esc(lav.nome)}</td></tr>
        <tr><th>Referente</th><td>${U.esc(prof.nome || '')}${prof.ruolo ? ' — ' + U.esc(prof.ruolo) : ''}
          ${prof.telefono ? '<br>' + U.esc(prof.telefono) : ''}${prof.email ? ' · ' + U.esc(prof.email) : ''}</td></tr>
      </tbody></table>

      ${b.problematica ? `<h2>Problematica riscontrata</h2><p>${U.esc(b.problematica).replace(/\n/g,'<br>')}</p>` : ''}
      ${b.misure ? `<div class="riquadro"><div class="tit">Rilievo</div>
        <p>${U.esc(b.misure).replace(/\n/g,'<br>')}</p></div>` : ''}

      <h2>Soluzione proposta e fasi operative</h2>
      ${b.descrizioneIA ? '<p>' + U.esc(b.descrizioneIA).replace(/\n/g,'<br>') + '</p>' : ''}
      ${fasi.length ? '<ol>' + fasi.map(f => '<li>' + U.esc(f) + '</li>').join('') + '</ol>' : ''}

      ${b.vantaggi.length ? `<h2>Perché la doppia fune</h2>
        <ul class="vantaggi">${b.vantaggi.map(v => '<li>' + U.esc(v) + '</li>').join('')}</ul>` : ''}

      <div class="totale"><span>Importo dei lavori, IVA esclusa</span><b>${U.euro2(b.importo)}</b></div>

      <h2>Condizioni di pagamento</h2>
      <table><thead><tr><th>Voce</th><th class="num">%</th><th class="num">Importo</th></tr></thead>
        <tbody>${pag.rate.map(r => `<tr><td>${U.esc(r.voce)}</td>
          <td class="num">${r.pct}%</td><td class="num">${U.euro2(b.importo * r.pct / 100)}</td></tr>`).join('')}
        </tbody></table>
      <div class="riquadro giallo"><div class="tit">Documento contrattuale</div>
        <p>${U.esc(pag.documento)}. ${U.esc(pag.nota)}</p></div>

      <div class="riquadro"><div class="tit">Verifica preliminare di fattibilità e valutazione dei rischi</div>
        <p>I lavori saranno eseguiti con sistemi di accesso e posizionamento mediante funi
        conformi al D.Lgs. 235/2003 e al D.Lgs. 81/08 Titolo IV, da operatori formati e
        certificati. In caso di accettazione dell’offerta, su richiesta del committente
        verrà consegnata la <strong>Valutazione del Rischio</strong> per lavori in
        sospensione, allegato del Piano Operativo di Sicurezza (POS).</p></div>

      ${b.note ? `<h2>Note</h2><p>${U.esc(b.note).replace(/\n/g,'<br>')}</p>` : ''}

      <div class="firme"><div>Il Committente — data e firma</div>
        <div>Realized — ${U.esc(prof.nome || 'il Consulente Tecnico Commerciale')}</div></div>

      <div class="pie"><span>Offerta ${prot} · valida 30 giorni</span>
        <span>Documento conforme al sistema qualità ISO 9001</span></div>
      </body></html>`;
  },

  anteprima(){
    const d = document.getElementById('p-anteprima');
    d.innerHTML = `<h2>Anteprima</h2><div class="anteprima">
      <div class="barra-a"><span>Documento generato — è quello che finisce nel PDF</span>
        <button class="b piccolo" onclick="Proposte.stampa()">Stampa</button></div>
      <iframe id="p-iframe"></iframe></div>`;
    const f = document.getElementById('p-iframe');
    f.srcdoc = this.documento();
    d.scrollIntoView({behavior:'smooth'});
  },

  stampa(){
    const w = window.open('', '_blank');
    w.document.write(this.documento()); w.document.close();
    setTimeout(() => w.print(), 400);
  },

  async pdf(){
    const b = this.bozza;
    const nome = 'Offerta ' + (b.condominio || b.cliente || 'senza-nome') + ' ' + U.oggi();
    avviso('Genero il PDF…');
    const r = await API.post('/pdf', {html:this.documento(), nome, cartella:'proposte'});
    if(r.errore) return avviso(r.errore, 'err');
    b.pdf = r.percorso;
    await this.salva();
    modale(`<h3>PDF generato</h3>
      <p>Salvato in:</p><p class="mono" style="background:#fff;padding:11px;border-radius:8px;
        border:1px solid var(--bordo);word-break:break-all">${U.esc(r.percorso)}</p>
      <p style="color:var(--tenue);font-size:13.5px">Motore: ${U.esc(r.motore)}.
        Da qui puoi allegarlo alla mail o inviarlo su WhatsApp dal telefono.</p>
      <div class="azioni">
        <button class="b primario" onclick="API.post('/apri',{percorso:'${U.esc(r.percorso)}'});chiudiModale()">Apri il PDF</button>
        <button class="b" onclick="API.post('/apri',{percorso:'${U.esc(r.percorso)}',rivela:true});chiudiModale()">Mostra nel Finder</button>
      </div>`);
  },

  testoBreve(){
    const b = this.bozza;
    const prof = STATO.config.profilo || {};
    const lav = REGOLE.lavorazioni.find(l => l.id === b.lavorazione) || {nome:''};
    return `Gentile ${b.cliente || 'Amministratore'},
come da accordi le trasmetto il preventivo per ${b.condominio || 'il cantiere'}.

Intervento: ${lav.nome}
Importo: ${U.euro2(b.importo)} + IVA
${b.problematica ? '\nProblematica rilevata: ' + b.problematica + '\n' : ''}
Resto a sua completa disposizione per qualsiasi dubbio o chiarimento in merito e le confermo la mia disponibilità a presidiare l'assemblea di condominio qualora fosse necessario.

Attendo suoi aggiornamenti. Grazie.
Buon lavoro.

${prof.nome || ''}${prof.ruolo ? '\n' + prof.ruolo : ''}${prof.telefono ? '\n' + prof.telefono : ''}
Realized`;
  },

  whatsapp(){
    const b = this.bozza;
    const c = STATO.clienti.find(x => x.id === b.clienteId);
    const testo = this.testoBreve();
    if(c && c.telefono){
      window.open('https://wa.me/' + U.telPulito(c.telefono) + '?text=' + encodeURIComponent(testo), '_blank');
    } else {
      modale(`<h3>Invio su WhatsApp</h3>
        <p>Questo cliente non ha un numero salvato. Inseriscilo qui oppure copia il testo.</p>
        <div class="campo"><label>Numero</label><input type="tel" id="wa-num" placeholder="333 1234567"></div>
        <textarea class="mono" id="wa-testo" style="min-height:220px;margin-top:12px">${U.esc(testo)}</textarea>
        <div class="azioni">
          <button class="b primario" onclick="window.open('https://wa.me/'+U.telPulito(document.getElementById('wa-num').value)+'?text='+encodeURIComponent(document.getElementById('wa-testo').value),'_blank')">Apri WhatsApp</button>
          <button class="b" onclick="U.copia(document.getElementById('wa-testo').value)">Copia testo</button>
        </div>`);
    }
  },

  mail(){
    const b = this.bozza;
    const c = STATO.clienti.find(x => x.id === b.clienteId);
    const ogg = 'Preventivo ' + (b.condominio || '');
    const testo = this.testoBreve();
    modale(`<h3>Invio per mail</h3>
      <div class="box giallo"><p>Il mansionario chiede di consegnare il preventivo
        <strong>a mano</strong>: la mail fa perdere l’occasione di gestire le obiezioni a caldo
        e di prendere altre richieste. Usala solo se non è proprio possibile incontrarlo,
        e telefona subito dopo per commentarlo insieme.</p></div>
      <div class="campo"><label>Destinatario</label>
        <input type="email" id="m-a" value="${U.esc(c ? (c.email || '') : '')}"></div>
      <div class="campo" style="margin-top:11px"><label>Oggetto</label>
        <input type="text" id="m-ogg" value="${U.esc(ogg)}"></div>
      <textarea class="mono" id="m-testo" style="min-height:260px;margin-top:11px">${U.esc(testo)}</textarea>
      <p style="font-size:13px;color:var(--tenue);margin-top:9px">
        Il PDF va allegato a mano: genera prima il PDF, poi trascinalo nella mail.</p>
      <div class="azioni">
        <button class="b primario" onclick="Proposte.apriMail()">Apri nel client di posta</button>
        <button class="b" onclick="U.copia(document.getElementById('m-testo').value)">Copia testo</button>
        <button class="b" onclick="Proposte.pdf()">Genera PDF da allegare</button>
      </div>`);
  },

  apriMail(){
    const a = document.getElementById('m-a').value;
    location.href = 'mailto:' + encodeURIComponent(a) +
      '?subject=' + encodeURIComponent(document.getElementById('m-ogg').value) +
      '&body=' + encodeURIComponent(document.getElementById('m-testo').value);
  }
};


/* ==================================================================
   MATERIALE PROMOZIONALE
   ================================================================== */
const Locandine = {
  tipo:'assemblea',
  dati:{},

  modelli:{
    assemblea:{
      nome:'Avviso ai condomini — offerta balconi',
      fonte:'Capitolo 7 · “Organizziamo noi l’assemblea”',
      campi:[
        {k:'condominio', l:'Condominio', v:'Condominio Via Libertà 120'},
        {k:'data', l:'Data dell’incontro', v:''},
        {k:'ora', l:'Ora', v:'18:30'},
        {k:'luogo', l:'Luogo', v:'Androne del condominio'},
        {k:'sconto', l:'Sconto applicato', v:'20%'},
        {k:'minimo', l:'Numero minimo di balconi per colonna', v:'4'},
        {k:'referente', l:'Referente', v:''},
        {k:'telefono', l:'Telefono', v:''}
      ]
    },
    cantiere:{
      nome:'Avviso in bacheca — sopralluoghi in cantiere',
      fonte:'Capitolo 7 · azione per i privati dopo una diffida',
      campi:[
        {k:'condominio', l:'Condominio', v:'Condominio Via Libertà 120'},
        {k:'data1', l:'Primo appuntamento', v:''},
        {k:'data2', l:'Secondo appuntamento', v:''},
        {k:'fascia', l:'Fascia oraria', v:'dalle 16:00 alle 19:00'},
        {k:'referente', l:'Referente', v:''},
        {k:'telefono', l:'Telefono', v:''}
      ]
    },
    volantino:{
      nome:'Volantino servizi',
      fonte:'Capitolo 1 · vantaggi della doppia fune',
      campi:[
        {k:'titolo', l:'Titolo', v:'Lavori in facciata senza ponteggio'},
        {k:'sottotitolo', l:'Sottotitolo', v:'ripristino dei sistemi realized'},
        {k:'zona', l:'Zona servita', v:''},
        {k:'referente', l:'Referente', v:''},
        {k:'telefono', l:'Telefono', v:''},
        {k:'email', l:'Email', v:''}
      ]
    }
  },

  render(){
    const prof = STATO.config.profilo || {};
    const m = this.modelli[this.tipo];
    if(!Object.keys(this.dati).length || this.dati.__tipo !== this.tipo){
      this.dati = {__tipo:this.tipo};
      m.campi.forEach(c => {
        this.dati[c.k] = c.v ||
          (c.k === 'referente' ? (prof.nome || '') :
           c.k === 'telefono'  ? (prof.telefono || '') :
           c.k === 'email'     ? (prof.email || '') : '');
      });
    }
    return `
      <h1>Materiale promozionale</h1>
      <p class="occhiello">Locandine e avvisi pronti da stampare, costruiti sulle azioni
        vincenti del capitolo 7.</p>

      <div class="campo" style="max-width:520px">
        <label>Tipo di materiale</label>
        <select onchange="Locandine.cambia(this.value)">
          ${Object.keys(this.modelli).map(k =>
            `<option value="${k}" ${this.tipo===k?'selected':''}>${this.modelli[k].nome}</option>`).join('')}
        </select>
        <span class="aiuto">${U.esc(m.fonte)}</span>
      </div>

      <div class="scheda">
        <h3>Contenuti</h3>
        <div class="griglia g2">
          ${m.campi.map(c => `<div class="campo"><label>${U.esc(c.l)}</label>
            <input type="text" value="${U.esc(this.dati[c.k] || '')}"
              oninput="Locandine.campo('${c.k}',this.value)"></div>`).join('')}
        </div>
      </div>

      <div class="azioni">
        <button class="b giallo" onclick="Locandine.aggiorna()">Aggiorna anteprima</button>
        <button class="b primario" onclick="Locandine.pdf()">Genera PDF</button>
        <button class="b" onclick="Locandine.stampa()">Stampa</button>
      </div>

      <div class="anteprima"><div class="barra-a"><span>Anteprima A4</span></div>
        <iframe id="l-iframe" style="height:900px"></iframe></div>
    `;
  },

  cambia(t){ this.tipo = t; this.dati = {}; vaiA('locandine'); },
  campo(k, v){ this.dati[k] = v; clearTimeout(this._t);
    this._t = setTimeout(() => this.aggiorna(), 500); },
  aggiorna(){ const f = document.getElementById('l-iframe'); if(f) f.srcdoc = this.documento(); },

  documento(){
    const d = this.dati;
    const base = `<!doctype html><html lang="it"><head><meta charset="utf-8">${STILE_DOC}
      <style>
        body{padding:0}
        .foglio{display:block}
        .cap{background:#0A2A66;color:#fff;padding:20px 30px;text-align:center}
        .cap .marchio{font-size:26pt;font-weight:800;letter-spacing:4px;color:#F2E33C}
        .cap .claim{font-size:10pt;color:#b9c6e0;letter-spacing:1.5px;margin-top:5px}
        .corpo{padding:22px 30px 10px}
        .mega{font-size:24pt;font-weight:800;color:#0A2A66;line-height:1.15;margin:0 0 12px;text-align:center}
        .sotto{font-size:13pt;color:#5b6880;text-align:center;margin-bottom:20px}
        .fascia{background:#F2E33C;color:#0A2A66;padding:13px 20px;border-radius:10px;
          text-align:center;font-size:14pt;font-weight:800;margin:11px 0;line-height:1.32}
        .dati{font-size:13pt;line-height:2;text-align:center;margin:22px 0}
        .dati b{color:#0A2A66}
        .punti{list-style:none;padding:0;margin:12px 0}
        .punti li{padding:7px 0 7px 30px;position:relative;font-size:11pt;border-bottom:1px solid #dfe4ee}
        .punti li:before{content:"✓";position:absolute;left:4px;color:#0A2A66;font-weight:800;font-size:14pt}
        .contatto{background:#0A2A66;color:#fff;padding:16px 24px;text-align:center;
          border-radius:0 0 8px 8px;page-break-inside:avoid;break-inside:avoid}
        .contatto .nome{font-size:13pt;font-weight:700;color:#F2E33C}
        .contatto .rec{font-size:11.5pt;color:#fff}
        .nota{font-size:8.5pt;color:#5b6880;text-align:center;margin:9px 0 2px}
      </style></head><body><div class="foglio">
      <div class="cap"><div class="marchio">REALIZED</div>
        <div class="claim">RIPRISTINO SISTEMI REALIZED</div></div><div class="corpo">`;
    const piede = (extra) => `</div><div class="contatto">
        <span class="nome">${U.esc(d.referente || '')}</span>${d.telefono ?
          '<span class="rec"> &nbsp;·&nbsp; ' + U.esc(d.telefono) + '</span>' : ''}${d.email ?
          '<span class="rec"> &nbsp;·&nbsp; ' + U.esc(d.email) + '</span>' : ''}
      </div>${extra || ''}</div></body></html>`;

    if(this.tipo === 'assemblea'){
      return base + `
        <div class="mega">Rifacimento dei balconi<br>del vostro condominio</div>
        <div class="sotto">${U.esc(d.condominio || '')}</div>
        <div class="fascia">Incontro con i condomini<br>
          ${d.data ? U.data(d.data) : '____'} · ore ${U.esc(d.ora || '')}<br>
          <span style="font-size:11pt;font-weight:600">${U.esc(d.luogo || '')}</span></div>
        <p style="font-size:12pt;text-align:center">In occasione dei lavori già deliberati dal
          condominio, Realized mette a disposizione dei singoli proprietari un’offerta
          dedicata per il ripristino dei balconi privati.</p>
        <div class="fascia" style="background:#eef3fc;color:#0A2A66;font-size:13pt">
          Sconto del ${U.esc(d.sconto || '')} per interventi che riguardino
          almeno ${U.esc(d.minimo || '')} balconi per colonna</div>
        <ul class="punti">
          <li>Lavoriamo su corda: nessun ponteggio davanti alle vostre finestre</li>
          <li>Cantiere rapido: dove serve il suolo pubblico, solo l’area d’intervento e per pochi giorni</li>
          <li>Nessun rischio di intrusione in casa dal ponteggio</li>
          <li>Balconi e terrazzi restano accessibili durante i lavori</li>
          <li>Operatori certificati, materiali Kerakoll, azienda ISO 9001 e ISO 45001</li>
        </ul>
        <p class="nota">Una copia dell’offerta è stata lasciata nella vostra buca delle lettere.
          Chi non potesse presentarsi può contattare direttamente il referente.</p>
        ` + piede();
    }

    if(this.tipo === 'cantiere'){
      return base + `
        <div class="mega">Sopralluoghi gratuiti<br>per i balconi privati</div>
        <div class="sotto">${U.esc(d.condominio || '')}</div>
        <p style="font-size:12pt;text-align:center">Il nostro tecnico sarà presente in cantiere
          nei giorni indicati per effettuare i sopralluoghi sui balconi dei singoli proprietari
          e consegnare l’offerta dedicata.</p>
        <div class="fascia">
          ${d.data1 ? U.data(d.data1) : '____'}${d.data2 ? ' &nbsp;·&nbsp; ' + U.data(d.data2) : ''}<br>
          <span style="font-size:12pt">${U.esc(d.fascia || '')}</span></div>
        <ul class="punti">
          <li>Sopralluogo e preventivo senza impegno</li>
          <li>Valutazione dell’ammaloramento balcone per balcone</li>
          <li>Possibilità di sconto ulteriore dopo il sopralluogo individuale</li>
          <li>Intervento su corda: nessun ponteggio, cantiere rapido e poco ingombrante</li>
        </ul>
        <p class="nota">Chi non potesse essere presente negli orari indicati può telefonare
          per concordare un altro appuntamento.</p>
        ` + piede();
    }

    return base + `
      <div class="mega">${U.esc(d.titolo || '')}</div>
      <div class="sotto">${U.esc(d.sottotitolo || '')}</div>
      <ul class="punti">${REGOLE.vantaggi.slice(0,7).map(v =>
        '<li>' + U.esc(v) + '</li>').join('')}</ul>
      ${d.zona ? '<div class="fascia" style="background:#eef3fc;color:#0A2A66;font-size:13pt">Operativi in zona ' + U.esc(d.zona) + '</div>' : ''}
      <p class="nota">Messa in sicurezza · ripristino cornicioni e frontalini · rifacimento
        balconi · tinteggiature · cappotto termico · impermeabilizzazioni · pulizia gronde</p>
      ` + piede();
  },

  stampa(){
    const w = window.open('', '_blank');
    w.document.write(this.documento()); w.document.close();
    setTimeout(() => w.print(), 400);
  },

  async pdf(){
    const nome = this.modelli[this.tipo].nome + ' ' + U.oggi();
    avviso('Genero il PDF…');
    const r = await API.post('/pdf', {html:this.documento(), nome, cartella:'locandine'});
    if(r.errore) return avviso(r.errore, 'err');
    modale(`<h3>Locandina generata</h3>
      <p class="mono" style="background:#fff;padding:11px;border-radius:8px;
        border:1px solid var(--bordo);word-break:break-all">${U.esc(r.percorso)}</p>
      <div class="azioni">
        <button class="b primario" onclick="API.post('/apri',{percorso:'${U.esc(r.percorso)}'});chiudiModale()">Apri</button>
        <button class="b" onclick="API.post('/apri',{percorso:'${U.esc(r.percorso)}',rivela:true});chiudiModale()">Mostra nel Finder</button>
      </div>`);
  }
};


/* ==================================================================
   NOTE DI LAVORO (markdown)
   ================================================================== */
const Note = {
  file:[], aperto:null, contenuto:'', sporco:false,

  async render(){
    const r = await API.get('/md');
    this.file = r.file || [];
    const cartelle = {};
    this.file.forEach(f => {
      const parti = f.percorso.split('/');
      const c = parti.length > 1 ? parti[0] : '·';
      (cartelle[c] = cartelle[c] || []).push(f);
    });
    return `
      <h1>Note di lavoro</h1>
      <p class="occhiello">Un file markdown per ogni capitolo e sottocapitolo.
        La parte in alto è il riepilogo generato; sotto la riga
        <code>&lt;!-- generato: fine --&gt;</code> scrivi tu — e non viene mai sovrascritta.</p>
      <div class="split">
        <div class="albero">
          ${Object.keys(cartelle).sort().map(c => `
            <div class="cart">${U.esc(c.replace(/^\d+-/,'').replace(/-/g,' '))}</div>
            ${cartelle[c].map(f => `<div class="voce ${this.aperto===f.percorso?'sel':''}"
              onclick="Note.apri('${U.esc(f.percorso)}')">
              <span>${U.esc(f.percorso.split('/').pop().replace(/^\d+-/,'').replace(/\.md$/,'').replace(/-/g,' '))}</span>
              <small>${(f.byte/1024).toFixed(1)} kB</small></div>`).join('')}
          `).join('')}
        </div>
        <div>
          ${this.aperto ? `
            <div class="azioni" style="margin-top:0">
              <button class="b primario" onclick="Note.salva()">Salva</button>
              <button class="b" onclick="API.post('/apri',{percorso:'${U.esc(STATO.cartelle.md)}/${U.esc(this.aperto)}'})">Apri nell’editor di sistema</button>
              <span style="align-self:center;color:var(--tenue);font-size:13px" id="n-stato"></span>
            </div>
            <textarea class="editor" id="n-editor" oninput="Note.sporco=true"
              >${U.esc(this.contenuto)}</textarea>` :
            '<div class="vuoto-msg">Scegli un file a sinistra.<br><br>' +
            '<small>I file stanno in <code>' + U.esc(STATO.cartelle.md || 'md/') + '</code> — ' +
            'puoi aprirli anche con Obsidian o qualsiasi editor di testo.</small></div>'}
        </div>
      </div>`;
  },

  async apri(percorso){
    if(this.sporco && !confirm('Ci sono modifiche non salvate. Continuare?')) return;
    const r = await API.get('/md/leggi?percorso=' + encodeURIComponent(percorso));
    if(r.errore) return avviso(r.errore, 'err');
    this.aperto = percorso; this.contenuto = r.contenuto; this.sporco = false;
    vaiA('note');
  },

  async salva(){
    const t = document.getElementById('n-editor').value;
    const r = await API.post('/md/scrivi', {percorso:this.aperto, contenuto:t});
    if(r.errore) return avviso(r.errore, 'err');
    this.contenuto = t; this.sporco = false;
    document.getElementById('n-stato').textContent = 'salvato ' +
      new Date().toLocaleTimeString('it-IT');
    avviso('Note salvate', 'ok');
  }
};


/* ==================================================================
   IA — pannello riutilizzabile
   ================================================================== */
const IA = {
  pannello(contesto, descrizione){
    const disp = STATO.chiavi.gemini || STATO.chiavi.openrouter || STATO.chiavi.nvidia;
    if(!disp) return `<div class="box giallo"><div class="tit">Assistente IA non configurato</div>
      <p>Aggiungi una chiave Gemini o NVIDIA in
      <a href="#impostazioni" onclick="vaiA('impostazioni')">Impostazioni</a>
      per far scrivere i testi all’IA.</p></div>`;
    return `<div class="ia" data-ia="${contesto}">
      <div class="testa">
        <div><div class="titolo">Assistente</div>
          <div style="font-size:13.5px;color:var(--tenue);margin-top:3px">${U.esc(descrizione)}</div></div>
        <div style="display:flex;gap:8px;align-items:center">
          <select id="ia-motore">
            ${STATO.chiavi.gemini ? '<option value="gemini">Gemini</option>' : ''}
            ${STATO.chiavi.openrouter ? '<option value="openrouter">OpenRouter</option>' : ''}
            ${STATO.chiavi.nvidia ? '<option value="nvidia">NVIDIA</option>' : ''}
          </select>
          <button class="b primario" id="ia-vai" onclick="IA.genera('${contesto}')">Genera</button>
        </div>
      </div>
      <div class="esito" id="ia-esito"></div>
    </div>`;
  },

  prompt(contesto){
    if(contesto === 'proposta'){
      const b = Proposte.bozza;
      const lav = REGOLE.lavorazioni.find(l => l.id === b.lavorazione) || {nome:'', fasi:[]};
      return {
        sistema:'Sei un consulente tecnico commerciale di Realized, azienda italiana di ' +
          'ripristino dei sistemi realized. Scrivi in italiano, tono professionale e ' +
          'concreto, mai enfatico. Non inventare materiali, prezzi o certificazioni che non ' +
          'ti vengono forniti. Rivolgiti a un amministratore di condominio.',
        prompt:`Scrivi due testi separati dalla riga "---".

TESTO 1 — Descrizione della soluzione (massimo 120 parole): spiega come l'intervento risolve
la problematica indicata, collegando la causa all'effetto. Niente elenchi, solo prosa.

TESTO 2 — Lettera di accompagnamento per la consegna del preventivo (massimo 100 parole).

Dati:
- Cliente: ${b.cliente || 'amministratore'}
- Cantiere: ${b.condominio || 'non indicato'}
- Problematica riscontrata: ${b.problematica || 'non indicata'}
- Rilievo e misure: ${b.misure || 'non indicate'}
- Ciclo di lavorazione: ${lav.nome}
- Fasi tecniche previste: ${lav.fasi.join(' | ') || 'non indicate'}
- Importo: ${U.euro2(b.importo)} + IVA`
      };
    }
    return {sistema:'', prompt:''};
  },

  async genera(contesto){
    const b = document.getElementById('ia-vai');
    const esito = document.getElementById('ia-esito');
    const motore = document.getElementById('ia-motore').value;
    b.disabled = true; b.innerHTML = '<span class="filo"></span> Scrivo…';
    esito.classList.add('visibile'); esito.textContent = 'Attendo la risposta del modello…';
    const p = this.prompt(contesto);
    const r = await API.post('/llm/genera', {provider:motore, prompt:p.prompt,
      sistema:p.sistema, temperatura:0.6, max_token:1200});
    b.disabled = false; b.textContent = 'Genera';
    if(r.errore){
      esito.innerHTML = '<span style="color:var(--err)"><strong>' + U.esc(r.errore) + '</strong>' +
        (r.dettaglio ? '<br><small class="mono">' + U.esc(r.dettaglio) + '</small>' : '') + '</span>';
      return;
    }
    this.ultimo = r.testo;
    esito.innerHTML = U.esc(r.testo).replace(/\n/g,'<br>') +
      `<div class="azioni" style="margin-bottom:0">
        <button class="b piccolo primario" onclick="IA.applica('${contesto}')">Usa nel documento</button>
        <button class="b piccolo" onclick="U.copia(IA.ultimo)">Copia</button>
        <button class="b piccolo fantasma" onclick="IA.genera('${contesto}')">Rigenera</button>
      </div>`;
  },

  applica(contesto){
    if(contesto === 'proposta'){
      const parti = (this.ultimo || '').split(/^---$/m);
      Proposte.bozza.descrizioneIA = (parti[0] || '')
        .replace(/^\s*TESTO 1[^\n]*\n/i,'').trim();
      Proposte.bozza.note = (parti[1] || '')
        .replace(/^\s*TESTO 2[^\n]*\n/i,'').trim();
      avviso('Testi inseriti nel documento', 'ok');
      Proposte.anteprima();
    }
  }
};


/* ==================================================================
   IMPOSTAZIONI
   ================================================================== */
const Impostazioni = {
  async render(){
    const c = await API.get('/config');
    STATO.config = c;
    const cap = await API.get('/capacita');
    this.ammessi = {};
    (cap.motori || []).forEach(m => this.ammessi[m.id] = m.modelli || []);
    const p = c.profilo || {};
    const riga = (id, etichetta, dati, aiuto) => `
      <div class="scheda">
        <h3>${etichetta} ${dati.impostata ?
          '<span class="tag attivo">chiave presente</span>' :
          '<span class="tag inattivo">non configurata</span>'}</h3>
        <p style="font-size:13.5px;color:var(--tenue)">${aiuto}</p>
        <div class="griglia g2">
          <div class="campo"><label>Chiave API</label>
            <input type="password" id="k-${id}" class="mono"
              placeholder="${dati.impostata ? dati.chiave : 'incolla qui la chiave'}">
            <span class="aiuto">lasciando vuoto mantieni quella già salvata</span></div>
          <div class="campo"><label>Modello${id === 'apify' ? ' (attore)' : ''}</label>
            ${id === 'apify' ?
              `<input type="text" id="m-apify" value="${U.esc(dati.attore || '')}">` :
              (this.ammessi[id] && this.ammessi[id].length ?
                `<select id="m-${id}">${this.ammessi[id].map(m =>
                   `<option value="${U.esc(m.id)}" ${dati.modello===m.id?'selected':''}>${U.esc(m.nome)}${m.nota?' — '+U.esc(m.nota):''}</option>`).join('')}</select>` :
                `<select id="m-${id}" disabled><option>nessun modello ammesso</option></select>`)}
            ${id !== 'apify' && (!this.ammessi[id] || !this.ammessi[id].length) ?
              '<span class="aiuto">questo provider non ha modelli in lista: non è selezionabile</span>' :
              (id !== 'apify' ? '<span class="aiuto">la scelta è limitata ai modelli approvati</span>' : '')}
          </div>
        </div>
        <div class="azioni">
          <button class="b primario" onclick="Impostazioni.salva('${id}')">Salva</button>
          ${id !== 'apify' && this.ammessi[id] && this.ammessi[id].length ?
            `<button class="b" onclick="Impostazioni.prova('${id}')">Prova la connessione</button>` : ''}
          ${dati.impostata ? `<button class="b pericolo" onclick="Impostazioni.cancella('${id}')">Rimuovi chiave</button>` : ''}
          <span id="e-${id}" style="align-self:center;font-size:13.5px"></span>
        </div>
      </div>`;

    return `
      <h1>Impostazioni</h1>
      <p class="occhiello">Le chiavi restano sul tuo Mac, nel file
        <code>dati/config.json</code> con permessi riservati al tuo utente. Non passano
        mai dal browser: le chiamate ai modelli le fa il backend.</p>

      <h2>Il tuo profilo</h2>
      <div class="scheda">
        <div class="griglia g3">
          <div class="campo"><label>Nome e cognome</label>
            <input type="text" id="p-nome" value="${U.esc(p.nome || '')}"></div>
          <div class="campo"><label>Ruolo</label>
            <input type="text" id="p-ruolo" value="${U.esc(p.ruolo || 'Consulente Tecnico Commerciale')}"></div>
          <div class="campo"><label>Sede / area</label>
            <input type="text" id="p-sede" value="${U.esc(p.sede || '')}"></div>
          <div class="campo"><label>Telefono</label>
            <input type="tel" id="p-telefono" value="${U.esc(p.telefono || '')}"></div>
          <div class="campo"><label>Email</label>
            <input type="email" id="p-email" value="${U.esc(p.email || '')}"></div>
          <div class="campo"><label>Livello</label>
            <select id="p-livello">
              <option value="junior" ${p.livello!=='senior'?'selected':''}>Junior — 9% / 11%</option>
              <option value="senior" ${p.livello==='senior'?'selected':''}>Senior — 10% / 13%</option>
            </select></div>
        </div>
        <div class="azioni"><button class="b primario" onclick="Impostazioni.salvaProfilo()">Salva profilo</button></div>
      </div>

      <h2>Motori LLM</h2>
      <div class="box blu"><p>La scelta è limitata a una <strong>lista chiusa di modelli
        approvati</strong>. Quando non scegli il motore a mano viene usato il primo
        configurato che abbia un modello in lista.</p>
        <table class="tabdati" style="margin:10px 0 0"><thead><tr>
          <th>Provider</th><th>Modello</th><th>Ricerca web</th></tr></thead><tbody>
          ${(cap.motori || []).map(m => (m.modelli || []).map(x => `<tr>
            <td>${U.esc(m.nome)}</td><td class="mono">${U.esc(x.id)}</td>
            <td>${m.ricercaWeb ? 'sì' : 'no'}</td></tr>`).join('')).join('') ||
            '<tr><td colspan="3">Nessun modello configurato</td></tr>'}
        </tbody></table></div>
      ${riga('gemini','Google Gemini', c.gemini,
        'Chiave da aistudio.google.com/apikey. Usata per scrivere descrizioni tecniche, ' +
        'lettere di accompagnamento e testi promozionali.')}
      ${riga('openrouter','OpenRouter', c.openrouter || {},
        'Chiave <span class="mono">sk-or-…</span> da openrouter.ai/keys. Oltre 400 modelli ' +
        'di fornitori diversi, molti con versione gratuita (suffisso <span class="mono">:free</span>).')}
      ${riga('nvidia','NVIDIA NIM', c.nvidia,
        'Chiave <span class="mono">nvapi-…</span> da build.nvidia.com. Accesso a Llama, ' +
        'Nemotron e agli altri modelli ospitati da NVIDIA.')}

      <h2>Scraping clienti</h2>
      ${riga('apify','Apify', c.apify,
        'Token da console.apify.com/account/integrations. Serve alla ricerca di ' +
        'uffici ed enti per zona su Google Maps. L’attore predefinito è ' +
        '<span class="mono">compass~crawler-google-places</span>.')}

      <h2>Google Maps e Google Earth</h2>
      ${(() => { const gm = c.google_maps || {}; return `
      <div class="scheda">
        <h3>Chiavi Google Maps Platform
          ${gm.browserImpostata ? '<span class="tag attivo">mappa attiva</span>' : '<span class="tag inattivo">mappa con OpenStreetMap</span>'}</h3>
        <p style="font-size:13.5px;color:var(--tenue)">Dal progetto Google Cloud dell’account
          <strong>vgdvignola@gmail.com</strong>. Guida completa con i link:
          <em>Note di lavoro → CONFIGURAZIONE-API-GOOGLE.md</em>.<br>
          • <strong>Chiave per la mappa</strong> (Maps JavaScript API): è l’unica che arriva al browser, come
          vuole Google; limitala al sito <code>http://127.0.0.1:9898/*</code>.<br>
          • <strong>Chiave per il server</strong> (Places, Routes, Geocoding, Map Tiles): resta sul Mac.<br>
          • <strong>API da attivare</strong> nel progetto (Libreria API): <em>Routes API</em> (tempi di guida, «10 Comuni vicini», giri),
          <em>Places API (New)</em>, <em>Geocoding API</em>, <em>Street View Static API</em> (foto del municipio), <em>Maps JavaScript API</em> (mappa).
          Imposta un <strong>limite di spesa / quote</strong> in Fatturazione. Sul telefono via Tailscale la chiave browser va limitata anche a <code>http://100.123.10.71:9903/*</code>.<br>
          Crea le chiavi da <a href="https://console.cloud.google.com/apis/credentials" target="_blank" rel="noopener">console.cloud.google.com/apis/credentials</a>.</p>
        <div class="griglia g2">
          <div class="campo"><label>Chiave per la mappa (browser)</label>
            <input type="password" id="k-gm-browser" class="mono" placeholder="${gm.browserImpostata ? gm.browser : 'incolla qui la chiave'}">
            <span class="aiuto">lasciando vuoto mantieni quella già salvata</span></div>
          <div class="campo"><label>Chiave per il server</label>
            <input type="password" id="k-gm-server" class="mono" placeholder="${gm.serverImpostata ? gm.server : 'incolla qui la chiave'}">
            <span class="aiuto">serve per tempi di guida (Routes), luoghi e Street View: non lascia mai il Mac</span></div>
        </div>
        <div class="azioni">
          <button class="b primario" onclick="Impostazioni.salvaMaps()">Salva</button>
          ${gm.browserImpostata || gm.serverImpostata ? '<button class="b pericolo" onclick="Impostazioni.cancellaMaps()">Rimuovi chiavi</button>' : ''}
          <button class="b" onclick="Impostazioni.provaMaps()">Prova le chiavi</button>
          <span id="e-gm" style="align-self:center;font-size:13.5px"></span>
        </div>
      </div>`; })()}

      <h2>Calendar, Tasks, Gmail e Drive</h2>
      ${(() => { const integ = c.integrazioni || {calendarioAuto:true, tasksAuto:true, recapAuto:true}; return `
      <div class="scheda">
        <p style="font-size:13.5px;color:var(--tenue)">Tutto sull'account <strong>vgdvignola@gmail.com</strong>,
          collegato con Composio. Guida completa: <em>Note di lavoro → CONFIGURAZIONE-API-GOOGLE.md</em>.</p>
        <div class="griglia g3">
          <label class="chk" style="text-transform:none;font-weight:400"><input type="checkbox" id="ig-cal" ${integ.calendarioAuto !== false ? 'checked' : ''}>
            Sincronizza da solo su Google Calendar (calendario «Realized S.r.l.»)</label>
          <label class="chk" style="text-transform:none;font-weight:400"><input type="checkbox" id="ig-task" ${integ.tasksAuto !== false ? 'checked' : ''}>
            Sincronizza da solo su Google Tasks (lista «Agenda TC»)</label>
          <label class="chk" style="text-transform:none;font-weight:400"><input type="checkbox" id="ig-recap" ${integ.recapAuto !== false ? 'checked' : ''}>
            Manda il recap di domani via mail ogni sera dalle 19:30 (solo con la dashboard aperta)</label>
        </div>
        <p class="aiuto">La sincronizzazione parte da sola dopo ogni salvataggio in Agenda; puoi anche forzarla
          col pulsante «↻ Sincronizza con Google». I messaggi ai clienti (bozza o invio) restano sempre una
          scelta manuale, mai automatici.</p>
        <div class="azioni">
          <button class="b primario" onclick="Impostazioni.salvaIntegrazioni()">Salva</button>
          <span id="e-integ" style="align-self:center;font-size:13.5px"></span>
        </div>
      </div>`; })()}

      <div class="scheda">
        <h3>Google Drive</h3>
        <p style="font-size:13.5px;color:var(--tenue)">Backup periodico dei dati (agenda, clienti, proposte) e
          archivio dei PDF generati (preventivi, locandine), nella cartella <em>Agenda TC</em> su Drive.</p>
        <div class="azioni">
          <button class="b" onclick="Impostazioni.verificaDrive()">Verifica account Drive</button>
          <button class="b primario" onclick="Impostazioni.backupDrive()">Backup ora</button>
          <span id="e-drive" style="align-self:center;font-size:13.5px"></span>
        </div>
      </div>

      <div class="box rosso"><div class="tit">Una nota sulle chiavi</div>
        <p>Il file <code>dati/config.json</code> contiene le chiavi in chiaro, protetto dai
        permessi del filesystem. Non copiare quella cartella su cloud condivisi e non
        includerla se mandi il progetto a qualcuno. Se una chiave finisce dove non deve,
        revocala dal pannello del fornitore: rimuoverla da qui non la disattiva.</p></div>

      <h2>Dati e cartelle</h2>
      <table class="tabdati"><tbody>
        <tr><td>Documenti generati</td><td class="mono">${U.esc(STATO.cartelle.output || '')}</td></tr>
        <tr><td>Note markdown</td><td class="mono">${U.esc(STATO.cartelle.md || '')}</td></tr>
        <tr><td>Dati e configurazione</td><td class="mono">${U.esc(STATO.cartelle.dati || '')}</td></tr>
        <tr><td>Motore PDF</td><td>${STATO.pdf ? 'WeasyPrint attivo' : 'WeasyPrint non trovato — si userà Chrome'}</td></tr>
      </tbody></table>
      <div class="azioni">
        <button class="b" onclick="API.post('/apri',{percorso:'${U.esc(STATO.cartelle.output||'')}'})">Apri la cartella dei documenti</button>
        <button class="b" onclick="Impostazioni.esportaTutto()">Esporta tutti i dati (JSON)</button>
      </div>`;
  },

  async salva(id){
    const chiave = document.getElementById('k-' + id).value.trim();
    const modello = document.getElementById('m-' + id).value;
    const corpo = {};
    corpo[id] = id === 'apify' ? {chiave, attore: modello} : {chiave, modello};
    await API.post('/config', corpo);
    await avviaStato();
    if(typeof Assistente !== 'undefined') Assistente.aggiornaMotori();
    document.getElementById('e-' + id).innerHTML =
      '<span style="color:var(--ok)">salvato</span>';
    avviso('Configurazione salvata', 'ok');
  },

  async cancella(id){
    if(!confirm('Rimuovere la chiave salvata?')) return;
    const corpo = {}; corpo[id] = {cancella:true};
    await API.post('/config', corpo);
    await avviaStato(); vaiA('impostazioni');
  },

  async prova(id){
    const e = document.getElementById('e-' + id);
    e.innerHTML = '<span class="filo"></span> provo…';
    const r = await API.post('/llm/prova', {provider:id,
      modello: document.getElementById('m-' + id).value});
    e.innerHTML = r.errore ?
      '<span style="color:var(--err)">' + U.esc(r.errore) + '</span>' :
      '<span style="color:var(--ok)">funziona — ' + U.esc(r.modello) + '</span>';
  },

  async modelli(id){
    const e = document.getElementById('e-' + id);
    e.innerHTML = '<span class="filo"></span> carico…';
    const r = await API.get('/llm/modelli?provider=' + id);
    if(r.errore){ e.innerHTML = '<span style="color:var(--err)">' + U.esc(r.errore) + '</span>'; return; }
    const sel = document.getElementById('m-' + id);
    const corrente = sel.value;
    sel.innerHTML = r.modelli.map(m =>
      `<option value="${U.esc(m.id)}" ${m.id===corrente?'selected':''}>${U.esc(m.id)}</option>`).join('');
    e.innerHTML = '<span style="color:var(--ok)">' + r.modelli.length + ' modelli</span>';
  },

  async salvaMaps(){
    const browser = document.getElementById('k-gm-browser').value.trim();
    const server  = document.getElementById('k-gm-server').value.trim();
    if(!browser && !server) return avviso('Incolla almeno una chiave', 'err');
    const r = await API.post('/config', {google_maps:{browser, server}});
    if(r.errore) return avviso(r.errore, 'err');
    if(typeof Agenda !== 'undefined'){ Agenda._ch = undefined; Agenda.gmFallito = false; }
    avviso('Chiavi Google Maps salvate: la mappa dell’Agenda userà Google Maps', 'ok');
    vaiA('impostazioni');
  },

  async provaMaps(){
    const e = document.getElementById('e-gm');
    e.innerHTML = '<span class="filo"></span> provo…';
    let r;
    try { r = await API.get('/mappa/prova'); } catch(err){ r = {righe:[]}; }
    const colore = {ok:'var(--ok)', presente:'var(--blu-chiaro)', assente:'var(--tenue)', errore:'var(--err)'};
    e.innerHTML = (r.righe || []).map(x => `<div><span style="color:${colore[x.esito] || 'inherit'};font-weight:700">
      ${x.esito === 'ok' ? '✓' : x.esito === 'errore' ? '✗' : '•'} ${U.esc(x.voce)}</span>
      <span style="color:var(--tenue)"> — ${U.esc(x.dettaglio)}</span></div>`).join('') || 'nessuna risposta dal server';
  },

  async cancellaMaps(){
    if(!confirm('Rimuovere le chiavi Google Maps dalla dashboard? (Per disattivarle davvero revocale anche dalla console Google Cloud.)')) return;
    await API.post('/config', {google_maps:{cancella:true}});
    if(typeof Agenda !== 'undefined') Agenda._ch = undefined;
    vaiA('impostazioni');
  },

  async salvaIntegrazioni(){
    await API.post('/config', {integrazioni:{
      calendarioAuto: document.getElementById('ig-cal').checked,
      tasksAuto: document.getElementById('ig-task').checked,
      recapAuto: document.getElementById('ig-recap').checked}});
    STATO.config = await API.get('/config');
    document.getElementById('e-integ').innerHTML = '<span style="color:var(--ok)">salvato</span>';
    avviso('Preferenze salvate', 'ok');
  },

  async verificaDrive(){
    const e = document.getElementById('e-drive');
    e.innerHTML = '<span class="filo"></span> verifico…';
    let r; try { r = await API.get('/drive/verifica'); } catch(err){ r = {errore:'server non raggiungibile'}; }
    e.innerHTML = r.ok
      ? '<span style="color:var(--ok)">✓ collegato a ' + U.esc(r.email) + '</span>'
      : '<span style="color:var(--err)">✗ ' + (r.email ? 'collegato a ' + U.esc(r.email) + ', non a vgdvignola@gmail.com'
          : U.esc(r.errore || 'errore')) + ' — esegui <code>composio link googledrive --alias vgdv</code></span>';
  },

  async backupDrive(){
    const e = document.getElementById('e-drive');
    e.innerHTML = '<span class="filo"></span> backup in corso…';
    let r; try { r = await API.post('/drive/backup', {}); } catch(err){ r = {errore:'server non raggiungibile'}; }
    e.innerHTML = r.errore ? '<span style="color:var(--err)">' + U.esc(r.errore) + '</span>'
                            : '<span style="color:var(--ok)">✓ backup salvato: ' + U.esc(r.nome) + '</span>';
  },

  async salvaProfilo(){
    const v = k => (document.getElementById('p-' + k) || {}).value || '';
    await API.post('/config', {profilo:{nome:v('nome'), ruolo:v('ruolo'), sede:v('sede'),
      telefono:v('telefono'), email:v('email'), livello:v('livello')}});
    STATO.config = await API.get('/config');
    avviso('Profilo salvato', 'ok');
  },

  esportaTutto(){
    U.scarica('guida-tc-dati-' + U.oggi() + '.json',
      JSON.stringify({clienti:STATO.clienti, proposte:STATO.proposte,
        attivita:STATO.attivita, profilo:STATO.config.profilo}, null, 2),
      'application/json');
  }
};
