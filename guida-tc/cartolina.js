/* 🕯 Cartolina del giorno — v3.60.0 (21/10/2026, decisioni di Vincenzo: tutte sì).
   Alla prima apertura del giorno (per dispositivo) una cartolina a tutta pagina: santo del giorno, onomastici e compleanni
   dei contatti, occasioni per chiamare (meteo di ieri, festività, un anno fa, assemblee, piano della settimana).
   In alto, accanto al meteo, il badge «🕯 santo · 🎉 onomastici» apre la sezione Santi (v2.34.0: settimana in corso e prossima). Niente parte da solo: ogni chiamata o messaggio è un clic.
   Il lunedì gli amministratori ricevono gli auguri su WhatsApp e la telefonata va al martedì (mansionario). */
const Cartolina = {
  d: null, foto: [],
  FESTE_FOTO: {'11-01':'ognissanti', '12-08':'immacolata', '12-25':'natale', '12-26':'natale', '01-01':'capodanno', '01-06':'epifania',
               '04-25':'liberazione', '05-01':'festa-lavoro', '06-02':'repubblica', '08-15':'ferragosto', '09-19':'san-gennaro', '10-04':'san-francesco',
               '04-02':'san-francesco-paola', '10-31':'halloween'},

  async avvia(){
    try { this.d = await API.get('/giorno'); } catch(e){ return; }
    try { this.foto = (await API.get('/giorno/foto?n=elenco')).foto || []; } catch(e){}
    this.badge();
    let visto = ''; try { visto = localStorage.getItem('vins_cartolina') || ''; } catch(e){}
    let spenta = false; try { spenta = localStorage.getItem('vins_cartolina_spenta') === '1'; } catch(e){}
    if(visto !== this.d.data && !spenta) setTimeout(() => { if(!document.querySelector('.modale-sfondo:not([hidden]) .modale *, #modale.aperto')) this.apri(); else setTimeout(() => this.apri(), 4000); }, 3000);
  },

  badge(){
    const m = document.getElementById('meteo-bt'); if(!m || !this.d) return;
    let b = document.getElementById('santo-bt');
    if(!b){ b = document.createElement('button'); b.id = 'santo-bt'; b.className = 'bt santo-bt'; m.parentNode.insertBefore(b, m.nextSibling); }
    b.onclick = () => this.santi();   // v2.43.0: anche sul pulsante già scritto in index.html (prima apriva la cartolina)
    b.title = 'Calendario completo dei santi (passati e a venire)';
    b.innerHTML = '🕯 ' + U.esc(this.d.santo) + (this.d.nOnomastici ? ' · 🎉 ' + this.d.nOnomastici : '');
  },

  sfondo(){
    const mm = this.d.data.slice(5);
    const f = this.FESTE_FOTO[mm] && this.foto.includes(this.FESTE_FOTO[mm] + '.jpg') ? this.FESTE_FOTO[mm] + '.jpg' : '';
    if(f) return f;
    const tutte = this.foto.filter(x => !/offerta|halloween|carnevale|capodanno|natale|pasqu|ferragosto|epifania/.test(x));
    const n = Math.floor((new Date(this.d.data) - new Date(this.d.data.slice(0, 4) + '-01-01')) / 864e5);
    return tutte.length ? tutte[n % tutte.length] : '';
  },

  async meteoIeri(){
    try {
      const r = await (await fetch('https://api.open-meteo.com/v1/forecast?latitude=40.8518&longitude=14.2681&daily=precipitation_sum,wind_speed_10m_max&past_days=1&forecast_days=1&timezone=Europe%2FRome')).json();
      const p = (r.daily.precipitation_sum || [])[0] || 0, v = (r.daily.wind_speed_10m_max || [])[0] || 0;
      return {pioggia:p, vento:v, forte:p >= 10 || v >= 45};
    } catch(e){ return null; }
  },

  /* v3.60.1 — scorrere i giorni (◀ ▶) e la settimana intera con santi e onomastici */
  piu(data, n){ const x = new Date(data + 'T12:00'); x.setDate(x.getDate() + n); return x.toISOString().slice(0, 10); },
  async vai(data){
    try { this.d = await API.get('/giorno?data=' + data); } catch(e){ return avviso('Server non raggiungibile', 'err'); }
    this.apri(true);
  },
  async settimana(){
    const lun = this.piu(this.d.data, -((new Date(this.d.data + 'T12:00').getDay() + 6) % 7));
    const giorni = await Promise.all([0, 1, 2, 3, 4, 5, 6].map(i => API.get('/giorno?data=' + this.piu(lun, i)).catch(() => null)));
    const el = document.getElementById('ct-sett'); if(!el) return;
    const oggi = U.oggi();
    el.innerHTML = giorni.filter(Boolean).map(g => `<button class="ct-g ${g.data === this.d.data ? 'sel' : ''} ${g.data === oggi ? 'oggi' : ''}" onclick="Cartolina.vai('${g.data}')">
      <small>${new Date(g.data + 'T12:00').toLocaleDateString('it-IT', {weekday:'short', day:'numeric'})}</small>
      <b>${U.esc(g.santo)}</b>${g.napoli ? '<i>⭐ Napoli</i>' : ''}
      <span>${g.nOnomastici ? '🎉 ' + g.nOnomastici + ' onomastic' + (g.nOnomastici === 1 ? 'o' : 'i') : '—'}${(g.compleanni || []).some(c => c.giorno === g.data && c.tipo === 'compleanno') ? ' · 🎂' : ''}</span></button>`).join('');
  },

  async apri(navigando){
    if(!this.d) return;
    const d = this.d, f = this.sfondo(), lun = d.lunedi;
    const giorno = new Date(d.data + 'T12:00').toLocaleDateString('it-IT', {weekday:'long', day:'numeric', month:'long'});
    const riga = o => {
      const tel = (o.telefono || '').replace(/[^\d+]/g, '');
      const prop = o.proprieta && o.proprieta !== 'mio' ? ` <small class="cl-origine">(${U.esc(o.proprieta.replace('girato:', 'di '))})</small>` : '';
      return `<div class="ct-r"><span><b>${U.esc(o.nome)}</b>${prop}<br><small>${U.esc(o.santo)}${o.attivo ? ' · cliente attivo' : o.fidelizzato ? ' · fidelizzato' : ''}</small></span>
        <span class="ct-az">${o.telefonaOggi && tel ? `<a class="b piccolo primario" href="tel:${U.esc(tel)}">📞 Chiama per gli auguri</a>` : (lun ? '<small class="cl-origine">📞 martedì (lunedì niente telefonate agli amministratori)</small>' : '')}
          <button class="b piccolo" onclick="Cartolina.auguri('${o.id}')">💬 Auguri</button>
          <button class="b piccolo" onclick="chiudiModale();Attivita.apri('${o.id}','telefonata')">＋</button></span></div>`;
    };
    const occ = [];
    d.compleanni.forEach(x => occ.push(`🎂 ${U.esc(x.testo)}${x.giorno !== d.data ? ' · ' + U.data(x.giorno) : ''}`));
    d.feste.forEach(x => occ.push(`🏛 ${x.tra ? 'Tra ' + x.tra + ' giorn' + (x.tra === 1 ? 'o' : 'i') : 'Oggi'}: <b>${U.esc(x.festa)}</b> — «Prima del ponte, c'è qualcosa da verificare nei suoi stabili?»`));
    d.unAnnoFa.forEach(x => occ.push(`📆 Un anno fa: ${U.esc(x.cosa)} con <a onclick="chiudiModale();Clienti.apri('${x.id}')">${U.esc(x.nome)}</a> — «vuole un controllo a un anno?»`));
    if(d.stagione === 'assemblee') occ.push('🗓 Stagione delle assemblee: «Ha l’assemblea in programma? Le preparo l’offerta in tempo».');
    if(d.piano) occ.push(`📰 Questa settimana nel piano: ${d.piano.canale === 'email' ? '✉️' : '💬'} <b>${U.esc(d.piano.tema)}</b> — «Ha visto quello che le ho mandato?»`);
    modale(`<div class="ct" onclick="try{localStorage.setItem('vins_cartolina','${d.data}')}catch(e){}">
      <div class="ct-testa" style="${f ? `background-image:linear-gradient(90deg,rgba(0,31,82,.92),rgba(0,31,82,.45)),url('/api/giorno/foto?n=${encodeURIComponent(f)}')` : ''}">
        <div class="ct-nav"><button class="b piccolo" onclick="event.stopPropagation();Cartolina.vai(Cartolina.piu('${d.data}', -1))" title="Giorno prima">◀</button>
          <div class="ct-data">${U.esc(giorno)}${d.data !== U.oggi() ? ` · <a onclick="event.stopPropagation();Cartolina.vai('${U.oggi()}')" style="color:#fff;text-decoration:underline;cursor:pointer">torna a oggi</a>` : ''}</div>
          <button class="b piccolo" onclick="event.stopPropagation();Cartolina.vai(Cartolina.piu('${d.data}', 1))" title="Giorno dopo">▶</button>
          <button class="b piccolo" onclick="event.stopPropagation();Cartolina.vai(Cartolina.piu('${d.data}', -7))" title="Settimana prima">◀◀</button>
          <button class="b piccolo" onclick="event.stopPropagation();Cartolina.vai(Cartolina.piu('${d.data}', 7))" title="Settimana dopo">▶▶</button></div>
        <div class="ct-santo" onclick="event.stopPropagation();Cartolina.santi()" title="Calendario completo dei santi" style="cursor:pointer">🕯 ${U.esc(d.santo)} <small style="font-size:14px;font-weight:600;color:#F5E84B">› tutti i santi</small></div>
        ${d.nota ? `<div class="ct-nota">${U.esc(d.nota)}</div>` : ''}${d.napoli ? '<div class="ct-nota">⭐ festa sentita a Napoli</div>' : ''}
      </div>
      <div class="ct-sett" id="ct-sett"><small class="cl-origine">Carico la settimana…</small></div>
      <div class="ct-corpo">
        <h3>🎉 Onomastici di oggi tra i tuoi contatti (${d.nOnomastici})</h3>
        ${d.onomastici.length ? d.onomastici.map(riga).join('') : '<p class="cl-origine">Nessun onomastico oggi tra i tuoi contatti.</p>'}
        <h3>💡 Altre occasioni per chiamare</h3>
        <div id="ct-meteo" class="cl-origine">🌧 Controllo il meteo di ieri…</div>
        ${occ.length ? '<ul class="ct-occ">' + occ.map(x => '<li>' + x + '</li>').join('') + '</ul>' : ''}
      </div>
      <div class="azioni ct-piede"><button class="b primario" onclick="try{localStorage.setItem('vins_cartolina','${d.data}')}catch(e){};chiudiModale()">Buona giornata! 💪</button>
        <a class="b" onclick="chiudiModale();vaiA('agenda').then(()=>Agenda.vai('ricorrenze'))">🎂 Ricorrenze</a>
        <label class="cl-origine"><input type="checkbox" onchange="try{localStorage.setItem('vins_cartolina_spenta', this.checked ? '1' : '')}catch(e){}"> non mostrare più all'apertura</label></div></div>`);
    this.settimana();
    if(d.data !== U.oggi()){ const e0 = document.getElementById('ct-meteo'); if(e0) e0.textContent = ''; return; }
    const m = await this.meteoIeri(), el = document.getElementById('ct-meteo');
    if(el) el.innerHTML = !m ? '' : m.forte
      ? `🌧 <b>Ieri a Napoli ${m.pioggia ? m.pioggia.toFixed(0) + ' mm di pioggia' : ''}${m.pioggia && m.vento >= 45 ? ' e ' : ''}${m.vento >= 45 ? 'vento fino a ' + m.vento.toFixed(0) + ' km/h' : ''}</b>: «Con il maltempo di ieri, tutto bene nei suoi stabili? Nessuna infiltrazione?» — buona scusa per i clienti attivi.`
      : `☀️ Ieri niente maltempo forte a Napoli (${m.pioggia.toFixed(0)} mm, vento ${m.vento.toFixed(0)} km/h).`;
  },

  /* v2.34.0 (17/12/2026) — sezione Santi: cliccando il santo del giorno, i santi della settimana in corso e della prossima.
     v2.43.0 (19/12/2026) — calendario completo: anno per anno (◀ ▶), mese per mese, ricerca per santo o nome.
     Calendario in locale (santi.py), nessuna rete. Un clic su un giorno apre la sua cartolina. */
  _sn: {}, snVista: null,
  async snAnno(a){
    if(!this._sn[a]) this._sn[a] = await API.get('/santi?anno=' + a);
    return this._sn[a];
  },
  snRiga(g, oggiIso){
    const dt = new Date(g.data + 'T12:00'), oggi = g.data === oggiIso, passato = g.data < oggiIso;
    const extra = [];
    if(g.festa && g.festa !== g.santo) extra.push('🏛 <b>' + U.esc(g.festa) + '</b>');
    if(g.napoli) extra.push('⭐ festa sentita a Napoli');
    if(g.nota) extra.push(U.esc(g.nota));
    if(g.nomi.length) extra.push('Onomastico di: ' + g.nomi.map(U.esc).join(', '));
    const cont = g.nOnomastici ? `<div class="sn-cont">🎉 ${g.nOnomastici} tra i tuoi contatti: ${g.contatti.map(U.esc).join(', ')}${g.nOnomastici > g.contatti.length ? '…' : ''}</div>` : '';
    return `<div class="sn-g ${oggi ? 'oggi' : ''} ${passato ? 'passato' : ''}" ${oggi ? 'id="sn-oggi"' : ''} onclick="Cartolina.vai('${g.data}')" title="Apri la cartolina di questo giorno">
      <div class="sn-d"><b>${dt.toLocaleDateString('it-IT', {weekday:'short'})}</b><span>${dt.getDate()}</span><small>${dt.toLocaleDateString('it-IT', {month:'short'})}</small></div>
      <div class="sn-t"><div class="sn-s">${U.esc(g.santo)}${oggi ? ' <em>oggi</em>' : ''}</div>${extra.length ? '<div class="sn-x">' + extra.join(' · ') + '</div>' : ''}${cont}</div></div>`;
  },
  async santi(anno, mese){
    const oggiIso = U.oggi();
    anno = anno || +oggiIso.slice(0, 4);
    if(mese === undefined) mese = anno === +oggiIso.slice(0, 4) ? +oggiIso.slice(5, 7) - 1 : 0;   // si apre sul mese di oggi
    let r; try { r = await this.snAnno(anno); } catch(e){ return avviso('Server non raggiungibile', 'err'); }
    this.snVista = {anno, mese};
    const MESI = ['Gen','Feb','Mar','Apr','Mag','Giu','Lug','Ago','Set','Ott','Nov','Dic'];
    const meseOggi = anno === +oggiIso.slice(0, 4) ? +oggiIso.slice(5, 7) - 1 : -1;
    const chip = (v, t) => `<button class="b piccolo sn-chip ${mese === v ? 'sel' : ''} ${v === meseOggi ? 'ora' : ''}" onclick="Cartolina.santi(${anno}, ${typeof v === 'string' ? "'" + v + "'" : v})">${t}</button>`;
    let corpo;
    if(mese === 'sett'){
      let w; try { w = await API.get('/santi'); } catch(e){ return avviso('Server non raggiungibile', 'err'); }
      corpo = '<h3 class="sn-tit">Questa settimana</h3>' + w.giorni.slice(0, 7).map(g => this.snRiga(g, oggiIso)).join('')
            + '<h3 class="sn-tit">Settimana prossima</h3>' + w.giorni.slice(7, 14).map(g => this.snRiga(g, oggiIso)).join('');
    } else {
      const gg = r.giorni.filter(g => +g.data.slice(5, 7) - 1 === mese);
      corpo = `<h3 class="sn-tit">${new Date(anno, mese, 15).toLocaleDateString('it-IT', {month:'long', year:'numeric'})}</h3>` + gg.map(g => this.snRiga(g, oggiIso)).join('');
    }
    this._snCorpo = corpo;
    modale(`<div class="sn"><h2>🕯 Calendario dei santi</h2>
      <p class="cl-origine">Tocca un giorno per aprire la sua cartolina con onomastici e occasioni per chiamare.</p>
      <div class="sn-anno"><button class="b piccolo" onclick="Cartolina.santi(${anno - 1}, ${mese === 'sett' ? 0 : mese})" title="Anno prima">◀</button>
        <b>${anno}</b><button class="b piccolo" onclick="Cartolina.santi(${anno + 1}, ${mese === 'sett' ? 0 : mese})" title="Anno dopo">▶</button>
        <input type="search" id="sn-cerca" placeholder="Cerca un santo o un nome…" oninput="Cartolina.snCerca(this.value)"></div>
      <div class="sn-mesi">${chip('sett', '📌 2 settimane')}${MESI.map((m, i) => chip(i, m)).join('')}</div>
      <div id="sn-lista">${corpo}</div>
      <div class="azioni" style="margin-top:12px"><button class="b primario" onclick="Cartolina.vai(U.oggi())">🃏 Cartolina di oggi</button>
        ${anno !== +oggiIso.slice(0, 4) || mese !== meseOggi ? `<button class="b" onclick="Cartolina.santi(${+oggiIso.slice(0, 4)}, ${+oggiIso.slice(5, 7) - 1})">📅 Torna a oggi</button>` : ''}
        <a class="b" onclick="chiudiModale();vaiA('agenda').then(()=>Agenda.vai('ricorrenze'))">🎂 Ricorrenze</a></div></div>`);
    const t = document.getElementById('sn-oggi'); if(t && mese !== 'sett') t.scrollIntoView({block:'center'});
  },
  snCerca(q){
    const el = document.getElementById('sn-lista'), v = this.snVista; if(!el || !v) return;
    q = (q || '').trim().toLowerCase();
    if(q.length < 2){ el.innerHTML = this._snCorpo || ''; return; }
    const r = this._sn[v.anno]; if(!r) return;
    const tr = r.giorni.filter(g => [g.santo, g.festa, g.nota].concat(g.nomi, g.contatti).join(' ').toLowerCase().includes(q));
    el.innerHTML = `<h3 class="sn-tit">«${U.esc(q)}» nel ${v.anno}: ${tr.length} giorn${tr.length === 1 ? 'o' : 'i'}</h3>` + (tr.map(g => this.snRiga(g, U.oggi())).join('') || '<p class="cl-origine">Nessun giorno trovato.</p>');
  },

  auguri(id){
    const c = STATO.clienti.find(x => x.id === id), o = this.d.onomastici.find(x => x.id === id); if(!c) return;
    const nome = (c.nome || '').replace(/^(amm\.?|avv\.?|arch\.?|ing\.?|dott\.?|geom\.?|studio)\s+/i, '');
    chiudiModale();
    Attivita.apri(id, 'whatsapp', {msg:'Buongiorno ' + nome + ', oggi è ' + (o ? o.santo : 'il suo onomastico') + ': le faccio tanti auguri di buon onomastico! 🎉\nUn cordiale saluto, Vincenzo Vignola · Realized S.r.l.'});
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `.santo-bt{white-space:nowrap;max-width:280px;overflow:hidden;text-overflow:ellipsis}
  .ct{margin:-8px}.ct-testa{border-radius:14px;padding:34px 28px;color:#fff;background:#001F52;background-size:cover;background-position:center}
  .ct-data{text-transform:uppercase;letter-spacing:.16em;font-weight:700;color:#F5E84B;font-size:14px;flex:1}
  .ct-nav{display:flex;gap:6px;align-items:center}.ct-nav .b{background:rgba(255,255,255,.18);color:#fff;border-color:rgba(255,255,255,.35)}
  .ct-sett{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:6px;margin:10px 0 0}
  .ct-g{border:1px solid #E3E7EF;background:#fff;border-radius:10px;padding:6px;text-align:left;cursor:pointer;display:grid;gap:2px;font-size:12px;min-width:0}
  .ct-g b{font-size:12.5px;color:#001F52;line-height:1.15}.ct-g i{font-style:normal;color:#b45309;font-size:11px}.ct-g span{color:#5B6577}
  .ct-g.sel{border:2px solid #1D3F8F;background:#EEF3FF}.ct-g.oggi small{color:#b91c1c;font-weight:700}
  @media(max-width:700px){.ct-sett{grid-template-columns:repeat(4,minmax(0,1fr))}}
  .ct-santo{font-size:34px;font-weight:800;margin-top:6px;line-height:1.1}.ct-nota{margin-top:6px;color:#DCE3F2}
  .ct-corpo{padding:10px 4px}.ct-corpo h3{margin:14px 0 6px}
  .ct-r{display:flex;justify-content:space-between;gap:10px;align-items:center;border-bottom:1px solid #E3E7EF;padding:7px 0;flex-wrap:wrap}
  .ct-az{display:flex;gap:6px;flex-wrap:wrap;align-items:center}.ct-occ{margin:6px 0 0 18px;display:grid;gap:6px}
  .ct-piede{border-top:1px solid #E3E7EF;padding-top:10px;align-items:center}
  .sn-anno{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:6px 0}.sn-anno b{font-size:18px;color:#001F52}
  .sn-anno input{flex:1;min-width:180px;padding:7px 10px;border:1px solid #CBD5E1;border-radius:8px;color:#1F2937;background:#fff}
  .sn-mesi{display:flex;gap:5px;flex-wrap:wrap;margin:4px 0 6px}.sn-chip{background:#fff;color:#001F52}
  .sn-chip.sel{background:#EEF3FF;border:2px solid #1D3F8F;font-weight:700}.sn-chip.ora{text-decoration:underline}
  .sn h2{margin:0 0 4px}.sn-tit{margin:14px 0 6px;color:#001F52}
  .sn-g{display:flex;gap:12px;align-items:flex-start;border:1px solid #E3E7EF;border-radius:10px;padding:8px 10px;margin-bottom:6px;background:#fff;color:#1F2937;cursor:pointer}
  .sn-g:hover{border-color:#1D3F8F}.sn-g.oggi{border:2px solid #1D3F8F;background:#EEF3FF}.sn-g.passato{opacity:.7}
  .sn-d{display:grid;justify-items:center;min-width:44px;line-height:1.1;color:#5B6577}.sn-d b{text-transform:capitalize;font-size:12px}
  .sn-d span{font-size:22px;font-weight:800;color:#001F52}.sn-d small{font-size:11px}
  .sn-t{min-width:0}.sn-s{font-weight:700;color:#001F52;font-size:15px}.sn-s em{font-style:normal;font-size:11px;background:#FEE2E2;color:#991b1b;border-radius:6px;padding:1px 6px;margin-left:4px}
  .sn-x{font-size:12.5px;color:#5B6577;margin-top:2px}.sn-cont{font-size:12.5px;color:#14532d;margin-top:3px}`;
  document.head.appendChild(st);
  // dopo che i dati sono pronti (STATO.clienti) e il meteo è in testata
  const prova = (n) => { if(typeof STATO !== 'undefined' && (STATO.clienti || []).length && document.getElementById('meteo-bt')) Cartolina.avvia(); else if(n < 40) setTimeout(() => prova(n + 1), 500); };
  setTimeout(() => prova(0), 1500);
})();
