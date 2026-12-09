/* Azioni da fare (matrice importante/urgente): badge in barra laterale + Sessione di lavoro.
   Le azioni arrivano da /api/azioni (Agenda, Pagamenti, Comunicazioni, gestionale).
   La sessione le fa completare in ordine di priorità, passo passo, con l'aiuto dell'LLM. */

const Azioni = {
  dati: null,
  async carica(){
    try { this.dati = await fetch('/api/azioni').then(r => r.json()); }
    catch(e){ this.dati = null; }
    return this.dati;
  },
  async aggiornaBadge(){
    const d = await this.carica();
    if(!d) return;
    // solo gli strumenti di lavoro hanno i contatori (non Sessione, Note, Impostazioni…)
    const conAzioni = new Set(['dashboard','recap','agenda','clienti','prospetti','comunicazioni',
      'proposte','preventivi','locandine','documenti','archivio','manutenzione','pagamenti']);
    document.querySelectorAll('#sidebar .cap[data-vista]').forEach(a => {
      a.querySelector('.badge-quad')?.remove();
      if(!conAzioni.has(a.dataset.vista)) return;
      const b = (d.badge && d.badge[a.dataset.vista]) || {quad:{}};
      // quattro colonnine sempre presenti: Q1 urgente+importante, Q2 importante, Q3 urgente, Q4 da valutare.
      // Zero in trasparenza, così le colonne restano incolonnate.
      const wrap = document.createElement('span');
      wrap.className = 'badge-quad';
      [1,2,3,4].forEach(q => {
        const n = (b.quad && (b.quad[q] || b.quad[String(q)])) || 0;
        const col = (d.quadranti[q] || {}).colore || '#6B7280';
        const cell = document.createElement('span');
        cell.className = 'bq' + (n ? '' : ' zero');
        cell.textContent = n;
        if(n){ cell.style.background = col; }
        else { cell.style.color = col; }   // 0 sbiadito, colore del quadrante
        cell.title = (d.quadranti[q] || {}).nome + ': ' + n;
        wrap.appendChild(cell);
      });
      a.appendChild(wrap);
    });
    if(typeof Menu !== 'undefined') Menu.riassumi();
  }
};

