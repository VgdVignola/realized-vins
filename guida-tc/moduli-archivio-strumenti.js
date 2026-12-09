/* Archivio — strumenti su foto e file (revisione e ottimizzazione delle foto,
   rinomina) e pannello delle regole con i file .md. Estende l'oggetto Archivio. */

Object.assign(Archivio, {
  cartelle:[], cartellaScelta:'', analisiFoto:null, anteprimaNomi:null,
  impostazioni:null, esempiRegole:null, mdRegole:null, mdAperto:'REGOLE-CARTELLE.md',

  async caricaCartelle(){
    const r = await API.get('/archivio/cartelle-lavoro');
    this.cartelle = r.cartelle || [];
    if(!this.cartelle.some(c => c.rel === this.cartellaScelta))
      this.cartellaScelta = (this.cartelle[0] || {}).rel || '';
  },

  sceltaCartella(pulsante){
    return `<div class="azioni" style="margin-top:0;align-items:center">
      <select style="min-width:320px;max-width:100%" onchange="Archivio.cartellaScelta=this.value">
        ${this.cartelle.map(c => `<option value="${U.esc(c.rel)}" ${c.rel===this.cartellaScelta?'selected':''}>
          ${U.esc(c.etichetta)}</option>`).join('')}
      </select>${pulsante}</div>`;
  },

  cm(v){ return String(v).replace('.', ','); },

  misura(fo){
    return fo ? `${this.cm(fo.cm[0])} × ${this.cm(fo.cm[1])} cm · ${fo.px[0]} × ${fo.px[1]} px a ${fo.dpi} dpi` +
      (fo.note.length ? ' — ' + fo.note.join('; ') : '') : '—';
  },

  /* ------------------------------ foto ------------------------------ */
  async corpoFoto(){
    await this.caricaCartelle();
    return `
      <h2>Revisione delle foto</h2>
      <p style="color:var(--tenue);font-size:14px;margin-top:-6px">Controlla orientamento, misura e
        risoluzione, e per ogni foto dice dove è stata scattata e quando. L’ottimizzazione crea una
        <b>nuova</b> foto a norma con il nome standard: l’originale resta in <code>_originali/</code>.</p>
      ${this.sceltaCartella('<button class="b giallo" id="arch-foto-analizza" onclick="Archivio.analizzaFoto()">Analizza le foto</button>')}
      <div id="arch-foto">${this.analisiFoto ? this.corpoAnalisiFoto() : ''}</div>`;
  },

  async analizzaFoto(){
    const b = document.getElementById('arch-foto-analizza');
    if(b){ b.disabled = true; b.innerHTML = '<span class="filo"></span> Leggo le foto…'; }
    const r = await API.post('/archivio/foto/analizza', {cartella: this.cartellaScelta});
    if(b){ b.disabled = false; b.textContent = 'Analizza le foto'; }
    if(r.errore) return avviso(r.errore, 'err');
    this.analisiFoto = r;
    document.getElementById('arch-foto').innerHTML = this.corpoAnalisiFoto();
  },

  corpoAnalisiFoto(){
    const a = this.analisiFoto, imp = a.impostazioni;
    if(!a.foto.length) return '<div class="vuoto-msg">Nessuna foto in questa cartella.</div>';
    const daFare = a.foto.filter(f => !f.errore && !f.conforme).length;
    return `
      <p style="font-size:13.5px">${a.foto.length} foto, <b>${daFare}</b> da ottimizzare. Standard:
        ${imp.verticale ? 'verticale, ' : ''}${imp.lato} ${this.cm(imp.misura_cm)} cm, al massimo
        ${this.cm(imp.max_larghezza_cm)} × ${this.cm(imp.max_altezza_cm)} cm, ${imp.dpi} dpi, JPG.</p>
      ${daFare ? `<div class="azioni"><button class="b primario" onclick="Archivio.ottimizzaFoto()">
        Ottimizza le selezionate</button></div>` : ''}
      <div class="arch-foto-griglia">
        ${a.foto.map(f => f.errore ? `
          <div class="arch-foto-scheda"><div class="arch-foto-testo"><b>${U.esc(f.nome)}</b>
            <span style="color:var(--err)">${U.esc(f.errore)}</span></div></div>` : `
          <div class="arch-foto-scheda ${f.conforme ? 'ok' : ''}">
            <img src="/api/archivio/miniatura?percorso=${encodeURIComponent(f.percorso)}" loading="lazy" alt="">
            <div class="arch-foto-testo">
              <label style="display:flex;gap:6px;align-items:center">
                <input type="checkbox" data-foto="${U.esc(f.percorso)}" ${f.conforme ? '' : 'checked'}>
                <b class="mono" style="font-size:12px;word-break:break-all">${U.esc(f.nome)}</b></label>
              <div>📍 ${f.indirizzo ? U.esc(f.indirizzo) : '<i>indirizzo non trovato</i>'}
                <br><small style="color:var(--tenue)">${U.esc(f.fonte)}</small></div>
              <div>🕒 ${f.quando ? U.esc(f.quando.replace('T', ' ').slice(0, 16)) : '<i>data di scatto assente</i>'}</div>
              <div>${f.larghezza} × ${f.altezza} px · ${f.orientamento}${f.dpi ? ' · ' + f.dpi + ' dpi' : ''}</div>
              ${f.conforme ? '<span class="tag attivo">già a norma</span>' :
                `<div>→ ${U.esc(this.misura(f.obiettivo))}</div>`}
              <div class="mono" style="font-size:11.5px;color:var(--tenue);word-break:break-all">
                nome: ${U.esc(f.nuovoNome)}</div>
            </div>
          </div>`).join('')}
      </div>`;
  },

  async ottimizzaFoto(){
    const scelte = [...document.querySelectorAll('[data-foto]:checked')].map(i => i.dataset.foto);
    if(!scelte.length) return avviso('Nessuna foto selezionata', 'err');
    if(!confirm('Ottimizzare ' + scelte.length + ' foto? Gli originali restano in _originali/.')) return;
    const box = document.getElementById('arch-foto');
    box.innerHTML = '<p style="color:var(--tenue)"><span class="filo"></span> Ottimizzo le foto…</p>';
    const r = await API.post('/archivio/foto/ottimizza', {percorsi: scelte});
    const fatte = r.ottimizzate || [], errori = r.errori || [];
    box.innerHTML = `
      <h2>Rapporto di ottimizzazione</h2>
      <div class="tab-scroll"><table class="tabdati"><thead><tr>
        <th>Foto</th><th>Indirizzo</th><th>Scatto</th><th>Misura finale</th></tr></thead><tbody>
        ${fatte.map(o => `<tr>
          <td><small class="mono">${U.esc(o.nuovo)}</small><br>
            <small style="color:var(--tenue)">da ${U.esc(o.nome)}</small></td>
          <td><small>${U.esc(o.indirizzo || '—')}</small></td>
          <td><small>${U.esc((o.quando || '—').replace('T', ' ').slice(0, 16))}</small></td>
          <td><small>${U.esc(this.misura(o))}</small></td></tr>`).join('')}
      </tbody></table></div>
      ${errori.length ? `<div class="box rosso"><div class="tit">${errori.length} non riuscite</div>
        ${errori.map(e => '<p>' + U.esc(e.nome || '') + ': ' + U.esc(e.errore || '') + '</p>').join('')}</div>` : ''}
      <div class="azioni"><button class="b" onclick="Archivio.analizzaFoto()">Rianalizza la cartella</button></div>`;
    avviso(fatte.length + ' foto ottimizzate', errori.length ? 'err' : 'ok');
  },

  /* ----------------------------- rinomina ---------------------------- */
  async corpoRinomina(){
    await this.caricaCartelle();
    return `
      <h2>Rinomina dei file</h2>
      <p style="color:var(--tenue);font-size:14px;margin-top:-6px">Le foto prendono indirizzo, data e
        ora di scatto; gli altri file vengono ripuliti secondo la convenzione dei documenti. Controlli,
        correggi se serve, applichi: ogni rinomina si annulla dal Registro.</p>
      ${this.sceltaCartella('<button class="b giallo" id="arch-nomi-prepara" onclick="Archivio.preparaNomi()">Prepara i nuovi nomi</button>')}
      <div id="arch-nomi">${this.anteprimaNomi ? this.corpoNomi() : ''}</div>`;
  },

  async preparaNomi(){
    const b = document.getElementById('arch-nomi-prepara');
    if(b){ b.disabled = true; b.innerHTML = '<span class="filo"></span> Leggo i file…'; }
    const r = await API.post('/archivio/rinomina/anteprima', {cartella: this.cartellaScelta});
    if(b){ b.disabled = false; b.textContent = 'Prepara i nuovi nomi'; }
    if(r.errore) return avviso(r.errore, 'err');
    this.anteprimaNomi = r;
    document.getElementById('arch-nomi').innerHTML = this.corpoNomi();
  },

  corpoNomi(){
    const voci = this.anteprimaNomi.voci;
    if(!voci.length) return '<div class="vuoto-msg">Nessun file in questa cartella.</div>';
    const daFare = voci.filter(v => v.nuovo && !v.invariato).length;
    return `
      ${daFare ? `<div class="azioni"><button class="b primario" onclick="Archivio.applicaNomi()">
        Rinomina i selezionati</button></div>` : '<p>Tutti i nomi sono già a posto.</p>'}
      <div class="tab-scroll"><table class="tabdati"><thead><tr><th style="width:34px"></th>
        <th>Nome attuale</th><th>Nuovo nome</th><th>Da dove</th></tr></thead><tbody>
        ${voci.map((v, i) => `<tr>
          <td>${v.nuovo && !v.invariato ? `<input type="checkbox" data-nome="${i}" checked>` : ''}</td>
          <td><small class="mono">${U.esc(v.nome)}</small></td>
          <td>${v.errore ? `<small style="color:var(--err)">${U.esc(v.errore)}</small>` :
            v.invariato ? '<span class="tag attivo">già a posto</span>' :
            `<input type="text" class="mono" data-nuovo="${i}" value="${U.esc(v.nuovo)}"
              style="font-size:12px;width:100%">`}</td>
          <td><small>${v.tipo === 'foto' ? '📍 ' + U.esc(v.indirizzo || 'nessun indirizzo') +
            '<br><span style="color:var(--tenue)">' + U.esc(v.fonte || '') + '</span>' : 'documento'}</small></td>
        </tr>`).join('')}</tbody></table></div>`;
  },

  async applicaNomi(){
    const voci = this.anteprimaNomi.voci;
    const scelte = [...document.querySelectorAll('[data-nome]:checked')].map(c => {
      const i = Number(c.dataset.nome);
      const campo = document.querySelector(`[data-nuovo="${i}"]`);
      return {percorso: voci[i].percorso, nuovo: (campo ? campo.value : voci[i].nuovo).trim()};
    }).filter(v => v.nuovo);
    if(!scelte.length) return avviso('Nessun file selezionato', 'err');
    if(!confirm('Rinominare ' + scelte.length + ' file?')) return;
    const r = await API.post('/archivio/rinomina/applica', {voci: scelte});
    avviso(r.rinominati + ' file rinominati' + (r.errori.length ? ', ' + r.errori.length + ' errori' : ''),
           r.errori.length ? 'err' : 'ok');
    await this.preparaNomi();
  },

  /* ------------------------------ regole ----------------------------- */
  async corpoRegole(){
    const r = await API.get('/archivio/impostazioni');
    this.impostazioni = r.impostazioni; this.esempiRegole = r.esempi; this.mdRegole = r.md;
    this.cartellaRegole = r.cartellaRegole;
    return this.paginaRegole();
  },

  paginaRegole(errori){
    const i = this.impostazioni, f = i.foto, es = this.esempiRegole || {};
    const sel = (att, val) => att === val ? 'selected' : '';
    return `
      <h2>Regole di cartelle, rinomina e foto</h2>
      <p style="color:var(--tenue);font-size:14px;margin-top:-6px">«Aggiorna gli esempi» mostra
        l’effetto senza salvare; «Salva le regole» le mette in vigore e riscrive i file .md in
        <code>99_SISTEMA/REGOLE/</code>.</p>
      ${errori && errori.length ? `<div class="box rosso"><div class="tit">Da correggere</div>
        <ul style="margin-bottom:0">${errori.map(e => '<li>' + U.esc(e) + '</li>').join('')}</ul></div>` : ''}
      <div class="griglia g2">
        <div class="scheda">
          <h3 style="margin:0 0 10px;font-size:15px;color:var(--blu)">Cartelle</h3>
          <label class="interruttore"><input type="checkbox" data-imp="cartelle.mese"
            ${i.cartelle.mese ? 'checked' : ''}><span>Dividi i lavori mese per mese dentro l’anno</span></label>
          <div class="campo" style="margin-top:8px"><label>Nome della cartella del mese</label>
            <input type="text" class="mono" data-imp="cartelle.modello_mese" value="${U.esc(i.cartelle.modello_mese)}">
            <span class="aiuto"><code>{mm} {nomemese}</code> — es. <b>${U.esc(es.mese || '')}</b>.
              Struttura: <code>02_LAVORI/${U.esc((es.lavoro||'').slice(0,4)||'2026')}/${i.cartelle.mese ? U.esc(es.mese||'')+'/' : ''}&lt;Cliente&gt;/&lt;lavoro&gt;/</code></span></div>
          <div class="campo"><label>Nome della cartella di un lavoro</label>
            <input type="text" class="mono" data-imp="cartelle.modello_lavoro" value="${U.esc(i.cartelle.modello_lavoro)}">
            <span class="aiuto"><code>{data} {palazzo} {indirizzo} {cliente}</code> — es.
              <b>${U.esc(es.lavoro || '')}</b></span></div>
          <label class="interruttore"><input type="checkbox" data-imp="cartelle.indice_cliente"
            ${i.cartelle.indice_cliente ? 'checked' : ''}><span>Elenco LAVORI.md nella cartella del cliente</span></label>
          <h3 style="margin:18px 0 10px;font-size:15px;color:var(--blu)">Rinomina</h3>
          <div class="campo"><label>Nome delle foto</label>
            <input type="text" class="mono" data-imp="rinomina.modello_foto" value="${U.esc(i.rinomina.modello_foto)}">
            <span class="aiuto"><code>{indirizzo} {data} {ora} {fase} {cliente} {palazzo}</code> — es.
              <b>${U.esc(es.foto || '')}</b></span></div>
          <div class="campo"><label>Se la foto non ha il GPS</label>
            <select data-imp="rinomina.senza_gps">
              <option value="pratica" ${sel(i.rinomina.senza_gps, 'pratica')}>indirizzo della pratica o dell’impegno in Agenda</option>
              <option value="sconosciuto" ${sel(i.rinomina.senza_gps, 'sconosciuto')}>«indirizzo-sconosciuto», da correggere a mano</option>
            </select></div>
        </div>
        <div class="scheda">
          <h3 style="margin:0 0 10px;font-size:15px;color:var(--blu)">Foto</h3>
          <label class="interruttore"><input type="checkbox" data-imp="foto.verticale" ${f.verticale ? 'checked' : ''}>
            <span>Sempre verticali (le orizzontali si riquadrano)</span></label>
          <div class="griglia g2" style="margin-top:10px">
            <div class="campo"><label>Lato di riferimento</label>
              <select data-imp="foto.lato">
                <option value="altezza" ${sel(f.lato, 'altezza')}>altezza</option>
                <option value="larghezza" ${sel(f.lato, 'larghezza')}>larghezza</option></select></div>
            <div class="campo"><label>Misura del lato (cm, fino a 15)</label>
              <input type="number" min="1" max="15" step="0.5" data-imp="foto.misura_cm" value="${f.misura_cm}"></div>
            <div class="campo"><label>Larghezza massima (cm)</label>
              <input type="number" min="1" max="15" step="0.5" data-imp="foto.max_larghezza_cm" value="${f.max_larghezza_cm}"></div>
            <div class="campo"><label>Altezza massima (cm)</label>
              <input type="number" min="1" max="15" step="0.5" data-imp="foto.max_altezza_cm" value="${f.max_altezza_cm}"></div>
            <div class="campo"><label>Risoluzione (dpi)</label>
              <input type="number" min="72" max="600" data-imp="foto.dpi" value="${f.dpi}"></div>
            <div class="campo"><label>Qualità JPG (60–95)</label>
              <input type="number" min="60" max="95" data-imp="foto.qualita" value="${f.qualita}"></div>
          </div>
          <label class="interruttore"><input type="checkbox" data-imp="foto.conserva_originali"
            ${f.conserva_originali ? 'checked' : ''}><span>Conserva gli originali in _originali/</span></label>
          <div class="box blu" style="margin:12px 0 0;padding:10px 12px;font-size:13px">
            <b>Foto verticale 3:4</b> → ${U.esc(this.misura(es.verticale))}<br>
            <b>Foto orizzontale 4:3</b> → ${U.esc(this.misura(es.orizzontale))}</div>
        </div>
      </div>
      <div class="azioni">
        <button class="b" onclick="Archivio.anteprimaRegole()">Aggiorna gli esempi</button>
        <button class="b primario" onclick="Archivio.salvaRegole()">Salva le regole</button>
      </div>
      <h2>Rivedi le regole</h2>
      <p style="color:var(--tenue);font-size:14px;margin-top:-6px">${this.cartellaRegole ?
        'Un file per tipo di operazione, in <code>' + U.esc(this.cartellaRegole) + '</code>.' :
        'I file .md si scrivono nell’archivio appena è creato.'}</p>
      <div class="azioni" style="margin-top:0">
        ${Object.keys(this.mdRegole || {}).map(n => `<button class="b piccolo ${this.mdAperto === n ? 'primario' : ''}"
          onclick="Archivio.apriMd('${n}')">${n.replace('REGOLE-', '').replace('.md', '').toLowerCase()}</button>`).join('')}
      </div>
      <div id="arch-md">${this.corpoMd()}</div>`;
  },

  corpoMd(){
    return `<pre class="scheda mono" style="white-space:pre-wrap;font-size:12.5px;line-height:1.6;
      max-height:520px;overflow:auto">${U.esc((this.mdRegole || {})[this.mdAperto] || '')}</pre>`;
  },

  apriMd(nome){
    this.mdAperto = nome;
    document.getElementById('arch-corpo').innerHTML = this.paginaRegole();
  },

  regoleDalModulo(){
    const imp = JSON.parse(JSON.stringify(this.impostazioni));
    document.querySelectorAll('[data-imp]').forEach(el => {
      const [sezione, chiave] = el.dataset.imp.split('.');
      imp[sezione][chiave] = el.type === 'checkbox' ? el.checked :
        (el.type === 'number' ? Number(el.value) : el.value);
    });
    return imp;
  },

  async anteprimaRegole(){
    const r = await API.post('/archivio/impostazioni', {impostazioni: this.regoleDalModulo(), anteprima: true});
    this.impostazioni = r.impostazioni || this.impostazioni;
    if(!(r.errori || []).length){ this.esempiRegole = r.esempi; this.mdRegole = r.md; }
    document.getElementById('arch-corpo').innerHTML = this.paginaRegole(r.errori);
  },

  async salvaRegole(){
    const r = await API.post('/archivio/impostazioni', {impostazioni: this.regoleDalModulo()});
    if(r.errore){
      document.getElementById('arch-corpo').innerHTML = this.paginaRegole(r.errori || [r.errore]);
      return avviso('Regole non salvate', 'err');
    }
    avviso('Regole salvate' + (this.cartellaRegole ? ' e file .md riscritti' : ''), 'ok');
    this.vista = 'regole'; vaiA('archivio');
  }
});
