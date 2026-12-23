/* Oggi — v2 fase 2 (punto 1). La pagina da cui si lavora tutto il giorno, in tre colonne:
   DA FARE ADESSO (impegni di oggi ancora aperti, chiamate da fare, messaggi da inviare) ·
   FATTO OGGI (quello che hai registrato) · DA CHIUDERE STASERA (recap vocale, report a Realized).
   Il tasto grande «＋ Attività» registra una volta sola quello che fai. */
const Oggi = {
  async render(){
    const oggi = U.oggi(), d = new Date();
    try { await Agenda.carica(); } catch(e){}
    let pw = null;
    try { pw = await API.get('/promemoria-wa?solo=conta'); } catch(e){}
    let bz = null, rs = null;                     // v3.19.4: bozze da approvare e riepilogo (clienti senza prossimo passo)
    try { bz = await API.get('/bozze'); } catch(e){}
    try { rs = await API.get('/riepilogo-serale'); } catch(e){}
    const richiami = [];
    STATO.clienti.forEach(c => (c.seguiti || []).forEach(n => (n.azioni || []).forEach(a => { if(!a.fatto && a.data && a.data <= oggi) richiami.push({c, a}); })));
    richiami.sort((x, y) => (x.a.data + (x.a.ora || '')).localeCompare(y.a.data + (y.a.ora || '')));

    // --- da fare adesso
    const aperti = (Agenda.dati ? Agenda.del(d) : []).filter(o => o.v.natura !== 'fascia' && !Agenda.chiusa(o.chiave));
    const ora = d.toTimeString().slice(0, 5);
    const impegno = o => `<div class="og-riga ${o.v.ora && o.v.ora < ora ? 'passato' : ''}">
        <b>${U.esc(o.v.ora || '—')}</b> <span>${U.esc(o.v.t || '')}</span>
        <span class="og-az"><button class="b piccolo" title="Chiudi con l’esito" onclick="Agenda.chiudi('${U.esc(o.chiave)}')">✓</button>
          <button class="b piccolo" title="Apri" onclick="Agenda.editor('${U.esc(o.v.id)}')">✏️</button></span></div>`;
    const daInviare = pw && (pw.daInviare || pw.conta || 0);

    // --- fatto oggi: le note registrate oggi
    const fatte = [];
    STATO.clienti.forEach(c => (c.seguiti || []).forEach(n => { if(n.data === oggi) fatte.push({c, n}); }));
    fatte.sort((a, b) => (b.n.ora || '').localeCompare(a.n.ora || ''));
    const ic = {telefonata:'📞', incontro:'🤝', whatsapp:'💬', mail:'✉️', nota:'📝'};

    // --- da chiudere stasera
    const recap = (typeof NoteVocali !== 'undefined' && (NoteVocali.note || []).some(n => n.tipo === 'recap' && n.data === oggi));
    const g = d.getDay(), pb = (window.REGOLE_VINS || {}).piano_battaglia || {giorno:5, entro:'15:00'};

    // v3.5 — percorso degli incontri di oggi su Google Maps, in ordine di orario, partendo dall'ufficio
    const tappe = aperti.filter(o => o.v.ora && Agenda.luogoDi(o.v)).map(o => Agenda.luogoDi(o.v)).map(l => l.lat ? l.lat + ',' + l.lng : l.indirizzo);
    const giro = tappe.length ? 'https://www.google.com/maps/dir/?api=1&origin=' + encodeURIComponent('Via Santa Lucia 93, Napoli') + '&destination=' + encodeURIComponent(tappe[tappe.length - 1])
      + (tappe.length > 1 ? '&waypoints=' + encodeURIComponent(tappe.slice(0, -1).join('|')) : '') + '&travelmode=driving' : '';
    setTimeout(() => this.comuni(), 0);           // v2.53.0: arriva dopo, così la pagina non aspetta
    return `<div class="og-testa"><h1>Oggi · ${U.esc(Agenda.breve ? Agenda.breve(d) : oggi)}</h1>
        ${giro ? `<a class="b giallo" href="${giro}" target="_blank" rel="noopener" title="Gli incontri di oggi con un indirizzo, in ordine di orario">🗺 Percorso di oggi (${tappe.length})</a>` : ''}
        <button class="b primario og-piu" onclick="Attivita.apri()">＋ Attività</button></div>
      <section class="scheda og-col" style="margin-top:14px"><h3>Chi chiamo oggi</h3><div id="og-comuni"><p class="cl-origine">Carico…</p></div></section>
      <div class="og-col3">
        <section class="scheda og-col"><h3>Da fare adesso</h3>
          <div class="og-sotto">Impegni di oggi (${aperti.length})</div>
          ${aperti.length ? aperti.map(impegno).join('') : '<p class="cl-origine">Niente in agenda per oggi.</p>'}
          <div class="og-sotto">Richiami di oggi e arretrati (${richiami.length})</div>
          ${richiami.slice(0, 8).map(x => `<div class="og-riga"><b>${U.esc(x.a.ora || '')}</b><span>${U.esc(x.c.nome)}<br><small class="cl-origine">${U.esc(x.a.testo)}${x.a.riporti ? ' · ↪' + x.a.riporti : ''}</small></span>
            <span class="og-az"><button class="b piccolo" onclick="DaChiamare.nr('${x.c.id}','${x.a.id}')" title="Non risponde: richiamo automatico">NR</button><button class="b piccolo" onclick="DaChiamare.nota('${x.c.id}','${x.a.id}')">＋ Esito</button></span></div>`).join('') || '<p class="cl-origine">Nessun richiamo per oggi.</p>'}
          <div class="og-sotto">Messaggi</div>
          <div class="og-riga"><span>${daInviare ? '<b>' + daInviare + '</b> promemoria da inviare' : 'Nessun promemoria da inviare ora'}${bz && bz.bozze && bz.bozze.length ? ' · <b>' + bz.bozze.length + '</b> bozze da approvare' : ''}</span>
            <span class="og-az"><button class="b piccolo" onclick="vaiA('messaggi')">Apri</button></span></div>
        </section>
        <section class="scheda og-col"><h3>Fatto oggi (${fatte.length})</h3>
          ${fatte.length ? fatte.map(x => `<div class="og-riga"><b>${U.esc(x.n.ora || '')}</b>
              <span>${ic[x.n.tipo] || '•'} ${U.esc(x.c.nome)}${x.n.esito ? ' · ' + U.esc((Clienti.ESITI_TEL || {})[x.n.esito] || x.n.esito) : ''}
              <br><small class="cl-origine">${U.esc((x.n.testo || '').slice(0, 90))}</small></span></div>`).join('')
            : '<p class="cl-origine">Ancora niente: ogni chiamata o incontro si registra con «＋ Attività».</p>'}
        </section>
        <section class="scheda og-col"><h3>Da chiudere stasera</h3>
          <div class="og-check ${recap ? 'ok' : ''}"><span>${recap ? '✅' : '⬜'} Recap vocale delle 18</span>
            ${recap ? '' : `<button class="b piccolo" onclick="NoteVocali.vaiARegistrare('recap')">🎙 Registra</button>`}</div>
          ${rs && rs.senzaPasso && rs.senzaPasso.length ? `<div class="og-check"><span>⬜ ${rs.senzaPasso.length} clienti senza prossimo passo: ${rs.senzaPasso.slice(0, 4).map(U.esc).join(', ')}${rs.senzaPasso.length > 4 ? '…' : ''}</span></div>` : '<div class="og-check ok"><span>✅ Ogni cliente in lavorazione ha un prossimo passo</span></div>'}
          ${g === pb.giorno ? `<div class="og-check"><span>⬜ Report settimanale a Realized entro le ${U.esc(pb.entro)}</span>
            <button class="b piccolo" onclick="vaiA('dashboard')">Prepara</button></div>` : ''}
        </section>
        <section class="scheda og-col" id="og-scadenze"><h3 style="margin:0">Contratti in scadenza</h3><p class="cl-origine">Carico…</p></section>
      </div>`;
  },

  esito(ipa){
    modale(`<h2>📞 ${U.esc((this.nomi || {})[ipa] || '')}</h2><div id="og-storia"></div><div class="azioni"><button class="b" onclick="chiudiModale();Oggi.comuni()">Chiudi</button></div>`);
    StoriaComune.monta(document.getElementById('og-storia'), ipa, 'telefonata');
  },

  /* v2.53.0 — Comuni del mese con un'azione per oggi (o arretrata) e contratti luce/gas che stanno per scadere */
  async comuni(){
    const gg = s => (s || '').slice(0, 10).split('-').reverse().join('/');
    let d = null;
    try {
      const sp = typeof FiltroRegioni !== 'undefined' && FiltroRegioni.spente().length;   // nessuna provincia spenta = tutta Italia
      d = await API.get('/oggi-comuni' + (sp ? '?prov=' + encodeURIComponent(FiltroRegioni.attive().join(',')) : ''));
    } catch(e){}
    const a = document.getElementById('og-comuni'), s = document.getElementById('og-scadenze');
    if(!a || !s) return;                          // nel frattempo hai cambiato pagina
    const vai = `<a href="#comunimese" onclick="vaiA('comunimese');return false">🧭 Apri il Percorso →</a>`;
    if(!d || d.errore){
      a.innerHTML = '<p class="cl-origine">Dati dei Comuni non disponibili adesso.</p>' + vai;
      s.innerHTML = '<h3 style="margin:0">Contratti in scadenza</h3><p class="cl-origine">Dati non disponibili adesso: ricarica la pagina tra poco.</p>'; return;
    }
    const diario = ipa => `<a class="b piccolo" href="/diario-comune/${encodeURIComponent(ipa)}" target="_blank" rel="noopener" title="Diario del Comune">📒</a>`;
    // v2.58.0: 5 Comuni con il motivo; «Esito» apre la storia del Comune con la telefonata già scelta
    this.nomi = Object.fromEntries((d.chiama || []).map(x => [x.ipa, x.comune]));
    const chiama = (d.chiama || []).map(x => `<div class="og-riga"><b>${x.tipo === 'richiamo' ? '🔁' : '📞'}</b>
        <span><a href="/scheda/${encodeURIComponent(x.ipa)}" target="_blank" rel="noopener"><b>${U.esc(x.comune)}</b></a><br><small>${U.esc(x.motivo)}</small>
        <br><small>${x.chiama ? U.esc(x.chiama.ruolo + (x.chiama.nome ? ' ' + x.chiama.nome : '')) + ' <a href="tel:' + U.esc(x.chiama.tel) + '">☎ ' + U.esc(x.chiama.tel.replace('+39', '')) + '</a>' + (x.chiama.daVerificare ? ' (da verificare)' : '') : 'Numero da cercare: apri la scheda'}</small></span>
        <span class="og-az"><button class="b piccolo primario" onclick="Oggi.esito('${U.esc(x.ipa)}')">Esito</button><a class="b piccolo" href="/dossier/${encodeURIComponent(x.ipa)}" target="_blank" rel="noopener" title="Dossier: promemoria e documenti">🗂</a></span></div>`).join('') || '<p class="cl-origine">Nessun Comune da proporre: servono contratti con la data nota nelle province accese.</p>';
    a.innerHTML = chiama + (d.richiami > (d.chiama || []).length ? `<p class="cl-avv">Hai ${d.richiami} richiami arrivati a scadenza: qui ci sono i ${d.chiama.length} più vecchi.</p>` : '')
      + '<div class="og-sotto">Altre azioni sui Comuni</div>' + (d.azioni.length ? d.azioni.map(x => `<div class="og-riga"><b>${U.esc(gg(x.scadenza).slice(0, 5))}</b>
        <span>${U.esc(x.comune)}<br><small class="cl-origine">${U.esc(x.testo)}${x.soggetto && x.soggetto.telefono ? ' · <a href="tel:' + U.esc(x.soggetto.telefono) + '">☎ ' + U.esc(x.soggetto.telefono) + '</a>' : ''}</small></span>
        <span class="og-az">${diario(x.ipa)}</span></div>`).join('') : '<p class="cl-origine">Nessuna azione dei Comuni del mese per oggi.</p>')
      + (d.azioniTotale > d.azioni.length ? `<p class="cl-origine">… e altre ${d.azioniTotale - d.azioni.length}.</p>` : '') + vai;
    const SOL = {alta:'data solida', media:'data da verificare', bassa:'data stimata'};
    s.innerHTML = `<div class="og-scad-t"><h3 style="margin:0">Contratti in scadenza nei prossimi ${d.giorni} giorni (${d.scadenzeTotale})</h3>
        <a href="/priorita-comuni" target="_blank" rel="noopener">Tutti, anche i già scaduti →</a></div>`
      + (d.avvisi || []).map(x => `<p class="cl-avv">${U.esc(x)}</p>`).join('')
      + (d.scadenze.length ? `<div class="og-scad">${d.scadenze.map(x => `<div class="og-riga">
          <b>${x.giorni === 0 ? 'oggi' : x.giorni === 1 ? 'domani' : x.giorni + ' gg'}</b>
          <span>${U.esc(x.comune)} (${U.esc(x.prov)}) · ${x.commodity === 'gas' ? '🔥 gas' : '⚡ luce'} · ${U.esc(gg(x.fine))}
            <small class="og-sol ${U.esc(x.solidita)}" title="${U.esc(x.comeFine || '')}">${SOL[x.solidita] || U.esc(x.solidita)}</small>
            <br><small class="cl-origine">${U.esc(x.fornitore)} · ${x.chiama ? U.esc(x.chiama.ruolo + (x.chiama.nome ? ' ' + x.chiama.nome : '')) + ' <a href="tel:' + U.esc(x.chiama.tel) + '">☎ ' + U.esc(x.chiama.tel.replace('+39', '')) + '</a>' + (x.chiama.daVerificare ? ' (numero da verificare)' : '') : 'telefono: dato mancante'}
            ${x.ultima ? '<br>Ultima attività ' + U.esc(gg(x.ultima.data)) + ': ' + U.esc(x.ultima.testo.slice(0, 90)) : ''}</small></span>
          <span class="og-az">${diario(x.ipa)}</span></div>`).join('')}</div>`
        : `<p class="cl-origine">${d.dati ? 'Nessun contratto con data nota in scadenza nelle province accese.' : 'L’elenco delle scadenze non è ancora stato calcolato sul server.'}</p>`);
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `
  .og-testa{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
  .og-testa h1{flex:1;margin:0;text-transform:capitalize}
  .og-piu{font-size:17px;padding:12px 22px}
  .og-col3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));grid-template-rows:auto 1fr;gap:14px;margin-top:14px}
  .og-col3 > .og-col{margin:0}.og-col3 > .og-col:first-child{grid-row:1 / 3}#og-scadenze{grid-column:2 / 4}
  @media(max-width:1000px){.og-col3{grid-template-columns:minmax(0,1fr);grid-template-rows:none}.og-col3 > .og-col:first-child{grid-row:auto}#og-scadenze{grid-column:auto}}
  .og-col h3{margin:0 0 6px}
  .og-sotto{font-size:12px;font-weight:700;color:var(--tenue);text-transform:uppercase;letter-spacing:.5px;margin:12px 0 4px}
  .og-riga{display:flex;gap:8px;align-items:center;padding:6px 0;border-bottom:1px solid var(--bordo)}
  .og-riga > span:not(.og-az){flex:1;min-width:0}
  .og-riga.passato{opacity:.6}
  .og-az{display:flex;gap:4px;flex:none}
  .og-scad-t{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;align-items:baseline}
  .og-scad{margin-top:6px}
  .og-scad .og-riga > b{min-width:52px}
  .og-sol{border-radius:6px;padding:1px 6px;background:#fff3cd;color:#5c4400;white-space:nowrap}.og-sol.alta{background:#dcfce7;color:#14532d}
  .og-check{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:9px 10px;border:1px solid var(--bordo);border-radius:10px;margin:6px 0}
  .og-check.ok{background:color-mix(in srgb, #16a34a 9%, transparent);border-color:#16a34a55}`;
  document.head.appendChild(st);
})();
