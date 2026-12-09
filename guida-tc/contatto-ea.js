/* 📇 Contatto EA — dalla scheda del cliente o del possibile cliente prepara il contatto
   per la rubrica del telefono: nome che inizia con «EA», riepilogo con tutti gli estremi
   e scheda contatto (vCard). Si manda al TUO numero su WhatsApp (tocchi «Salva contatto»),
   si scarica come .vcf o si inquadra il QR col telefono. Nulla parte senza il tuo clic. */

const ContattoEA = {
  tipo:'', id:'', r:null, t:null,

  async apri(tipo, id){
    modale('<h3>📇 Contatto per la rubrica</h3><p class="cl-origine">Preparo il contatto…</p>');
    let r;
    try { r = await API.post('/contatto-ea/anteprima', {tipo, id}); } catch(e){ return avviso('Server non raggiungibile', 'err'); }
    if(r.errore) return modale('<h3>📇 Contatto per la rubrica</h3><div class="vuoto-msg">' + U.esc(r.errore) + '</div>');
    this.tipo = tipo; this.id = id; this.r = r; this.disegna();
  },

  nome(){ const i = document.getElementById('ce-nome'); return i ? i.value.trim() : this.r.nomeRubrica; },
  q(){ return 'tipo=' + encodeURIComponent(this.tipo) + '&id=' + encodeURIComponent(this.id) + '&nome=' + encodeURIComponent(this.nome()); },

  disegna(){
    const r = this.r;
    modale(`<h3>📇 Contatto per la rubrica</h3>
      <p class="cl-origine">Ti arrivano su WhatsApp (${r.destinatario ? '+' + U.esc(r.destinatario) : '<b>numero del profilo mancante</b>'}) il riepilogo e la
        <b>scheda contatto</b>: sul telefono tocchi «Salva contatto» e finisce in rubrica con tutti i campi, il nome che inizia con «EA».</p>
      <div class="campo"><label>Nome in rubrica</label><input id="ce-nome" type="text" value="${U.esc(r.nomeRubrica)}" oninput="ContattoEA.aggiorna()"></div>
      <div class="ce-griglia">
        <pre class="ce-testo" id="ce-testo">${U.esc(r.testo)}</pre>
        <div class="ce-qr"><img id="ce-qr" src="/api/contatto-ea/qr?${this.q()}" alt="QR del contatto">
          <small>Oppure inquadra con la fotocamera del telefono: si apre il contatto da salvare, senza WhatsApp.</small></div>
      </div>
      <div class="azioni">
        <button class="b primario" onclick="ContattoEA.invia(this)" ${r.destinatario ? '' : 'disabled'}>📲 Invia a me su WhatsApp</button>
        <a class="b" id="ce-vcf" href="/api/contatto-ea/vcf?${this.q()}">⬇ Scarica .vcf</a>
        <button class="b" onclick="ContattoEA.copia()">📋 Copia il testo</button>
        <button class="b fantasma" onclick="chiudiModale()">Chiudi</button></div>`);
  },

  aggiorna(){
    clearTimeout(this.t);
    this.t = setTimeout(async () => {
      const i = document.getElementById('ce-qr'), a = document.getElementById('ce-vcf');
      if(i) i.src = '/api/contatto-ea/qr?' + this.q();
      if(a) a.href = '/api/contatto-ea/vcf?' + this.q();
      try {
        const r = await API.post('/contatto-ea/anteprima', {tipo:this.tipo, id:this.id, nome:this.nome()});
        if(!r.errore){ this.r = Object.assign(this.r, {testo:r.testo}); const p = document.getElementById('ce-testo'); if(p) p.textContent = r.testo; }
      } catch(e){}
    }, 500);
  },

  async copia(){ try { await navigator.clipboard.writeText(this.r.testo); avviso('Testo copiato', 'ok'); } catch(e){ avviso('Copia non riuscita', 'err'); } },

  async invia(bt){
    bt.disabled = true; bt.textContent = 'Invio…';
    let r;
    try { r = await API.post('/contatto-ea/invia', {tipo:this.tipo, id:this.id, nome:this.nome()}); } catch(e){ r = {errore:'Server non raggiungibile'}; }
    bt.disabled = false; bt.textContent = '📲 Invia a me su WhatsApp';
    if(r.errore) return avviso(r.errore, 'err');
    avviso(r.avviso || 'Inviato sul tuo WhatsApp: apri la chat e tocca «Salva contatto»', r.avviso ? 'err' : 'ok');
  }
};

