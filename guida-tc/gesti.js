/* Gesti di VinS sul telefono — v2. Uno, due e tre dita, configurabili.
   Ogni GESTO (es. «2 dita ⬅️») è collegato a un'AZIONE (es. «Cliente successivo»). La configurazione
   standard è in STANDARD; quella del telefono si cambia in «Altro → Gesti» e resta salvata su quel telefono.
   Zone escluse: 32 px dai bordi laterali (Indietro di Android), il calendario a tutto schermo (ha i suoi gesti),
   mappe, strisce che scorrono, campi in cui stai scrivendo. */
const Gesti = {
  CHIAVE: 'vins-gesti',
  BORDO: 32,

  // ------------------------------------------------------------ i gesti riconosciuti
  GESTI: {
    g1_sx:        ['1 dito ⬅️ sul contenuto', 'Navigare'],
    g1_dx:        ['1 dito ➡️ sul contenuto', 'Navigare'],
    g1_riga_dx:   ['1 dito ➡️ su una riga di elenco', 'Elenchi'],
    g1_riga_sx:   ['1 dito ⬅️ su una riga di elenco', 'Elenchi'],
    g1_giu_cima:  ['1 dito ⬇️ quando sei in cima', 'Navigare'],
    g1_lungo:     ['Pressione lunga su una riga', 'Elenchi'],
    g1_doppio:    ['Doppio tocco sul titolo in alto', 'Navigare'],
    g2_su:        ['2 dita ⬆️', 'Viste'],
    g2_giu:       ['2 dita ⬇️', 'Viste'],
    g2_sx:        ['2 dita ⬅️', 'Viste'],
    g2_dx:        ['2 dita ➡️', 'Viste'],
    g2_stringi:   ['Stringere 2 dita', 'Viste'],
    g2_allarga:   ['Allargare 2 dita', 'Viste'],
    g2_tocco:     ['Tocco con 2 dita', 'Navigare'],
    g3_su:        ['3 dita ⬆️', 'Scorciatoie'],
    g3_giu:       ['3 dita ⬇️', 'Scorciatoie'],
    g3_sx:        ['3 dita ⬅️', 'Scorciatoie'],
    g3_dx:        ['3 dita ➡️', 'Scorciatoie'],
    g3_tocco:     ['Tocco con 3 dita', 'Scorciatoie']
  },

  // ------------------------------------------------------------ la configurazione standard
  STANDARD: {
    g1_sx:'pagina_succ', g1_dx:'pagina_prec', g1_riga_dx:'riga_fatto', g1_riga_sx:'riga_rimanda',
    g1_giu_cima:'aggiorna', g1_lungo:'menu_riga', g1_doppio:'in_cima',
    g2_su:'raggruppa', g2_giu:'raggruppa', g2_sx:'elemento_succ', g2_dx:'elemento_prec',
    g2_stringi:'compatto', g2_allarga:'dettagliato', g2_tocco:'indietro',
    g3_su:'piu', g3_giu:'registra', g3_sx:'recente_succ', g3_dx:'recente_prec', g3_tocco:'cerca'
  },

  // ------------------------------------------------------------ le azioni possibili
  AZIONI: {
    nessuna:       ['— nessuna —', () => false],
    pagina_succ:   ['Pagina successiva (barra in basso)', () => Gesti.pagina(1)],
    pagina_prec:   ['Pagina precedente (barra in basso)', () => Gesti.pagina(-1)],
    riga_fatto:    ['Riga: fatto (chiamato, inviato, caricato)', (c) => Gesti.riga(c.riga, 'fatto')],
    riga_rimanda:  ['Riga: rimanda / salta', (c) => Gesti.riga(c.riga, 'rimanda')],
    menu_riga:     ['Menu della riga (chiama, WhatsApp, attività, apri)', (c) => Gesti.menuRiga(c.riga)],
    aggiorna:      ['Aggiorna (Sync G e ricarica la pagina)', () => { document.getElementById('sync-g')?.click(); vaiA(vistaCorrente); return 'Aggiorno…'; }],
    in_cima:       ['Torna in cima', () => { window.scrollTo({top:0, behavior:'smooth'}); return '⬆ In cima'; }],
    raggruppa:     ['Cambia raggruppamento dell’elenco', () => Gesti.raggruppa()],
    elemento_succ: ['Cliente / area successiva', () => Gesti.elemento(1)],
    elemento_prec: ['Cliente / area precedente', () => Gesti.elemento(-1)],
    compatto:      ['Vista compatta', () => { document.body.classList.add('v2-compatto'); Gesti.salvaPref('compatto', true); return '▤ Compatto'; }],
    dettagliato:   ['Vista dettagliata', () => { document.body.classList.remove('v2-compatto'); Gesti.salvaPref('compatto', false); return '▦ Dettagliato'; }],
    indietro:      ['Indietro (chiude la finestra o torna alla pagina prima)', () => Gesti.indietro()],
    piu:           ['Apri il ＋', () => { Piu.apri(); return ''; }],
    registra:      ['🎙 Registra una nota vocale', () => { NoteVocali.vaiARegistrare(); return '🎙 Registra'; }],
    attivita:      ['＋ Attività', () => { Attivita.apri(); return ''; }],
    calendario:    ['🗓 Calendario', () => { CalMobile.apri(); return ''; }],
    oggi:          ['☀ Vai a Oggi', () => { vaiA('oggi'); return '☀ Oggi'; }],
    cerca:         ['🔎 Cerca', () => Gesti.cerca()],
    recente_succ:  ['Pagina recente successiva', () => Gesti.recente(1)],
    recente_prec:  ['Pagina recente precedente', () => Gesti.recente(-1)]
  },

  ORDINE: ['oggi', 'urgenti', 'agenda', 'messaggi', 'clienti', 'sopralluoghi'],
  conf: null, recenti: [], iRecente: -1,

  // ------------------------------------------------------------ configurazione
  carica(){
    let c = {}; try { c = JSON.parse(localStorage.getItem(this.CHIAVE)) || {}; } catch(e){}
    this.conf = Object.assign({attivi:true}, this.STANDARD, c);
    try { if(JSON.parse(localStorage.getItem('vins-gesti-pref') || '{}').compatto) document.body.classList.add('v2-compatto'); } catch(e){}
  },
  salva(){ try { localStorage.setItem(this.CHIAVE, JSON.stringify(this.conf)); } catch(e){} },
  salvaPref(k, v){ try { const p = JSON.parse(localStorage.getItem('vins-gesti-pref') || '{}'); p[k] = v; localStorage.setItem('vins-gesti-pref', JSON.stringify(p)); } catch(e){} },
  esegui(gesto, ctx){
    if(!this.conf.attivi) return;
    const id = this.conf[gesto] || 'nessuna', a = this.AZIONI[id];
    if(!a || id === 'nessuna') return;
    let r; try { r = a[1](ctx || {}); } catch(e){ console.warn('[gesti]', e); r = false; }
    if(r !== false){ this.vibra(); if(r) this.etichetta(r); }
  },

  // ------------------------------------------------------------ azioni
  pagina(dir){
    const i = this.ORDINE.indexOf(vistaCorrente), n = this.ORDINE[(i < 0 ? 0 : i + dir + this.ORDINE.length) % this.ORDINE.length];
    vaiA(n); return '→ ' + ((VISTE[n] || {}).titolo || n);
  },
  RIGHE: '.og-riga, .pw-riga, .tabdati tbody tr, .tab tbody tr, .ab-tab tbody tr, .bz-bozza, .og-check',
  bottone(riga, parole){
    return [...riga.querySelectorAll('button, a.b')].find(b => parole.some(p => (b.textContent || '').toLowerCase().includes(p)));
  },
  riga(riga, cosa){
    if(!riga) return false;
    const b = cosa === 'fatto'
      ? this.bottone(riga, ['segna inviato', 'chiamato', 'caricata', 'approva', '✓', 'fatto'])
      : this.bottone(riga, ['non serve', 'rimanda', 'salta', 'scarta', 'più tardi']);
    if(!b) return cosa === 'fatto' ? '— niente da segnare qui' : '— niente da rimandare qui';
    riga.classList.add(cosa === 'fatto' ? 'g-ok' : 'g-no');
    setTimeout(() => b.click(), 180);
    return cosa === 'fatto' ? '✓ ' + b.textContent.trim().slice(0, 24) : '↷ ' + b.textContent.trim().slice(0, 24);
  },
  menuRiga(riga){
    if(!riga) return false;
    const tel = riga.querySelector('a[href^="tel:"]'), on = riga.innerHTML;
    const cid = (on.match(/Clienti\.apri\('([^']+)'\)/) || on.match(/Urgenti\.apri\('cliente','([^']+)'\)/) || [])[1];
    const nome = (riga.querySelector('b, strong, a') || {}).textContent || '';
    const num = tel ? tel.getAttribute('href').slice(4) : '';
    modale(`<h3>${U.esc(nome.trim().slice(0, 60) || 'Azioni')}</h3><div class="g-menu">
      ${num ? `<a class="b primario" href="tel:${U.esc(num)}">📞 Chiama</a>
        <a class="b" target="_blank" rel="noopener" href="https://wa.me/${U.esc(num.replace(/[^\d]/g, '').replace(/^3/, '393'))}">💬 WhatsApp</a>` : ''}
      <button class="b giallo" onclick="chiudiModale();Attivita.apri('${U.esc(cid || '')}')">＋ Attività</button>
      ${cid ? `<button class="b" onclick="chiudiModale();vaiA('clienti');setTimeout(()=>Clienti.apri('${U.esc(cid)}'),350)">👤 Apri la scheda</button>` : ''}
      <button class="b" onclick="chiudiModale()">Chiudi</button></div>`);
    return '';
  },
  raggruppa(){
    if(vistaCorrente === 'albert' && typeof Albert !== 'undefined'){
      const r = ['giorno', 'soggetto', 'tipo'], n = r[(r.indexOf(Albert.raggr) + 1) % r.length];
      Albert.raggr = n; vaiA('albert'); return '▤ Per ' + n;
    }
    return '— qui non si raggruppa';
  },
  elemento(dir){
    // scheda cliente aperta: cliente successivo nell'elenco visibile
    if(document.getElementById('velo')?.classList.contains('aperto') && Clienti._ultimoAperto){
      const el = (Clienti.visibili ? Clienti.visibili() : STATO.clienti), i = el.findIndex(c => c.id === Clienti._ultimoAperto);
      const c = el[(i + dir + el.length) % el.length];
      if(c){ Clienti.apri(c.id); return '👤 ' + c.nome; }
    }
    // sopralluogo aperto: area successiva
    if(vistaCorrente === 'sopralluoghi' && Sopralluoghi.sp && (Sopralluoghi.sp.aree || []).length){
      const a = Sopralluoghi.sp.aree, i = a.findIndex(x => x.id === Sopralluoghi.area), n = a[(i + dir + a.length) % a.length];
      Sopralluoghi.area = n.id; Sopralluoghi.voce = ''; Sopralluoghi.mostra(Sopralluoghi.sp); return '📷 ' + (n.nome || 'Area');
    }
    return false;
  },
  indietro(){
    if(document.getElementById('velo')?.classList.contains('aperto')){ chiudiModale(); return '✕ Chiuso'; }
    if(document.getElementById('piu-menu')){ document.getElementById('piu-menu').remove(); return ''; }
    history.back(); return '← Indietro';
  },
  cerca(){
    document.body.classList.add('menu');
    setTimeout(() => document.getElementById('q')?.focus(), 250);
    return '🔎 Cerca';
  },
  recente(dir){
    if(this.recenti.length < 2) return '— nessuna pagina recente';
    this.iRecente = Math.max(0, Math.min(this.recenti.length - 1, (this.iRecente < 0 ? this.recenti.length - 1 : this.iRecente) - dir));
    this._daRecente = true; vaiA(this.recenti[this.iRecente]);
    return '↺ ' + ((VISTE[this.recenti[this.iRecente]] || {}).titolo || '');
  },

  // ------------------------------------------------------------ riscontri
  vibra(){ try { navigator.vibrate && navigator.vibrate(15); } catch(e){} },
  etichetta(t){
    let e = document.getElementById('g-et');
    if(!e){ e = document.createElement('div'); e.id = 'g-et'; document.body.appendChild(e); }
    e.textContent = t; e.classList.add('vis');
    clearTimeout(this._t); this._t = setTimeout(() => e.classList.remove('vis'), 900);
  },

  // ------------------------------------------------------------ riconoscimento
  escluso(t){
    return !!(document.body.classList.contains('cm-aperto') || t.closest('#cm, .leaflet-container, .gm-style, .piu-striscia, .sp-griglia, #tel-barra, input, textarea, select, [contenteditable="true"]'));
  },
  avvia(){
    this.carica();
    // la pagina non deve ricaricarsi da sola tirando in giù: lo fa il gesto «Aggiorna»
    document.documentElement.style.overscrollBehaviorY = 'contain';
    const orig = vaiA;
    window.vaiA = async (v, a) => { if(!this._daRecente && this.recenti[this.recenti.length - 1] !== v){ this.recenti.push(v); this.recenti = this.recenti.slice(-8); this.iRecente = -1; } this._daRecente = false; return orig(v, a); };
    if(typeof Clienti !== 'undefined'){ const ap = Clienti.apri.bind(Clienti); Clienti.apri = id => { Clienti._ultimoAperto = id; return ap(id); }; }

    let s = null, lungo = null, ultimoTocco = 0;
    const centro = ts => { let x = 0, y = 0; [...ts].forEach(t => { x += t.clientX; y += t.clientY; }); return {x:x / ts.length, y:y / ts.length}; };
    const dist = ts => ts.length > 1 ? Math.hypot(ts[0].clientX - ts[1].clientX, ts[0].clientY - ts[1].clientY) : 0;

    document.addEventListener('touchstart', e => {
      if(!this.conf.attivi || this.escluso(e.target)) { s = null; return; }
      const n = e.touches.length, c = centro(e.touches);
      if(c.x < this.BORDO || c.x > window.innerWidth - this.BORDO){ s = null; return; }
      clearTimeout(lungo);
      if(!s || n > s.n) s = {n, x:c.x, y:c.y, d:dist(e.touches), t:Date.now(), riga:e.target.closest(this.RIGHE), cima:window.scrollY <= 0,
                              titolo:!!e.target.closest('.briciole, #contenuto h1'), fatto:false, mosso:false};
      if(n === 1 && s.riga) lungo = setTimeout(() => { if(s && !s.mosso && s.n === 1){ s.fatto = true; this.esegui('g1_lungo', s); } }, 550);
    }, {passive:true});

    document.addEventListener('touchmove', e => {
      if(!s) return;
      const c = centro(e.touches), dx = c.x - s.x, dy = c.y - s.y;
      if(Math.hypot(dx, dy) > 10){ s.mosso = true; clearTimeout(lungo); }
      s.ux = c.x; s.uy = c.y; if(e.touches.length > 1) s.ud = dist(e.touches);
      // la riga segue il dito, per far capire cosa succede
      if(s.n === 1 && s.riga && Math.abs(dx) > Math.abs(dy) * 1.5 && Math.abs(dx) > 12){ s.riga.style.transform = `translateX(${dx * 0.6}px)`; s.riga.style.transition = 'none'; }
      if(s.n >= 2) e.preventDefault();       // due/tre dita: niente zoom né scorrimento del browser
    }, {passive:false});

    document.addEventListener('touchend', e => {
      clearTimeout(lungo);
      if(!s || e.touches.length) return;
      const x = s; s = null;
      if(x.riga){ x.riga.style.transition = ''; x.riga.style.transform = ''; }
      if(x.fatto) return;
      const dx = (x.ux ?? x.x) - x.x, dy = (x.uy ?? x.y) - x.y, durata = Date.now() - x.t, m = Math.hypot(dx, dy);
      const oriz = Math.abs(dx) > 60 && Math.abs(dx) > 1.6 * Math.abs(dy), vert = Math.abs(dy) > 60 && Math.abs(dy) > 1.6 * Math.abs(dx);
      if(x.n === 1){
        if(!x.mosso && x.titolo && Date.now() - ultimoTocco < 350){ ultimoTocco = 0; return this.esegui('g1_doppio'); }
        if(!x.mosso){ ultimoTocco = x.titolo ? Date.now() : 0; return; }
        if(oriz && x.riga) return this.esegui(dx > 0 ? 'g1_riga_dx' : 'g1_riga_sx', x);
        if(oriz && Math.abs(dx) > window.innerWidth * 0.3) return this.esegui(dx < 0 ? 'g1_sx' : 'g1_dx');
        if(vert && dy > 90 && x.cima && window.scrollY <= 0) return this.esegui('g1_giu_cima');
        return;
      }
      const g = x.n === 2 ? 'g2' : 'g3';
      if(x.n === 2 && x.ud){
        const k = x.ud / x.d;
        if(k > 1.3) return this.esegui('g2_allarga');
        if(k < 0.75) return this.esegui('g2_stringi');
      }
      if(m < 15 && durata < 300) return this.esegui(g + '_tocco');
      if(oriz) return this.esegui(g + (dx < 0 ? '_sx' : '_dx'));
      if(vert) return this.esegui(g + (dy < 0 ? '_su' : '_giu'));
    });
  },

  // ------------------------------------------------------------ pagina di configurazione e guida
  render(){
    const gruppi = {};
    Object.entries(this.GESTI).forEach(([k, [n, gr]]) => (gruppi[gr] = gruppi[gr] || []).push([k, n]));
    const diverso = k => this.conf[k] !== this.STANDARD[k];
    return `<h1>Gesti sul telefono</h1>
      <p class="occhiello">Con 1, 2 e 3 dita navighi VinS senza cercare i pulsanti. Qui sotto la configurazione di questo telefono:
        cambia l’azione di ogni gesto, oppure torna allo standard. <a href="#" onclick="Tour.avvia('gesti');return false">▶ Tutorial dei gesti</a></p>
      <div class="scheda"><label class="interruttore"><input type="checkbox" ${this.conf.attivi ? 'checked' : ''}
          onchange="Gesti.conf.attivi=this.checked;Gesti.salva();avviso(this.checked?'Gesti attivi':'Gesti spenti','ok')"> <b>Gesti attivi su questo telefono</b></label>
        <p class="cl-origine">Restano sempre liberi i bordi laterali (Indietro di Android), il bordo in basso (Home), il calendario a tutto schermo (ha i suoi gesti), mappe e campi di testo.</p></div>
      ${Object.entries(gruppi).map(([gr, el]) => `<section class="scheda"><h3>${U.esc(gr)}</h3><table class="tab g-tab"><tbody>
        ${el.map(([k, n]) => `<tr class="${diverso(k) ? 'g-diverso' : ''}"><td><b>${U.esc(n)}</b>${diverso(k) ? '<br><small class="cl-origine">standard: ' + U.esc(this.AZIONI[this.STANDARD[k]][0]) + '</small>' : ''}</td>
          <td><select onchange="Gesti.conf['${k}']=this.value;Gesti.salva();vaiA('gesti')">${Object.entries(this.AZIONI).map(([a, [t]]) =>
            `<option value="${a}" ${this.conf[k] === a ? 'selected' : ''}>${U.esc(t)}</option>`).join('')}</select></td></tr>`).join('')}
      </tbody></table></section>`).join('')}
      <section class="scheda"><h3>Barra in basso</h3>
        <p class="cl-origine">4 tasti, 2 a sinistra e 2 a destra del ＋: ${Piu.barra().map(id => U.esc(Piu.FUNZIONI()[id][1])).join(' · ')}.
          Per cambiarli apri il ＋, tieni premuta una tessera e trascinala su un tasto; trascinando un tasto su un altro si scambiano.</p>
        <button class="b" onclick="Piu.standard();vaiA('gesti')">↺ Barra standard (Oggi · Chiama · Calendario · Messaggi)</button></section>
      <div class="azioni"><button class="b" onclick="if(confirm('Tornare alla configurazione standard dei gesti?')){Gesti.conf=Object.assign({attivi:true},Gesti.STANDARD);Gesti.salva();vaiA('gesti');}">↺ Torna allo standard</button>
        <button class="b primario" onclick="Tour.avvia('gesti')">▶ Tutorial</button></div>`;
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `
  #g-et{position:fixed;left:50%;top:42%;transform:translate(-50%,-50%);z-index:9500;background:rgba(0,31,82,.9);color:#fff;font-weight:700;
    font-size:18px;padding:12px 20px;border-radius:14px;opacity:0;pointer-events:none;transition:opacity .2s;max-width:80vw;text-align:center}
  #g-et.vis{opacity:1}
  .g-ok{background:color-mix(in srgb, #16a34a 18%, #fff)!important;transition:background .2s}
  .g-no{background:color-mix(in srgb, #dc2626 14%, #fff)!important;transition:background .2s}
  .g-menu{display:flex;flex-direction:column;gap:8px}
  .g-menu .b{min-height:48px;justify-content:center;font-size:16px}
  .g-tab select{margin:0}
  .g-diverso td{background:#fffbeb}
  body.v2-compatto #contenuto .og-riga, body.v2-compatto #contenuto tr{padding-top:2px!important;padding-bottom:2px!important}
  body.v2-compatto #contenuto small.cl-origine, body.v2-compatto #contenuto .occhiello{display:none}
  body.v2-compatto #contenuto{font-size:14px}`;
  document.head.appendChild(st);
  setTimeout(() => Gesti.avvia(), 1200);
})();
