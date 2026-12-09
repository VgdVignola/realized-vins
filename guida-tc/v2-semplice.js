/* VinS v2 — fase 3 (punti 4–7): uso più semplice.
   · Messaggi: UNA casella «Da inviare» (promemoria WhatsApp + bozze: recap, solleciti, ricevute, fidelizzazione)
   · Un solo tasto ＋ al posto di REC, 🐞, piramide e VgdV (che restano raggiungibili dal suo menu)
   · Riquadri WhatsApp e Mail in alto chiusi: si aprono con ▾
   · Scheda cliente: azioni rapide in testa (📞 💬 ✉️ 🧭 ＋ ✏️) e avviso di possibile doppione */

const Messaggi = {
  /* v3.17.10 — pulizia: promemoria e bozze rimasti da inviare con data PRIMA di oggi → «non serve» / scartati.
     Esclusi i solleciti (scartarli li segnerebbe come fatti) e le bozze di prova (🧪). Si conferma con l'elenco. */
  async pulisci(){
    const oggi = U.oggi(), recap = (document.getElementById('ms-recap') || {}).checked;
    try { await PromemoriaWA.carica(); } catch(e){}
    let bz = {bozze:[]}; try { bz = await API.get('/bozze'); } catch(e){}
    const pr = ((PromemoriaWA.d || {}).programmati || []).filter(x => ['programmato', 'da_inviare'].includes(x.stato) && (x.quando || '').slice(0, 10) < oggi);
    const bo = (bz.bozze || []).filter(b => b.tipo !== 'sollecito' && !/PROVA|🧪/.test(b.nomeMomento || '') && ((recap && b.tipo === 'recap') || ((b.dovutoIl || b.creata || '').slice(0, 10) < oggi && (b.dovutoIl || b.creata)))
      && !(!recap && b.momento !== 'dopo' && ((b.evento || {}).inizio || ((b.evento || {}).chiave || '').split('|')[1] || '').slice(0, 10) >= oggi));   // i recap di appuntamenti futuri restano
    if(!pr.length && !bo.length) return avviso('Niente da pulire: nessun messaggio rimasto indietro ✓', 'ok');
    const el = pr.map(x => '• 🔔 ' + (x.quando || '').slice(0, 10) + ' ' + ((x.evento || {}).titolo || x.chiave)).concat(bo.map(b => '• ✉ ' + (b.dovutoIl || '').slice(0, 10) + ' ' + (b.cliente || '') + ' · ' + (b.nomeMomento || b.tipo)));
    if(!confirm('Segno «non serve» ' + (pr.length + bo.length) + ' messaggi non inviati' + (recap ? ' (recap compresi)' : ' prima di oggi') + ':\n\n' + el.slice(0, 30).join('\n') + (el.length > 30 ? '\n… e altri ' + (el.length - 30) : '') + '\n\nNon parte niente. Procedo?')) return;
    let n = 0;
    for(const x of pr){ const r = await API.post('/promemoria-wa/segna', {chiave:x.chiave, stato:'saltato'}).catch(() => ({})); if(!r.errore) n++; }
    for(const b of bo){ const r = await API.post('/bozze/scarta', {id:b.id, testo:b.testo, oggetto:b.oggetto, canale:b.canale}).catch(() => ({})); if(!r.errore) n++; }
    avviso('🧹 ' + n + ' messaggi tolti da «da inviare»', 'ok');
    vaiA('messaggi');
  },
  async render(){
    try { await PromemoriaWA.carica(); } catch(e){}
    try { await ModelliWA.carica(); } catch(e){}
    return `<h1>Messaggi da inviare</h1>
      <p class="occhiello">Tutto quello che c’è da mandare, in un posto: promemoria degli appuntamenti e bozze
        (recap, solleciti, ricevute, fidelizzazione). Il tono si cambia sopra ogni testo; niente parte senza di te.
        Canali e impostazioni: <a href="#" onclick="vaiA('comunicazioni');return false">Comunicazioni</a>.</p>
      <div class="azioni"><button class="b" onclick="Messaggi.pulisci()" title="Segna «non serve» tutto ciò che era da inviare prima di oggi (promemoria e bozze). Solleciti e prove esclusi.">🧹 Pulisci i non inviati fino a ieri</button>
        <label class="cl-origine"><input type="checkbox" id="ms-recap"> pulisci anche i recap degli appuntamenti (anche futuri)</label></div>
      ${ModelliWA.box()}
      ${PromemoriaWA.box()}
      <h2>Bozze da approvare</h2>
      ${Bozze.corpo()}`;
  }
};