const Lavoro = {
  dati: null,
  i: 0,

  async render(){
    this.dati = await Azioni.carica();
    if(!this.dati || !this.dati.azioni){
      return '<h1>Sessione di lavoro</h1><p style="color:var(--tenue)">Non riesco a leggere le azioni: riavvia il server.</p>';
    }
    this.i = 0;
    const d = this.dati;
    const Q = d.quadranti;
    const chip = q => `<div class="chip" style="background:${Q[q].colore}">${d.perQuadrante[q]||0}
      <small>${U.esc(Q[q].nome)}</small></div>`;
    return `<h1>Sessione di lavoro</h1>
      <p class="occhiello">Tutte le azioni da fare in ordine di importanza (matrice importante/urgente),
        una alla volta, con l'aiuto dell'assistente. ${d.arretrate ? `<b style="color:#DC2626">${d.arretrate} in arretrato.</b>` : ''}</p>
      <div class="lv-quad">${[1,2,3,4].map(chip).join('')}</div>
      <div id="lv-focus"></div>
      <h3 style="margin-top:22px">Tutte le azioni (${d.totale})</h3>
      <div class="lv-lista" id="lv-lista"></div>`;
  },

  // chiamato dal router dopo il render
  avvia(){
    if(!this.dati) return;
    this.mostra();
    this.lista();
  },

  vistaTitolo: {agenda:'Agenda', pagamenti:'Pagamenti', comunicazioni:'Comunicazioni', clienti:'Clienti'},

  mostra(){
    const box = document.getElementById('lv-focus');
    if(!box) return;
    const az = this.dati.azioni;
    if(!az.length){ box.innerHTML = '<div class="lv-focus" style="border-left-color:#16a34a"><h3>Tutto fatto 🎉</h3><p>Nessuna azione in sospeso.</p></div>'; return; }
    if(this.i >= az.length){ box.innerHTML = '<div class="lv-focus" style="border-left-color:#16a34a"><h3>Fine sessione</h3><p>Hai scorso tutte le azioni.</p><button class="b" onclick="Lavoro.i=0;Lavoro.mostra()">Ricomincia</button></div>'; return; }
    const a = az[this.i];
    const Q = this.dati.quadranti[a.q];
    box.innerHTML = `<div class="lv-focus" style="border-left-color:${Q.colore}">
      <div style="margin-bottom:8px">
        <span class="lv-tag" style="background:${Q.colore}">${U.esc(Q.nome)}</span>
        ${a.arretrata ? `<span class="lv-tag arr">In arretrato da ${a.giorniRitardo} gg</span>` : ''}
        <span style="color:var(--tenue);font-size:13px">Azione ${this.i+1} di ${az.length} · ${U.esc(this.vistaTitolo[a.vista]||a.vista)}${a.area ? ' · ' + U.esc(a.area) : ''}</span>
      </div>
      <h3>${U.esc(a.titolo)}</h3>
      ${a.ora ? `<p style="color:var(--tenue);margin:2px 0">Orario previsto: ${U.esc(a.ora)}${a.quando ? ' · ' + U.esc(a.quando) : ''}</p>` : ''}
      <div class="azioni" style="margin-top:12px">
        <button class="b primario" onclick="Lavoro.aiuto()">Come procedo?</button>
        <button class="b" onclick="Lavoro.vai('${a.vista}')">Vai allo strumento</button>
        <button class="b" onclick="Lavoro.fatto()">Fatto ✓</button>
        <button class="b fantasma" onclick="Lavoro.prossima()">Salta →</button>
      </div>
      <div id="lv-llm"></div>
    </div>`;
  },

  lista(){
    const el = document.getElementById('lv-lista');
    if(!el) return;
    const Q = this.dati.quadranti;
    el.innerHTML = this.dati.azioni.map((a,idx)=>`<div class="riga">
      <span class="lv-pallino" style="background:${Q[a.q].colore}"></span>
      <span style="flex:1">${U.esc(a.titolo)}</span>
      ${a.arretrata ? `<span style="color:#DC2626;font-size:12px">arretrata ${a.giorniRitardo}gg</span>` : ''}
      <span style="color:var(--tenue);font-size:12px">${U.esc(this.vistaTitolo[a.vista]||a.vista)}</span>
      <button class="b fantasma piccolo" onclick="Lavoro.i=${idx};Lavoro.mostra();window.scrollTo({top:0,behavior:'smooth'})">apri</button>
    </div>`).join('');
  },

  async aiuto(){
    const a = this.dati.azioni[this.i];
    const box = document.getElementById('lv-llm');
    box.innerHTML = '<div class="lv-llm"><span class="filo"></span> L\'assistente sta pensando…</div>';
    const prompt = `Sono un consulente tecnico commerciale di Realized S.r.l.. Devo completare questa azione:
"${a.titolo}" (priorità: ${this.dati.quadranti[a.q].nome}${a.arretrata ? ', in arretrato da ' + a.giorniRitardo + ' giorni' : ''}; area: ${a.area || a.vista}).
Dimmi in modo pratico e breve COME procedere passo passo per chiuderla adesso: 3-5 passi concreti,
e se serve un messaggio pronto (telefonata/WhatsApp/mail) scrivilo. Niente premesse.`;
    try{
      const r = await fetch('/api/llm/genera', {method:'POST', headers:{'content-type':'application/json'},
        body: JSON.stringify({prompt, sistema:'Assistente operativo del consulente commerciale. Concreto, in italiano, passo passo.', con_mansionario:true, max_token:700})})
        .then(x=>x.json());
      box.innerHTML = `<div class="lv-llm">${r.errore ? '⚠️ ' + U.esc(r.errore) : U.esc(r.testo||'').trim()}</div>`;
    }catch(e){ box.innerHTML = '<div class="lv-llm">⚠️ Assistente non raggiungibile.</div>'; }
  },

  vai(vista){ if(typeof vaiA === 'function') vaiA(vista); },

  async fatto(){
    const a = this.dati.azioni[this.i];
    if(a.fonte === 'agenda' && a.chiave){
      await fetch('/api/azioni/fatto', {method:'POST', headers:{'content-type':'application/json'},
        body: JSON.stringify({chiave:a.chiave})}).catch(()=>{});
    }
    if(a.fonte === 'comunicazioni-recap' && a.chiave){
      await fetch('/api/recap-comunicazioni/fatto', {method:'POST', headers:{'content-type':'application/json'},
        body: JSON.stringify({chiave:a.chiave})}).catch(()=>{});
    }
    this.dati.azioni.splice(this.i, 1);   // via dalla lista
    Azioni.aggiornaBadge();
    if(this.i >= this.dati.azioni.length) this.i = Math.max(0, this.dati.azioni.length - 1);
    this.mostra(); this.lista();
  },

  prossima(){ this.i++; this.mostra(); window.scrollTo({top:0, behavior:'smooth'}); }
};
