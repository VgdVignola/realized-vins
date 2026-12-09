/* Calendario da telefono — v1.142.0 (02/10/2026), pensato per Pixel 9 (412×915 CSS px).
   Ruotando il telefono in orizzontale si apre il calendario a tutto schermo; tornando in verticale
   si torna dov'eri. Usa le voci dell'Agenda (quindi anche Google Calendar dopo la sincronizzazione).

   Gesti (due dita, lontano dai bordi per non scontrarsi col «Indietro» di Android):
     ⬆️ su = vista più ampia (Giorno → 3 giorni → Settimana → Mese) · ⬇️ giù = più stretta
     ⬅️ sinistra = avanti · ➡️ destra = indietro · pizzico = come su/giù · doppio tocco = oggi
   Un dito: scorre le ore · tocco su un impegno = modifica · tocco su un'ora vuota = nuovo impegno
   Pressione lunga + trascina = sposta (giorno e ora, a scatti di 15') · maniglia in basso = durata
   🎙 = istruzioni a voce (o scritte, con il microfono della tastiera): anteprima e «Applica». */
const CalMobile = {
  LIVELLI: ['giorno', '3g', 'settimana', 'mese'],
  NOMI: {giorno:'Giorno', '3g':'3 giorni', settimana:'Settimana', mese:'Mese'},
  INI: 7 * 60, FIN: 21 * 60, PPM: 1.1, PPM_MIN: 0.45, PPM_MAX: 4, blocchi: true,
  attivo: false, vista: '3g', base: null,

  /* ------------------------------------------------------------ apertura */
  abilitato(){
    let no = false; try { no = localStorage.getItem('vins-cal-oriz') === 'no'; } catch(e){}
    return !no && window.matchMedia('(pointer:coarse)').matches;
  },
  bloccato(){
    const a = document.activeElement;
    if(a && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName) && !a.closest('#cm')) return true;
    if(document.getElementById('velo')?.classList.contains('aperto')) return true;
    if(typeof NoteVocali !== 'undefined' && NoteVocali.rec && NoteVocali.rec.state === 'recording') return true;
    return false;
  },
  controlla(){
    const oriz = window.matchMedia('(orientation: landscape)').matches;
    if(oriz && !this.attivo && this.abilitato() && !this.bloccato()) this.apri();
    else if(!oriz && this.attivo) this.chiudi();
  },
  async apri(){
    if(typeof Agenda === 'undefined') return;
    await Agenda.carica();
    try { this.vista = localStorage.getItem('vins-cal-vista') || '3g'; } catch(e){}
    if(!this.LIVELLI.includes(this.vista)) this.vista = '3g';
    try { this.blocchi = localStorage.getItem('vins-cal-blocchi') !== 'no'; } catch(e){}
    try { const p = parseFloat(localStorage.getItem('vins-cal-ppm')); if(p) this.PPM = Math.max(this.PPM_MIN, Math.min(this.PPM_MAX, p)); } catch(e){}
    this.base = new Date(); this.base.setHours(0, 0, 0, 0);
    let el = document.getElementById('cm');
    if(!el){ el = document.createElement('div'); el.id = 'cm'; document.body.appendChild(el); }
    this.attivo = true;
    document.body.classList.add('cm-aperto');
    history.pushState({cm:1}, '');
    this.disegna(true);
  },
  chiudi(daIndietro){
    const el = document.getElementById('cm');
    if(el) el.remove();
    this.attivo = false;
    document.body.classList.remove('cm-aperto');
    if(document.fullscreenElement && document.exitFullscreen) document.exitFullscreen().catch(() => {});
    if(!daIndietro && history.state && history.state.cm) history.back();
  },

  /* ------------------------------------------------------------ date */
  ymd(d){ return Agenda.ymd(d); },
  giorni(){
    const b = this.base;
    if(this.vista === 'giorno') return [b];
    if(this.vista === '3g') return [0, 1, 2].map(i => Agenda.piu(b, i));
    const l = Agenda.lunedi(b);
    const sette = [0, 1, 2, 3, 4, 5, 6].map(i => Agenda.piu(l, i));
    // lun–ven; sabato e domenica solo se hanno impegni
    return sette.filter((d, i) => i < 5 || Agenda.del(d).some(o => o.v.ora));
  },
  passo(){ return {giorno:1, '3g':3, settimana:7, mese:0}[this.vista]; },
  sposta(dir){
    if(this.vista === 'mese'){ const d = new Date(this.base); d.setMonth(d.getMonth() + dir, 1); this.base = d; }
    else this.base = Agenda.piu(this.base, dir * this.passo());
    this.vibra(); this.disegna(true);
  },
  livello(dir){   // +1 = più ampia
    const i = Math.max(0, Math.min(this.LIVELLI.length - 1, this.LIVELLI.indexOf(this.vista) + dir));
    if(this.LIVELLI[i] === this.vista) return;
    this.vista = this.LIVELLI[i];
    try { localStorage.setItem('vins-cal-vista', this.vista); } catch(e){}
    this.vibra(); this.etichetta('📅 ' + this.NOMI[this.vista]); this.disegna(true);
  },
  oggi(){ this.base = new Date(); this.base.setHours(0, 0, 0, 0); this.vibra(); this.disegna(true); },
  vibra(){ try { navigator.vibrate && navigator.vibrate(15); } catch(e){} },
  titolo(){
    const g = this.giorni();
    if(this.vista === 'mese') return this.base.toLocaleDateString('it-IT', {month:'long', year:'numeric'});
    if(g.length === 1) return Agenda.breve(g[0]) + ' ' + g[0].getFullYear();
    return Agenda.breve(g[0]) + ' – ' + Agenda.breve(g[g.length - 1]);
  },
  hhmm(m){ return String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0'); },
  min(h){ const [a, b] = (h || '').split(':').map(Number); return isNaN(a) ? null : a * 60 + (b || 0); },

  /* ------------------------------------------------------------ disegno */
  disegna(scorriAdesso, scrollA){
    const el = document.getElementById('cm'); if(!el) return;
    const sc = el.querySelector('.cm-corpo'), top = sc ? sc.scrollTop : 0;
    el.innerHTML = `<div class="cm-testa">
        <button class="cm-b" onclick="CalMobile.sposta(-1)" aria-label="Indietro">◀</button>
        <button class="cm-b" onclick="CalMobile.oggi()">Oggi</button>
        <button class="cm-b" onclick="CalMobile.sposta(1)" aria-label="Avanti">▶</button>
        <b class="cm-tit">${U.esc(this.titolo())}</b>
        <select class="cm-sel" onchange="CalMobile.vista=this.value;try{localStorage.setItem('vins-cal-vista',this.value)}catch(e){};CalMobile.disegna(true)">
          ${this.LIVELLI.map(k => `<option value="${k}" ${k === this.vista ? 'selected' : ''}>${this.NOMI[k]}</option>`).join('')}</select>
        ${this.vista === 'mese' ? '' : `<button class="cm-b" onclick="CalMobile.zoomTasto(0.8)" aria-label="Zoom indietro">－</button>
        <button class="cm-b" onclick="CalMobile.zoomTasto(1.25)" aria-label="Zoom avanti">＋</button>`}
        <button class="cm-b ${this.blocchi ? 'si' : ''}" onclick="CalMobile.commutaBlocchi()" title="Fasce di lavoro e spazi liberi">▦</button>
        <button class="cm-b cm-mic" onclick="CalMobile.voce()" aria-label="Istruzioni a voce">🎙</button>
        <button class="cm-b" onclick="CalMobile.guida()" aria-label="Gesti">?</button>
        <button class="cm-b" onclick="CalMobile.chiudi()" aria-label="Chiudi">✕</button>
      </div>
      <div class="cm-corpo ${this.blocchi ? '' : 'senza-blocchi'}">${this.htmlAgenda()}</div>
      <div class="cm-etichetta" id="cm-et"></div>`;
    const corpo = el.querySelector('.cm-corpo');
    this.gesti(corpo);
    // mese: il tocco su un giorno apre quel giorno qui, non nell'Agenda sotto
    corpo.addEventListener('click', e => {
      if(this._noClick){ e.preventDefault(); e.stopPropagation(); this._noClick = false; return; }
      const c = e.target.closest('[onclick*="calScala=\'giorno\'"]');
      if(c){ e.preventDefault(); e.stopPropagation();
        const m = (c.getAttribute('onclick') || '').match(/daYmd\('([\d-]+)'\)/);
        if(m){ this.base = Agenda.daYmd(m[1]); this.vista = 'giorno'; this.disegna(true); } }
    }, true);
    this.compatta(corpo);
    let ancora = corpo.scrollTop;
    corpo.addEventListener('scroll', () => {     // in giù di 80 px la barra si nasconde, in su di 80 px ricompare: niente sfarfallio
      const y = corpo.scrollTop, via = el.classList.contains('testa-via');
      if(!via && y - ancora > 80){ el.classList.add('testa-via'); ancora = y; }
      else if(via && (ancora - y > 80 || y < 10)){ el.classList.remove('testa-via'); ancora = y; }
      else if((!via && y < ancora) || (via && y > ancora)) ancora = y;
    }, {passive:true});
    if(!this._fsAgganciato){
      this._fsAgganciato = true;
      const fs = () => {        // tutto schermo di Android al primo tocco (Chrome lo concede solo dopo un tocco)
        const d = document.documentElement;
        if(this.attivo && !document.fullscreenElement && d.requestFullscreen) d.requestFullscreen({navigationUI:'hide'}).catch(() => {});
      };
      document.addEventListener('click', e => { if(e.target.closest('#cm')) fs(); }, true);
    }
    if(this.vista !== 'mese'){
      const C = Agenda.CAL, ora = new Date(), m = ora.getHours() * 60 + ora.getMinutes();
      corpo.scrollTop = scrollA != null ? scrollA
        : scorriAdesso ? Math.max(0, (Math.min(Math.max(m, C.INI), C.FIN) - C.INI) * this.PPM - 40) : top;
    }
  },
  /* testata dei giorni su una riga: le etichette (senza ora, ricorrenze, pagamenti) diventano un «+N» che si apre al tocco */
  compatta(corpo){
    corpo.querySelectorAll('.ag-cal-testa .g').forEach(g => {
      const n = g.querySelectorAll('.ag-cal-tutto').length;
      if(!n) return;
      const b = document.createElement('button');
      b.className = 'cm-piu'; b.textContent = '+' + n;
      b.onclick = e => { e.stopPropagation(); const ap = !g.classList.contains('aperto');
        corpo.querySelectorAll('.ag-cal-testa .g.aperto').forEach(x => x.classList.remove('aperto')); g.classList.toggle('aperto', ap); };
      g.appendChild(b);
    });
  },
  commutaBlocchi(){
    this.blocchi = !this.blocchi;
    try { localStorage.setItem('vins-cal-blocchi', this.blocchi ? 'si' : 'no'); } catch(e){}
    this.disegna();
  },
  /* lo STESSO calendario del Mac (Agenda.vCalendario / vMese): fasce, spazi liberi, comunicazioni,
     tragitti, pagamenti, ricorrenze, colori. Qui sopra solo gesti, zoom e trascinamento. */
  htmlAgenda(){
    const A = Agenda, prima = {vista:A.vista, giorno:A.giorno, calScala:A.calScala, calWeekend:A.calWeekend, giorni:A.giorni, ppm:A.CAL.PPM};
    try {
      A.vista = 'calendario'; A.giorno = new Date(this.base); A.CAL.PPM = this.PPM;
      if(this.vista === 'mese'){
        A.calScala = 'mese';
        const barra = A.barraData(), h = A.vMese();      // la barra dei comandi del Mac qui non serve
        return h.startsWith(barra) ? h.slice(barra.length) : h;
      }
      A.calScala = this.vista === 'giorno' ? 'giorno' : 'settimana';
      if(this.vista === '3g'){ A.calWeekend = true; const b = this.base; A.giorni = () => [0, 1, 2].map(i => A.piu(b, i)); }
      return A.vCalendario(true);
    } finally {
      A.vista = prima.vista; A.giorno = prima.giorno; A.calScala = prima.calScala; A.calWeekend = prima.calWeekend;
      A.giorni = prima.giorni; A.CAL.PPM = prima.ppm;
    }
  },

  htmlGriglia(){
    const g = this.giorni(), oggi = this.ymd(new Date()), H = (this.FIN - this.INI) * this.PPM;
    const ore = [];
    for(let m = this.INI; m <= this.FIN; m += 60) ore.push(`<div class="cm-ora" style="top:${(m - this.INI) * this.PPM}px">${this.hhmm(m)}</div>`);
    const adesso = new Date(), mAd = adesso.getHours() * 60 + adesso.getMinutes();
    // attività del giorno senza un'ora: sotto il nome del giorno, toccabili
    const senza = d => Agenda.del(d).filter(o => !o.v.ora && o.v.natura !== 'fascia');
    const conSenza = g.some(d => senza(d).length);
    return `<div class="cm-teste-g"><div class="cm-sp"></div>${g.map(d => `<div class="cm-tg ${this.ymd(d) === oggi ? 'oggi' : ''}">${Agenda.breve(d)}
        ${conSenza ? `<div class="cm-senza">${senza(d).map(o => `<span class="cm-ev cm-chip" data-id="${U.esc(o.v.id)}" style="background:${this.colore(o.v)}">${U.esc(o.v.t || '')}</span>`).join('')}</div>` : ''}</div>`).join('')}</div>
      <div class="cm-griglia" style="height:${H}px">
        <div class="cm-ore">${ore.join('')}</div>
        ${g.map(d => {
          const ds = this.ymd(d);
          // solo attività e appuntamenti: le fasce (blocchi di lavoro) non si disegnano
          const tutte = Agenda.del(d).filter(o => o.v.natura !== 'fascia');
          return `<div class="cm-col ${ds === oggi ? 'oggi' : ''}" data-data="${ds}" style="height:${H}px">
            ${Array.from({length:(this.FIN - this.INI) / 60}, (_, i) => `<div class="cm-riga" style="top:${i * 60 * this.PPM}px"></div>`).join('')}
            ${this.corsie(tutte.filter(o => o.v.ora && o.v.natura !== 'fascia')).map(o => this.htmlEv(o)).join('')}
            ${ds === oggi && mAd >= this.INI && mAd <= this.FIN ? `<div class="cm-adesso" style="top:${(mAd - this.INI) * this.PPM}px"></div>` : ''}
          </div>`;
        }).join('')}
      </div>`;
  },
  // impegni sovrapposti: affiancati in corsie, come in Google Calendar
  corsie(el){
    const ev = el.map(o => ({o, a:this.min(o.v.ora), b:this.min(o.v.ora) + Math.max(26 / this.PPM, o.v.durata || 30)}))
      .filter(x => x.a !== null).sort((x, y) => x.a - y.a);
    let gruppo = [], fine = -1;
    const chiudi = () => { const n = Math.max(...gruppo.map(x => x.corsia)) + 1; gruppo.forEach(x => { x.o.corsia = x.corsia; x.o.corsie = n; }); gruppo = []; };
    ev.forEach(x => {
      if(gruppo.length && x.a >= fine) chiudi();
      const usate = gruppo.filter(y => y.b > x.a).map(y => y.corsia);
      x.corsia = 0; while(usate.includes(x.corsia)) x.corsia++;
      gruppo.push(x); fine = Math.max(fine, x.b);
    });
    if(gruppo.length) chiudi();
    return ev.map(x => x.o);
  },
  colore(v){
    const t = (v.t || '').toLowerCase();
    if(/sopralluog/.test(t)) return '#ea580c';
    if(/appuntament|incontr/.test(t)) return '#16a34a';
    if(/telefon|chiam|richiam/.test(t)) return '#2563eb';
    if(/riunion|verifica|teams/.test(t)) return '#7c3aed';
    return '#0A2A66';
  },
  htmlFascia(o){
    const m = this.min(o.v.ora); if(m === null) return '';
    const d = o.v.durata || 60;
    return `<div class="cm-fascia" style="top:${(m - this.INI) * this.PPM}px;height:${d * this.PPM}px">${U.esc(o.v.t || '')}</div>`;
  },
  htmlEv(o){
    const m = this.min(o.v.ora); if(m === null) return '';
    const d = Math.max(15, o.v.durata || 30), fatto = Agenda.chiusa && Agenda.chiusa(o.chiave);
    return `<div class="cm-ev ${fatto ? 'fatto' : ''} ${o.v.tipo === 'una' ? '' : 'ric'}" data-id="${U.esc(o.v.id)}" data-chiave="${U.esc(o.chiave)}"
        style="top:${(Math.max(m, this.INI) - this.INI) * this.PPM}px;height:${Math.max(24, d * this.PPM - 2)}px;background:${this.colore(o.v)};
          left:calc(${(o.corsia || 0) * 100 / (o.corsie || 1)}% + 2px);width:calc(${100 / (o.corsie || 1)}% - 4px);right:auto">
        <b>${U.esc(o.v.ora)}</b> ${U.esc(o.v.t || '')}${o.v.tipo === 'una' ? '' : ' ↻'}
        ${o.v.tipo === 'una' ? '<span class="cm-maniglia"></span>' : ''}</div>`;
  },
  htmlMese(){
    const b = this.base, primo = new Date(b.getFullYear(), b.getMonth(), 1), ini = Agenda.lunedi(primo), oggi = this.ymd(new Date());
    const celle = [];
    for(let i = 0; i < 42; i++){
      const d = Agenda.piu(ini, i), ds = this.ymd(d), ev = Agenda.del(d).filter(o => o.v.natura !== 'fascia');
      celle.push(`<div class="cm-cella ${d.getMonth() !== b.getMonth() ? 'fuori' : ''} ${ds === oggi ? 'oggi' : ''}" data-giorno="${ds}">
        <span class="cm-n">${d.getDate()}</span>${ev.slice(0, 3).map(o => `<div class="cm-pill" style="background:${this.colore(o.v)}">${U.esc((o.v.ora ? o.v.ora + ' ' : '') + (o.v.t || ''))}</div>`).join('')}
        ${ev.length > 3 ? `<small>+${ev.length - 3}</small>` : ''}</div>`);
    }
    return `<div class="cm-mese">${['Lun','Mar','Mer','Gio','Ven','Sab','Dom'].map(x => `<div class="cm-mh">${x}</div>`).join('')}${celle.join('')}</div>`;
  },
  etichetta(t){
    const e = document.getElementById('cm-et'); if(!e) return;
    e.textContent = t; e.classList.add('vis');
    clearTimeout(this._tEt); this._tEt = setTimeout(() => e.classList.remove('vis'), 900);
  },

  /* ------------------------------------------------------------ gesti */
  gesti(corpo){
    let due = null, lungo = null, trascina = null, tocco = null, ultimoDue = 0;
    const BORDO = 32;
    const centro = t => ({x:(t[0].clientX + t[1].clientX) / 2, y:(t[0].clientY + t[1].clientY) / 2,
                          dist:Math.hypot(t[0].clientX - t[1].clientX, t[0].clientY - t[1].clientY)});

    corpo.addEventListener('touchstart', e => {
      if(e.touches.length === 2){
        clearTimeout(lungo); tocco = null;
        const c = centro(e.touches), W = window.innerWidth;
        due = (c.x < BORDO || c.x > W - BORDO) ? null
          : Object.assign(c, {t:Date.now(), modo:'', st:corpo.scrollTop, top:corpo.getBoundingClientRect().top});
        return;
      }
      if(e.touches.length !== 1) return;
      const t = e.touches[0];
      if(t.clientX < BORDO || t.clientX > window.innerWidth - BORDO) return;
      const ev = e.target.closest('.ag-cal-ev');
      tocco = {x:t.clientX, y:t.clientY, mossa:false, t:Date.now()};
      const id = ev && ((ev.getAttribute('onclick') || '').match(/editor\('([^']+)'\)/) || [])[1];
      const v = id && Agenda.dati.voci.find(x => x.id === id);
      if(v && v.tipo === 'una'){
        ev.dataset.id = id;
        const r = ev.getBoundingClientRect(), maniglia = t.clientY > r.bottom - 14;   // bordo in basso = durata
        lungo = setTimeout(() => { trascina = this.iniziaTrascina(ev, t, maniglia); tocco = null; }, maniglia ? 150 : 480);
      }
    }, {passive:true});

    corpo.addEventListener('touchmove', e => {
      if(due && e.touches.length === 2){
        e.preventDefault();
        const c = centro(e.touches), dx = c.x - due.x, dy = c.y - due.y, scala = c.dist / due.dist;
        // il primo movimento chiaro decide: allargare/avvicinare le dita = zoom, spostarle insieme = scorrimento
        if(!due.modo){
          if(Math.abs(scala - 1) > 0.12) due.modo = 'zoom';
          else if(Math.hypot(dx, dy) > 30) due.modo = 'scorri';
        }
        if(due.modo === 'zoom' && this.vista !== 'mese'){
          const g = corpo.querySelector('.ag-cal-corpo');
          const k = Math.max(this.PPM_MIN / this.PPM, Math.min(this.PPM_MAX / this.PPM, scala));
          due.k = k;
          if(g){ g.style.transformOrigin = `0 ${due.y - due.top + due.st - g.offsetTop}px`; g.style.transform = `scaleY(${k})`; }
          this.etichetta('🔍 ' + Math.round(this.PPM * k * 100) + '%');
        } else if(due.modo === 'scorri' && Math.abs(dx) > Math.abs(dy)) corpo.style.transform = `translateX(${dx * 0.5}px)`;
        return;
      }
      if(trascina){ e.preventDefault(); this.muoviTrascina(trascina, e.touches[0]); return; }
      if(tocco){
        const t = e.touches[0], dx = t.clientX - tocco.x, dy = t.clientY - tocco.y;
        if(Math.hypot(dx, dy) > 8){ tocco.mossa = true; clearTimeout(lungo); }
        // i primi 10 px decidono: orizzontale = cambio giorno, verticale = scorrimento delle ore
        if(!tocco.dir && Math.hypot(dx, dy) > 10) tocco.dir = Math.abs(dx) > Math.abs(dy) ? 'o' : 'v';
        if(tocco.dir === 'o'){ e.preventDefault(); corpo.style.transition = 'none'; corpo.style.transform = `translateX(${dx}px)`; tocco.dx = dx; }
      }
    }, {passive:false});

    corpo.addEventListener('touchend', e => {
      clearTimeout(lungo);
      if(due && e.touches.length < 2){
        corpo.style.transform = '';
        const fine = e.changedTouches.length >= 1 && e.touches.length === 1
          ? centro([e.changedTouches[0], e.touches[0]]) : null;
        const c = fine || due, dx = c.x - due.x, dy = c.y - due.y, scala = c.dist / due.dist;
        const d0 = due; due = null;
        if(d0.modo === 'zoom'){
          if(this.vista === 'mese'){ if(scala > 1.25) this.livello(-1); return; }   // nel mese: allargare = settimana
          return this.zoom(d0.k || 1, d0.y - d0.top, d0.st);
        }
        if(Math.abs(dx) > 60 && Math.abs(dx) > 1.5 * Math.abs(dy)) return this.sposta(dx < 0 ? 1 : -1);
        if(Math.abs(dy) > 60 && Math.abs(dy) > 1.5 * Math.abs(dx)) return this.livello(dy < 0 ? 1 : -1);
        if(Date.now() - d0.t < 300){        // tocco breve a due dita: due di fila = oggi
          if(Date.now() - ultimoDue < 450){ ultimoDue = 0; return this.oggi(); }
          ultimoDue = Date.now();
        }
        return;
      }
      if(trascina){ const t = trascina; trascina = null; this._noClick = true; setTimeout(() => this._noClick = false, 400); this.fineTrascina(t); return; }
      if(tocco && tocco.dir === 'o'){
        const x = tocco, W = corpo.clientWidth, v = Math.abs(x.dx || 0) / Math.max(1, Date.now() - x.t);
        tocco = null; corpo.style.transition = ''; corpo.style.transform = '';
        this._noClick = true; setTimeout(() => this._noClick = false, 350);
        if(Math.abs(x.dx || 0) > W * 0.25 || (Math.abs(x.dx || 0) > 40 && v > 0.5)) return this.sposta(x.dx < 0 ? 1 : -1);
        return;
      }
      tocco = null;     // i tocchi semplici li gestiscono i clic del calendario del Mac (modifica, nuovo, giorno)
    });
  },

  /* zoom delle ore: allargando le dita le ore si allungano (piu' dettaglio), avvicinandole si accorciano.
     Il punto sotto le dita resta fermo; la scala resta ricordata. */
  zoom(k, yDito, scroll0){
    const prima = this.PPM;
    this.PPM = Math.max(this.PPM_MIN, Math.min(this.PPM_MAX, Math.round(prima * k * 100) / 100));
    try { localStorage.setItem('vins-cal-ppm', this.PPM); } catch(e){}
    const hdr = (document.querySelector('#cm .ag-cal-testa') || {}).offsetHeight || 0;
    const minuto = (scroll0 + yDito - hdr) / prima;
    this.disegna(false, Math.max(0, minuto * this.PPM - yDito + hdr));
    this.vibra();
    this.etichetta('🔍 ' + Math.round(this.PPM * 100) + '%');
  },
  zoomTasto(k){
    const c = document.querySelector('#cm .cm-corpo');
    this.zoom(k, c ? c.clientHeight / 2 : 150, c ? c.scrollTop : 0);
  },

  /* ------------------------------------------------------------ trascinamento */
  iniziaTrascina(ev, t, durata){
    const v = Agenda.dati.voci.find(x => x.id === ev.dataset.id);
    if(!v) return null;
    this.vibra();
    ev.classList.add('trascino');
    return {ev, v, durata, y0:t.clientY, top0:parseFloat(ev.style.top), h0:parseFloat(ev.style.height), ini:Agenda.CAL.INI, fin:Agenda.CAL.FIN,
            prima:{data:v.data, ora:v.ora, durata:v.durata}, data:v.data, ora:v.ora, dur:v.durata || 30};
  },
  muoviTrascina(s, t){
    if(!s) return;
    const dy = t.clientY - s.y0;
    if(s.durata){
      const h = Math.max(15 * this.PPM, s.h0 + dy), dur = Math.round(h / this.PPM / 15) * 15;
      s.ev.style.height = dur * this.PPM + 'px'; s.dur = dur;
      return this.etichetta('⏱ ' + dur + ' min');
    }
    const m = Math.round((s.top0 + dy) / this.PPM / 15) * 15 + s.ini;
    const mm = Math.max(s.ini, Math.min(s.fin - 15, m));
    s.ev.style.top = (mm - s.ini) * this.PPM + 'px';
    s.ora = this.hhmm(mm);
    // colonna sotto il dito: cambia il giorno
    s.ev.style.visibility = 'hidden';
    const sotto = document.elementFromPoint(t.clientX, t.clientY);
    s.ev.style.visibility = '';
    const col = sotto && sotto.closest('.ag-cal-col');
    const dataCol = c => ((c && c.getAttribute('onclick')) || '').match(/'(\d{4}-\d{2}-\d{2})'/)?.[1];
    if(col && col !== s.ev.parentNode) col.appendChild(s.ev);
    if(col && dataCol(col)) s.data = dataCol(col);
    this.etichetta(Agenda.breve(Agenda.daYmd(s.data)) + ' ' + s.ora);
  },
  conflitti(data, ora, dur, id){
    const d = Agenda.daYmd(data), m = this.min(ora), f = m + dur, dow = d.getDay(), avv = [];
    // riunioni fisse dalle REGOLE (Salute e regole); senza regole, quelle d'area di sempre
    const fisse = (window.REGOLE_VINS && window.REGOLE_VINS.riunioni_fisse) || [
      {nome:'riunione di gruppo', giorno:1, dalle:'09:00', alle:'11:00'}, {nome:'verifica di metà settimana', giorno:3, dalle:'16:30', alle:'18:00'}];
    fisse.forEach(r => { if(dow === r.giorno && m < this.min(r.alle) && f > this.min(r.dalle)) avv.push(r.dalle + '–' + r.alle + ' c’è «' + r.nome + '»'); });
    Agenda.del(d).filter(o => o.v.id !== id && o.v.ora && o.v.natura !== 'fascia').forEach(o => {
      const a = this.min(o.v.ora), b = a + (o.v.durata || 30);
      if(a < f && b > m) avv.push('si sovrappone a «' + o.v.t + '» (' + o.v.ora + ')');
    });
    return avv;
  },
  async fineTrascina(s){
    if(!s) return;
    s.ev.classList.remove('trascino');
    const nuovo = s.durata ? {data:s.v.data, ora:s.v.ora, durata:s.dur} : {data:s.data, ora:s.ora, durata:s.v.durata};
    if(nuovo.data === s.prima.data && nuovo.ora === s.prima.ora && nuovo.durata === s.prima.durata) return;
    const avv = this.conflitti(nuovo.data, nuovo.ora, nuovo.durata || 30, s.v.id);
    if(avv.length && !confirm('Attenzione: ' + avv.join('; ') + '.\nConfermi lo spostamento?')) return this.disegna();
    Object.assign(s.v, nuovo);
    await Agenda.salva();
    this.disegna();
    this.annulla(s.v, s.prima, s.durata
      ? 'Durata ' + nuovo.durata + ' min'
      : 'Spostato a ' + Agenda.breve(Agenda.daYmd(nuovo.data)) + ' ' + nuovo.ora);
  },
  annulla(v, prima, testo){
    let t = document.getElementById('cm-annulla');
    if(!t){ t = document.createElement('div'); t.id = 'cm-annulla'; document.getElementById('cm').appendChild(t); }
    t.innerHTML = `${U.esc(testo)} <button class="cm-b">↩ Annulla</button>`;
    t.querySelector('button').onclick = async () => { Object.assign(v, prima); await Agenda.salva(); t.remove(); this.disegna(); };
    clearTimeout(this._tAnn); this._tAnn = setTimeout(() => t.remove(), 6000);
  },

  /* ------------------------------------------------------------ modifica e nuovo */
  dopoModale(){
    const v = document.getElementById('velo');
    const obs = new MutationObserver(() => { if(!v.classList.contains('aperto')){ obs.disconnect(); if(this.attivo) this.disegna(); } });
    obs.observe(v, {attributes:true, attributeFilter:['class']});
  },
  modifica(id){ Agenda.editor(id); this.dopoModale(); },
  nuovo(data, ora){ Agenda.editor(undefined, '', data, ora); this.dopoModale(); },

  /* ------------------------------------------------------------ istruzioni a voce */
  vociVisibili(){
    const out = [], oggi = new Date();
    for(let i = -3; i < 15; i++){
      const d = Agenda.piu(oggi, i);
      Agenda.del(d).filter(o => o.v.natura !== 'fascia').forEach(o => out.push({id:o.v.id, t:o.v.t, data:this.ymd(d), ora:o.v.ora || '', durata:o.v.durata || 0, tipo:o.v.tipo}));
    }
    return out;
  },
  voce(){
    const puo = window.isSecureContext && navigator.mediaDevices && window.MediaRecorder;
    modale(`<h2>🎙 Istruzioni per il calendario</h2>
      <p class="cl-origine">Esempi: «Sposta Rossi da lunedì a giovedì alle 10» · «Aggiungi sopralluogo Bianchi domani alle 15 in via Roma 10» ·
        «Allunga la riunione di mercoledì di mezz’ora». Vedi le modifiche prima di applicarle.</p>
      ${puo ? `<button class="b primario cm-rec" id="cm-rec" onclick="CalMobile.registra()">🎙 Tocca e parla</button>`
            : `<p class="cl-origine">Il microfono della pagina richiede l’indirizzo https (Tailscale). Intanto usa il 🎤 della tastiera Google qui sotto.</p>`}
      <textarea id="cm-istr" rows="3" placeholder="…oppure scrivi o detta qui con il microfono della tastiera"></textarea>
      <div class="azioni"><button class="b" onclick="CalMobile.interpreta()">Interpreta</button></div>
      <div id="cm-anteprima"></div>`);
  },
  async registra(){
    const b = document.getElementById('cm-rec');
    if(this._rec && this._rec.state === 'recording'){ this._rec.stop(); return; }
    let flusso;
    try { flusso = await navigator.mediaDevices.getUserMedia({audio:true}); }
    catch(e){ return avviso('Microfono non disponibile: ' + e.message, 'err'); }
    const parti = [];
    this._rec = new MediaRecorder(flusso);
    this._rec.ondataavailable = e => e.data.size && parti.push(e.data);
    this._rec.onstop = async () => {
      flusso.getTracks().forEach(t => t.stop());
      if(b) b.textContent = '⏳ Interpreto…';
      const blob = new Blob(parti, {type:this._rec.mimeType || 'audio/webm'});
      const audio = await new Promise(r => { const f = new FileReader(); f.onload = () => r(f.result); f.readAsDataURL(blob); });
      await this.interpreta(audio, blob.type);
      if(b) b.textContent = '🎙 Tocca e parla';
    };
    this._rec.start();
    this.vibra();
    if(b) b.textContent = '⏹ Fine (tocca quando hai finito)';
  },
  async interpreta(audio, mime){
    const testo = (document.getElementById('cm-istr') || {}).value || '';
    const box = document.getElementById('cm-anteprima');
    if(!audio && !testo.trim()) return avviso('Detta o scrivi un’istruzione', 'err');
    if(box) box.innerHTML = '<p class="cl-origine">⏳ Interpreto…</p>';
    let r;
    try { r = await API.post('/agenda/istruzioni', {audio:audio || '', mime:mime || '', testo, voci:this.vociVisibili(), oggi:this.ymd(new Date())}); }
    catch(e){ if(box) box.innerHTML = '<p class="cl-origine">Server non raggiungibile.</p>'; return; }
    if(r.errore){ if(box) box.innerHTML = `<div class="box giallo"><p>${U.esc(r.errore)}</p></div>`; return; }
    this._ops = r.operazioni || [];
    const nome = id => (Agenda.dati.voci.find(v => v.id === id) || {}).t || id;
    const ic = {sposta:'↔️', crea:'➕', elimina:'🗑', durata:'⏱', dubbio:'❓'};
    if(box) box.innerHTML = `<p><b>Ho capito:</b> «${U.esc(r.trascrizione || testo)}»</p>
      ${this._ops.length ? `<div class="cm-ops">${this._ops.map((o, i) => `<label class="cm-op">
          <input type="checkbox" data-i="${i}" ${o.azione === 'dubbio' ? 'disabled' : 'checked'}>
          ${ic[o.azione] || ''} <b>${U.esc(o.azione === 'crea' ? o.titolo : nome(o.id))}</b>
          ${o.data ? ' · ' + U.esc(Agenda.breve(Agenda.daYmd(o.data))) : ''}${o.ora ? ' ' + U.esc(o.ora) : ''}${o.durata ? ' · ' + o.durata + ' min' : ''}
          <br><small class="cl-origine">${U.esc(o.spiegazione || '')}</small></label>`).join('')}</div>
        <div class="azioni"><button class="b primario" onclick="CalMobile.applica()">✔ Applica</button>
          <button class="b" onclick="chiudiModale()">✕ No</button></div>`
        : '<p class="cl-origine">Nessuna modifica riconosciuta: riprova con giorno, ora e nome.</p>'}`;
  },
  async applica(){
    const scelte = [...document.querySelectorAll('.cm-op input:checked')].map(x => this._ops[+x.dataset.i]);
    let fatte = 0;
    for(const o of scelte){
      const v = Agenda.dati.voci.find(x => x.id === o.id);
      if(o.azione === 'crea'){
        Agenda.dati.voci.push({id:'cm' + Date.now().toString(36) + fatte, t:o.titolo || 'Impegno', tipo:'una', data:o.data || this.ymd(new Date()),
          ora:o.ora || '', durata:o.durata || 60, area:'Commerciale', q:2, nota:o.luogo || ''});
        fatte++;
      } else if(v && v.tipo === 'una'){
        if(o.azione === 'sposta'){ if(o.data) v.data = o.data; if(o.ora) v.ora = o.ora; fatte++; }
        else if(o.azione === 'durata' && o.durata){ v.durata = o.durata; fatte++; }
        else if(o.azione === 'elimina' && confirm('Eliminare «' + v.t + '»?')){ Agenda.dati.voci = Agenda.dati.voci.filter(x => x !== v); fatte++; }
      }
    }
    if(fatte) await Agenda.salva();
    chiudiModale();
    avviso(fatte ? fatte + ' modifiche applicate' : 'Nessuna modifica applicata (gli impegni ricorrenti si cambiano dall’Agenda)', fatte ? 'ok' : 'err');
    if(this.attivo) this.disegna();
  },

  guida(){
    modale(`<h2>Gesti del calendario</h2><table class="tab"><tbody>
      <tr><td>Due dita ⬆️ / ⬇️</td><td>Vista più ampia / più stretta: Giorno · 3 giorni · Settimana · Mese</td></tr>
      <tr><td>Allarga / avvicina le dita</td><td>Zoom avanti / indietro sulle ore (anche con ＋ e －); nel Mese allargare apre la Settimana</td></tr>
      <tr><td>Un dito ⬅️ / ➡️</td><td>Giorno / settimana avanti e indietro (un dito su / giù scorre le ore)</td></tr>
      <tr><td>Doppio tocco a due dita</td><td>Torna a oggi</td></tr>
      <tr><td>Tocco su un impegno</td><td>Modifica</td></tr>
      <tr><td>Tocco su un’ora vuota</td><td>Nuovo impegno a quell’ora</td></tr>
      <tr><td>Pressione lunga e trascina</td><td>Sposta giorno e ora (15′) · dal bordo in basso cambia la durata</td></tr>
      <tr><td>▦</td><td>Mostra / nasconde fasce di lavoro e spazi liberi, come sul Mac</td></tr>
      <tr><td>🎙</td><td>Istruzioni a voce o scritte, con anteprima</td></tr>
      <tr><td>Telefono in verticale</td><td>Chiude il calendario</td></tr></tbody></table>
      <p class="cl-origine">I gesti partono lontano dai bordi, per non attivare l’«Indietro» di Android.
        <label class="interruttore"><input type="checkbox" ${this.abilitato() ? 'checked' : ''} onchange="try{localStorage.setItem('vins-cal-oriz', this.checked ? 'si' : 'no')}catch(e){}"> Apri il calendario ruotando il telefono</label></p>`);
  },

  avvia(){
    const mq = window.matchMedia('(orientation: landscape)');
    (mq.addEventListener ? mq.addEventListener('change', () => this.controlla()) : mq.addListener(() => this.controlla()));
    window.addEventListener('popstate', () => { if(this.attivo) this.chiudi(true); });
    setTimeout(() => this.controlla(), 1500);
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `
  #cm{position:fixed;inset:0;z-index:90;background:#fff;display:flex;flex-direction:column;
    padding:env(safe-area-inset-top) env(safe-area-inset-right) 0 env(safe-area-inset-left);font-size:13px}
  body.cm-aperto{overflow:hidden}
  body.cm-aperto .rec-bolla, body.cm-aperto .segnala-bolla, body.cm-aperto #assist-bolla, body.cm-aperto #pir-bolla, body.cm-aperto #tour-invito{display:none!important}
  .cm-testa{display:flex;align-items:center;gap:6px;padding:6px 10px;background:#001F52;color:#fff;flex-wrap:nowrap;overflow-x:auto}
  .cm-tit{flex:1;white-space:nowrap;font-size:15px;padding:0 6px}
  .cm-vista{display:flex;gap:4px}
  .cm-b{min-width:40px;min-height:40px;border-radius:10px;border:1px solid rgba(255,255,255,.35);background:transparent;color:inherit;font:inherit;font-weight:600;padding:0 10px}
  .cm-b.si{background:#F5E84B;color:#001F52;border-color:#F5E84B}
  .cm-mic{background:#dc2626;border-color:#dc2626}
  .cm-corpo{flex:1;overflow-y:auto;overflow-x:hidden;position:relative;touch-action:pan-y;transition:transform .12s}
  .cm-teste-g{display:flex;position:sticky;top:0;z-index:3;background:#fff;border-bottom:1px solid #e3e8f0}
  .cm-sp{width:44px;flex:none}
  .cm-tg{flex:1;text-align:center;font-weight:700;padding:5px 0;color:#001F52}
  .cm-tg.oggi{color:#fff;background:#2563eb;border-radius:8px 8px 0 0}
  .cm-griglia{display:flex;position:relative}
  .cm-ore{width:44px;flex:none;position:relative}
  .cm-ora{position:absolute;left:4px;font-size:11px;color:#64748b;transform:translateY(-6px)}
  .cm-col{flex:1;position:relative;border-left:1px solid #eef1f6}
  .cm-col.oggi{background:#f5f8ff}
  .cm-riga{position:absolute;left:0;right:0;border-top:1px solid #eef1f6}
  .cm-fascia{position:absolute;left:0;right:0;background:repeating-linear-gradient(135deg,#f1f5f9 0 6px,#e2e8f0 6px 12px);color:#64748b;font-size:10px;padding:2px 4px;overflow:hidden}
  .cm-ev{position:absolute;left:3px;right:3px;border-radius:7px;color:#fff;padding:3px 6px;overflow:hidden;font-size:12px;line-height:1.25;box-shadow:0 1px 3px rgba(0,0,0,.2);z-index:2}
  .cm-ev.fatto{opacity:.5;text-decoration:line-through}
  .cm-ev.ric{opacity:.9;border:1px dashed rgba(255,255,255,.6)}
  .cm-ev.trascino{opacity:.85;box-shadow:0 8px 24px rgba(0,0,0,.35);transform:scale(1.03);z-index:5}
  .cm-maniglia{position:absolute;left:30%;right:30%;bottom:2px;height:5px;border-radius:3px;background:rgba(255,255,255,.7)}
  .cm-adesso{position:absolute;left:0;right:0;height:2px;background:#dc2626;z-index:4}
  .cm-adesso::before{content:'';position:absolute;left:-4px;top:-4px;width:10px;height:10px;border-radius:50%;background:#dc2626}
  .cm-senza{display:flex;flex-direction:column;gap:2px;padding:2px 3px 3px;max-height:64px;overflow-y:auto}
  .cm-ev.cm-chip{position:static;display:block;font-size:11px;font-weight:600;text-align:left;padding:1px 6px;border-radius:5px;white-space:nowrap;text-overflow:ellipsis}
  .cm-senzaora{position:absolute;top:2px;right:4px;font-size:10px;background:#F5E84B;color:#001F52;border-radius:6px;padding:0 5px;z-index:3}
  .cm-mese{display:grid;grid-template-columns:repeat(7,1fr);gap:2px;padding:4px}
  .cm-mh{text-align:center;font-weight:700;color:#001F52;padding:3px}
  .cm-cella{min-height:62px;border:1px solid #eef1f6;border-radius:6px;padding:2px;overflow:hidden}
  .cm-cella.fuori{opacity:.4}
  .cm-cella.oggi{border-color:#2563eb;box-shadow:inset 0 0 0 1px #2563eb}
  .cm-n{font-weight:700;font-size:12px}
  .cm-pill{color:#fff;border-radius:4px;font-size:10px;padding:0 3px;margin-top:1px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .cm-etichetta{position:fixed;left:50%;top:50%;transform:translate(-50%,-50%);background:rgba(0,31,82,.88);color:#fff;font-size:20px;font-weight:700;
    padding:12px 22px;border-radius:14px;opacity:0;pointer-events:none;transition:opacity .2s;z-index:6}
  .cm-etichetta.vis{opacity:1}
  #cm-annulla{position:fixed;left:50%;bottom:16px;transform:translateX(-50%);background:#001F52;color:#fff;border-radius:12px;padding:6px 8px 6px 14px;
    display:flex;align-items:center;gap:10px;z-index:7;box-shadow:0 6px 20px rgba(0,0,0,.3)}
  #cm .ag-cal-barra{display:none}
  #cm .ag-cal{max-height:none;overflow:visible;border:0;border-radius:0;margin:0}
  #cm .ag-cal-testa{top:0}
  #cm .senza-blocchi .ag-cal-slot, #cm .senza-blocchi .ag-cal-libero, #cm .senza-blocchi .ag-cal-aperto{display:none}
  #cm .ag-cal-ev.trascino{opacity:.85;box-shadow:0 8px 24px rgba(0,0,0,.35);z-index:9}
  #cm .ag-cal-ev{touch-action:pan-y}
  /* barra comandi sottile */
  #cm .cm-testa{padding:3px 8px;gap:4px;transition:margin-top .2s}
  #cm .cm-b{min-height:34px;min-width:34px;padding:0 8px;border-radius:8px}
  #cm .cm-tit{font-size:14px}
  .cm-sel{flex:none;width:auto;max-width:130px;margin:0;min-height:34px;border-radius:8px;border:1px solid #F5E84B;background:#F5E84B;color:#001F52;font-weight:700;padding:0 6px}
  #cm.testa-via .cm-testa{margin-top:-46px}
  /* testata dei giorni su una riga */
  #cm .ag-cal-testa .g{display:flex;align-items:center;justify-content:center;gap:6px;padding:3px 4px 5px;font-size:13px;
    position:relative;line-height:1.1;min-height:0;flex-wrap:nowrap;white-space:nowrap}
  #cm .ag-cal-testa .g b{font-size:20px;margin:0}
  #cm .ag-cal-testa .g{height:56px;box-sizing:border-box;overflow:hidden;padding-top:2px;padding-bottom:4px}
  #cm .ag-cal-testa .g.aperto{height:auto;overflow:visible}
  #cm .ag-cal-testa{padding:0;min-height:0}
  #cm .ag-cal-testa .ag-cal-cap{position:absolute;left:6px;right:6px;bottom:1px;font-size:0;margin:0}
  #cm .ag-cal-testa .ag-cal-cap .t{height:4px;margin:0}
  #cm .ag-cal-testa .ag-cal-tra{display:none}
  #cm .ag-cal-testa .ag-com-chip{font-size:12px;margin:0}
  #cm .ag-cal-testa .ag-com-chip *{font-size:12px;padding:1px 5px;margin:0}
  #cm .ag-cal-testa .g .ag-cal-tutto{display:none}
  #cm .ag-cal-testa .g.aperto .ag-cal-tutto{display:block;font-size:11px;white-space:normal}
  #cm .ag-cal-testa .g.aperto{flex-wrap:wrap;position:absolute;z-index:8;background:#fff;box-shadow:0 6px 20px rgba(0,0,0,.25);border-radius:8px;width:260px}
  .cm-piu{border:0;border-radius:6px;background:#F5E84B;color:#001F52;font-weight:700;font-size:12px;padding:3px 7px}
  .cm-rec{width:100%;min-height:56px;font-size:18px;margin:8px 0}
  .cm-op{display:block;padding:8px;border:1px solid #e3e8f0;border-radius:10px;margin:6px 0}`;
  document.head.appendChild(st);
  CalMobile.avvia();
})();
