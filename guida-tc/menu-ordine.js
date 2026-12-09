/* v3.17.0 — Ordine del menu: sposta su/giù, porta in primo piano o in «Altro», ordina per nome o per uso.
   L'ordine si salva sul server (dati/menu-ordine.json), così vale anche sul telefono. */
const MenuOrdine = {
  GRUPPI: {principale: '#menu .gruppo-voci.principale', altro: '#menu .gruppo-voci[data-gruppo="altro"]'},
  NOMI: {principale: 'In primo piano', altro: 'Altro'},
  stato: null, uso: {},
  cont(g){ return document.querySelector(this.GRUPPI[g]); },
  voci(g){ const c = this.cont(g); return c ? [...c.querySelectorAll(':scope > a.cap[data-vista]')] : []; },
  nome(a){ return (a.querySelector('span:last-child') || a).textContent.trim(); },
  attuale(){ const o = {}; for(const g in this.GRUPPI) o[g] = this.voci(g).map(a => a.dataset.vista); return o; },
  async avvia(){
    return;   // v3.19.3: menu fisso a 7 pagine (l'ordine salvato non si applica più)
    this.originale = this.originale || this.attuale();
    try { this.stato = await (await fetch('/api/menu-ordine')).json(); } catch(e){ this.stato = null; }
    if(this.stato && this.stato.gruppi) this.applica(this.stato.gruppi);
    const t = document.querySelector('#menu .gruppo[data-gruppo="altro"]');
    if(t && !document.getElementById('menu-ordina')){
      const b = document.createElement('button'); b.id = 'menu-ordina'; b.className = 'menu-ordina'; b.textContent = '⇅ Ordina menu';
      b.onclick = e => { e.stopPropagation(); this.apri(); };
      const nav = document.getElementById('menu'); nav.insertBefore(b, nav.firstChild);
    }
  },
  applica(gruppi){
    const tutte = {}; for(const g in this.GRUPPI) this.voci(g).forEach(a => tutte[a.dataset.vista] = a);
    for(const g in this.GRUPPI){
      const c = this.cont(g); if(!c) continue;
      (gruppi[g] || []).forEach(id => { if(tutte[id]){ c.appendChild(tutte[id]); delete tutte[id]; } });
    }
    // voci nuove (non ancora nell'ordine salvato) restano dove sono, in fondo al loro gruppo
  },
  async salva(){
    const g = this.attuale();
    try { await fetch('/api/menu-ordine', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({gruppi: g})}); } catch(e){}
  },
  async caricaUso(){
    try {
      const u = await (await fetch('/api/uso?giorni=30')).json(); this.uso = {};
      (u.ui || []).forEach(([k, n]) => { if(k.startsWith('vista:')) this.uso[k.slice(6)] = n; });
    } catch(e){ this.uso = {}; }
  },
  sposta(id, d){
    for(const g in this.GRUPPI){
      const v = this.voci(g), i = v.findIndex(a => a.dataset.vista === id);
      if(i < 0) continue;
      const j = i + d; if(j < 0 || j >= v.length) return;
      if(d < 0) this.cont(g).insertBefore(v[i], v[j]); else this.cont(g).insertBefore(v[j], v[i]);
    }
    this.salva(); this.disegna();
  },
  cambiaGruppo(id){
    for(const g in this.GRUPPI){
      const a = this.voci(g).find(x => x.dataset.vista === id);
      if(a){ const altro = g === 'principale' ? 'altro' : 'principale'; this.cont(altro).appendChild(a); break; }
    }
    this.salva(); this.disegna();
  },
  ordina(g, modo){
    const v = this.voci(g);
    v.sort(modo === 'nome' ? (a, b) => this.nome(a).localeCompare(this.nome(b), 'it')
                          : (a, b) => (this.uso[b.dataset.vista] || 0) - (this.uso[a.dataset.vista] || 0) || this.nome(a).localeCompare(this.nome(b), 'it'));
    v.forEach(a => this.cont(g).appendChild(a));
    this.salva(); this.disegna();
  },
  ordinaTutti(modo){ for(const g in this.GRUPPI) this.ordina(g, modo); },
  ripristina(){ this.applica(this.originale); this.salva(); this.disegna(); },
  async apri(){ await this.caricaUso(); modale('<div id="mo-corpo"></div>'); this.disegna(); },
  disegna(){
    const el = document.getElementById('mo-corpo'); if(!el) return;
    const lista = g => this.voci(g).map((a, i, arr) => `<div class="mo-riga"><span class="mo-ic">${(a.querySelector('.num') || {}).textContent || ''}</span>
        <span class="mo-n">${U.esc(this.nome(a))}</span><span class="mo-uso" title="aperture negli ultimi 30 giorni">${this.uso[a.dataset.vista] || 0}</span>
        <button class="b piccolo" ${i ? '' : 'disabled'} onclick="MenuOrdine.sposta('${a.dataset.vista}',-1)" title="Su">↑</button>
        <button class="b piccolo" ${i < arr.length - 1 ? '' : 'disabled'} onclick="MenuOrdine.sposta('${a.dataset.vista}',1)" title="Giù">↓</button>
        <button class="b piccolo" onclick="MenuOrdine.cambiaGruppo('${a.dataset.vista}')" title="${g === 'principale' ? 'Sposta in Altro' : 'Porta in primo piano'}">${g === 'principale' ? '⤓ Altro' : '⤒ Primo piano'}</button></div>`).join('');
    el.innerHTML = `<h2>⇅ Ordina il menu</h2>
      <p class="tenue">Sposta le voci con ↑ ↓, portale in primo piano o in «Altro», oppure ordinale in un colpo. Il numero è quante volte hai aperto la voce negli ultimi 30 giorni. L'ordine si salva da solo e vale su tutti i dispositivi.</p>
      <div class="mo-tutti"><b>Tutto il menu:</b> <button class="b piccolo" onclick="MenuOrdine.ordinaTutti('uso')">Più usati prima</button>
        <button class="b piccolo" onclick="MenuOrdine.ordinaTutti('nome')">A → Z</button> <button class="b piccolo" onclick="MenuOrdine.ripristina()">Ripristina l'ordine iniziale</button></div>
      ${Object.keys(this.GRUPPI).map(g => `<div class="mo-gruppo"><div class="mo-testa"><b>${this.NOMI[g]}</b>
        <button class="b piccolo" onclick="MenuOrdine.ordina('${g}','uso')">Più usati</button><button class="b piccolo" onclick="MenuOrdine.ordina('${g}','nome')">A → Z</button></div>${lista(g)}</div>`).join('')}`;
  }
};