/* ＋ e barra in basso: UN catalogo di funzioni. La barra ha 4 posti (2 a sinistra, 2 a destra del ＋);
   nel ＋ ci sono tutte le funzioni importanti: quelle già nella barra sono trasparenti e non cliccabili.
   Pressione lunga su una tessera del ＋ e trascina su un posto della barra = la sostituisce;
   pressione lunga su un tasto della barra e trascina su un altro = si scambiano. Salvato su questo telefono. */
const Piu = {
  CHIAVE: 'vins-barra',
  STANDARD: ['oggi', 'chiama', 'calendario', 'messaggi'],
  FUNZIONI(){
    const vai = (vista, poi) => async () => { await vaiA(vista); if(poi) setTimeout(poi, 350); };
    return {
      agente:      ['🤖', 'Agente', 'ricerche, estrazioni, documenti', () => Agente.apri()],
      oggi:        ['☀', 'Oggi', 'la giornata', vai('oggi'), 'oggi'],
      chiama:      ['📞', 'Chiama', 'da telefonare', vai('urgenti'), 'urgenti'],
      calendario:  ['🗓', 'Calendario', 'a tutto schermo con i gesti', () => (typeof CalMobile !== 'undefined' ? CalMobile.apri() : vaiA('agenda'))],
      messaggi:    ['✉', 'Messaggi', 'da inviare', vai('messaggi'), 'messaggi'],
      attivita:    ['＋', 'Attività', 'chiamata, incontro, sopralluogo', () => Attivita.apri()],
      cliente:     ['👤', 'Nuovo cliente', 'anche da foto o testo', vai('clienti', () => Clienti.modifica())],
      preventivo:  ['%', 'Nuovo preventivo', 'offerta M-COM-4', vai('preventivi', () => PrevListini.apri())],
      sopralluogo: ['📷', 'Nuovo sopralluogo', 'scheda, aree e foto', vai('sopralluoghi', () => Sopralluoghi.nuovo())],
      bigliettino: ['📇', 'Bigliettino', 'foto del biglietto → rubrica', vai('bigliettini'), 'bigliettini'],
      registra:    ['🎙', 'Registra', 'nota vocale, recap delle 18', () => NoteVocali.vaiARegistrare()],
      clienti:     ['◉', 'Clienti', 'anagrafica e schede', vai('clienti'), 'clienti'],
      agenda:      ['◫', 'Agenda', 'matrice e impegni', vai('agenda'), 'agenda'],
      albert:      ['⇧', 'gestionale', 'da caricare', vai('albert'), 'albert'],
      pianotc:     ['🧭', 'Piano T.C.', 'il giovedì entro le 17', vai('pianotc'), 'pianotc'],
      piramide:    ['🔺', 'Piramide', 'telefonata di 5 minuti', () => document.getElementById('pir-bolla')?.click()],
      vgdv:        ['💬', 'VgdV', 'mansionario, numeri, clienti', () => document.getElementById('assist-bolla')?.click()],
      segnala:     ['🐞', 'Segnala', 'bug o idea su VinS', () => NoteVocali.segnala()]
    };
  },
  barra(){
    let b = null; try { b = JSON.parse(localStorage.getItem(this.CHIAVE)); } catch(e){}
    const f = this.FUNZIONI();
    return Array.isArray(b) && b.length === 4 && b.every(x => f[x]) ? b : this.STANDARD.slice();
  },
  salvaBarra(b){ try { localStorage.setItem(this.CHIAVE, JSON.stringify(b)); } catch(e){} if(typeof Telefono !== 'undefined') Telefono.disegna(); },
  esegui(id){ const f = this.FUNZIONI()[id]; if(f) f[3](); },

  monta(){
    if(document.getElementById('piu-bolla')) return;
    document.body.classList.add('v2-un-tasto');
    const b = document.createElement('button');
    b.id = 'piu-bolla'; b.className = 'piu-bolla'; b.textContent = '＋'; b.title = 'Tutte le funzioni';
    b.onclick = () => this.apri();
    document.body.appendChild(b);
    setInterval(() => b.classList.toggle('recap', !!document.querySelector('#rec-bolla.recap')), 5000);
  },

  apri(){
    let m = document.getElementById('piu-menu');
    if(m){ m.remove(); return; }
    const f = this.FUNZIONI(), inBarra = this.barra(), telefono = window.matchMedia('(max-width:700px)').matches;
    m = document.createElement('div'); m.id = 'piu-menu'; m.className = 'piu-menu';
    m.innerHTML = `<button class="piu-fr" data-d="-1" aria-label="Indietro">◀</button>
      <div class="piu-striscia">${Object.entries(f).map(([id, [ic, t, s]]) => {
        const fisso = telefono && inBarra.includes(id);
        return `<button class="piu-tessera ${fisso ? 'in-barra' : ''}" data-id="${id}" ${fisso ? 'aria-disabled="true"' : ''}>
          <span>${ic}</span><b>${t}</b><small>${fisso ? 'già nella barra' : s}</small></button>`; }).join('')}</div>
      <button class="piu-fr" data-d="1" aria-label="Avanti">▶</button>
      ${telefono ? '<div class="piu-aiuto">Tieni premuta una tessera e trascinala su un tasto della barra per sostituirlo</div>' : ''}`;
    const str = m.querySelector('.piu-striscia');
    m.querySelectorAll('.piu-tessera').forEach(x => {
      x.onclick = () => { if(x.classList.contains('in-barra') || this._trascinato) return; m.remove(); this.esegui(x.dataset.id); };
      if(telefono) this.trascinabile(x, x.dataset.id, 'menu');
    });
    m.querySelectorAll('.piu-fr').forEach(x => x.onclick = e => { e.stopPropagation(); str.scrollBy({left:+x.dataset.d * str.clientWidth * 0.8, behavior:'smooth'}); });
    str.addEventListener('wheel', e => { if(Math.abs(e.deltaY) > Math.abs(e.deltaX)){ e.preventDefault(); str.scrollLeft += e.deltaY; } }, {passive:false});
    document.body.appendChild(m);
    setTimeout(() => document.addEventListener('click', function via(e){
      if(!e.target.closest('#piu-menu') && !e.target.closest('#piu-bolla') && !e.target.closest('.tel-piu')){ m.remove(); document.removeEventListener('click', via, true); }
    }, true), 0);
  },

  /* pressione lunga (450 ms) → la tessera si stacca e segue il dito; si lascia su un tasto della barra */
  trascinabile(el, id, da){
    let t = null, ghost = null, st = null;
    const fine = () => { clearTimeout(t); t = null; };
    el.addEventListener('touchstart', e => {
      if(e.touches.length !== 1) return;
      const p = e.touches[0]; st = {x:p.clientX, y:p.clientY};
      t = setTimeout(() => {
        try { navigator.vibrate && navigator.vibrate(20); } catch(_){}
        this._trascinato = true;
        ghost = el.cloneNode(true); ghost.classList.add('piu-ghost'); ghost.classList.remove('in-barra');
        document.body.appendChild(ghost); this.muovi(ghost, p.clientX, p.clientY);
        document.body.classList.add('piu-trascino');
      }, 450);
    }, {passive:true});
    el.addEventListener('touchmove', e => {
      const p = e.touches[0];
      if(!ghost){ if(st && Math.hypot(p.clientX - st.x, p.clientY - st.y) > 10) fine(); return; }
      e.preventDefault(); this.muovi(ghost, p.clientX, p.clientY);
      document.querySelectorAll('#tel-barra .tel-posto').forEach(b => b.classList.remove('bersaglio'));
      ghost.style.visibility = 'hidden';
      const sotto = document.elementFromPoint(p.clientX, p.clientY)?.closest('.tel-posto');
      ghost.style.visibility = '';
      if(sotto) sotto.classList.add('bersaglio');
    }, {passive:false});
    el.addEventListener('touchend', e => {
      fine();
      if(!ghost) return;
      const p = e.changedTouches[0];
      ghost.style.visibility = 'hidden';
      const sotto = document.elementFromPoint(p.clientX, p.clientY)?.closest('.tel-posto');
      ghost.remove(); ghost = null; document.body.classList.remove('piu-trascino');
      document.querySelectorAll('.tel-posto.bersaglio').forEach(b => b.classList.remove('bersaglio'));
      setTimeout(() => this._trascinato = false, 300);
      if(!sotto) return;
      const b = this.barra(), i = +sotto.dataset.i, f = this.FUNZIONI();
      if(da === 'barra'){ const j = b.indexOf(id); [b[i], b[j]] = [b[j], b[i]]; }
      else { if(b.includes(id)) return; b[i] = id; }
      this.salvaBarra(b);
      if(document.getElementById('piu-menu')){ document.getElementById('piu-menu').remove(); this.apri(); }
      try { Gesti.etichetta((da === 'barra' ? '⇄ ' : '↧ ') + f[id][1]); } catch(_){}
    });
  },
  muovi(g, x, y){ g.style.left = (x - 50) + 'px'; g.style.top = (y - 60) + 'px'; },
  standard(){ this.salvaBarra(this.STANDARD.slice()); }
};

