/* 📲 QR WhatsApp — v3.58.0 (21/10/2026); v2.45.0: presentazioni modificabili per codice QR (Realized PA predefinita). Riquadro in Comunicazioni: interruttore, testi della risposta automatica,
   menu 1 · 2 · 4 (schede servizi, finanziamenti, restauri in PDF), statistiche per materiale e scelte. */
const QRWa = {
  box(){ setTimeout(() => this.disegna(), 0); return '<section class="scheda" id="qr-box"><h2>📲 QR WhatsApp</h2><p class="cl-origine">Carico…</p></section>'; },
  async disegna(){
    const el = document.getElementById('qr-box'); if(!el) return;
    let d; try { d = await API.get('/qr-whatsapp'); } catch(e){ el.innerHTML = '<h2>📲 QR WhatsApp</h2><p>Server non raggiungibile.</p>'; return; }
    const et = ['1 · Presentazione di Realized S.r.l.', '2 · Presentazione di Vincenzo (poi parte la scheda contatto)', '3 · Menu delle schede'];
    el.innerHTML = `<h2>📲 QR WhatsApp <label class="interruttore" style="font-size:14px;margin-left:10px"><input type="checkbox" ${d.attivo ? 'checked' : ''} onchange="QRWa.attiva(this.checked)"> risposta automatica ${d.attivo ? 'accesa' : 'spenta'}</label></h2>
      <p class="cl-origine">Chi inquadra il QR scrive «${U.esc(d.frase)} (codice)». VinS risponde con la presentazione del codice (3 messaggi e la scheda contatto), di base Realized PA. Il codice dice da quale materiale arriva il contatto: B badge, V biglietto da visita.
        Il 377 riceve sempre tutto, come prova.</p>
      <div class="griglia g3">
        <div class="box"><b>${d.contatti}</b> contatti dal QR<br><small>${Object.entries(d.perSupporto).map(([k, n]) => U.esc(k) + ' ' + n).join(' · ') || '—'}</small></div>
        <div class="box"><b>${(d.seqConti || {}).inviate || 0}</b> hanno ricevuto le 4 schede Realized PA<br><small>i clic sui link del Drive non si possono contare</small></div>
        <div class="box"><b>${(d.seqConti || {}).dati || 0}</b> hanno lasciato nome, Ente e ruolo<br><small>salvati nella scheda cliente</small></div></div>
      <div id="qr-contatti"></div><div id="qr-pres"></div>`;
    this.disegnaContatti();
    el.insertAdjacentHTML('beforeend', `<h3 style="margin-top:14px">🖨 QR da stampare</h3>
      <p class="cl-origine">Ogni QR apre WhatsApp verso <b>+${U.esc(d.numeroQR || '')}</b> con la frase già scritta e il codice del supporto.
        Numero: <input id="qr-num" value="${U.esc(d.numeroQR || '')}" style="width:150px"> <button class="b piccolo" onclick="QRWa.salvaNumero()">Salva</button></p>
      <p style="font-size:13px;line-height:1.9">${Object.entries(d.supporti || {}).map(([k, n]) =>
        `<a class="b piccolo" target="_blank" rel="noopener" href="/api/qr-whatsapp/qr.svg?codice=${encodeURIComponent(k)}" title="${U.esc((d.linkQR || {})[k] || '')}">${U.esc(k)} · ${U.esc(n)}</a>`).join(' ')}</p>`);
    this.pres = JSON.parse(JSON.stringify(d.presentazioni || [])); this.supporti = d.supporti || {}; this.telProfilo = d.telefonoProfilo;
    this.seq = JSON.parse(JSON.stringify(d.sequenza || {schede:[]}));
    el.insertAdjacentHTML('beforeend', '<div id="qr-seq"></div><div id="qr-ritmo"></div><div id="qr-google"></div>');
    this.disegnaPres(); this.disegnaSeq(); this.disegnaRitmo();   // v2.46.2: rubrica Google sospesa (disegnaGoogle non mostrata)
  },
  /* v2.47.0 — chi ha scritto dal QR, con Ente, ruolo e i messaggi raccolti */
  async disegnaContatti(){
    const el = document.getElementById('qr-contatti'); if(!el) return;
    let d; try { d = await API.get('/qr-whatsapp/contatti'); } catch(e){ return; }
    const L = d.contatti || [], dt = x => x ? new Date(x).toLocaleString('it-IT', {day:'2-digit', month:'2-digit', hour:'2-digit', minute:'2-digit'}) : '';
    el.innerHTML = `<h3 style="margin-top:14px">👥 Contatti dal QR (${L.length})</h3>
      ${L.length ? `<div style="overflow-x:auto"><table class="tab" style="width:100%;font-size:13px;border-collapse:collapse">
        <tr style="text-align:left;background:#eef2f8"><th>Chi</th><th>Ente · ruolo</th><th>Da</th><th>Messaggi</th><th>Ultimo messaggio</th><th></th></tr>
        ${L.map(c => `<tr style="border-top:1px solid #dde3ec">
          <td><b>${U.esc(c.nome || c.numero)}</b><br><small>${U.esc(c.numero)}</small></td>
          <td>${U.esc(c.ente || '—')}${c.ruolo ? '<br><small>' + U.esc(c.ruolo) + '</small>' : ''}${c.datiLasciati ? '' : '<br><small style="color:#8a4b00">dati non ancora lasciati</small>'}</td>
          <td><small>${U.esc(c.supporto || '')}<br>${dt(c.primo)}</small></td>
          <td>${c.ricevuti}${c.daLeggere ? ' <b style="color:#b00020">(' + c.daLeggere + ' nuovi)</b>' : ''}</td>
          <td><small>${U.esc(c.ultimo || '')}</small><br><small style="color:#555">${dt(c.ultimoIl)}</small></td>
          <td style="white-space:nowrap"><button class="b piccolo" onclick="QRWa.chat('${c.chiave}', this)">💬 Chat</button>
            <button class="b piccolo" title="Appuntamento in agenda" onclick="QRWa.azione('${c.chiave}','appuntamento')">📅</button>
            <button class="b piccolo" title="Richiamata in agenda" onclick="QRWa.azione('${c.chiave}','richiamata')">📞</button>
            <button class="b piccolo" title="Bozza mail con schede e documenti" onclick="QRWa.azione('${c.chiave}','mail')">📧</button></td></tr>
          <tr id="qr-chat-${c.chiave}" style="display:none"><td colspan="6"></td></tr>`).join('')}</table></div>`
        : '<p class="cl-origine">Ancora nessuno ha scritto dal QR (il 377 di prova non conta).</p>'}`;
  },
  /* v2.47.2 — azioni: appuntamento, richiamata, bozza mail (resta bozza: la mandi tu) */
  async azione(k, tipo){
    const r = document.getElementById('qr-chat-' + k); if(!r) return;
    const m = await API.get('/qr-whatsapp/modello-azione?numero=' + encodeURIComponent(k));
    const oggi = new Date().toISOString().slice(0, 10), td = r.firstElementChild;
    if(tipo === 'mail'){
      td.innerHTML = `<div class="box" style="padding:10px"><b>📧 Bozza mail</b> (finisce nelle bozze di Gmail, non parte da sola)<br>
        A <input id="qa-mail-${k}" value="${U.esc(m.mail || '')}" style="width:260px" placeholder="mail@comune.esempio.it"><br>
        Oggetto <input id="qa-ogg-${k}" value="${U.esc(m.oggetto)}" style="width:100%"><br>
        <textarea id="qa-corpo-${k}" style="width:100%;min-height:220px;font-size:13px;padding:8px;border-radius:8px">${U.esc(m.corpo)}</textarea>
        <button class="b" onclick="QRWa.faiAzione('${k}','mail')">Crea la bozza</button> <span id="qa-esito-${k}"></span></div>`;
    } else {
      const app = tipo === 'appuntamento';
      td.innerHTML = `<div class="box" style="padding:10px"><b>${app ? '📅 Appuntamento' : '📞 Richiamata'}</b> con ${U.esc(m.nome || '+39 ' + k)}${m.ente ? ' · ' + U.esc(m.ente) : ''}<br>
        Giorno <input type="date" id="qa-data-${k}" value="${app ? '' : m.giornoRichiamo}" min="${oggi}"> ora <input type="time" id="qa-ora-${k}" value="${app ? '' : '10:00'}">
        ${app ? `durata <select id="qa-dur-${k}"><option>30</option><option selected>60</option><option>90</option></select> min · luogo <input id="qa-luogo-${k}" style="width:180px" placeholder="es. Municipio, online">` : ''}<br>
        Nota <input id="qa-nota-${k}" style="width:100%" placeholder="${app ? 'es. presentazione al sindaco e al responsabile tecnico' : 'es. chiedere le fatture e il nome del RUP'}">
        <button class="b" onclick="QRWa.faiAzione('${k}','${tipo}')">Metti in agenda</button> <span id="qa-esito-${k}"></span></div>`;
    }
    r.style.display = '';
  },
  async faiAzione(k, tipo){
    const v = id => (document.getElementById('qa-' + id + '-' + k) || {}).value || '';
    const d = tipo === 'mail' ? {numero:k, tipo, mail:v('mail'), oggetto:v('ogg'), corpo:v('corpo')}
                              : {numero:k, tipo, data:v('data'), ora:v('ora'), durata:v('dur'), luogo:v('luogo'), nota:v('nota')};
    const r = await API.post('/qr-whatsapp/azione', d), es = document.getElementById('qa-esito-' + k);
    if(r.errore){ avviso(r.errore, 'err'); if(r.mailto && es) es.innerHTML = `<a href="${r.mailto}">Apri nella posta</a>`; return; }
    avviso(r.messaggio || 'Fatto', 'ok'); if(es) es.textContent = '✓ ' + (r.messaggio || 'fatto');
  },
  async chat(k, b){
    const r = document.getElementById('qr-chat-' + k); if(!r) return;
    if(r.style.display !== 'none'){ r.style.display = 'none'; return; }
    const d = await API.get('/qr-whatsapp/chat?numero=' + encodeURIComponent(k));
    r.firstElementChild.innerHTML = `<div style="max-height:360px;overflow-y:auto;background:#f7f9fc;border-radius:8px;padding:8px">${(d.messaggi || []).map(m =>
      `<div style="margin:4px 0;${m.da === 'cliente' ? '' : 'text-align:right'}"><span style="display:inline-block;max-width:80%;text-align:left;white-space:pre-wrap;padding:6px 9px;border-radius:8px;background:${m.da === 'cliente' ? '#ffffff' : '#e3f1e3'};border:1px solid #dde3ec;color:#1a1a1a">${U.esc(m.testo || '')}${m.audio ? `<br><audio controls preload="none" style="height:32px;margin-top:4px" src="/api/wa/audio?file=${encodeURIComponent(m.audio)}"></audio>` : ''}<br><small style="color:#555">${U.esc((m.quando || '').replace('T', ' ').slice(0, 16))}${m.automatico ? ' · automatico' : ''}</small></span></div>`).join('') || 'Nessun messaggio salvato.'}</div>`;
    r.style.display = '';
  },
  /* v2.46.0 — sequenza dopo il QR: presentazione, link alle schede, scheda contatto, richiesta dati; poi etichetta e rubrica */
  disegnaSeq(){
    const el = document.getElementById('qr-seq'); if(!el) return;
    const q = this.seq, ta = (k, h) => `<textarea data-k="${k}" class="qr-sq" style="width:100%;min-height:${h}px;font-size:13.5px;padding:8px 10px;border-radius:8px">${U.esc(q[k] || '')}</textarea>`;
    el.innerHTML = `<h3 style="margin-top:14px">🔁 Sequenza dopo il QR
        <label class="interruttore" style="font-size:14px;margin-left:10px"><input type="checkbox" ${q.attiva ? 'checked' : ''} onchange="QRWa.seq.attiva=this.checked"> ${q.attiva ? 'accesa' : 'spenta'}</label></h3>
      <p class="cl-origine">Accesa, chi scrive dal QR riceve in ordine: messaggio 1 della presentazione, i link alle schede qui sotto, il messaggio 2,
        la scheda contatto e la richiesta di <b>nome, cognome, Ente e ruolo</b>. Quando risponde, VinS mette l'etichetta WhatsApp
        «${U.esc(q.etichetta || 'Realized')}» sulla chat, compila la scheda cliente (classe Realized) e ti avvisa su Telegram.
        Se il messaggio non si capisce, non fa niente: lo leggi tu.</p>
      <label style="font-size:12.5px">Frase prima dei link</label>${ta('introSchede', 40)}
      ${(q.schede || []).map((x, i) => `<div style="display:flex;gap:6px;margin:4px 0"><input class="qr-sct" data-i="${i}" value="${U.esc(x.titolo || '')}" style="width:35%" placeholder="Titolo">
        <input class="qr-scl" data-i="${i}" value="${U.esc(x.link || '')}" style="flex:1" placeholder="https://…">
        <button class="b piccolo" onclick="QRWa.seq.schede.splice(${i},1);QRWa.disegnaSeq()">✕</button></div>`).join('')}
      <button class="b piccolo" onclick="QRWa.leggiSeq();QRWa.seq.schede.push({titolo:'',link:''});QRWa.disegnaSeq()">+ scheda</button>
      <label style="font-size:12.5px;display:block;margin-top:8px">Richiesta dei dati (ultimo messaggio)</label>${ta('richiesta', 90)}
      <label style="font-size:12.5px;display:block">Grazie dopo la risposta ({nome} = il nome che ha scritto)</label>${ta('grazie', 50)}
      <label style="font-size:12.5px">Etichetta WhatsApp Business</label> <input class="qr-sq" data-k="etichetta" value="${U.esc(q.etichetta || '')}" style="width:160px">
      <h4 style="margin-top:14px">↩️ A chi riscrive dal QR (entro 24 ore)</h4>
      <p class="cl-origine">Riceve questo messaggio invece della presentazione completa. <b>{comandi}</b> diventa l'elenco delle parole chiave qui sotto (se sono accese).</p>
      ${ta('ritorno', 80)}
      <h4 style="margin-top:14px">🔑 Parole chiave per chi ha già scritto dal QR
        <label class="interruttore" style="font-size:13px;margin-left:8px"><input type="checkbox" id="qr-cm-on" ${q.comandiAttivi ? 'checked' : ''}> ${q.comandiAttivi ? 'accese' : 'spente'}</label></h4>
      <p class="cl-origine">Valgono per 90 giorni dal QR e solo se il messaggio è <b>esattamente</b> una delle parole (maiuscole o minuscole uguali). Qualsiasi altro messaggio lo leggi tu.</p>
      ${(q.comandi || []).map((c, i) => `<div class="box" style="margin:6px 0;padding:8px">
        <div style="display:flex;gap:6px;flex-wrap:wrap"><input class="qr-cm" data-i="${i}" data-c="parole" value="${U.esc((c.parole || []).join(', '))}" style="flex:1;min-width:200px" placeholder="parole, separate da virgola">
          <select class="qr-cm" data-i="${i}" data-c="cosa">${[['schede','manda tutte le schede'],['scheda','manda la scheda col numero (SCHEDA 1…)'],['vcard','manda la scheda contatto'],['testo','manda il testo qui sotto']]
            .map(([v, n]) => `<option value="${v}" ${c.cosa === v ? 'selected' : ''}>${n}</option>`).join('')}</select>
          <button class="b piccolo" onclick="QRWa.leggiSeq();QRWa.seq.comandi.splice(${i},1);QRWa.disegnaSeq()">✕</button></div>
        <input class="qr-cm" data-i="${i}" data-c="aiuto" value="${U.esc(c.aiuto || '')}" style="width:100%;margin-top:4px" placeholder="riga di istruzione (va in {comandi})">
        <textarea class="qr-cm" data-i="${i}" data-c="testo" style="width:100%;min-height:36px;margin-top:4px;font-size:13px;padding:6px 8px;border-radius:8px" placeholder="testo (solo per «manda il testo»; per le schede, vuoto = i link della sequenza)">${U.esc(c.testo || '')}</textarea></div>`).join('')}
      <button class="b piccolo" onclick="QRWa.leggiSeq();(QRWa.seq.comandi = QRWa.seq.comandi || []).push({parole:[], cosa:'testo', testo:'', aiuto:''});QRWa.disegnaSeq()">+ parola chiave</button>
      <p style="margin-top:8px"><button class="b" onclick="QRWa.salvaSeq()">Salva la sequenza</button>
        <button class="b piccolo" onclick="QRWa.baseSeq()">Testi di base</button></p>`;
  },
  leggiSeq(){
    document.querySelectorAll('.qr-sq').forEach(x => this.seq[x.dataset.k] = x.value);
    document.querySelectorAll('.qr-sct').forEach(x => this.seq.schede[+x.dataset.i].titolo = x.value);
    document.querySelectorAll('.qr-scl').forEach(x => this.seq.schede[+x.dataset.i].link = x.value.trim());
    const on = document.getElementById('qr-cm-on'); if(on) this.seq.comandiAttivi = on.checked;
    document.querySelectorAll('.qr-cm').forEach(x => { const c = this.seq.comandi[+x.dataset.i];
      c[x.dataset.c] = x.dataset.c === 'parole' ? x.value.split(',').map(p => p.trim()).filter(Boolean) : x.value; });
  },
  async salvaSeq(){ this.leggiSeq(); const r = await API.post('/qr-whatsapp', {sequenza:this.seq}); if(r.errore) return avviso(r.errore, 'err'); avviso('Sequenza salvata', 'ok'); this.disegna(); },
  async baseSeq(){ if(!confirm('Torno ai testi e ai link di base della sequenza?')) return; await API.post('/qr-whatsapp', {sequenzaBase:true}); this.disegna(); },
  /* v2.46.0 — ritmo degli invii automatici */
  async disegnaRitmo(){
    const el = document.getElementById('qr-ritmo'); if(!el) return;
    let d; try { d = await API.get('/wa/ritmo'); } catch(e){ return; }
    const c = d.config || {}, n = (k, w) => `<input type="number" id="qr-r-${k}" value="${c[k]}" style="width:${w || 60}px">`;
    el.innerHTML = `<h3 style="margin-top:14px">⏱ Ritmo degli invii automatici
        <label class="interruttore" style="font-size:14px;margin-left:10px"><input type="checkbox" id="qr-r-attivo" ${c.attivo ? 'checked' : ''}> ${c.attivo ? 'acceso' : 'spento'}</label></h3>
      <p class="cl-origine">Vale per tutte le risposte automatiche (QR, parole chiave, fuori orario…), non per i messaggi che mandi tu.
        Oltre il limite il messaggio aspetta in coda e parte appena si può. Prima di ogni invio WhatsApp mostra «sta scrivendo…» per un tempo a caso.</p>
      <p>Al minuto ${n('alMinuto')} · all'ora ${n('allOra')} · al giorno ${n('alGiorno')} · «sta scrivendo» da ${n('pausaMin', 50)} a ${n('pausaMax', 50)} secondi
        <button class="b piccolo" onclick="QRWa.salvaRitmo()">Salva</button></p>
      <p class="cap-nota">Inviati: ${d.conteggi.alMinuto} nell'ultimo minuto · ${d.conteggi.allOra} nell'ultima ora · ${d.conteggi.alGiorno} in 24 ore ·
        in coda: <b>${d.inCoda}</b>${d.inCoda && d.attesa ? ' (il prossimo tra circa ' + Math.ceil(d.attesa / 60) + ' min)' : ''}</p>`;
  },
  async salvaRitmo(){
    const v = {attivo: document.getElementById('qr-r-attivo').checked};
    ['alMinuto','allOra','alGiorno','pausaMin','pausaMax'].forEach(k => v[k] = +document.getElementById('qr-r-' + k).value);
    const r = await API.post('/config', {whatsapp:{ritmo:v}}); if(r.errore) return avviso(r.errore, 'err'); avviso('Ritmo salvato', 'ok'); this.disegnaRitmo();
  },
  /* v2.46.0 — rubrica Google (Contatti di vgdvignola): consenso una volta, poi «R Nome Cognome» nel gruppo Realized */
  async disegnaGoogle(){
    const el = document.getElementById('qr-google'); if(!el) return;
    let g; try { g = await API.get('/google-contatti'); } catch(e){ return; }
    el.innerHTML = `<h3 style="margin-top:14px">📇 Rubrica Google
        <label class="interruttore" style="font-size:14px;margin-left:10px"><input type="checkbox" ${g.attivo ? 'checked' : ''} onchange="QRWa.google({attivo:this.checked})"> ${g.attivo ? 'accesa' : 'spenta'}</label></h3>
      <p class="cl-origine">${g.collegato ? '✅ Collegata' + (g.collegatoIl ? ' dal ' + U.esc(g.collegatoIl.slice(0, 10)) : '') + ' · ' + g.creati + ' contatti creati da VinS'
          : (g.configurato ? '🔑 Chiavi inserite: ora premi «Collega» dal PC del server' : '1) incolla ID client e segreto client di Google · 2) premi «Collega»')}</p>
      <p>ID client <input id="qr-g-id" placeholder="${U.esc(g.clientId || '…apps.googleusercontent.com')}" style="width:260px">
        Segreto <input id="qr-g-sec" type="password" placeholder="${g.configurato ? '••••••' : ''}" style="width:160px">
        <button class="b piccolo" onclick="QRWa.google({clientId:document.getElementById('qr-g-id').value, clientSecret:document.getElementById('qr-g-sec').value})">Salva chiavi</button></p>
      <p>Prima del nome <input id="qr-g-pre" value="${U.esc(g.prefisso)}" style="width:50px"> · gruppo <input id="qr-g-gr" value="${U.esc(g.gruppo)}" style="width:120px">
        <button class="b piccolo" onclick="QRWa.google({prefisso:document.getElementById('qr-g-pre').value, gruppo:document.getElementById('qr-g-gr').value})">Salva</button></p>
      <p><button class="b" onclick="QRWa.collegaGoogle()" ${g.configurato ? '' : 'disabled'}>Collega</button>
        ${g.collegato ? '<button class="b piccolo" onclick="QRWa.verificaGoogle()">Verifica</button> <button class="b piccolo" onclick="QRWa.provaGoogle()">Crea contatto di prova</button> <button class="b piccolo" onclick="QRWa.google({scollega:true, attivo:false})">Scollega</button>' : ''}</p>
      <p class="cap-nota">Se apri «Collega» dal telefono, alla fine Google apre una pagina che non si carica (localhost): copia il suo indirizzo e incollalo qui
        <input id="qr-g-url" style="width:220px" placeholder="http://localhost:9903/api/google-contatti/ritorno?…"> <button class="b piccolo" onclick="QRWa.incollaGoogle()">Usa</button>.
        Indirizzo di ritorno da mettere nel client Google: <code>${U.esc(g.indirizzoRitorno)}</code></p>`;
  },
  async google(v){ const r = await API.post('/google-contatti', v); if(r.errore) return avviso(r.errore, 'err'); avviso('Salvato', 'ok'); this.disegnaGoogle(); },
  async collegaGoogle(){ const r = await API.get('/google-contatti/collega'); if(r.errore) return avviso(r.errore, 'err'); window.open(r.link, '_blank', 'noopener'); },
  async incollaGoogle(){ const r = await API.post('/google-contatti/incolla', {indirizzo:document.getElementById('qr-g-url').value}); if(r.errore) return avviso(r.errore, 'err'); avviso('Rubrica Google collegata', 'ok'); this.disegnaGoogle(); },
  async verificaGoogle(){ const r = await API.post('/google-contatti/verifica', {}); if(r.errore) return avviso(r.errore, 'err'); avviso('Funziona. Gruppi: ' + ((r.gruppi || []).join(', ') || 'nessuno'), 'ok'); },
  async provaGoogle(){ if(!confirm('Creo il contatto «R Prova VinS» nella tua rubrica Google? Poi lo cancelli dal telefono.')) return;
    const r = await API.post('/google-contatti/prova', {}); if(r.errore) return avviso(r.errore, 'err'); avviso('Creato: ' + r.nome + '. Tra poco compare sul telefono.', 'ok'); },
  /* v2.45.0 — presentazioni: si creano, si modificano e si scelgono per codice QR */
  disegnaPres(){
    const el = document.getElementById('qr-pres'); if(!el) return;
    const et = ['1 · Presentazione', '2 · Chi sono (poi parte la scheda contatto)', '3 · Cosa fare adesso'];
    const campi = [['nome','Nome e titolo'],['ruolo','Ruolo'],['org','Società'],['telefono','Telefono (vuoto = numero dei QR)'],['email','Mail'],['url','Sito']];
    el.innerHTML = `<h3 style="margin-top:14px">✏️ Presentazioni (risposta automatica al QR)</h3>
      <p class="cl-origine">A chi inquadra un QR parte la presentazione del suo codice; se il codice non è in nessuna, la <b>predefinita</b>.
        Dopo il messaggio 2 parte la scheda contatto (vCard) con i dati qui sotto.</p>
      ${this.pres.map((p, i) => `<details class="box" ${p.predefinita ? 'open' : ''} style="margin-bottom:8px"><summary><b>${U.esc(p.nome || 'Senza nome')}</b>
          ${p.predefinita ? ' · <span class="verde">predefinita</span>' : ''}${(p.codici || []).length ? ' · codici ' + p.codici.map(U.esc).join(', ') : ''}</summary>
        <div class="campo"><label>Nome della presentazione</label><input style="width:100%" value="${U.esc(p.nome || '')}" onchange="QRWa.pres[${i}].nome=this.value"></div>
        <label class="interruttore"><input type="radio" name="qr-pred" ${p.predefinita ? 'checked' : ''} onchange="QRWa.pres.forEach((x,j)=>x.predefinita=j===${i})"> predefinita</label>
        <div class="campo"><label>Codici QR che la usano</label>${Object.entries(this.supporti).map(([k, n]) =>
          `<label style="margin-right:10px;font-size:13px"><input type="checkbox" ${(p.codici || []).includes(k) ? 'checked' : ''}
            onchange="QRWa.codice(${i},'${U.esc(k)}',this.checked)"> ${U.esc(k)} · ${U.esc(n)}</label>`).join('')}</div>
        ${[0, 1, 2].map(t => `<div class="campo"><label>${et[t]}</label><textarea rows="${t === 0 ? 8 : 6}" style="width:100%"
          onchange="QRWa.pres[${i}].testi[${t}]=this.value">${U.esc((p.testi || [])[t] || '')}</textarea></div>`).join('')}
        <div class="campo"><label><b>📇 Scheda contatto (vCard)</b></label>${campi.map(([k, n]) => `<div style="display:flex;gap:8px;align-items:center;margin:3px 0">
          <span style="width:230px;font-size:12.5px">${n}</span><input style="flex:1" value="${U.esc((p.vcard || {})[k] || '')}"
          onchange="(QRWa.pres[${i}].vcard=QRWa.pres[${i}].vcard||{})['${k}']=this.value"></div>`).join('')}
</div>
        <div class="azioni"><button class="b" onclick="QRWa.duplica(${i})">⧉ Duplica</button>
          ${p.predefinita ? '' : `<button class="b" onclick="QRWa.togli(${i})">🗑 Togli</button>`}</div>
      </details>`).join('')}
      <div class="azioni"><button class="b primario" onclick="QRWa.salvaPres()">💾 Salva le presentazioni</button>
        <button class="b" onclick="QRWa.nuova()">+ Nuova presentazione</button>
        <button class="b" onclick="QRWa.basePres()">↩ Presentazioni di base</button></div>
      <small class="cl-origine">Mai cifre di risparmio nei testi.</small>`;
  },
  codice(i, k, si){ this.pres.forEach((p, j) => { p.codici = (p.codici || []).filter(c => c !== k); if(si && j === i) p.codici.push(k); }); this.disegnaPres(); },
  duplica(i){ const c = JSON.parse(JSON.stringify(this.pres[i])); c.id = 'p' + Date.now().toString(36); c.nome += ' (copia)'; c.predefinita = false; c.codici = []; this.pres.push(c); this.disegnaPres(); },
  nuova(){ this.pres.push({id:'p' + Date.now().toString(36), nome:'Nuova presentazione', predefinita:false, codici:[], testi:['', '', ''], vcard:Object.assign({}, (this.pres.find(p => p.predefinita) || {}).vcard || {})}); this.disegnaPres(); },
  togli(i){ if(!confirm('Togliere «' + this.pres[i].nome + '»?')) return; this.pres.splice(i, 1); this.disegnaPres(); },
  async salvaPres(){ const r = await API.post('/qr-whatsapp', {presentazioni:this.pres}); if(r.errore) return avviso(r.errore, 'err'); avviso('Presentazioni salvate', 'ok'); this.disegna(); },
  async basePres(){ if(!confirm('Torno alla presentazione di base (Realized PA)? Le modifiche fatte si perdono.')) return; await API.post('/qr-whatsapp', {presentazioniBase:true}); this.disegna(); },
  async salvaNumero(){ const r = await API.post('/qr-whatsapp', {numeroQR:(document.getElementById('qr-num') || {}).value || ''}); if(r.errore) return avviso(r.errore, 'err'); avviso('Numero dei QR salvato', 'ok'); this.disegna(); },
  async attiva(si){ await API.post('/qr-whatsapp', {attivo:si}); avviso('Risposta automatica ' + (si ? 'accesa' : 'spenta'), 'ok'); this.disegna(); },
  async salva(){ const t = [...document.querySelectorAll('.qr-t')].map(x => x.value); await API.post('/qr-whatsapp', {testi:t}); avviso('Testi salvati', 'ok'); this.disegna(); },
  async base(){ if(!confirm('Torno ai testi di base?')) return; await API.post('/qr-whatsapp', {testiBase:true}); this.disegna(); }
};
