/* VinS Realized v1.2.0 — Rubrica dei Comuni (Campania e Basilicata) a cascata (Provincia → Comune → organi e uffici → persone)
   con un FASCICOLO per ogni Comune: chi decide, uffici chiave, dati dal sito (su richiesta), energia, diario e cose da fare.
   Dati: /api/realized/rubrica (fonti ufficiali), /api/realized/sito, stato e attività in realized-pipeline.json (condiviso con la Pipeline). */
const RubricaComuni = {
  R: null, aperte: {NA:true}, q: '', ord: 'priorita', filtro: '',
  ICONE: {sindaco:'🏛 Sindaco', vicesindaco:'🎗 Vicesindaco', tecnico:'🔧 Ufficio tecnico', tesoreria:'💶 Ragioneria / tesoreria', fatture:'🧾 Ufficio fatture (SDI)', segreteria:'📋 Segreteria / AA.GG.', centralino:'☎ Centralino / URP'},
  TIPI: ['📞 Telefonata', '📧 PEC', '✉️ Mail', '🤝 Incontro', '📄 Documenti', '📊 Analisi', '🖋 Atto / incarico', '🔧 Pratica', '📝 Nota'],
  esc(s){ return U.esc(s == null ? '' : String(s)); },
  euro(v){ return v ? Math.round(v).toLocaleString('it-IT') + ' €' : '—'; },
  tel(t){ return t ? `<a href="tel:${this.esc(t)}">${this.esc(t.replace('+39', ''))}</a>` : ''; },
  mail(m){ return m ? `<a href="mailto:${this.esc(m)}">${this.esc(m)}</a>` : ''; },

  async carica(){
    if(!this.R) this.R = await API.get('/realized/rubrica');
    if(typeof Realized !== 'undefined'){ await Realized.carica(); }
  },
  stato(c){ return (typeof Realized !== 'undefined' && Realized.stato(c.id)) || {fase:'da_contattare'}; },

  /* ---------------- ELENCO A CASCATA ---------------- */
  render(){
    setTimeout(async () => { await this.carica(); this.disegna(); }, 30);
    FiltroRegioni.hook = () => this.disegna();
    return `<h1>Rubrica Comuni · Campania, Basilicata, Molise, Calabria, Puglia, Lazio e Abruzzo</h1>${FiltroRegioni.barra()}
      <p class="occhiello">3.081 Comuni (550 Campania, 131 Basilicata, 136 Molise, 404 Calabria, 257 Puglia, 378 Lazio, 305 Abruzzo, 92 Umbria, 225 Marche, 273 Toscana, 330 Emilia-Romagna) da fonti ufficiali: <b>Indice PA</b> (Ente e 4.031 uffici con responsabili e telefoni), <b>Ministero dell’Interno</b> (Sindaco, Vicesindaco, Giunta, date),
      <b>ISTAT</b> (abitanti), <b>SIOPE</b> (spesa per energia elettrica 2024–2025). Centralino, interni, orari e deleghe si leggono dal <b>sito del Comune su richiesta</b>.
      Apri un Comune per la sua scheda.</p>
      <div class="azioni"><label>Cerca <input id="rc-q" placeholder="Comune, persona, ufficio…" oninput="RubricaComuni.q=this.value;RubricaComuni.disegna()"></label>
        <label>Ordina <select onchange="RubricaComuni.ord=this.value;RubricaComuni.disegna()"><option value="priorita">per priorità (spesa + abitanti)</option><option value="nome">per nome</option><option value="spesa">per spesa energia</option><option value="abitanti">per abitanti</option></select></label>
        <label>Mostra <select onchange="RubricaComuni.filtro=this.value;RubricaComuni.disegna()"><option value="">tutti</option><option value="avvisi">con ⚠ da verificare</option><option value="commissariati">commissariati</option><option value="sito">con dati dal sito</option><option value="lavorati">già contattati</option></select></label></div>
      <div id="rc-agg" class="cl-origine"></div><div id="rc-el">Carico…</div>`;
  },
  visibili(){
    const q = this.q.toLowerCase().trim();
    return (this.R.comuni || []).filter(c => {
      if(this.filtro === 'avvisi' && !c.note.some(n => n.startsWith('⚠'))) return false;
      if(this.filtro === 'commissariati' && !c.ruoliChiave.commissari.length) return false;
      if(this.filtro === 'sito' && !(this.R.conSito || []).includes(c.ipa)) return false;
      if(this.filtro === 'lavorati' && this.stato(c).fase === 'da_contattare') return false;
      if(!q) return true;
      return (c.nome + ' ' + c.organi.map(o => o.nome).join(' ') + ' ' + c.uffici.map(u => u.nome + ' ' + u.responsabile).join(' ')).toLowerCase().includes(q);
    });
  },
  disegna(){
    const el = document.getElementById('rc-el'); if(!el) return;
    const a = this.R.aggiornamenti || {};
    document.getElementById('rc-agg').innerHTML = `Aggiornamenti: amministratori ${this.esc(a.ammcom)} · SIOPE ${this.esc(a.siope)} · ISTAT ${this.esc(a.istat)} · rubrica creata ${this.esc((this.R.creato || '').slice(0, 10))}`;
    const vis = this.visibili(), ord = {priorita:(x, y) => y.priorita - x.priorita, nome:(x, y) => x.nome.localeCompare(y.nome),
      spesa:(x, y) => (y.energia.siope2024 || 0) - (x.energia.siope2024 || 0), abitanti:(x, y) => y.abitanti - x.abitanti}[this.ord];
    const prov = FiltroRegioni.opzioni();
    el.innerHTML = prov.map(([p, n]) => {
      const l = vis.filter(c => c.provincia === p).sort(ord); if(!l.length) return '';
      const aperta = this.aperte[p] || this.q;
      return `<div class="box" style="padding:8px 12px"><h2 style="cursor:pointer;margin:4px 0" onclick="RubricaComuni.aperte['${p}']=!RubricaComuni.aperte['${p}'];RubricaComuni.disegna()">
        ${aperta ? '▾' : '▸'} Provincia di ${n} <small class="cl-origine">· ${l.length} Comuni · spesa energia 2024 ${this.euro(l.reduce((s, c) => s + (c.energia.siope2024 || 0), 0))}</small></h2>
        ${aperta ? `<table style="width:100%;font-size:13px"><tr><th align="left">Comune</th><th align="right">Abitanti</th><th align="right">Energia 2024</th><th align="left">Sindaco / Commissario</th><th align="left">Vicesindaco</th><th align="left">Fase</th><th></th></tr>
          ${l.map(c => { const k = c.ruoliChiave, s = k.sindaco ? k.sindaco.nome : k.commissari.length ? '⚖ ' + k.commissari[0].nome + ' (comm.)' : '—';
            const f = (typeof Realized !== 'undefined' ? Realized.FASI.find(x => x[0] === this.stato(c).fase) : null) || ['', ''];
            return `<tr><td><a href="#" onclick="RubricaComuni.apri('${c.ipa}');return false"><b>${this.esc(c.nome)}</b></a>${c.note.some(x => x.startsWith('⚠')) ? ' <span title="Ci sono dati da verificare">⚠</span>' : ''}</td>
              <td align="right">${c.abitanti.toLocaleString('it-IT')}</td><td align="right">${this.euro(c.energia.siope2024)}</td><td>${this.esc(s)}</td>
              <td>${this.esc(k.vicesindaco ? k.vicesindaco.nome : '')}</td><td>${this.esc(f[1])}</td>
              <td><button class="b piccolo" title="Crea e apre la scheda PDF del Comune (uso interno)" onclick="RubricaComuni.scheda('${c.ipa}', this)">Scheda</button> <a class="b piccolo" target="_blank" href="/diario-comune/${c.ipa}" title="Telefonate, incontri, messaggi e passaggi di questo Comune">Diario</a></td></tr>`; }).join('')}</table>` : ''}</div>`;
    }).join('') || '<div class="vuoto-msg">Nessun Comune trovato.</div>';
  },

  /* v1.39.0 (30/11/2026): il pulsante «Scheda» crea la scheda PDF del Comune (la stessa di Telegram e dello script) e la apre in una nuova scheda del browser */
  async scheda(ipa, bt){
    const w = window.open('', '_blank'); const say = t => { if(w){ w.document.open(); w.document.write('<p style="font:16px system-ui;padding:30px">' + t + '</p>'); w.document.close(); } };
    say('⏳ Preparo la scheda del Comune… (da 30 secondi a due minuti la prima volta, poi è immediata)');
    const t0 = bt ? bt.textContent : ''; if(bt){ bt.textContent = '⏳'; bt.disabled = true; }
    const fine = () => { if(bt){ bt.textContent = t0; bt.disabled = false; } };
    try{
      for(let i = 0; i < 300; i++){                       // fino a 10 minuti, controllo ogni 2 secondi
        const r = await fetch('/scheda-job/' + encodeURIComponent(ipa)); const j = await r.json();
        if(j.stato === 'pronto'){ const u = '/scheda-pdf/' + encodeURIComponent(ipa); if(w) w.location.href = u; else window.open(u, '_blank'); return fine(); }
        if(j.stato === 'errore') throw new Error(j.errore || 'errore');
        say('⏳ Preparo la scheda del Comune… ' + (j.secondi || 0) + ' secondi');
        await new Promise(ok => setTimeout(ok, 2000));
      }
      throw new Error('tempo scaduto');
    } catch(e){ say('<span style="color:#a00">Scheda non creata: ' + e.message + '</span>'); avviso('Scheda non creata', 'err'); fine(); }
  },
  /* ---------------- SCHEDA DEL COMUNE (fascicolo a video) ---------------- */
  async apri(ipa){
    const c = this.R.comuni.find(x => x.ipa === ipa); this.c = c;
    c._sito = await API.get('/realized/sito?ipa=' + encodeURIComponent(ipa));
    c._en = await API.get('/realized/energia?ipa=' + encodeURIComponent(ipa));
    c._pr = await API.get('/realized/pratica?ipa=' + encodeURIComponent(ipa));
    this._colleghi = ((await API.get('/realized/dati?f=colleghi')) || {}).elenco || [];
    const man = await API.get('/realized/dati?f=manuali'); c._man = (man || {})[ipa] || {};
    modale(`<div id="rc-fasc" style="max-width:1100px">${this.fascicolo(c)}</div>`); this.storia();
  },
  persona(etichetta, o){
    if(!o) return `<tr><td>${etichetta}</td><td colspan="3" class="cl-origine">non indicato nelle fonti</td></tr>`;
    return `<tr><td>${etichetta}</td><td><b>${this.esc(o.nome)}</b>${o.incarico ? ' · ' + this.esc(o.incarico) : ''}</td><td>eletto ${this.esc(o.elezione)} · in carica dal ${this.esc(o.inCarica)}</td><td class="cl-origine">${this.esc(o.fonte)}</td></tr>`;
  },
  ufficio(u){
    return `<tr><td>${this.esc(u.nome)}</td><td>${this.esc(u.responsabile)}</td><td>${this.tel(u.telefono)} ${u.telResponsabile && u.telResponsabile !== u.telefono ? '· resp. ' + this.tel(u.telResponsabile) : ''}</td>
      <td>${this.mail(u.mail || u.mailResponsabile)} ${u.pec ? '· PEC ' + this.mail(u.pec) : ''}</td><td>${this.esc(u.indirizzo)}</td><td class="cl-origine">${this.esc(u.aggiornato)}</td></tr>`;
  },
  fascicolo(c){
    const k = c.ruoliChiave, s = this.stato(c), S = c._sito || {}, att = (s.attivita || []).slice().sort((a, b) => (b.data + b.ora).localeCompare(a.data + a.ora));
    const FASI = typeof Realized !== 'undefined' ? Realized.FASI : [];
    const blocco = (r) => k[r].length ? `<tr><th colspan="6" align="left" style="background:#eef2ff;color:#0b1530">${this.ICONE[r]}</th></tr>${k[r].map(u => this.ufficio(u)).join('')}` : `<tr><th colspan="6" align="left" style="background:#eef2ff;color:#0b1530">${this.ICONE[r]} <span class="cl-origine">— non presente nell’Indice PA</span></th></tr>`;
    return `<h2>${this.esc(c.denominazione)} <small>(${c.provincia})</small></h2>
      <div class="rz-kpi"><div><b>${c.abitanti.toLocaleString('it-IT')}</b><small>abitanti (ISTAT 2025)</small></div><div><b>${this.euro(c.energia.siope2024)}</b><small>energia elettrica 2024 (SIOPE)</small></div>
        <div><b>${this.euro(c.energia.siope2025)}</b><small>energia elettrica 2025 (SIOPE)</small></div><div><b>${c.priorita}</b><small>priorità</small></div></div>
      <p>${this.esc(c.indirizzo)} ${this.esc(c.cap)} · PEC ${this.mail(c.pec)} ${c.mail ? '· mail ' + this.mail(c.mail) : ''} · <a href="${this.esc(c.sito)}" target="_blank">sito</a> · cod. IPA ${this.esc(c.ipa)} · CF ${this.esc(c.cf)}</p>
      <div class="azioni"><label>Fase <select id="rc-fase">${FASI.map(([v, t]) => `<option value="${v}" ${s.fase === v ? 'selected' : ''}>${t}</option>`).join('')}</select></label>
        <label>Assegnato a <select id="rc-ass"><option value="">Vincenzo Vignola</option>${((this._colleghi) || []).map(x => `<option ${s.assegnato === x ? 'selected' : ''}>${this.esc(x)}</option>`).join('')}</select></label>
        <label style="flex:1">Prossima azione <input id="rc-pross" value="${this.esc(s.prossima)}" style="width:100%"></label><button class="b primario" onclick="RubricaComuni.salvaStato()">Salva</button></div>
      ${c.note.length ? `<div class="box giallo">${c.note.filter(n => !(S.centralino && S.centralino.length && n.startsWith('ℹ Centralino'))).map(n => `<div>${this.esc(n).replace(/\*\*(.*?)\*\*/g, '<b>$1</b>')}</div>`).join('')}</div>` : ''}

      <h3>🕰 Storia: attività, note e variazioni</h3><div id="rc-storia"></div>
      <h3>Chi decide</h3><table style="width:100%;font-size:13px">
        ${k.commissari.length ? k.commissari.map(o => this.persona('⚖ ' + o.carica, o)).join('') : this.persona(this.ICONE.sindaco, k.sindaco)}
        ${k.commissari.length ? '' : this.persona(this.ICONE.vicesindaco, k.vicesindaco)}
        ${c.organi.filter(o => o.carica.startsWith('Assessore') && !(k.vicesindaco && o.nome === k.vicesindaco.nome)).map(o => this.persona('Assessore', o)).join('')}
        ${c.organi.filter(o => /Presidente del consiglio/i.test(o.incarico)).map(o => this.persona('Presidente del Consiglio', o)).join('')}
        <tr><td>Indice PA · responsabile</td><td colspan="3">${this.esc(c.responsabileIPA.nome)} · ${this.esc(c.responsabileIPA.titolo)} <span class="cl-origine">(aggiornato ${this.esc(c.aggiornatoIPA)})</span></td></tr></table>
      <p class="cl-origine">Deleghe (bilancio, patrimonio, utenze/energia) e chi firma la spesa per le bollette: dal sito del Comune qui sotto o dai decreti di nomina della Giunta.</p>

      <h3>Uffici chiave (Indice PA)</h3><table style="width:100%;font-size:12.5px"><tr><th align="left">Ufficio</th><th align="left">Responsabile</th><th align="left">Telefono</th><th align="left">Mail / PEC</th><th align="left">Indirizzo</th><th align="left">Agg.</th></tr>
        ${['tecnico', 'tesoreria', 'fatture', 'segreteria', 'centralino'].map(blocco).join('')}</table>
      <details><summary>Tutti gli uffici del Comune (${c.uffici.length})</summary><table style="width:100%;font-size:12px">${c.uffici.map(u => this.ufficio(u)).join('')}</table></details>

      <h3>Dal sito del Comune ${S.letto ? `<small class="cl-origine">letto il ${this.esc(S.letto.replace('T', ' '))} · ${S.pagine.length} pagine</small>` : ''}</h3>
      <div class="azioni"><button class="b" onclick="RubricaComuni.leggiSito('${c.ipa}')">${S.letto ? '↻ Rileggi il sito' : '🔎 Leggi ora il sito (1–2 minuti)'}</button></div>
      ${S.letto ? `<p class="cl-origine">⚠ ${this.esc(S.avviso)}</p>
        ${S.centralino && S.centralino.length ? `<p><b>☎ Centralino:</b> ${S.centralino.map(t => this.tel(t.numero) + ` <small class="cl-origine">(${this.esc(t.contesto)} · <a href="${this.esc(t.url)}" target="_blank">pagina</a>)</small>`).join(' · ')}</p>` : ''}
        ${(S.note || []).map(n => `<div class="cl-avv">${this.esc(n)}</div>`).join('')}
        <details open><summary>Telefoni trovati (${S.telefoni.length})</summary><table style="width:100%;font-size:12px">${S.telefoni.map(t => `<tr><td>${this.tel(t.numero)}</td><td>${this.esc(t.pagina || '')}</td><td class="cl-origine">${this.esc(t.contesto)}</td><td><a href="${this.esc(t.url)}" target="_blank">↗</a></td></tr>`).join('')}</table></details>
        <details><summary>Orari (${S.orari.length})</summary>${S.orari.map(o => `<div>${this.esc(o.pagina || '')}: <b>${this.esc(o.testo)}</b> <a href="${this.esc(o.url)}" target="_blank">↗</a></div>`).join('')}</details>
        <details><summary>Interni (${S.interni.length})</summary>${S.interni.map(o => `<div>int. <b>${this.esc(o.interno)}</b> · ${this.esc(o.contesto)} <a href="${this.esc(o.url)}" target="_blank">↗</a></div>`).join('')}</details>
        <details><summary>Mail (${S.mail.length})</summary>${S.mail.map(o => `<div>${this.mail(o.mail)} · <span class="cl-origine">${this.esc(o.pagina || o.contesto)}</span></div>`).join('')}</details>
        <details><summary>Sindaco, Giunta e deleghe (${S.cariche.length})</summary>${S.cariche.map(o => `<div>${this.esc(o.testo)} ${o.deleghe.length ? '<b>· deleghe: ' + this.esc(o.deleghe.join(', ')) + '</b>' : ''} <a href="${this.esc(o.url)}" target="_blank">↗</a></div>`).join('')}</details>
        <details><summary>Pagine lette</summary>${S.pagine.map(p => `<div><a href="${this.esc(p.url)}" target="_blank">${this.esc(p.titolo || p.url)}</a></div>`).join('')}</details>` : '<p class="cl-origine">Non ancora letto: si legge solo su richiesta.</p>'}

${this.energia(c)}
${this.manuali(c)}
${this.pratica(c)}
      <h3>Cose da fare (anche in calendario)</h3>
      <div class="azioni"><input id="rc-d" type="date" value="${new Date().toISOString().slice(0, 10)}"><input id="rc-o" type="time" value="10:00">
        <select id="rc-t">${this.TIPI.map(t => `<option>${t}</option>`).join('')}</select><input id="rc-chi" placeholder="Con chi (es. Resp. tecnico)">
        <input id="rc-es" placeholder="Esito o cosa fare" style="flex:1"><label><input type="checkbox" id="rc-fatto" checked> già fatta</label>
        <button class="b primario" onclick="RubricaComuni.aggiungi()">+ Aggiungi</button></div>
      <p class="cl-origine">Le attività <b>da fare</b> finiscono anche nel calendario Realized.</p>
      <table style="width:100%;font-size:13px">${att.map((a, i) => `<tr style="${a.fatto ? '' : 'background:#fff7e6'}"><td>${this.esc(a.data)} ${this.esc(a.ora)}</td><td>${this.esc(a.tipo)}</td><td>${this.esc(a.chi)}</td><td>${this.esc(a.esito)}</td>
        <td>${a.fatto ? '✅ fatta' : `<button class="b piccolo" onclick="RubricaComuni.fatta('${a.id}')">Segna fatta</button>`}</td></tr>`).join('') || '<tr><td class="cl-origine">Nessuna attività registrata.</td></tr>'}</table>

      <h3>Fonti</h3>${c.fonti.map(f => `<div class="cl-origine">${this.esc(f.nome)} · aggiornato ${this.esc(f.aggiornato)} · letto ${this.esc(f.letto)} · <a href="${this.esc(f.link)}" target="_blank">link</a></div>`).join('')}
      <div class="azioni"><button class="b fantasma" onclick="chiudiModale()">Chiudi</button></div>`;
  },
  energia(c){
    const E = c._en || {}, v = E.energia, T = E.trasparenza;
    if(!v && !T) return `<h3>Energia e pagamenti</h3><p class="cl-origine">Dettaglio mensile SIOPE e contratti ANAC non ancora elaborati per questo Comune.</p>`;
    const mesi = ['01','02','03','04','05','06','07','08','09','10','11','12'];
    const max = v ? Math.max(1, ...Object.values(v.siope).flatMap(m => Object.values(m))) : 1;
    return `<h3>Energia e pagamenti <small class="cl-origine">SIOPE fino a ${this.esc(E.siopeFinoA)} · elaborato ${this.esc((E.creato || '').replace('T', ' '))}</small></h3>
      ${v ? `${(v.note || []).map(n => `<div>${this.esc(n)}</div>`).join('')}
      <table style="width:100%;font-size:11.5px"><tr><th>Anno</th>${mesi.map(m => `<th>${m}</th>`).join('')}<th>Totale</th></tr>
        ${Object.keys(v.siope).sort().map(a => `<tr><td><b>${a}</b></td>${mesi.map(m => { const x = v.siope[a][m] || 0;
          return `<td align="right" title="${this.euro(x)}" style="background:rgba(23,48,255,${(x / max * 0.55).toFixed(2)});color:${x / max > .5 ? '#fff' : 'inherit'}">${x ? Math.round(x / 1000) + 'k' : '—'}</td>`; }).join('')}<td align="right"><b>${this.euro(v.totali[a])}</b></td></tr>`).join('')}</table>
      <details ${v.contratti.length ? 'open' : ''}><summary>Contratti ANAC su energia (${v.contratti.length})</summary><table style="width:100%;font-size:12px"><tr><th align="left">Data</th><th align="left">CIG</th><th align="left">Oggetto</th><th align="right">Importo</th><th align="left">Fornitore</th><th>Consip</th><th align="left">Scadenza stimata</th></tr>
        ${v.contratti.map(x => `<tr><td>${this.esc(x.data)}</td><td>${this.esc(x.tipo)} ${this.esc(x.cig)}</td><td>${this.esc(x.oggetto)}<br><small class="cl-origine">${this.esc(x.procedura)}</small></td>
          <td align="right">${this.euro(+x.importo)}</td><td>${this.esc(x.fornitore)}</td><td>${x.consip ? '✓' : ''}</td><td>${this.esc(x.scadenzaStimata)}</td></tr>`).join('')}</table></details>` : ''}
      ${T ? `<details><summary>Pagamenti pubblicati in Amministrazione trasparente (${T.documenti.length} documenti · ${T.righeEnergia.length} righe sull’energia · letto ${this.esc(T.letto)})</summary>
        ${(T.note || []).map(n => `<div class="cl-avv">${this.esc(n)}</div>`).join('')}
        ${T.righeEnergia.slice(0, 80).map(r => `<div style="font-size:12px">${this.esc(r.riga)} <a href="${this.esc(r.url)}" target="_blank">↗</a></div>`).join('')}
        <p class="cl-origine">File salvati in: ${this.esc(T.cartella)}</p></details>` : ''}`;
  },
  manuali(c){
    const m = c._man || {}; if(!Object.keys(m).length) return '';
    return `<h3>Dati trovati a mano</h3>${Object.entries(m).map(([k, v]) => `<div>✎ <b>${this.esc(k)}</b>: ${this.esc(v.valore)} <small class="cl-origine">· ${this.esc(v.fonte)} · ${this.esc(v.data)}</small></div>`).join('')}`;
  },
  pratica(c){
    const P = c._pr;
    if(!P) return `<h3>Pratica</h3><div class="azioni"><button class="b" onclick="RubricaComuni.creaPratica('${c.ipa}')">📁 Crea la pratica (cartelle, lista di controllo, utenze)</button></div>`;
    const gruppi = [...new Set(P.lista.map(x => x.gruppo))], fatti = P.lista.filter(x => (P.check[x.codice] || {}).fatto).length;
    return `<h3>Pratica <small class="cl-origine">creata ${this.esc(P.creata)} · ${fatti}/${P.lista.length} passi · ${this.esc(P.cartella || P.avviso || '')}</small></h3>
      ${gruppi.map(g => `<div><b>${this.esc(g)}</b> ${P.lista.filter(x => x.gruppo === g).map(x => { const k = P.check[x.codice] || {};
        return `<label style="margin-right:10px"><input type="checkbox" ${k.fatto ? 'checked' : ''} onchange="RubricaComuni.spunta('${c.ipa}','${x.codice}',this.checked)"> ${this.esc(x.voce)}${k.data ? ' <small class="cl-origine">' + this.esc(k.data) + '</small>' : ''}</label>`; }).join('')}</div>`).join('')}
      <div class="azioni" style="margin-top:8px"><label class="b">⬆ Importa elenco utenze (Excel o CSV con colonna POD)<input type="file" accept=".xlsx,.xlsm,.csv" style="display:none" onchange="RubricaComuni.importa('${c.ipa}',this.files[0])"></label></div>
      ${P.utenze.length ? `<p><b>${P.utenze.length}</b> utenze · ${P.utenze.reduce((s, u) => s + (u.kwh || 0), 0).toLocaleString('it-IT')} kWh/anno · importato ${this.esc(P.importato.data)} da ${this.esc(P.importato.file)}</p>
        ${P.controlli.length ? `<div class="box giallo"><b>⚠ ${P.controlli.length} controlli da verificare</b>${P.controlli.slice(0, 60).map(x => `<div>${this.esc(x.pod)} · <b>${this.esc(x.tipo)}</b>: ${this.esc(x.testo)}</div>`).join('')}</div>` : '<p>✓ Nessuna anomalia nei controlli automatici.</p>'}
        <details><summary>Tabella utenze</summary><table style="width:100%;font-size:12px"><tr><th>POD</th><th>Indirizzo</th><th>Uso</th><th>kW</th><th>Tensione</th><th>IVA</th><th>kWh/anno</th><th>Fornitore</th></tr>
        ${P.utenze.map(u => `<tr><td>${this.esc(u.pod)}</td><td>${this.esc(u.indirizzo)}</td><td>${this.esc(u.uso)}</td><td>${this.esc(u.potenza)}</td><td>${this.esc(u.tensione)}</td><td>${this.esc(u.iva)}</td><td align="right">${this.esc(u.kwh)}</td><td>${this.esc(u.fornitore)}</td></tr>`).join('')}</table></details>` : ''}`;
  },
  async creaPratica(ipa){ this.c._pr = await API.post('/realized/pratica/crea', {ipa}); this.ridisegna(); avviso('Pratica creata', 'ok'); },
  async spunta(ipa, codice, fatto){ this.c._pr = await API.post('/realized/pratica/check', {ipa, codice, fatto}); this.ridisegna(); },
  importa(ipa, f){
    if(!f) return; const r = new FileReader();
    r.onload = async () => { const dati = r.result.split(',')[1]; const p = await API.post('/realized/pratica/importa', {ipa, nome:f.name, dati});
      if(p.errore) return avviso(p.errore, 'err'); this.c._pr = p; this.ridisegna(); avviso(p.utenze.length + ' utenze importate', 'ok'); };
    r.readAsDataURL(f);
  },
  /* v2.55.0: attività, note e variazioni in un elenco solo (storia-comune.js), subito sotto l'intestazione del fascicolo */
  storia(){ const el = document.getElementById('rc-storia'); if(el) StoriaComune.monta(el, this.c.ipa); },
  ridisegna(){ const el = document.getElementById('rc-fasc'); if(!el) return; const t = el.querySelector('.stc textarea'), bozza = t ? t.value : ''; el.innerHTML = this.fascicolo(this.c); this.storia(); if(bozza) el.querySelector('.stc textarea').value = bozza; },
  async salvaStato(){
    const id = this.c.id, s = Object.assign({persone:[], note:''}, Realized.stato(id)), prima = s.fase;
    s.fase = document.getElementById('rc-fase').value; s.prossima = document.getElementById('rc-pross').value.trim(); s.assegnato = (document.getElementById('rc-ass') || {}).value || '';
    if(prima !== s.fase) (s.storia = s.storia || []).push({data:new Date().toISOString().slice(0, 10), da:prima, a:s.fase});
    Realized.P[id] = s; await Realized.salva('pipeline', Realized.P); avviso('Fascicolo salvato', 'ok'); this.disegna();
  },
  async aggiungi(){
    const g = id => document.getElementById(id), id = this.c.id, s = Object.assign({fase:'da_contattare', persone:[], note:''}, Realized.stato(id));
    const a = {id:'at' + Date.now(), data:g('rc-d').value, ora:g('rc-o').value, tipo:g('rc-t').value, chi:g('rc-chi').value.trim(), esito:g('rc-es').value.trim(), fatto:g('rc-fatto').checked};
    if(!a.esito && !a.chi) return avviso('Scrivi con chi o cosa', 'err');
    (s.attivita = s.attivita || []).push(a);
    if(!a.fatto){ s.prossima = `${a.data.split('-').reverse().join('/')} ${a.tipo} ${a.chi}`.trim(); await this.inCalendario(a); }
    Realized.P[id] = s; await Realized.salva('pipeline', Realized.P); avviso(a.fatto ? 'Attività registrata' : 'Da fare aggiunto anche al calendario', 'ok'); this.ridisegna(); this.disegna();
  },
  async inCalendario(a){
    if(typeof Agenda === 'undefined') return;
    await Agenda.carica();
    Agenda.dati.voci.push({id:'rc' + a.id, t:`${a.tipo} · ${this.c.nome}${a.chi ? ' · ' + a.chi : ''}`, area:'Uffici comunali', q:1, tipo:'una', data:a.data, ora:a.ora, durata:60, avviso:30,
      nota:(a.esito || '') + ' · Rubrica Comuni › ' + this.c.nome, comune:this.c.ipa});
    await Agenda.salva();
  },
  async fatta(aid){
    const s = Realized.stato(this.c.id), a = (s.attivita || []).find(x => x.id === aid); if(!a) return;
    a.fatto = true; await Realized.salva('pipeline', Realized.P); this.ridisegna();
  },
  async leggiSito(ipa){
    avviso('Leggo il sito del Comune: 1–2 minuti…');
    const r = await API.post('/realized/leggi-sito', {ipa});
    if(r.errore) return avviso(r.errore, 'err');
    this.c._sito = r; this.ridisegna(); avviso('Sito letto: ' + (r.pagine || []).length + ' pagine', 'ok');
  },
};
