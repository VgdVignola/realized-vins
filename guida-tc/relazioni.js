/* 📊 Relazioni e obiettivi — v3.16.0 (13/10/2026).
   Tre schede: 🎯 Obiettivi del contratto (fatto, mancante, ritmo necessario, già su gestionale / da caricare),
   📝 Relazione (metà settimana da venerdì a oggi, o settimana intera, con confronto: copia o scarica .md),
   🤝 Incontri (le schede di preparazione degli appuntamenti in agenda, con brief AI su richiesta).
   Dati: relazioni.py sul server. gestionale e Delta restano la fonte ufficiale. */

const Relazioni = {
  vista:'obiettivi', tipo:'meta', d:null,
  STATI:{'raggiunto':['✅', '#166534'], 'in linea':['🟢', '#166534'], 'in ritardo':['🟡', '#a16207'], 'allarme':['🔴', '#b91c1c']},

  async render(){
    if(typeof AlbAtt !== 'undefined') await AlbAtt.carica();    // v3.70.0: numeri letti da gestionale
    const tab = (k, t) => `<button class="b ${this.vista === k ? 'primario' : ''}" onclick="Relazioni.vai('${k}')">${t}</button>`;
    let corpo = '';
    try {
      if(this.vista === 'obiettivi'){ const [o, st] = await Promise.all([API.get('/relazioni/obiettivi'), API.get('/settimane')]);
        if(typeof Settimane !== 'undefined' && st && !st.errore) Settimane.d = st;
        corpo = this.obiettivi(o); }
      else if(this.vista === 'relazione') corpo = this.relazione(this.d = await API.get('/relazioni/relazione?tipo=' + this.tipo));
      else if(this.vista === 'settimane') corpo = this.settimane(await API.get('/relazioni/settimane'));
      else corpo = this.incontri(await API.get('/relazioni/incontri'));
    } catch(e){ corpo = '<div class="vuoto-msg">Server non raggiungibile.</div>'; }
    return `<h1>📊 Relazioni e obiettivi</h1>
      <p class="cl-origine">I numeri vengono da VinS: gestionale e Delta restano la fonte ufficiale. «Su gestionale» = attività già caricate.</p>
      <div class="azioni" style="margin:8px 0 14px">${tab('obiettivi', '🎯 Obiettivi del contratto')}${tab('relazione', '📝 Relazione')}${tab('settimane', '📅 Settimana per settimana')}${tab('incontri', '🤝 Incontri in programma')}</div>
      ${corpo}`;
  },
  vai(k){ this.vista = k; vaiA('relazioni'); },

  /* v3.63.4 — con chi: i nomi del periodo da 📊 Settimane (note, gestionale, agenda, verbali), con referente e stato */
  conChi(o, v){
    // v3.63.7: due colonne · a sinistra i fatti (anche da registrare), a destra i previsti della prossima settimana
    const S = typeof Settimane !== 'undefined' && Settimane.d;
    let nn = [], pp = [], po = [], pw = null;
    if(S){
      S.settimane.forEach(w => (!v.soloSettimana || w.corrente) && (w.fatti[v.voce] || []).forEach(x => { if(x && x.data >= o.dal && x.data <= o.al) nn.push(x); }));
      const cor = S.settimane.findIndex(w => w.corrente);
      pw = S.settimane[cor + 1];
      const cw = S.settimane[cor];
      [cw, pw].forEach(w => w && (w.previsti[v.voce] || []).forEach(x => x && pp.push(x)));
      (S.daFissare[v.voce] || []).forEach(x => po.push(x));
    } else nn = v.nomi || [];
    const riga = x => `<div>${x.data ? x.data.slice(8, 10) + '/' + x.data.slice(5, 7) : '—'}${x.ora ? ' ' + U.esc(x.ora) : ''} · ${x.clienteId ? `<a href="#" onclick="Albert.apri('clienti','${U.esc(x.clienteId)}');return false">${U.esc(x.contatto || '—')}</a>` : U.esc(x.contatto || '—')}
        ${x.referente ? `· <small>referente: <b>${U.esc(x.referente)}</b></small>` : ''} ${x.luogo ? `<small class="cl-origine">· ${U.esc(x.luogo)}</small>` : ''} ${x.stato ? `<small class="cl-origine">· ${U.esc(x.stato)}</small>` : ''}</div>`;
    const ord = a => a.sort((a, b) => ((a.data || '9') + (a.ora || '')).localeCompare((b.data || '9') + (b.ora || '')));
    const daReg = nn.filter(x => /da registrare|da caricare/.test(x.stato || '')).length;
    const gg = s => s ? s.slice(8, 10) + '/' + s.slice(5, 7) : '';
    return `<details open><summary><b>Con chi · ${U.esc(v.nome)}</b></summary>
      <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:16px;margin-top:6px">
        <div><div style="font-weight:700;border-bottom:2px solid #16a34a;margin-bottom:4px">✅ ${v.voce === 'telefonate' ? 'Chiamati' : 'Fatti'}: ${nn.length}${daReg ? ` <small style="color:#b91c1c">(${daReg} da registrare o caricare)</small>` : ''}</div>
          ${nn.length ? ord(nn).map(riga).join('') : '<span class="cl-origine">nessun nome in VinS</span>'}</div>
        <div><div style="font-weight:700;border-bottom:2px solid #2563eb;margin-bottom:4px">📅 Pianificati fino al ${pw ? gg(pw.al) : '—'}: ${pp.length}</div>
          ${pp.length ? ord(pp).map(riga).join('') : '<span class="cl-origine">nessuno con una data</span>'}</div>
        <div><div style="font-weight:700;border-bottom:2px solid #d97706;margin-bottom:4px">📞 ${v.voce === 'telefonate' ? 'Da intercettare' : 'Potenziali da chiamare'}: ${po.length}</div>
          ${!po.length ? '<span class="cl-origine">nessuno</span>' : v.voce !== 'telefonate' ? ord(po).map(riga).join('')
            : [...new Set(po.map(x => x.lista || 'Altro'))].map(g => { const gg2 = po.filter(x => (x.lista || 'Altro') === g);
                return `<details ${g.startsWith('⏰') ? 'open' : ''} style="margin:4px 0"><summary><b>${U.esc(g)}: ${gg2.length}</b></summary>${gg2.map(riga).join('')}</details>`; }).join('')}</div>
      </div></details>`;
  },

  obiettivi(o){
    if(o.errore) return `<div class="vuoto-msg">${U.esc(o.errore)}</div>`;
    // v3.64.0: «Fatti» = i nomi registrati in VinS (Settimane), come da mansionario; niente più correzioni a mano diverse
    const S = typeof Settimane !== 'undefined' && Settimane.d;
    if(S) o.voci.forEach(v => {
      const n = []; S.settimane.forEach(w => (w.fatti[v.voce] || []).forEach(x => { if(x && x.data >= o.dal && x.data <= o.al) n.push(x); }));
      v.vins = n.length; v.fatti = n.length; v.rettifica = null;
      v.caricati = n.filter(x => x.albert || /su gestionale/.test(x.stato || '')).length; v.daCaricare = n.length - v.caricati;
      // v3.70.0 — conta gestionale (decisione 26/10): attività lette da gestionale › CRM › Attività; in VinS si aggiungono le «solo su gestionale» importate
      const tA = {appuntamenti:'Appuntamento', incontri:'Incontro', sopralluoghi:'Sopralluogo'}[v.voce];
      if(tA && typeof AlbAtt !== 'undefined' && AlbAtt.d && AlbAtt.d.letteIl){
        v.vins = n.length + AlbAtt.importate(tA, o.dal, o.al);
        v.albertLetti = AlbAtt.conta(tA, o.dal, o.al);
        v.caricati = v.albertLetti; v.daCaricare = Math.max(0, v.vins - v.albertLetti);
        v.fatti = v.albertLetti;
      }
      v.manca = Math.max(0, v.obiettivo - v.fatti);
      v.ritmoSett = o.giorniRestanti ? Math.round(v.manca / o.giorniRestanti * 5 * 10) / 10 : (v.manca ? null : 0);
      v.stato = !v.manca ? 'raggiunto' : v.fatti >= v.attesoAOggi ? 'in linea' : v.fatti >= v.attesoAOggi * .7 ? 'in ritardo' : 'allarme';
    });
    const telRiga = S ? (() => {
      const cw = S.settimane.find(w => w.corrente);
      const n = (cw && cw.fatti.telefonate || []).length;
      return `<tr><td><b>📞 Telefonate</b><br><small class="cl-origine">sottoprodotti 1 e 4 · settimana in corso</small></td><td colspan="7" style="color:#475569">
        parlate questa settimana: <b>${n}</b> · pianificate fino al ${U.esc((S.settimane.find(w => w.futura) || {}).al || '').slice(8, 10)}/${U.esc((S.settimane.find(w => w.futura) || {}).al || '').slice(5, 7)} · da intercettare</td></tr>
        <tr class="rel-conchi"><td colspan="8" style="font-size:13px;background:#f8fafc;padding:6px 12px 12px">${this.conChi(o, {voce: 'telefonate', nome: 'Telefonate', fatti: n, soloSettimana: true})}</td></tr>`;
    })() : '';
    const righe = o.voci.map(v => { const [i, col] = this.STATI[v.stato] || ['', ''];
      const perc = Math.min(100, Math.round(v.fatti / v.obiettivo * 100)), att = Math.min(100, Math.round(v.attesoAOggi / v.obiettivo * 100));
      return `<tr><td><b>${U.esc(v.nome)}</b></td><td style="text-align:right">${v.obiettivo}</td>
        <td style="text-align:right;white-space:nowrap"><b>${v.albertLetti != null ? v.vins : v.fatti}</b>
          <button class="b piccolo fantasma" title="Correggi il numero vero (es. da gestionale)" onclick="Relazioni.correggi('${U.esc(o.periodo)}', '${v.voce}', ${v.fatti})">✏️</button>
          ${v.rettifica ? `<br><small class="cl-origine" title="${U.esc(v.rettifica.nota || '')}">corretto a mano · VinS ${v.vins}</small>` : ''}</td>
        <td style="text-align:right">${v.albertLetti != null ? '<b>' + v.caricati + '</b>' : v.caricati}${v.daCaricare ? ` <small style="color:#b91c1c">(+${v.daCaricare} da caricare)</small>` : ''}${v.albertLetti != null ? '<br><small class="cl-origine">letti da gestionale</small>' : ''}</td>
        <td style="min-width:140px"><div style="position:relative;height:10px;background:#E3E7EF;border-radius:5px">
          <div style="width:${perc}%;height:100%;background:${col};border-radius:5px"></div>
          <div title="dove dovresti essere oggi" style="position:absolute;top:-3px;left:${att}%;width:2px;height:16px;background:#001F52"></div></div>
          <small>${perc}% · oggi atteso ${v.attesoAOggi}</small></td>
        <td style="text-align:right">${v.manca}</td>
        <td style="text-align:right"><b>${v.ritmoSett == null ? '—' : v.ritmoSett}</b>/sett.</td>
        <td style="color:${col};white-space:nowrap">${i} ${U.esc(v.stato)}</td>
        </tr><tr class="rel-conchi"><td colspan="8" style="font-size:13px;background:#f8fafc;padding:6px 12px 12px">${this.conChi(o, v)}</td></tr>`; }).join('');
    return `<section class="scheda"><h2>${U.esc(o.periodo)} · ${U.data(o.dal)} → ${U.data(o.al)}</h2>
      <p class="cl-origine">🔄 Numeri di gestionale letti: <b>${typeof AlbAtt !== 'undefined' ? AlbAtt.quando() : '—'}</b> · per appuntamenti, incontri e sopralluoghi l'avanzamento e lo stato si calcolano su gestionale ·
        <a href="#albert-allinea" onclick="vaiA('albert-allinea');return false">allineamento</a></p>
      <p>Giorni lavorativi: ${o.giorniPassati} passati, <b>${o.giorniRestanti} restanti</b> su ${o.giorniTotali}.
        ${o.daCaricare ? `<b style="color:#b91c1c">${o.daCaricare} attività ancora da caricare su gestionale</b> · <a href="#albert">vai al caricamento</a>` : '✓ Tutto caricato su gestionale'}</p>
      <div style="overflow-x:auto"><table class="tab"><thead><tr><th>Voce</th><th>Obiettivo</th><th>Fatti</th><th>Su gestionale</th><th>Avanzamento</th><th>Manca</th><th>Ritmo necessario</th><th>Stato</th></tr></thead>
      <tbody>${telRiga}${righe}</tbody></table></div>
      <p class="cl-origine" style="margin-top:8px">${U.esc(o.regola)} La barretta blu indica dove dovresti essere oggi, in proporzione ai giorni lavorativi passati.
        Contano gli appunti con i sottoprodotti (appuntamento, incontro, richiesta, sopralluogo, preventivo): registrali nell'Appunto veloce o in «Chiudi la nota».</p></section>`;
  },

  async correggi(periodo, voce, ora){
    const v = prompt('Numero vero per «' + voce + '» (vuoto = torna al conteggio di VinS):', ora);
    if(v === null) return;
    const nota = v.trim() ? (prompt('Nota (es. nomi dei clienti):', '') || '') : '';
    const q = new URLSearchParams({periodo, voce, valore:v.trim(), nota});
    const r = await API.get('/relazioni/rettifica?' + q);
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Numero aggiornato', 'ok'); vaiA('relazioni');
  },

  /* v3.16.2 — 📅 settimana per settimana: colori sul piano (verde ≥100%, giallo ≥60%, rosso sotto),
     esiti delle telefonate, messaggi per canale, numeri da fare nelle settimane che restano */
  COL:{ok:'#DCFCE7', med:'#FEF9C3', ko:'#FEE2E2', fut:'#E0E7FF', no:'#F8FAFC'},
  VOCI:[['appuntamenti', 'App.'], ['incontri', 'Inc.'], ['richieste', 'Rich.'], ['sopralluoghi', 'Sopr.'], ['preventivi', 'Prev.']],
  settimane(s){
    if(s.errore) return `<div class="vuoto-msg">${U.esc(s.errore)}</div>`;
    const C = this.COL, td = (v, bg, tit, b) => `<td style="text-align:center;background:${bg};${b ? 'font-weight:700' : ''}" title="${U.esc(tit || '')}">${v}</td>`;
    const colore = (f, p) => p <= 0 ? C.no : (f >= p ? C.ok : (f >= p * .6 ? C.med : C.ko));
    const righe = s.righe.map(r => {
      const nome = `<td style="white-space:nowrap"><b>${r.sett}</b>${r.inCorso ? ' <small>in corso</small>' : ''}<br><small>${U.data(r.dal).slice(0, 6)}–${U.data(r.al).slice(0, 6)}</small></td>`;
      if(r.futura){
        return `<tr>${nome}${this.VOCI.map(([k]) => td(Math.ceil(r.daFare[k]), C.fut, 'da fare per stare in linea', true)).join('')}
          <td colspan="9" style="text-align:center;color:#64748b;background:${C.fut}">settimana da fare · ${r.giorni} giorni</td></tr>`;
      }
      const quota = r.inCorso ? r.giorniFatti / r.giorni : 1;
      const tel = r.telefonate, m = r.messaggi;
      return `<tr>${nome}${this.VOCI.map(([k]) => { const p = r.pianoIniziale[k] * quota;
          return td(r.fatti[k] + (r.inCorso && r.daFare[k] ? ` <small style="color:#3730a3">→ ${Math.ceil(r.daFare[k])}</small>` : ''), colore(r.fatti[k], p),
            'fatti ' + r.fatti[k] + ' · piano ' + p.toFixed(1) + (r.inCorso ? ' · da fare entro venerdì ' + r.daFare[k] : '')); }).join('')}
        ${td(tel.totale, C.no, 'telefonate registrate', true)}${td(tel.parlato, tel.parlato ? C.ok : C.no, 'parlato con il decisore o la segreteria')}
        ${td(tel.non_risponde, tel.non_risponde ? C.med : C.no, 'non risponde / non raggiungibile')}${td(tel.numero, tel.numero ? C.ko : C.no, 'numero variato, errato o inesistente')}
        ${td(tel.non_congruo, tel.non_congruo ? C.ko : C.no, 'soggetto non congruo (non più amministratore, privato, non vuole essere contattato…)')}
        ${td(tel.senza_esito, C.no, 'nota senza esito scritto')}${td(m.whatsapp, C.no, 'WhatsApp inviati da VinS')}${td(m.sms, C.no, 'SMS')}${td(m.mail, C.no, 'mail inviate da VinS')}</tr>`;
    }).join('');
    const sum = k => s.righe.reduce((a, r) => a + ((r.telefonate || {})[k] || 0), 0), sumM = k => s.righe.reduce((a, r) => a + ((r.messaggi || {})[k] || 0), 0);
    const totale = `<tr style="border-top:2px solid #001F52"><td><b>Totale a oggi</b></td>${this.VOCI.map(([k]) => td(s.totali[k] + (s.senzaSettimana[k] ? ` <small title="senza settimana">(${s.senzaSettimana[k]} s.d.)</small>` : ''), C.no, '', true)).join('')}
        ${['totale', 'parlato', 'non_risponde', 'numero', 'non_congruo', 'senza_esito'].map(k => td(sum(k), C.no, '', true)).join('')}${['whatsapp', 'sms', 'mail'].map(k => td(sumM(k), C.no, '', true)).join('')}</tr>
      <tr><td><b>Obiettivo</b></td>${this.VOCI.map(([k]) => td(s.obiettivi[k], C.no, '', true)).join('')}<td colspan="9"></td></tr>
      <tr><td><b>Proiezione</b><br><small>al ritmo medio</small></td>${this.VOCI.map(([k]) => td(s.proiezione[k], colore(s.proiezione[k], s.obiettivi[k]), 'se continui al ritmo medio fino al ' + U.data(s.al), true)).join('')}<td colspan="9"></td></tr>`;
    const leg = (bg, t) => `<span style="display:inline-block;background:${bg};border-radius:4px;padding:1px 8px;margin-right:6px">${t}</span>`;
    return `<section class="scheda" id="rz-sett"><div class="azioni"><h2 style="margin:0">${U.esc(s.periodo)} · ${U.data(s.dal)} → ${U.data(s.al)}</h2><span style="flex:1"></span>
        <button class="b piccolo" onclick="Relazioni.stampa()">🖨 Stampa / PDF</button></div>
      <p><small>${leg(C.ok, 'in linea col piano')}${leg(C.med, 'sotto, ma oltre il 60%')}${leg(C.ko, 'sotto il 60% / problema')}${leg(C.fut, 'da fare per recuperare')}
        · giorni lavorativi ${s.giorniPassati}/${s.giorniTotali}, ne restano <b>${s.giorniRestanti}</b></small></p>
      <div style="overflow-x:auto"><table class="tab" style="font-size:13px">
        <thead><tr><th rowspan="2">Settimana</th><th colspan="5">Sottoprodotti del contratto</th><th colspan="6">Telefonate</th><th colspan="3">Messaggi</th></tr>
          <tr>${this.VOCI.map(([, n]) => `<th>${n}</th>`).join('')}<th>Tot.</th><th>✓ Parlato</th><th>Non risp.</th><th>N. variato</th><th>Non congruo</th><th>Senza esito</th><th>WA</th><th>SMS</th><th>Mail</th></tr></thead>
        <tbody>${righe}${totale}</tbody></table></div>
      <p class="cl-origine">Il colore confronta la settimana con il piano iniziale (obiettivo diviso sui giorni lavorativi); nella settimana in corso «→ n» è quanto fare entro venerdì,
        nelle settimane future il numero da fare per recuperare. Esiti delle telefonate: dal campo esito o, se manca, dal testo della nota.
        Numeri a mano per settimana: dati/obiettivi-settimane.json · «s.d.» = senza data (es. preventivi). Mail e WhatsApp scritti fuori da VinS non sono contati.</p></section>`;
  },
  stampa(){
    const el = document.getElementById('rz-sett'); if(!el) return;
    const w = window.open('', '_blank');
    w.document.write('<!doctype html><meta charset="utf-8"><title>Settimana per settimana</title><style>body{font-family:Avenir Next,Arial,sans-serif;margin:12mm;-webkit-print-color-adjust:exact;print-color-adjust:exact}'
      + 'table{border-collapse:collapse;width:100%}th,td{border:1px solid #CBD5E1;padding:4px 6px}th{background:#001F52;color:#fff}button{display:none}@page{size:A4 landscape;margin:10mm}</style>' + el.innerHTML);
    w.document.close(); setTimeout(() => w.print(), 400);
  },

  relazione(r){
    if(r.errore) return `<div class="vuoto-msg">${U.esc(r.errore)}</div>`;
    const t = (k, n) => `<button class="b piccolo ${this.tipo === k ? 'primario' : ''}" onclick="Relazioni.tipo='${k}';vaiA('relazioni')">${n}</button>`;
    return `<section class="scheda"><div class="azioni">${t('meta', 'Metà settimana (da venerdì a oggi)')}${t('settimana', 'Settimana intera')}
        <span style="flex:1"></span>
        <button class="b piccolo" onclick="Relazioni.copia()">📋 Copia</button>
        <button class="b piccolo primario" onclick="Relazioni.scarica()">⬇ Scarica .md</button></div>
      ${r.nonInAgenda && r.nonInAgenda.length ? `<p style="background:#FFF6E5;border-radius:8px;padding:8px 10px;margin-top:10px">
        ⚠️ <b>${r.nonInAgenda.length} appuntamenti scritti nelle note ma non in agenda</b>: ${r.nonInAgenda.map(m => U.esc(m.cliente)).join(', ')}. Mettili in calendario.</p>` : ''}
      <textarea id="rz-md" rows="30" style="width:100%;margin-top:10px;font-family:ui-monospace,Menlo,monospace;font-size:12.5px">${U.esc(r.markdown)}</textarea>
      <p class="cl-origine">Puoi correggere e aggiungere qui (mail da Outlook, richieste a RC/RA) prima di copiare o scaricare.</p></section>`;
  },
  copia(){ const t = document.getElementById('rz-md'); if(!t) return; navigator.clipboard.writeText(t.value).then(() => avviso('Relazione copiata', 'ok')); },
  scarica(){
    const t = document.getElementById('rz-md'); if(!t || !this.d) return;
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([t.value], {type:'text/markdown'}));
    a.download = this.d.al + '_vins_relazione-' + (this.tipo === 'meta' ? 'meta-settimana' : 'settimana') + '.md';
    a.click();
  },

  incontri(r){
    if(r.errore) return `<div class="vuoto-msg">${U.esc(r.errore)}</div>`;
    const avviso_ = r.nonInAgenda && r.nonInAgenda.length ? `<section class="scheda" style="background:#FFF6E5"><b>⚠️ Appuntamenti nelle note ma non in agenda</b>
      <ul>${r.nonInAgenda.map(m => `<li><b>${U.esc(m.cliente)}</b> (nota del ${U.data(m.data)}): «${U.esc(m.testo)}»
        <button class="b piccolo" onclick="Clienti.apri('${U.esc(m.clienteId)}')">Apri scheda</button></li>`).join('')}</ul></section>` : '';
    if(!r.incontri.length) return avviso_ + '<div class="vuoto-msg">Nessun appuntamento con un cliente in agenda nei prossimi 14 giorni.</div>';
    return avviso_ + r.incontri.map(x => `<section class="scheda">
      <h2>${U.data(x.data)} ${U.esc(x.ora)} · ${U.esc(x.cliente || x.titolo)} ${x.nuovo ? '<small class="ab-tipo" style="background:#F5E84B;color:#001F52">primo incontro</small>' : ''}</h2>
      <p><small>${[x.ruolo, x.studio, x.livello && ('livello ' + x.livello), x.statoCrm].filter(Boolean).map(U.esc).join(' · ')}</small><br>
        ${x.telefono ? '📞 ' + U.esc(x.telefono) + ' ' : ''}${x.email ? '✉️ ' + U.esc(x.email) + ' ' : ''}${x.luogo ? '📍 ' + U.esc(x.luogo) : ''}</p>
      <p><b>Obiettivo:</b> ${U.esc(x.obiettivo || '')}</p>
      ${x.temi && x.temi.length ? `<p><b>Da preparare:</b> ${x.temi.map(U.esc).join(' · ')}</p>` : ''}
      ${x.promesse && x.promesse.length ? `<p><b>Promesso e non ancora fatto:</b></p><ul>${x.promesse.map(p => `<li>${U.esc(p.testo || '')}${p.data ? ' (entro il ' + U.data(p.data) + ')' : ''}</li>`).join('')}</ul>` : ''}
      <details><summary>Storia dei contatti (${x.contatti})</summary><ul>${(x.storia || []).map(s => `<li><b>${U.data(s.data)}</b> ${U.esc(s.tipo || '')}${s.esito ? ' · ' + U.esc(s.esito) : ''}: ${U.esc(s.testo)}</li>`).join('')}</ul></details>
      <div class="azioni" style="margin-top:6px">
        <button class="b piccolo giallo" onclick="Relazioni.brief('${U.esc(x.clienteId)}', this)">✨ Brief AI per l'incontro</button>
        <button class="b piccolo" onclick="Clienti.apri('${U.esc(x.clienteId)}')">Apri scheda cliente</button></div>
      <div class="rz-brief" id="rz-b-${U.esc(x.clienteId)}"></div></section>`).join('');
  },
  async brief(id, btn){
    const el = document.getElementById('rz-b-' + id); if(!el) return;
    btn.disabled = true; el.innerHTML = '<p class="cl-origine">Preparo il brief…</p>';
    const r = await API.get('/relazioni/brief?id=' + encodeURIComponent(id));
    btn.disabled = false;
    el.innerHTML = r.errore ? `<p style="color:#b91c1c">${U.esc(r.errore)}</p>`
      : `<div style="white-space:pre-wrap;background:#F2F4F8;border-radius:8px;padding:10px;margin-top:6px">${U.esc(r.testo)}</div><small class="cl-origine">${U.esc(r.modo)} · solo dai fatti delle note: rileggilo</small>`;
  },
};