const Pannelli = {
  // WhatsApp e Mail in alto: chiusi (solo nome, pallino e «ultime 24 h»), ▾ apre l'elenco dei messaggi
  monta(){
    ['wa-switch', 'mail-switch'].forEach(id => {
      const b = document.getElementById(id);
      if(!b || b.querySelector('.pan-apri')) return;
      const t = document.createElement('span');
      t.className = 'pan-apri'; t.textContent = '▾'; t.title = 'Mostra gli ultimi messaggi';
      t.onclick = e => { e.stopPropagation(); b.classList.toggle('pan-aperto'); t.textContent = b.classList.contains('pan-aperto') ? '▴' : '▾'; };
      b.appendChild(t);
    });
  }
};

// scheda cliente: barra azioni rapide + doppione, prima della riga «Settore»
(function(){
  if(typeof Clienti === 'undefined' || !Clienti.barraSettore) return;
  const orig = Clienti.barraSettore.bind(Clienti);
  const norm = s => (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').split(/[^a-z0-9]+/).filter(x => x.length > 1).sort().join(' ');
  Clienti.barraSettore = function(c){
    const tel = (c.telefono || c.cellulare || '').replace(/[^\d+]/g, ''), wa = tel.replace(/^\+/, '').replace(/^3/, '393');
    const dove = c.indirizzo || '';
    const dop = STATO.clienti.filter(x => x.id !== c.id && norm(x.nome) && norm(x.nome) === norm(c.nome));
    return `<div class="cl-rapide">
        ${tel ? `<a class="b primario" href="tel:${U.esc(tel)}">📞 Chiama</a><a class="b" href="https://wa.me/${U.esc(wa)}" target="_blank" rel="noopener">💬 WhatsApp</a>` : ''}
        ${c.email ? `<a class="b" href="mailto:${U.esc(c.email)}">✉️ Mail</a>` : ''}
        ${dove ? `<a class="b" href="https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(dove)}" target="_blank" rel="noopener">🧭 Naviga</a>` : ''}
        <button class="b giallo" onclick="Attivita.apri('${U.esc(c.id)}')">＋ Attività</button>
        <button class="b" onclick="Clienti.modifica('${U.esc(c.id)}')">✏️ Modifica</button></div>
      ${dop.length ? `<div class="box giallo"><p>Possibile doppione: ${dop.map(x => `<a href="#" onclick="Clienti.apri('${U.esc(x.id)}');return false">${U.esc(x.nome)}</a>`).join(', ')}
        — <button class="b piccolo" onclick="chiudiModale();Clienti._dopLista=undefined;Clienti.pulisciDoppioni()">🧹 Pulisci doppioni</button></p></div>` : ''}
      ${orig(c)}`;
  };
})();

(function(){
  const st = document.createElement('style');
  st.textContent = `
  /* menu corto */
  #menu .gruppo-voci.principale{margin:6px 0 10px}
  #menu .gruppo-voci.principale .cap{font-size:15px;padding-top:9px;padding-bottom:9px}
  /* un solo tasto: gli altri pulsanti fluttuanti si nascondono (restano nel menu del ＋) */
  body.v2-un-tasto #rec-bolla, body.v2-un-tasto #segnala-bolla, body.v2-un-tasto #pir-bolla, body.v2-un-tasto #assist-bolla{display:none!important}
  .piu-bolla{position:fixed;right:22px;bottom:22px;z-index:900;width:62px;height:62px;border-radius:50%;border:0;cursor:pointer;
    background:#001F52;color:#F5E84B;font-size:34px;line-height:1;box-shadow:0 8px 24px rgba(0,0,0,.3)}
  .piu-bolla.recap{animation:nvpulsa 1.2s infinite;background:#dc2626;color:#fff}
  .piu-menu{position:fixed;left:50%;transform:translateX(-50%);bottom:96px;z-index:901;background:#fff;border-radius:16px;
    box-shadow:0 12px 40px rgba(0,0,0,.3);padding:8px;display:flex;align-items:center;gap:4px;width:min(760px, calc(100vw - 24px));box-sizing:border-box}
  .piu-striscia{flex:1;display:flex;gap:8px;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;-webkit-overflow-scrolling:touch;padding:4px}
  .piu-striscia::-webkit-scrollbar{display:none}
  .piu-tessera{flex:0 0 132px;scroll-snap-align:start;display:flex;flex-direction:column;align-items:center;gap:3px;text-align:center;
    border:1px solid var(--bordo);background:#f8fafc;border-radius:14px;padding:12px 8px;cursor:pointer;font:inherit;min-height:112px}
  .piu-tessera:hover{background:#eef2ff;border-color:#c7d2fe}
  .piu-tessera span{font-size:28px;line-height:1.1}
  .piu-tessera small{color:var(--tenue);font-size:11px;line-height:1.2}
  .piu-tessera.in-barra{opacity:.35;pointer-events:none;filter:grayscale(1)}
  .piu-menu{flex-wrap:wrap}
  .piu-aiuto{flex:1 0 100%;text-align:center;font-size:11px;color:var(--tenue);padding-top:4px}
  .piu-ghost{position:fixed;z-index:9999;width:100px;pointer-events:none;opacity:.92;transform:scale(1.08);box-shadow:0 10px 30px rgba(0,0,0,.35)}
  body.piu-trascino .piu-striscia{overflow-x:hidden}
  .piu-fr{flex:none;width:34px;height:60px;border:0;border-radius:10px;background:#f1f5f9;cursor:pointer;font-size:14px}
  body.cm-aperto .piu-bolla{display:none}
  /* riquadri WhatsApp e Mail chiusi */
  #wa-switch:not(.pan-aperto) .u5-cerca, #mail-switch:not(.pan-aperto) .u5-cerca,
  #wa-switch:not(.pan-aperto) .u5, #mail-switch:not(.pan-aperto) .u5{display:none!important}
  .pan-apri{margin-left:8px;padding:0 8px;border-radius:6px;background:rgba(0,0,0,.06);cursor:pointer;font-weight:700}
  /* scheda cliente */
  .cl-rapide{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}
  @media(max-width:700px){ .piu-bolla{right:16px;bottom:16px} .piu-fr{display:none} .piu-tessera{flex-basis:118px} }`;
  document.head.appendChild(st);
  Piu.monta();
  setTimeout(() => Pannelli.monta(), 2500);
  setInterval(() => Pannelli.monta(), 10000);
})();