/* 📇 Selezione per la rubrica — spunti uno, due, tre contatti (clienti o possibili
   clienti, anche mescolati) dalle tabelle e li porti in blocco: stessa scheda del
   contatto singolo, ma per tutti quelli scelti insieme. «Segna come spostati» è un
   gesto tuo, dopo aver davvero salvato i contatti sul telefono — nessuna spunta
   automatica, perché nessuna importazione da qui è garantita. */
const SelezioneEA = {
  set: new Set(), esportati: new Set(), _voci: null, _r: null, _esportatiCaricati: false,

  chiave(tipo, id){ return tipo + ':' + id; },
  ha(tipo, id){ return this.set.has(this.chiave(tipo, id)); },
  inRubrica(tipo, id){ return this.esportati.has(this.chiave(tipo, id)); },
  voci(){ return [...this.set].map(k => { const i = k.indexOf(':'); return {tipo: k.slice(0, i), id: k.slice(i + 1)}; }); },

  toggle(tipo, id, si){
    const k = this.chiave(tipo, id);
    if(si) this.set.add(k); else this.set.delete(k);
    this.aggiornaBarre();
  },
  svuota(){ this.set.clear(); this.aggiornaBarre(); },

  /* letto una volta sola (poi il refresh della pagina lo rinfresca): dice quali
     contatti hanno già il segno "✓ in rubrica" nelle tabelle */
  async caricaEsportati(){
    if(this._esportatiCaricati) return;
    this._esportatiCaricati = true;
    try { this.esportati = new Set((await API.get('/rubrica-ea/esportati')).esportati || []); } catch(e){}
  },

  aggiornaBarre(){
    ['cl-barra-sel', 'pr-barra-sel'].forEach(id => { const el = document.getElementById(id); if(el) el.innerHTML = this.barra(); });
  },

  barra(){
    const n = this.set.size;
    if(!n) return '';
    // v1.116.0: oltre alla rubrica, le azioni di gruppo su possibili clienti e clienti
    const tipi = new Set(this.voci().map(v => v.tipo));
    const gruppo = tipi.has('prospetto') && typeof Prospetti !== 'undefined' ? Prospetti.barraGruppo()
                 : tipi.has('cliente') && typeof Fidelizzazione !== 'undefined' ? `
      <button class="b piccolo giallo" onclick="SelezioneEA.fidelizza(true)">⭐ Segna fidelizzati</button>
      <button class="b piccolo" onclick="SelezioneEA.fidelizza(false)">Togli da fidelizzati</button>
      <button class="b piccolo giallo" onclick="FidListe.inLista(SelezioneEA.voci().filter(v => v.tipo === 'cliente').map(v => v.id))">📨 Aggiungi alle liste / mailing</button>
      <button class="b piccolo" onclick="Fidelizzazione.copiaMail(SelezioneEA.voci().filter(v => v.tipo === 'cliente').map(v => v.id))">📋 Copia mail</button>` : '';
    return `<div class="sel-barra"><b>${n} selezionat${n === 1 ? 'o' : 'i'}</b>
      ${gruppo}
      <button class="b piccolo" onclick="SelezioneEA.apri()">📇 Esporta in rubrica</button>
      <button class="b piccolo fantasma" onclick="SelezioneEA.svuota()">Deseleziona tutto</button></div>`;
  },

  // seleziona o deseleziona in un colpo un elenco di contatti (es. tutti quelli visibili)
  tutti(tipo, ids, si){
    ids.forEach(id => { const k = this.chiave(tipo, id); if(si) this.set.add(k); else this.set.delete(k); });
    document.querySelectorAll('input[data-sel-tipo="' + tipo + '"]').forEach(c => { c.checked = this.set.has(this.chiave(tipo, c.dataset.selId)); });
    this.aggiornaBarre();
  },

  async fidelizza(si){
    const ids = this.voci().filter(v => v.tipo === 'cliente').map(v => v.id);
    if(!confirm((si ? 'Segnare come ⭐ fidelizzati ' : 'Togliere dai fidelizzati ') + ids.length + ' clienti?')) return;
    ids.forEach(id => { const c = STATO.clienti.find(x => x.id === id); if(c)
      c.fidelizzazione = Object.assign({canale:c.telefono ? 'whatsapp' : 'email', dal:U.oggi()}, c.fidelizzazione, {attiva:si}); });
    await API.post('/clienti', {clienti:STATO.clienti});
    avviso(ids.length + (si ? ' clienti tra i fidelizzati' : ' clienti tolti dai fidelizzati'), 'ok');
    this.svuota();
  },

  async apri(){
    if(!this.set.size) return;
    this._voci = this.voci();
    modale('<h3>📇 Esporta in rubrica</h3><p class="cl-origine">Preparo i contatti…</p>');
    let r;
    try { r = await API.post('/contatto-ea/anteprima-multipla', {voci: this._voci}); } catch(e){ return avviso('Server non raggiungibile', 'err'); }
    if(!r.contatti || !r.contatti.length) return modale('<h3>📇 Esporta in rubrica</h3><div class="vuoto-msg">Nessuno dei contatti scelti è stato trovato.</div>');
    this._r = r; this.disegna();
  },

  disegna(){
    const r = this._r, n = r.contatti.length;
    modale(`<h3>📇 Esporta ${n} contatt${n === 1 ? 'o' : 'i'} in rubrica</h3>
      ${r.mancanti.length ? `<div class="box giallo"><p>${r.mancanti.length} contatto/i non trovato/i (forse eliminato/i nel frattempo).</p></div>` : ''}
      <p class="cl-origine">Ti arrivano su WhatsApp (${r.destinatario ? '+' + U.esc(r.destinatario) : '<b>numero del profilo mancante</b>'})
        il riepilogo e <b>una scheda contatto per ciascuno</b>: sul telefono tocchi «Salva contatto» una volta per uno,
        il nome comincia sempre con «EA». Oppure scarica un unico file .vcf con tutti insieme.</p>
      <ul class="sel-elenco">${r.contatti.map(c => `<li>📇 ${U.esc(c.nomeRubrica)}</li>`).join('')}</ul>
      <pre class="ce-testo">${U.esc(r.testo)}</pre>
      <div class="azioni">
        <button class="b primario" onclick="SelezioneEA.invia(this)" ${r.destinatario ? '' : 'disabled'}>📲 Invia a me su WhatsApp</button>
        <a class="b" href="/api/contatto-ea/vcf-multiplo?voci=${encodeURIComponent(JSON.stringify(this._voci))}">⬇ Scarica .vcf (${n})</a>
        <button class="b" onclick="SelezioneEA.copia()">📋 Copia il testo</button>
        <button class="b giallo" onclick="SelezioneEA.segnaSpostati()">✓ Segna come già spostati in rubrica</button>
        <button class="b fantasma" onclick="chiudiModale()">Chiudi</button></div>`);
  },

  async invia(bt){
    bt.disabled = true; bt.textContent = 'Invio…';
    let r;
    try { r = await API.post('/contatto-ea/invia-multiplo', {voci: this._voci}); } catch(e){ r = {errore: 'Server non raggiungibile'}; }
    bt.disabled = false; bt.textContent = '📲 Invia a me su WhatsApp';
    if(r.errore) return avviso(r.errore, 'err');
    avviso(r.avviso || `Inviati ${r.inviati} contatti sul tuo WhatsApp: tocca «Salva contatto» su ciascuno`, r.avviso ? 'err' : 'ok');
  },

  async copia(){ try { await navigator.clipboard.writeText(this._r.testo); avviso('Testo copiato', 'ok'); } catch(e){ avviso('Copia non riuscita', 'err'); } },

  async segnaSpostati(){
    try { await API.post('/rubrica-ea/segna', {voci: this._voci, esportato: true}); }
    catch(e){ return avviso('Server non raggiungibile', 'err'); }
    this._voci.forEach(v => this.esportati.add(this.chiave(v.tipo, v.id)));
    avviso('Segnati come già spostati in rubrica', 'ok');
    this.svuota();
    chiudiModale();
    if(typeof vistaCorrente !== 'undefined' && (vistaCorrente === 'clienti' || vistaCorrente === 'prospetti')) vaiA(vistaCorrente, true);
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `
  .ce-griglia{display:grid;grid-template-columns:1.4fr 1fr;gap:12px;align-items:start;margin:10px 0}
  .ce-testo{white-space:pre-wrap;background:#e7f7e4;border:1px solid #c4e8bd;border-radius:10px;padding:10px 12px;font-family:inherit;font-size:13.5px;margin:0;overflow-wrap:anywhere;max-height:220px;overflow-y:auto}
  .ce-qr{text-align:center}.ce-qr img{width:100%;max-width:230px;background:#fff;border:1px solid var(--bordo);border-radius:8px}
  .ce-qr small{display:block;color:var(--tenue);margin-top:4px}
  @media(max-width:700px){.ce-griglia{grid-template-columns:1fr}}
  .sel-barra{display:flex;align-items:center;gap:10px;background:#fff8d6;border:1px solid #e8d778;border-radius:8px;padding:8px 12px;margin:0 0 12px}
  .sel-elenco{margin:6px 0;padding-left:20px;max-height:120px;overflow-y:auto}
  .cl-sel-ea{font-size:11px;color:var(--ok,#159c62);white-space:nowrap}`;
  document.head.appendChild(st);
})();
