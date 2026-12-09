/* Sopralluoghi — una scheda per visita: cliente, fabbricato, aree di intervento, foto, note.
   Le foto (scattate dal telefono o trascinate sul Mac) vanno nella cartella del fabbricato,
   sotto 1 MB con l'originale conservato, e prendono il nome
   intestatario_indirizzo_AAAA-MM-GG_NNN.jpg in ordine di scatto (numeri da 001 a ogni sopralluogo).
   Le note vocali e le domande della scheda sopralluogo si aprono da qui, già collegate. */

const AZ = (arr, k) => [...(arr || [])].sort((a, b) => String(k ? a[k] : a).localeCompare(String(k ? b[k] : b), 'it', {sensitivity:'base'}));   // v3.48.0 elenchi sempre A→Z
const Sopralluoghi = {
  /* v3.82.1 — link a Google Foto: ricerca per giorno del sopralluogo (decisione 28/10: sempre il link per scaricare le foto del cellulare) */
  linkGoogleFoto(data){
    const M = ['gennaio','febbraio','marzo','aprile','maggio','giugno','luglio','agosto','settembre','ottobre','novembre','dicembre'];
    const [a, m, g] = String(data || '').split('-').map(Number);
    return a && m && g ? 'https://photos.google.com/search/' + encodeURIComponent(g + ' ' + M[m - 1] + ' ' + a) : 'https://photos.google.com/';
  },
  elenco:[], catalogo:[], stati:{}, sp:null, area:'', voce:'', coda:[], inCarico:false, luoghi:null, filtro:'', gruppo:'aperti', raccolta:'soggetto', ordine:(() => { try { return (JSON.parse(localStorage.getItem('vins-pratiche-vista')) || {}).ordine || 'modifica'; } catch(e){ return 'modifica'; } })(),
  totali:0, fatte:0, errori:0,
  VOTI:['pessimo', 'scarso', 'discreto', 'buono', 'ottimo'],     // v1.181.1: significato dei numeri 1–5

  async render(){
    if(this.sp){ await this.caricaPreventivo(); setTimeout(() => { this.attivaTrascina(); this.noteVocali(); this.fascicolo(); }, 0); setTimeout(() => this.dopo(), 400); return this.scheda(); }
    try { const r = await API.get('/sopralluoghi'); this.elenco = r.sopralluoghi || []; this.catalogo = r.catalogo || []; this.stati = r.stati || {}; this.categorie = r.categorieFoto || []; }
    catch(e){ return '<h1>Sopralluoghi</h1><div class="vuoto-msg">Server non raggiungibile.</div>'; }
    const q = this.filtro.toLowerCase();
    const SCHEDE = {aperti:['Da completare', x => x.stato !== 'chiusa'], in_cantiere:['In cantiere', x => x.stato === 'in_cantiere'],
      da_rifinire:['Da rifinire', x => x.stato === 'da_rifinire'], chiusa:['Chiusi', x => x.stato === 'chiusa'], tutti:['Tutti', () => true]};
    const v = this.elenco.filter(SCHEDE[this.gruppo][1])
      .filter(x => !q || [x.id, x.cliente, x.luogo, x.aree.join(' '), x.note].join(' ').toLowerCase().includes(q));
    let perc = []; try { perc = (await API.get('/pratiche-percorso')).pratiche || []; } catch(e){}
    const T = {sopralluogo:'📷 Sopralluogo', preventivo:'📄 Preventivo', consegna:'🤝 Consegnato', delibera:'✍️ Delibera', cantiere:'🧗 Cantiere', fattura:'€ Fattura'};
    const FARE = {preventivo:'prepara e consegna il preventivo (entro 2 giorni per i privati)', consegna:'consegna il preventivo a mano (o mail + telefonata) e segnalo qui', delibera:'segui la delibera: assemblea, materiale, finanziamento', cantiere:'acconto e programmazione con l\'RA', fattura:'fine lavori EDXMCOM8 e fattura'};
    /* v3.91.0 — pratiche raccolte per soggetto (amministratore/privato) o per fabbricato: più lavori e più offerte per ciascuno */
    const norma = t => String(t || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/\b(amm|avv|dott|dott\.ssa|dr|arch|rag|ing|geom|studio|legale)\b\.?/g, ' ').replace(/[^a-z0-9]+/g, ' ').trim();
    const viaCivico = t => { const m = norma(String(t || '').split(/,\s*\d{5}/)[0]).match(/^(.*?\b\d+)/); return m ? m[1] : norma(t); };   // v3.93.0: stesso riferimento anche se scritto in modo diverso
    const chiave = x => this.raccolta === 'fabbricato' ? (viaCivico(x.indirizzo) || x.luogoId || x.id) : (norma(x.cliente) || x.clienteId || x.id);
    const gruppi = new Map(); perc.forEach(x => { const k = chiave(x); if(!gruppi.has(k)) gruppi.set(k, []); gruppi.get(k).push(x); });
    const riga = (x, i) => `<tr data-g="${i}" ${this.gruppoAperto(chiave(x)) ? '' : 'hidden'}><td>${x.argomento ? `<b class="pr-lavoro">🔧 ${U.esc(x.argomento)}</b><br>` : ''}<a href="#sopralluoghi~${encodeURIComponent(x.id)}" target="_blank" rel="noopener" title="Apre la pratica in una scheda nuova"><b>${U.esc(x.destinatario || x.cliente || '—')}</b> ↗</a>${x.indirizzo ? `<br><span class="pr-ind">📍 ${U.esc(x.indirizzo)}</span>` : ''}<br><small>${U.esc(x.numero)} · ${U.data(x.data)}${x.totale ? ' · ' + U.euro(+x.totale) : ''}${x.gemellaDi ? ' · gemella di ' + U.esc(x.gemellaDi) : ''}${x.offerte.length > 1 ? ' · ' + x.offerte.length + ' offerte' : ''}<br>🆕 creata ${U.data(String(x.creata).slice(0, 10))} · 🔄 aggiornata ${U.data(String(x.aggiornata).slice(0, 10))} · ✏️ ultima modifica ${U.data(String(x.modificata).slice(0, 10))}</small><br><button class="b piccolo giallo" title="Richiesta e preventivo su gestionale, protocollo, M-COM-4 aggiornato" onclick="Sopralluoghi.albert('${x.id}')">🚀 gestionale</button>${x.cartella ? ` <button class="b piccolo" title="Apre sul Mac la cartella della pratica" onclick="Sopralluoghi.apriCartellaDi('${x.id}')">📂 Finder</button>` : ''} <button class="b piccolo" title="Apre VinSore con l'M-COM di riferimento della pratica e la bozza salvata" onclick="location.hash='guidato~${x.id}'">🧭 VinSore</button> <button class="b piccolo" title="Altra offerta per questo stesso lavoro: copia l'ultimo M-COM-4, stesso protocollo" onclick="Sopralluoghi.nuovaOfferta('${x.id}')">＋ Offerta</button> <button class="b piccolo" title="Altro lavoro per lo stesso soggetto: pratica gemella con le stesse foto e l'M-COM-4 da adattare" onclick="Sopralluoghi.nuovoLavoro('${x.id}')">＋ Lavoro</button></td>
        ${x.tappe.map(([k, ok, d]) => `<td style="text-align:center;${k === x.fermo ? 'background:#FFF4B8' : ''}">${k === 'consegna'
          ? (ok ? `✅<br><small>${U.esc(String(d))}</small><br><button class="b piccolo" title="Togli la consegna" onclick="Sopralluoghi.consegna('${x.id}',true)">✕</button>`
                : `${d ? '<b>' + U.esc(String(d)) + '</b><br>' : ''}<button class="b piccolo ${k === x.fermo ? 'primario' : ''}" title="Segna il preventivo come consegnato al cliente" onclick="Sopralluoghi.consegna('${x.id}')">✋ No · segna</button>`)
          : (ok ? '✅' : k === x.fermo ? '⏳' : '·') + (d ? '<br><small>' + U.esc(String(d)) + '</small>' : '')}</td>`).join('')}
        <td><small>${U.esc(FARE[x.fermo] || '')}</small></td></tr>`;
    const titoloGruppo = g => this.raccolta === 'fabbricato' ? `${g[0].indirizzo || '—'} · ${[...new Set(g.map(x => x.cliente).filter(Boolean))].join(', ')}` : (g[0].cliente || '—');
    /* v3.92.0 — gruppi chiusi di base (resta sempre il cliente), si aprono al clic; ordinamento a scelta */
    const ultima = g => g.reduce((m, x) => String(x.modificata) > m ? String(x.modificata) : m, '');
    const importo = g => g.reduce((t, x) => t + (+x.totale || 0), 0);
    const ORD = {modifica:['Ultima modifica', (a, b) => ultima(b).localeCompare(ultima(a))],
      nome:['Committente A→Z', (a, b) => titoloGruppo(a).localeCompare(titoloGruppo(b), 'it', {sensitivity:'base'})],
      nomeZ:['Committente Z→A', (a, b) => titoloGruppo(b).localeCompare(titoloGruppo(a), 'it', {sensitivity:'base'})],
      sopralluogo:['Sopralluogo più recente', (a, b) => Math.max(...b.map(x => +new Date(x.data) || 0)) - Math.max(...a.map(x => +new Date(x.data) || 0))],
      importo:['Importo più alto', (a, b) => importo(b) - importo(a)],
      numero:['Più pratiche', (a, b) => b.length - a.length]};
    const ord = ORD[this.ordine] || ORD.modifica;
    const elencoG = [...gruppi.entries()].map(([k, g]) => [k, [...g].sort((a, b) => String(b.modificata).localeCompare(String(a.modificata)))]).sort((a, b) => ord[1](a[1], b[1]));
    const percorso = perc.length ? `<section class="scheda"><h2 style="margin-top:0">🏢 Pratiche · a che punto sono</h2>
      <div class="sp-schede">${[['soggetto', 'Per soggetto'], ['fabbricato', 'Per fabbricato / condominio']].map(([k, t]) =>
        `<button class="${this.raccolta === k ? 'si' : ''}" onclick="Sopralluoghi.raccolta='${k}';vaiA('sopralluoghi')">${t}</button>`).join('')}</div>
      <div class="azioni"><label>Ordina per <select onchange="Sopralluoghi.ordine=this.value;Sopralluoghi.ricorda();vaiA('sopralluoghi')">${Object.entries(ORD).map(([k, [t]]) => `<option value="${k}" ${ord === ORD[k] ? 'selected' : ''}>${t}</option>`).join('')}</select></label>
        <button class="b piccolo" onclick="Sopralluoghi.tuttiGruppi(true)">▾ Apri tutti</button> <button class="b piccolo" onclick="Sopralluoghi.tuttiGruppi(false)">▸ Chiudi tutti</button></div>
      <table class="tab"><tr><th>Pratica</th>${Object.values(T).map(t => `<th style="text-align:center">${t}</th>`).join('')}<th>Prossimo passo</th></tr>
      ${elencoG.map(([k, g], i) => `<tr class="pr-gruppo" data-gt="${i}" data-k="${U.esc(k)}" style="cursor:pointer" title="Apri o chiudi" onclick="Sopralluoghi.apriGruppo(this)"><td colspan="8" style="background:#EAF0F8"><span class="pr-freccia">${this.gruppoAperto(k) ? '▾' : '▸'}</span> <b>${U.esc(titoloGruppo(g))}</b> <small>· ${g.length === 1 ? '1 pratica' : g.length + ' pratiche'} · ✏️ ${U.data(ultima(g).slice(0, 10))}${importo(g) ? ' · ' + U.euro(importo(g)) : ''}</small>${g.length > 1 ? `<br><small>${g.map(x => `🔧 ${U.esc(x.argomento || x.numero)} (✏️ ${U.data(String(x.modificata).slice(0, 10))})`).join(' &nbsp;·&nbsp; ')}</small>` : ''}</td></tr>${g.map(x => riga(x, i)).join('')}`).join('')}</table>
      <p class="cl-origine">⏳ = dove è ferma la pratica. Il preventivo conta se c'è una bozza o un'offerta emessa dal sopralluogo; la delibera se è registrata nella scheda del cliente dopo il sopralluogo.</p></section>` : '';
    /* v3.94.0 — anche le schede dei sopralluoghi raccolte sotto lo stesso soggetto */
    const cartaSp = x => `<div class="nv-carta" onclick="Sopralluoghi.apri('${x.id}')">
        <div class="nv-carta-testa"><b>${U.esc(x.luogo || '—')}</b>${x.lavoro ? ` <b class="pr-lavoro">🔧 ${U.esc(x.lavoro)}</b>` : ''}<small>${U.esc(x.id)} · ${U.data(x.data)} ${U.esc(x.ora || '')}${x.cliente ? ' · ' + U.esc(x.cliente) : ''}</small>
          <span class="nv-stato sp-${x.stato}">${U.esc(this.stati[x.stato] || x.stato)}</span><span class="nv-stato">📷 ${x.nFoto}</span>
          ${x.senzaFoto ? `<span class="nv-stato s-impegni">${x.senzaFoto} aree senza foto</span>` : ''}${x.verbale ? '<span class="nv-stato s-trascritta">📄 verbale</span>' : ''}
          ${x.stato !== 'chiusa' ? '<span class="b piccolo primario sp-riprendi">Riprendi →</span>' : ''}</div>
        <p>${x.aree.map(a => '<span class="sp-chip">' + U.esc(a) + '</span>').join(' ')}</p></div>`;
    const spMap = new Map(); v.forEach(x => { const k = norma(x.cliente) || x.id; if(!spMap.has(k)) spMap.set(k, []); spMap.get(k).push(x); });
    const gruppiSp = [...spMap.values()];
    const gruppoSp = g => { const k = 'sp:' + norma(g[0].cliente);
      return `<details class="sp-gruppo" ${q || this.gruppoAperto(k) ? 'open' : ''} data-k="${U.esc(k)}" ontoggle="Sopralluoghi.gruppoAperto('');this.open?Sopralluoghi.aperti.add(this.dataset.k):Sopralluoghi.aperti.delete(this.dataset.k);Sopralluoghi.ricorda()" style="margin:0 0 12px">
        <summary style="cursor:pointer;padding:10px 14px;background:#EAF0F8;border-radius:10px;margin-bottom:8px"><b>${U.esc(g[0].cliente || '—')}</b> <small>· ${g.length} sopralluoghi · ${g.map(x => U.esc(x.lavoro ? x.id + ' ' + x.lavoro : x.id)).join(' · ')}</small></summary>${g.map(cartaSp).join('')}</details>`; };
    return `<h1>🏢 Pratiche</h1>${percorso}
      <h2>Sopralluoghi</h2>
      <p class="occhiello">Una scheda per ogni visita: cliente, fabbricato, aree di intervento, foto e note.
        Le foto si rinominano <code>amministratore_indirizzo_data_001.jpg</code> e restano sotto 1 MB (l’originale è conservato).</p>
      <div class="azioni"><button class="b primario sp-grande" onclick="Sopralluoghi.nuovo()">▶ Nuovo sopralluogo</button>
        <label class="b giallo sp-grande" style="cursor:pointer" title="Foto, immagine o PDF della scheda informazioni: l’LLM la legge, crea il cliente se manca e imbastisce il sopralluogo">📷 Nuovo da scheda informazioni
          <input type="file" accept="image/*,application/pdf" capture="environment" style="display:none" onchange="Corner.leggiFile(this,'sopralluogo')"></label></div>
      <div class="sp-schede">${Object.entries(SCHEDE).map(([k, [t, f]]) =>
        `<button class="${this.gruppo === k ? 'si' : ''}" onclick="Sopralluoghi.gruppo='${k}';vaiA('sopralluoghi')">${t} <small>${this.elenco.filter(f).length}</small></button>`).join('')}</div>
      <div class="nv-filtri"><input type="search" placeholder="Cerca per cliente, indirizzo, area…" value="${U.esc(this.filtro)}"
        oninput="Sopralluoghi.filtro=this.value;clearTimeout(Sopralluoghi.t);Sopralluoghi.t=setTimeout(()=>vaiA('sopralluoghi'),300)"></div>
      ${v.length ? gruppiSp.map(g => g.length === 1 ? cartaSp(g[0]) : gruppoSp(g)).join('')
        : `<div class="vuoto-msg">${this.elenco.length ? 'Nessun sopralluogo con questa ricerca.' : 'Ancora nessun sopralluogo: premi «Nuovo sopralluogo».'}</div>`}`;
  },

  /* v3.92.0 — apertura dei gruppi e ordinamento: comodità ricordate nel browser */
  gruppoAperto(k){ return (this.aperti = this.aperti || new Set(this.letti().aperti || [])).has(String(k)); },
  letti(){ try { return JSON.parse(localStorage.getItem('vins-pratiche-vista')) || {}; } catch(e){ return {}; } },
  ricorda(){ try { localStorage.setItem('vins-pratiche-vista', JSON.stringify({aperti:[...(this.aperti || [])], ordine:this.ordine})); } catch(e){} },
  segnaGruppo(tr, apri){
    apri ? this.aperti.add(tr.dataset.k) : this.aperti.delete(tr.dataset.k);
    tr.querySelector('.pr-freccia').textContent = apri ? '▾' : '▸';
    document.querySelectorAll(`tr[data-g="${tr.dataset.gt}"]`).forEach(r => { r.hidden = !apri; });
  },
  apriGruppo(tr){ this.gruppoAperto(''); this.segnaGruppo(tr, !this.aperti.has(tr.dataset.k)); this.ricorda(); },
  tuttiGruppi(apri){ this.gruppoAperto(''); document.querySelectorAll('tr.pr-gruppo').forEach(tr => this.segnaGruppo(tr, apri)); this.ricorda(); },

  /* v3.91.0 — più offerte per un lavoro, più lavori per un soggetto */
  async nuovaOfferta(id){
    const r = await API.post('/pratica/nuova-offerta', {id});
    if(!r.ok) return avviso(r.errore || 'Offerta non creata', 'err');
    avviso('Nuova offerta creata dall\'ultimo M-COM-4'); location.hash = 'guidato~' + id;
  },
  nuovoLavoro(id){
    modale(`<h2>＋ Nuovo lavoro · pratica gemella</h2>
      <div class="campo"><label>Che lavoro è?</label><input id="pr-lavoro" placeholder="es. Sostituzione grondaia e pluviale"></div>
      <p class="cl-origine">Stesse foto, cartella e verbale M-COM-2. L'M-COM-4 parte dall'ultimo, senza protocollo: la pratica su gestionale va aperta a parte.</p>
      <div class="azioni"><button class="b primario" onclick="Sopralluoghi.creaLavoro('${id}')">Crea pratica gemella</button></div>`);
  },
  async creaLavoro(id){
    const r = await API.post('/pratica/nuovo-lavoro', {id, lavoro:document.getElementById('pr-lavoro').value});
    if(!r.ok) return avviso(r.errore || 'Pratica non creata', 'err');
    chiudiModale(); avviso('Pratica ' + r.id + ' creata'); vaiA('sopralluoghi');
  },

  /* v3.86.0 — procedura gestionale per la pratica: 1 richiesta su gestionale · 2 protocollo in VinS e M-COM-4 aggiornato · 3 preventivo su gestionale */
  async albert(spId, bozzaId){
    let bz = []; try { bz = ((await API.get('/offerte/bozze')).bozze || []).filter(b => b.sopralluogoId === spId).sort((a, b) => String(b.salvata).localeCompare(String(a.salvata))); } catch(e){}
    if(!bz.length) return avviso('Nessun M-COM-4 per questo sopralluogo: prepara prima il preventivo', 'err');
    const id = bozzaId || bz[0].id;
    let b = null; try { b = (await API.get('/offerte/bozza?id=' + encodeURIComponent(id))).bozza; } catch(e){}
    if(!b) return avviso('Bozza non trovata', 'err');
    const prot = b.protocollo || b.praticaId || '';
    modale(`<h2>🚀 gestionale · ${U.esc((b.destinatario || {}).nome || (b.cliente || {}).nome || '')}</h2>
      <div class="campo"><label>M-COM-4 di partenza</label><select onchange="Sopralluoghi.albert('${spId}', this.value)">${bz.map(x =>
        `<option value="${U.esc(x.id)}" ${x.id === id ? 'selected' : ''}>${U.esc((x.salvata || '').slice(0, 16).replace('T', ' '))} · ${U.esc(x.id)}</option>`).join('')}</select>
        <small>${U.esc(b.oggetto || (b.voci || []).map(v => v.titolo).join(', ')).slice(0, 160)}</small></div>
      <ol class="pa-proc">
        <li><b>Richiesta su Albert.</b> Se la pratica non c'è ancora, aprila su gestionale (Pratiche › nuova richiesta) a tuo nome.
          <br><a class="b" href="https://albert.non-usato.invalid/practices" target="_blank" rel="noopener">↗ Apri gestionale · Pratiche</a></li>
        <li><b>Protocollo.</b> Scrivi il codice della pratica gestionale: diventa il protocollo dell'M-COM-4, che si rigenera aggiornato.
          <div class="azioni"><input id="alb-prot" placeholder="26IT00…" value="${U.esc(prot)}" style="max-width:220px">
          <button class="b primario" onclick="Sopralluoghi.albertProtocollo('${spId}','${id}')">💾 Salva protocollo e aggiorna M-COM-4</button></div>
          <div id="alb-esito">${prot ? '✅ Protocollo attuale: <b>' + U.esc(prot) + '</b>' + (b.ultimoDocx ? '' : '') : ''}</div></li>
        <li><b>Preventivo su Albert.</b> VinS prepara righe, fasi e prezzi netti dall'M-COM-4 e apre la pratica: il compilatore parte da solo e <b>non salva</b>.
          <div class="azioni"><button class="b giallo" ${prot ? '' : 'disabled title="Prima il protocollo"'} onclick="Sopralluoghi.albertCrea('${id}')">🚀 Crea preventivo su gestionale</button>
          <button class="b" onclick="Sopralluoghi.albertCrea('${id}', true)">🧮 Rivedi prima in «Preventivo (come gestionale)»</button></div></li>
        <li><b>Dopo il tuo 💾 su gestionale:</b> consegna il preventivo e segnalo nella colonna 🤝 Consegnato.</li>
      </ol>`);
  },
  async albertProtocollo(spId, id){
    const prot = (document.getElementById('alb-prot').value || '').trim().toUpperCase().replace(/\s+/g, '');
    if(!/^\d{2}IT\d{9}$/.test(prot)) return avviso('Protocollo non valido: es. 26IT001071234', 'err');
    const es = document.getElementById('alb-esito'); es.innerHTML = '⏳ Salvo e rigenero l\'M-COM-4…';
    let b = null; try { b = (await API.get('/offerte/bozza?id=' + encodeURIComponent(id))).bozza; } catch(e){}
    if(!b) return es.innerHTML = '⚠ Bozza non trovata';
    b.protocollo = prot; b.praticaId = prot;
    const s = await API.post('/offerte/bozza', {bozza:b});
    if(!s.ok) return es.innerHTML = '⚠ ' + U.esc(s.errore || 'Non salvato');
    const g = await API.post('/offerte/genera', {offerta:Object.assign({}, b, {forza:true})});
    const pdf = g.ok ? await API.post('/offerte/pdf', {percorso:g.percorso}).catch(() => ({})) : {};
    es.innerHTML = g.ok ? '✅ Protocollo <b>' + U.esc(prot) + '</b> salvato · M-COM-4 aggiornato: <small>' + U.esc((g.percorso || '').split('/').pop()) + '</small> · ' + U.euro(g.totali.totale) + ' + IVA' + (pdf.pdf ? ' · 📄 PDF creato' : ' · ⚠ PDF non creato: ' + U.esc(pdf.errore || ''))
                        : '⚠ Protocollo salvato, M-COM-4 non rigenerato: ' + U.esc(g.errore || '');
    setTimeout(() => this.albert(spId, id), g.ok ? 2500 : 6000);
  },
  async albertCrea(id, soloRivedi){
    if(typeof PreventivoAlbert === 'undefined') return avviso('Modulo «Preventivo (come gestionale)» non caricato', 'err');
    await PreventivoAlbert.carica();
    await PreventivoAlbert.daMcom4(id);
    chiudiModale();
    if(soloRivedi){ vaiA('preventivo'); return; }
    await PreventivoAlbert.creaSuAlbert();
  },

  /* v3.84.0 — preventivo consegnato al cliente: data e modo (a mano / mail + telefonata / WhatsApp), o tolto */
  async consegna(id, togli){
    let il = '', modo = '';
    if(!togli){
      il = prompt('Data di consegna del preventivo (AAAA-MM-GG)', new Date().toISOString().slice(0, 10));
      if(!il) return;
      modo = prompt('Come è stato consegnato? (a mano · mail + telefonata · WhatsApp)', 'a mano') || '';
    } else if(!confirm('Togliere la consegna del preventivo?')) return;
    try { await API.post('/sopralluogo/consegna', {id, il, modo}); } catch(e){ return avviso('Server non raggiungibile', 'err'); }
    vaiA('sopralluoghi');
  },

  /* ------------------------------------------------ nuova scheda */
  async nuovo(ctx){
    ctx = ctx || {};
    if(!this.luoghi){ try { this.luoghi = (await API.get('/sopralluoghi/luoghi')).luoghi || []; } catch(e){ return avviso('Server non raggiungibile', 'err'); } }
    if(!this.catalogo.length){ const r = await API.get('/sopralluoghi'); this.catalogo = r.catalogo || []; this.stati = r.stati || {}; }
    if(typeof Agenda !== 'undefined' && !Agenda.dati) try { await Agenda.carica(); } catch(e){}
    const oggi = typeof Agenda !== 'undefined' && Agenda.dati ? Agenda.del(new Date()).filter(o => o.v.q && o.v.q <= 2) : [];
    const ora = new Date().toTimeString().slice(0, 5);
    // l'impegno di adesso (o il prossimo) che parla di sopralluogo è la proposta naturale
    const proposto = ctx.agendaId ? null : oggi.find(o => /sopralluog|ispezion/i.test(o.v.t) && (o.v.ora || '') <= ora) || null;
    this.nuovoCtx = Object.assign({clienteId:'', luogoId:''}, ctx);
    // l'impegno si propone, il cliente no: di base è «Da individuare» (lo scegli tu)
    if(proposto && !ctx.clienteId) this.nuovoCtx.agendaId = proposto.chiave;
    const cl = STATO.clienti.find(c => c.id === this.nuovoCtx.clienteId);
    modale(`<div class="sp-nuovo"><h2>▶ Nuovo sopralluogo</h2>
      <div class="griglia g2">
        <div class="campo"><label>Cliente</label><input id="spn-cliente" list="spn-clienti" value="${U.esc(cl ? cl.nome : '')}" placeholder="Da individuare — scrivi per cercare tra i clienti"
          onchange="Sopralluoghi.scegliCliente(this.value)"><datalist id="spn-clienti"><option value="Da individuare">${STATO.clienti.map(c => `<option value="${U.esc(c.nome)}">`).join('')}</datalist></div>
        <div class="campo"><label>Impegno in agenda <small>(facoltativo)</small></label><select id="spn-agenda"><option value="">— nessuno —</option>${oggi.map(o =>
          `<option value="${U.esc(o.chiave)}" ${this.nuovoCtx.agendaId === o.chiave ? 'selected' : ''}>${U.esc((o.v.ora || '') + ' ' + o.v.t)}</option>`).join('')}</select></div>
      </div>
      <div class="campo"><label>Destinatario del preventivo <small>(chi lo riceve: «Spettabile …»)</small></label>
        <input id="spn-dest" placeholder="es. Condominio Via Toledo 3 c/o Studio Allegretto, oppure Sig. Mario Rossi"></div>
      <div class="campo"><label>Fabbricato</label><div id="spn-luoghi"></div>
        <input type="search" id="spn-cerca" placeholder="…oppure cerca un indirizzo tra tutti i fabbricati" oninput="Sopralluoghi.luoghiNuovo()"></div>
      <div class="griglia g2"><div class="campo"><label>Data</label><input type="date" id="spn-data" value="${U.oggi()}"></div>
        <div class="campo"><label>Ora</label><input type="time" id="spn-ora" value="${ora}"></div></div>
      <div class="campo"><label>Aree di intervento</label><div class="sp-aree-scelta">${this.catalogo.filter(a => !a.aerea).map(a => `<label class="interruttore"><input type="checkbox" class="spn-area"
        value="${a.tipo}" ${a.tipo === 'generale' ? 'checked' : ''}> ${U.esc(a.nome)}</label>`).join('')}
        <label class="interruttore"><input type="checkbox" id="spn-altro-k" onchange="document.getElementById('spn-altro').style.display=this.checked?'':'none';if(this.checked)document.getElementById('spn-altro').focus()"> Altro…</label></div>
        <input id="spn-altro" style="display:none;margin-top:6px" placeholder="Descrivi l’intervento (es. sostituzione pluviali, rimozione antenne)">
        <small class="cl-origine">Si possono aggiungere anche dopo, e con un nome tuo (es. «Facciata cortile»).</small></div>
      <div class="azioni"><button class="b primario" onclick="Sopralluoghi.crea(this)">Crea la scheda</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div></div>`);
    this.luoghiNuovo();
  },

  scegliCliente(nome){
    if(/^da individuare$/i.test(nome.trim())) nome = '';
    this.nuovoCtx.clienteNome = nome.trim();
    const c = STATO.clienti.find(x => x.nome.toLowerCase() === nome.trim().toLowerCase());
    this.nuovoCtx.clienteId = c ? c.id : '';
    this.nuovoCtx.luogoId = '';
    this.luoghiNuovo();
  },

  /* fabbricati del cliente: i suoi luoghi e, per un amministratore, quelli dei suoi condomini */
  luoghiNuovo(){
    const box = document.getElementById('spn-luoghi'); if(!box) return;
    const cid = this.nuovoCtx.clienteId, q = (document.getElementById('spn-cerca') || {}).value || '';
    const suoi = new Set(cid ? [cid, ...STATO.clienti.filter(c => c.amministratoreId === cid).map(c => c.id)] : []);
    let v = this.luoghi.filter(l => l.clienti.some(x => suoi.has(x)));
    if(q.trim().length > 1) v = this.luoghi.filter(l => (l.nome + ' ' + l.indirizzo).toLowerCase().includes(q.toLowerCase())).slice(0, 12);
    const scelto = this.luoghi.find(l => l.id === this.nuovoCtx.luogoId);
    if(scelto && !v.some(l => l.id === scelto.id)) v.unshift(scelto);     // il fabbricato appena scelto resta visibile
    if(v.length === 1 && !this.nuovoCtx.luogoId) this.nuovoCtx.luogoId = v[0].id;
    box.innerHTML = v.length ? v.map(l => `<label class="sp-luogo ${this.nuovoCtx.luogoId === l.id ? 'si' : ''}"><input type="radio" name="spn-luogo" value="${l.id}"
        ${this.nuovoCtx.luogoId === l.id ? 'checked' : ''} onchange="Sopralluoghi.nuovoCtx.luogoId=this.value;Sopralluoghi.luoghiNuovo()">
        <span>${l.tipo === 'condominio' ? '🏢' : '🏠'} <b>${U.esc(l.nome || l.indirizzo)}</b><br><small>${U.esc(l.indirizzo)}</small></span></label>`).join('')
      : `<p class="cl-origine">${cid ? 'Questo cliente non ha ancora fabbricati: scrivi l’indirizzo qui sotto.' : 'Scegli il cliente o cerca l’indirizzo.'}</p>`;
    // indirizzo che non c'è: lo si cerca su Google Maps (Places) e si crea il fabbricato
    // nel punto esatto del palazzo, con il cliente nuovo se serve, senza uscire da qui
    const nomeNuovo = !cid && this.nuovoCtx.clienteNome;
    const ruolo = (document.getElementById('spn-ruolo') || {}).value || 'privato';
    if(q.trim().length >= 4) box.innerHTML += `<div class="sp-crea">
        ${nomeNuovo ? `<span>«${U.esc(nomeNuovo)}» non è tra i clienti: lo aggiungo come
          <select id="spn-ruolo">${['privato', 'amministratore', 'condominio', 'altro'].map(x => `<option ${x === ruolo ? 'selected' : ''}>${x}</option>`).join('')}</select></span>` : ''}
        <div id="spn-google" class="sp-google"><span class="nv-giro"></span> cerco su Google Maps…</div></div>`;
    clearTimeout(this._tG);
    if(q.trim().length >= 4) this._tG = setTimeout(() => this.cercaGoogle(q.trim()), 450);
  },

  async cercaGoogle(q){
    this._qG = q;
    let r;
    try { r = await API.get('/luoghi/cerca?q=' + encodeURIComponent(q)); } catch(e){ r = {errore:'server non raggiungibile'}; }
    const box = document.getElementById('spn-google');
    if(!box || this._qG !== q) return;                     // risposta a una ricerca vecchia
    this._risG = r.luoghi || [];
    // civico = la parte dopo la prima virgola è un numero (14, 14/b), non il CAP «80138 Napoli»
    const civico = x => /^\s*\d{1,4}\s*[a-zA-Z]?(\s*\/\s*\w+)?\s*$/.test(x.indirizzo.split(',')[1] || '');
    box.innerHTML = r.errore ? `<p style="color:var(--err)">Google Maps: ${U.esc(r.errore)}</p>
        <button class="b" onclick="Sopralluoghi.nuovoFabbricato(this)">+ Crea lo stesso con l’indirizzo scritto</button>`
      : this._risG.length ? `<b>Google Maps</b> <small class="cl-origine">scegli il palazzo: il fabbricato nasce in quel punto</small>` + this._risG.map((x, i) =>
        `<button class="sp-g" onclick="Sopralluoghi.nuovoFabbricato(this, ${i})">📍 <b>${U.esc(x.nome)}</b><br><small>${U.esc(x.indirizzo)}</small>
          ${civico(x) ? '' : '<small class="sp-g-avv">⚠ senza numero civico: è il punto della strada, non del palazzo</small>'}</button>`).join('')
      : '<p class="cl-origine">Google Maps non trova nulla: aggiungi il numero civico e il comune.</p>';
  },

  async nuovoFabbricato(bt, i){
    const q = document.getElementById('spn-cerca').value.trim();
    const pos = i != null ? this._risG[i] : null;
    bt.disabled = true; bt.textContent = 'Creo e localizzo…';
    const r = await API.post('/sopralluogo/fabbricato', {clienteId:this.nuovoCtx.clienteId, clienteNome:this.nuovoCtx.clienteNome, indirizzo:q, posizione:pos,
      ruolo:(document.getElementById('spn-ruolo') || {}).value}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore){ bt.disabled = false; bt.textContent = '+ Nuovo fabbricato'; return avviso(r.errore, 'err'); }
    if(r.avviso) avviso(r.avviso, 'err');
    if(typeof Clienti !== 'undefined') await Clienti.ricarica();
    this.luoghi = (await API.get('/sopralluoghi/luoghi')).luoghi || [];
    this.nuovoCtx.clienteId = r.clienteId; this.nuovoCtx.luogoId = r.luogoId;
    document.getElementById('spn-cerca').value = '';
    this.luoghiNuovo();
    avviso('Fabbricato creato e pronto per le foto', 'ok');
  },

  async crea(bt){
    if(!this.nuovoCtx.luogoId) return avviso('Scegli il fabbricato, o crealo con «+ Nuovo fabbricato»', 'err');
    if(document.getElementById('spn-altro-k').checked && !document.getElementById('spn-altro').value.trim()) return avviso('Descrivi l’intervento «Altro»', 'err');
    bt.disabled = true;
    const r = await API.post('/sopralluogo/crea', {clienteId:this.nuovoCtx.clienteId, luogoId:this.nuovoCtx.luogoId,
      agendaId:document.getElementById('spn-agenda').value, destinatario:document.getElementById('spn-dest').value.trim(), data:document.getElementById('spn-data').value, ora:document.getElementById('spn-ora').value,
      aree:[...document.querySelectorAll('.spn-area:checked')].map(x => x.value),
      altre:document.getElementById('spn-altro-k').checked ? [document.getElementById('spn-altro').value] : []}).catch(() => ({errore:'Server non raggiungibile'}));
    bt.disabled = false;
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale();
    this.mostra(r.sopralluogo);
  },

  /* ------------------------------------------------ scheda */
  /* v3.65.0 — 📑 Dopo il preventivo: contratto (≤ / > 20 k€), pagamenti, M-COM-6 e M-COM-8, passo per passo */
  async dopo(){
    const el = document.getElementById('sp-dopo'); if(!el || !this.sp) return;
    const d = await API.get('/pratica/dopo?id=' + encodeURIComponent(this.sp.id)).catch(() => ({errore:'Server non raggiungibile'}));
    if(d.errore){ el.innerHTML = ''; return; }
    this._dopo = d;
    const eu = n => (Math.round(n * 100) / 100).toLocaleString('it-IT', {minimumFractionDigits:2}) + ' €';
    const pag = d.pagamenti;
    const off = (d.offerte || []).map(o => o.protocollo).filter(Boolean);
    el.innerHTML = `<div class="box" style="border:2px solid #1e3a8a;border-radius:12px;padding:14px">
      <h3>📑 Dopo il preventivo · contratto, pagamenti, inizio e fine lavori</h3>
      <p><b>${d.origine === 'deliberato' ? 'Deliberato' : 'Preventivato'}: ${eu(d.importo)} + IVA</b> → ${d.oltre20k ? '<b style="color:#b91c1c">oltre 20.000 €</b>' : 'fino a 20.000 €'}: <b>${U.esc(d.documento)}</b>
        ${d.oltre20k ? '<br><small>M-COM-5 non modificabile: firmato in ogni parte e siglato ogni pagina; parti in giallo con l’RA; richieste del cliente solo in allegato (studio legale).</small>' : '<br><small>Conferma d’ordine completa: dati del condominio, codice fiscale, amministratore, pagamento della tabella, Sì/No detrazione, firme.</small>'}</p>
      <h4>💶 Condizione di pagamento ${pag.ammessa ? '<span style="color:#15803d">✓ ammessa</span>' : '<span style="color:#b91c1c">✕ non in tabella</span>'}</h4>
      <div class="azioni" style="flex-wrap:wrap">${pag.opzioni.map(o => `<button class="b piccolo ${o.testo === pag.condizione ? 'primario' : ''}" onclick="Sopralluoghi.dopoPaga(${JSON.stringify(o.testo).replace(/"/g, '&quot;')})">${o.codice} · ${U.esc(o.testo)}</button>`).join('')}</div>
      ${pag.rate.length ? `<table class="tabdati" style="margin-top:6px"><thead><tr><th>Rata</th><th>Quando</th><th style="text-align:right">Importo + IVA</th></tr></thead><tbody>
        ${pag.rate.map(r => `<tr><td>${r.pct}%</td><td>${U.esc(r.quando)}</td><td style="text-align:right">${eu(r.importo)}</td></tr>`).join('')}</tbody></table>
        <small class="cl-origine">Fattura d’acconto il giorno dell’inserimento in programmazione · acconto verificato 7 giorni prima · senza acconto il cantiere non parte · un SAL non saldato ferma i lavori.</small>` : ''}
      <h4>✅ Passaggi <small class="cl-origine">prossimo: ${U.esc(d.prossimo)}</small></h4>
      <ol style="padding-left:20px">${d.passi.map(p => `<li style="margin:6px 0">
        <label style="cursor:pointer"><input type="checkbox" ${p.fatto ? 'checked' : ''} onchange="Sopralluoghi.dopoPasso('${p.k}', this.checked)"> <b>${U.esc(p.titolo)}</b></label>
        ${p.file.length ? `<br><small>📎 ${p.file.map(U.esc).join(' · ')}</small>` : (p.codice ? `<br><small class="cl-origine">file atteso in cartella con il codice <code>_${p.codice}_</code></small>` : '')}
        <br><small class="cl-origine">${U.esc(p.nota)}</small>
        ${p.casella ? `<br><label class="b piccolo" style="cursor:pointer" title="Il file va in ${U.esc(p.cartellina)} con il nome giusto (AAAA-MM-GG_${U.esc(p.codice)}_…)">📥 Carica il file<input type="file" style="display:none" onchange="Sopralluoghi.dopoCarica('${p.k}', this)"></label>
          <span class="sp-drop" data-passo="${p.k}" style="display:inline-block;border:1px dashed #94a3b8;border-radius:6px;padding:2px 10px;font-size:12px;color:#64748b">oppure trascinalo qui</span>` : ''}
        ${p.k === 'mcom6' ? `<button class="b piccolo giallo" onclick="Sopralluoghi.dopoModulo('mcom6')">📝 Crea M-COM-6 da far firmare</button>` : ''}
        ${p.k === 'mcom8' ? `<button class="b piccolo giallo" onclick="Sopralluoghi.dopoModulo('mcom8')">📝 Crea M-COM-8 da far firmare</button>` : ''}
        ${['acconto', 'sal', 'saldo'].includes(p.k) ? `<button class="b piccolo giallo" onclick="document.getElementById('sp-fatt').scrollIntoView({behavior:'smooth'})">🧾 Dati per la fattura</button>` : ''}</li>`).join('')}</ol>
      ${this.fatturazione(d)}
      <small class="cl-origine">Offerte della pratica: ${off.length ? off.map(U.esc).join(' · ') : '—'} · i moduli vanno in 3_Contratto (inizio) e 4_Cantiere (fine), le fatture in 6_Fatture.</small></div>`;
    el.querySelectorAll('.sp-drop').forEach(z => {
      z.addEventListener('dragover', e => { e.preventDefault(); z.style.background = '#e0f2fe'; });
      z.addEventListener('dragleave', () => { z.style.background = ''; });
      z.addEventListener('drop', e => { e.preventDefault(); z.style.background = ''; const fl = e.dataTransfer.files; if(fl && fl[0]) this.dopoCarica(z.dataset.passo, {files: fl}); });
    });
  },
  /* v3.66.0 — 🧾 dati per la fatturazione da girare all'RA */
  fatturazione(d){
    const f = d.fatturazione || {}, rate = d.pagamenti.rate || [];
    const campo = (k, t, w) => `<label style="display:block;margin:4px 0"><small>${t}</small><br><input class="sp-ft" data-k="${k}" value="${U.esc(f[k] == null ? '' : f[k])}" style="width:${w || '100%'}"></label>`;
    const raNome = /papa/i.test(d.ra || '') ? 'Pierpaolo Papa' : (d.ra || '');
    return `<div id="sp-fatt" style="margin-top:14px;border-top:2px solid #e2e8f0;padding-top:10px">
      <h4>🧾 Dati per la fatturazione <small class="cl-origine">da girare all’RA per l’emissione · si salvano nella pratica</small></h4>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px 16px">
        ${campo('intestatario', 'Intestatario')}${campo('cf', 'Codice fiscale')}${campo('piva', 'Partita IVA (se c’è)')}${campo('indirizzo', 'Indirizzo di fatturazione')}
        ${campo('pec', 'PEC')}${campo('sdi', 'Codice SDI')}${campo('amministratore', 'Amministratore')}${campo('ammRecapiti', 'Recapiti amministratore')}
        ${campo('cantiere', 'Cantiere')}${campo('protocolli', 'Offerte / protocolli gestionale')}</div>
      <div style="display:grid;grid-template-columns:2fr 1fr 1fr 1fr;gap:4px 12px;margin-top:6px">
        <label><small>Rata da fatturare</small><br><select id="sp-ft-rata" onchange="Sopralluoghi.ftRata(this.value)" style="width:100%">
          ${rate.map((r, i) => `<option value="${i}" ${r.quando === f.rata ? 'selected' : ''}>${r.pct}% · ${U.esc(r.quando)} · ${r.importo.toLocaleString('it-IT', {minimumFractionDigits:2})} €</option>`).join('')}</select></label>
        ${campo('imponibile', 'Imponibile €')}
        <label><small>Aliquota IVA</small><br><select class="sp-ft" data-k="iva" style="width:100%">${['', '10%', '22%', '4%'].map(x => `<option ${x === (f.iva || '') ? 'selected' : ''} value="${x}">${x || 'la indica l’RA'}</option>`).join('')}</select></label>
        <label><small>Ritenuta 4% (condominio)</small><br><input type="checkbox" class="sp-ft" data-k="ritenuta" ${f.ritenuta ? 'checked' : ''}> sì</label></div>
      <div style="display:grid;grid-template-columns:1fr 2fr;gap:4px 16px">${campo('scadenza', 'Scadenza (AAAA-MM-GG, prima dell’inizio lavori)')}${campo('descrizione', 'Descrizione in fattura (vuoto = automatica)')}</div>
      ${campo('note', 'Note per l’RA')}
      <label><small>RA destinatario</small><br><input id="sp-ft-ra" value="${U.esc(raNome)}" style="width:280px"></label>
      <div class="azioni" style="margin-top:8px"><button class="b" onclick="Sopralluoghi.ftSalva(false)">💾 Salva i dati</button>
        <button class="b primario" onclick="Sopralluoghi.ftSalva(true)">📨 Prepara la richiesta per l’RA (Word + testo mail)</button></div>
      <div id="sp-ft-esito"></div></div>`;
  },
  ftRata(i){
    const r = (this._dopo.pagamenti.rate || [])[+i]; if(!r) return;
    const f = this._dopo.fatturazione; f.rata = r.quando; f.pct = r.pct; f.imponibile = r.importo;
    const el = document.querySelector('.sp-ft[data-k="imponibile"]'); if(el) el.value = r.importo;
  },
  async ftSalva(richiesta){
    const f = Object.assign({}, this._dopo.fatturazione);
    document.querySelectorAll('.sp-ft').forEach(x => { f[x.dataset.k] = x.type === 'checkbox' ? x.checked : x.value.trim(); });
    const r = await API.post('/pratica/dopo', {id:this.sp.id, fatturazione:f, richiesta, ra:document.getElementById('sp-ft-ra').value});
    if(r.errore) return avviso(r.errore, 'err');
    this._dopo.fatturazione = f;
    if(!richiesta) return avviso('Dati di fatturazione salvati', 'ok');
    document.getElementById('sp-ft-esito').innerHTML = `<p>📄 Creato <b>${U.esc(r.file.split('/').pop())}</b> in 6_Fatture.</p>
      <textarea id="sp-ft-mail" style="width:100%;height:140px">${U.esc(r.mail)}</textarea>
      <button class="b piccolo" onclick="navigator.clipboard.writeText(document.getElementById('sp-ft-mail').value).then(()=>avviso('Testo copiato: incollalo nella mail all’RA con il Word allegato','ok'))">📋 Copia il testo della mail</button>
      <small class="cl-origine">Non parte nulla da solo: la mail la mandi tu dalla posta aziendale.</small>`;
  },
  async dopoCarica(k, inp){
    const f = inp.files && inp.files[0]; if(!f) return;
    if(f.size > 25e6) return avviso('File troppo grande (max 25 MB)', 'err');
    const b64 = await new Promise((ok, ko) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = ko; r.readAsDataURL(f); });
    const r = await API.post('/pratica/dopo', {id:this.sp.id, carica:{passo:k, nome:f.name, base64:b64}});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('📥 Salvato: ' + r.file.split('/').pop(), 'ok'); this.dopo();
  },
  async dopoPasso(k, fatto){
    const r = await API.post('/pratica/dopo', {id:this.sp.id, passo:k, fatto});
    if(r.errore) return avviso(r.errore, 'err');
    this.dopo();
  },
  async dopoPaga(testo){
    const r = await API.post('/pratica/dopo', {id:this.sp.id, pagamento:testo});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Condizione di pagamento: ' + testo, 'ok'); this.dopo();
  },
  async dopoModulo(tipo){
    const d = this._dopo || {}, off = (d.offerte || []).map(o => o.protocollo).filter(Boolean).join(' · ');
    const dl = (d.delibere || [])[0] || {};
    const chiedi = (t, v) => { const x = prompt(t, v || ''); return x === null ? null : x.trim(); };
    const campi = {offerta: chiedi('N. offerta / protocollo gestionale', off), conferma: chiedi('Data della conferma d’ordine (AAAA-MM-GG)', dl.data || '')};
    if(campi.offerta === null || campi.conferma === null) return;
    if(tipo === 'mcom6'){ campi.inizio = chiedi('Data di inizio lavori (AAAA-MM-GG), concordata con l’RA', ''); if(campi.inizio === null) return; }
    else { campi.fine = chiedi('Data di consegna delle lavorazioni (AAAA-MM-GG)', U.oggi()); campi.lavorazioni = chiedi('Lavorazioni consegnate', ''); campi.note = chiedi('Note (es. piccole parti da completare)', ''); if(campi.fine === null) return; }
    campi.ra = chiedi('Firma per Realized S.r.l. (nome del Responsabile Area)', '');
    if(campi.ra === null) return;
    const r = await API.post('/pratica/dopo', {id:this.sp.id, genera:tipo, campi});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('📝 Creato: ' + r.file.split('/').pop(), 'ok'); this.dopo();
  },

  async apri(id){
    const r = await API.get('/sopralluogo?id=' + encodeURIComponent(id)).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    this.mostra(r);
  },

  async mostra(sp){
    this.ascoltaIncolla();
    if(!this.elenco.length){ try { const r = await API.get('/sopralluoghi'); this.elenco = r.sopralluoghi || []; this.catalogo = r.catalogo || []; this.stati = r.stati || {}; this.categorie = r.categorieFoto || []; } catch(e){} }
    const cambio = !this.sp || this.sp.id !== sp.id;
    this.sp = sp;
    if(cambio || !sp.aree.some(a => a.id === this.area)){ this.area = (sp.aree.find(a => a.tipo !== 'generale') || sp.aree[0] || {}).id || ''; this.voce = ''; }
    if(vistaCorrente !== 'sopralluoghi') await vaiA('sopralluoghi');
    await this.caricaPreventivo();
    contenuto.innerHTML = this.scheda();
    this.attivaTrascina();
    this.noteVocali();
    this.fascicolo();
    setTimeout(() => this.dopo(), 300);   // v3.66.0
  },

  indietro(){ this.sp = null; vaiA('sopralluoghi'); },

  /* v3.88.0 — la pratica a sezioni e sottosezioni comprimibili: stato ricordato nel browser, indice con salti, «una alla volta» */
  statoSez(){ try { return JSON.parse(localStorage.getItem('vins.sp.sez') || '{}'); } catch(e){ return {}; } },
  salvaSez(k, v){ try { const s = this.statoSez(); s[k] = v; localStorage.setItem('vins.sp.sez', JSON.stringify(s)); } catch(e){} },
  sez(id, titolo, html, aperta, badge, h3){
    const k = 's:' + id, st = this.statoSez(), open = k in st ? st[k] : !!aperta;
    return `<details class="sp-sez" data-sez="${id}" data-k="${k}" ${h3 ? 'data-h3="1"' : ''} ${open ? 'open' : ''}><summary><span class="sp-sez-t">${titolo}</span>${badge ? ` <small class="sp-sez-b">${badge}</small>` : ''}</summary><div class="sp-sez-corpo">${html}</div></details>`;
  },
  apriSez(id){ const d = document.querySelector(`details.sp-sez[data-sez="${id}"]`); if(d){ d.hidden = false; d.open = true; d.scrollIntoView({behavior:'smooth', block:'start'}); } },
  comprimiTutto(v){ document.querySelectorAll('.sp details.sp-sez, .sp details.sp-sub').forEach(d => { d.open = v; }); },
  unaVolta(v){ try { localStorage.setItem('vins.sp.uno', v ? '1' : '0'); } catch(e){} },
  struttura(){
    const root = document.querySelector('.sp'); if(!root) return;
    const st = this.statoSez(), slug = s => String(s).toLowerCase().replace(/<[^>]*>/g, '').replace(/[^a-z0-9à-ù]+/g, '-').slice(0, 40);
    root.querySelectorAll('details.sp-sez').forEach(sez => {
      const corpo = sez.querySelector(':scope > .sp-sez-corpo'); if(!corpo) return;
      if(sez.dataset.h3 && !sez.dataset.t){          // il titolo della sezione è il suo h3: va nel riquadro, e le note dopo il titolo restano
        const h = corpo.querySelector('h3');
        if(h){ sez.querySelector('.sp-sez-t').innerHTML = h.innerHTML; h.remove(); sez.dataset.t = '1'; }
      }
      if(sez.dataset.sez === 'preventivo' || sez.dataset.sez === 'dopo'){
        [...corpo.querySelectorAll('h4')].filter(h => !h.closest('details.sp-sub')).forEach(h => {
          const c0 = h.cloneNode(true); c0.querySelectorAll('small,span').forEach(x => x.remove()); const tit = c0.textContent.trim(),
            k = 'u:' + sez.dataset.sez + '/' + slug(tit), open = k in st ? st[k] : /Cicli operativi|Passaggi|Preventivatore rapido/.test(tit);
          const det = document.createElement('details'); det.className = 'sp-sub'; det.dataset.k = k; if(open) det.open = true;
          const sum = document.createElement('summary'), pic = h.querySelector('small'), cor = document.createElement('div'); cor.className = 'sp-sub-corpo';
          const hint = pic ? pic.outerHTML : ''; if(pic) pic.remove();
          sum.innerHTML = h.innerHTML; det.appendChild(sum); if(hint) cor.insertAdjacentHTML('beforeend', '<div class="sp-sub-hint">' + hint + '</div>'); det.appendChild(cor);
          const mov = []; let n = h.nextSibling;
          while(n && !(n.nodeType === 1 && (n.tagName === 'H4' || (n.matches('.azioni') && n.querySelector('.sp-grande'))))){ mov.push(n); n = n.nextSibling; }
          h.parentNode.insertBefore(det, h); mov.forEach(x => cor.appendChild(x)); h.remove();
        });
      }
      const vuoto = !corpo.textContent.trim() && !corpo.querySelector('img,input,select,textarea,button,table');
      sez.hidden = vuoto;
    });
    const ind = document.getElementById('sp-indice'); if(!ind) return;
    const vis = [...root.querySelectorAll('details.sp-sez')].filter(s => !s.hidden);
    const uno = (localStorage.getItem('vins.sp.uno') === '1');
    const html = '<button class="b piccolo" onclick="Sopralluoghi.comprimiTutto(false)" title="Chiude tutte le sezioni">⊟ Comprimi tutto</button> <button class="b piccolo" onclick="Sopralluoghi.comprimiTutto(true)" title="Apre tutte le sezioni">⊞ Espandi tutto</button> '
      + `<label class="sp-uno" title="Aprendo una sezione si chiudono le altre"><input type="checkbox" ${uno ? 'checked' : ''} onchange="Sopralluoghi.unaVolta(this.checked)"> una alla volta</label> `
      + vis.map(s => `<button class="b piccolo fantasma" onclick="Sopralluoghi.apriSez('${s.dataset.sez}')">${s.querySelector('.sp-sez-t').textContent.replace(/\s+/g, ' ').trim().slice(0, 34)}</button>`).join(' ');
    if(ind.innerHTML !== html) ind.innerHTML = html;
  },
  scheda(){
    const sp = this.sp, r = sp.riepilogo, a = sp.aree.find(x => x.id === this.area) || {};
    const cat = this.catalogo.find(c => c.tipo === a.tipo) || {voci:[]};
    const fotoArea = sp.foto.filter(f => f.area === a.id);
    const conta = v => fotoArea.filter(f => f.voce === v).length;
    const img = (f, m) => `/api/fabbricato/immagine?luogo=${encodeURIComponent(sp.luogoId)}&id=${f.fid}${m ? '&m=1' : ''}&v=${f.versione || 0}`;
    const chiusa = sp.stato === 'chiusa';
    return `<div class="sp">
      <div class="sp-cambia"><button class="b piccolo fantasma" onclick="Sopralluoghi.indietro()">← Tutti i sopralluoghi</button>
        <select onchange="if(this.value)Sopralluoghi.apri(this.value)"><option value="">Passa a un altro sopralluogo…</option>${this.elenco.filter(x => x.id !== sp.id).map(x =>
          `<option value="${x.id}">${x.stato === 'chiusa' ? '✓' : '○'} ${U.data(x.data)} · ${U.esc(x.luogo)}${x.cliente ? ' · ' + U.esc(x.cliente) : ''} (${U.esc(this.stati[x.stato] || '')})</option>`).join('')}</select></div>
      <h1>${U.esc(sp.luogo.nome || sp.luogo.indirizzo || 'Sopralluogo')}</h1>
      <p class="occhiello">${U.esc(sp.id)} · ${U.data(sp.data)} alle ${U.esc(sp.ora)}${sp.cliente.nome ? ' · <a href="#" onclick="Clienti.apri(\'' + sp.cliente.id + '\');return false">' + U.esc(sp.cliente.nome) + '</a>' : ''}
        · ${U.esc(sp.luogo.indirizzo || '')}${sp.luogo.maps ? ' · <a href="' + U.esc(sp.luogo.maps) + '" target="_blank" rel="noopener">mappa</a>' : ''}</p>
      <div class="sp-barra">
        <select onchange="Sopralluoghi.salva({stato:this.value})">${Object.entries(this.stati).map(([k, t]) => `<option value="${k}" ${sp.stato === k ? 'selected' : ''}>${U.esc(t)}</option>`).join('')}</select>
        <span class="nv-stato">📷 ${r.foto} foto · ${r.byte >= 1e6 ? (r.byte / 1e6).toFixed(1) + ' MB' : Math.round(r.byte / 1024) + ' KB'}</span>
        ${r.senzaFoto.length ? `<span class="nv-stato s-impegni">senza foto: ${U.esc(r.senzaFoto.join(', '))}</span>` : ''}
        <button class="b piccolo" onclick="Sopralluoghi.notaVocale()">🎙 Nota vocale</button>
        <button class="b piccolo" onclick="Intervista.scegli({luogoId:'${sp.luogoId}', clienteId:'${sp.clienteId}'})">🎤 Domande del sopralluogo</button>
        <button class="b piccolo" onclick="SchedaFab.apri('${sp.luogoId}')">🏢 Scheda fabbricato</button>
        <button class="b piccolo primario" title="Vai al verbale M-COM-2: compila i campi e crea il verbale"
          onclick="Sopralluoghi.apriSez('mcom2')">📄 Verbale M-COM-2${sp.mcom2Approvato ? ' ✔ approvato' : (sp.verbale || {}).esiste ? ' · da approvare' : ' · da compilare'}</button>
        ${sp.foto.length ? `<button class="b piccolo giallo" onclick="Sopralluoghi.galleria()">🖼 Galleria (${sp.foto.length})</button>` : ''}
        <a class="b piccolo" target="_blank" rel="noopener" href="${Sopralluoghi.linkGoogleFoto(sp.data)}" title="Google Foto: le foto scattate col cellulare il giorno del sopralluogo (da scaricare e caricare qui)">📲 Google Foto del ${U.esc(U.data(sp.data))}</a>
        <span class="sp-salvato" title="Ogni modifica si salva da sola sul server">✓ salvato${this.salvatoAlle ? ' alle ' + this.salvatoAlle : ' in automatico'}</span>
        <label class="sp-interr ${sp.aerea ? 'on' : ''}" title="Vista aerea: inquadramento dall’alto e viste del palazzo da Google Earth"><input type="checkbox" ${sp.aerea ? 'checked' : ''}
          onchange="Sopralluoghi.salva({aerea:this.checked})"> 🛰 Vista aerea</label>
      </div>
      <div id="sp-indice" class="sp-indice"></div>
      ${this.sez('llm', '🤖 Lettura delle foto con LLM', this.boxFotoLLM(), false)}
      ${sp.aerea ? this.sez('aerea', '🛰 Vista aerea', this.sezioneAerea(), false) : ''}
      ${this.sez('foto', '📷 Foto e aree', `<div class="sp-schede">${sp.aree.map(x => { const k = r.aree.find(y => y.id === x.id) || {};
        return `<button class="${x.id === a.id ? 'si' : ''}" onclick="Sopralluoghi.area='${x.id}';Sopralluoghi.voce='';Sopralluoghi.mostra(Sopralluoghi.sp)">${U.esc(x.nome)} <small>${k.foto || 0}</small></button>`; }).join('')}
        <select onchange="if(this.value)Sopralluoghi.nuovaArea(this.value);this.value=''"><option value="">+ Area</option>${AZ(this.catalogo.filter(c => !c.aerea), 'nome').map(c =>
          `<option value="${c.tipo}">${U.esc(c.nome)}</option>`).join('')}<option value="personalizzata">Con un nome mio…</option></select></div>

      ${a.id ? `<div class="sp-area">
        <div class="griglia g4">
          <div class="campo"><label>Stato (1 pessimo – 5 ottimo)</label><select onchange="Sopralluoghi.campoArea('stato',this.value)"><option value="">—</option>${[1, 2, 3, 4, 5].map(n => `<option ${String(a.stato) === String(n) ? 'selected' : ''}>${n}</option>`).join('')}</select></div>
          <div class="campo"><label>Misure</label><input value="${U.esc(a.misure)}" placeholder="es. 12 ml frontalini, 3 piani" onchange="Sopralluoghi.campoArea('misure',this.value)"></div>
          <div class="campo sp-largo"><label>Criticità</label><input value="${U.esc(a.criticita)}" placeholder="es. ferri scoperti lato strada" onchange="Sopralluoghi.campoArea('criticita',this.value)"></div>
        </div>
        <div class="campo"><label>Note dell’area</label><textarea rows="3" onchange="Sopralluoghi.campoArea('note',this.value)" placeholder="Scrivi o detta con il microfono della tastiera">${U.esc(a.note)}</textarea></div>
        ${cat.voci.length ? `<div class="sp-voci"><b>Cosa fotografare</b> <small class="cl-origine">per ogni voce: 📎 carica una o più foto, 📋 incolla dagli appunti (anche ⌘V); tocca il nome per mandarci anche «Scatta» e il riquadro grande</small>
          ${cat.voci.map(v => this.rigaVoce(a, v, chiusa)).join('')}</div>` : ''}
        ${chiusa ? '<p class="cl-origine">Sopralluogo chiuso: per aggiungere foto rimettilo «Da rifinire».</p>' : `
        <div class="sp-carica" id="sp-zona">
          <label class="sp-box">
            <input type="file" accept="image/*,.heic" multiple hidden onchange="Sopralluoghi.aggiungi(this.files);this.value=''">
            <span class="sp-box-ico">🖼</span>
            <b>Trascina qui le foto, anche tante insieme</b>
            <span>oppure tocca per sceglierle dalla galleria o da una cartella (selezione multipla), o incollale dagli appunti con ⌘V</span>
            <small>Vanno in «${U.esc(a.nome)}»${this.voce ? ' → ' + U.esc((cat.voci.find(v => v.id === this.voce) || {}).testo || '') : ''} · ottimizzate sotto 1 MB e rinominate in ordine di scatto</small>
          </label>
          <label class="b primario sp-grande">📷 Scatta<input type="file" accept="image/*" capture="environment" multiple hidden onchange="Sopralluoghi.aggiungi(this.files);this.value=''"></label>
          <button class="b primario sp-grande" title="Incolla l’immagine copiata negli appunti (o premi ⌘V)" onclick="Sopralluoghi.incolla('${a.id}',${this.voce ? `'${this.voce}'` : 'undefined'})">📋 Incolla</button>
          <div id="sp-coda" class="sp-coda"></div></div>`}
        ${fotoArea.length > 1 && !chiusa ? `<div class="sp-ordina"><button class="b piccolo giallo" onclick="Sopralluoghi.raggruppa()"
          title="Mette in fila le foto dell’area per categoria (${U.esc((this.categorie || []).join(', '))}); dentro ogni categoria resta l’ordine attuale. I file si rinumerano">⇆ Raggruppa per categoria</button>
          <small class="cl-origine">Trascina una foto nel punto che vuoi (o tocca il suo numero e scrivi la posizione); ◀ ▶ la spostano di un posto. Il numero del file segue l’ordine.</small></div>` : ''}
        ${fotoArea.length > 1 && !chiusa ? `<div class="sp-ordina" id="sp-multi" style="flex-wrap:wrap;background:#EAF0F8;border-radius:10px;padding:8px 10px">
          <button class="b piccolo" onclick="Sopralluoghi.scegliTutte(true)">☑ Tutte</button><button class="b piccolo" onclick="Sopralluoghi.scegliTutte(false)">☐ Nessuna</button>
          <b id="sp-multi-n">${[...this.scelte].filter(x => fotoArea.some(f => f.fid === x)).length} selezionate</b>
          <button class="b piccolo pericolo" onclick="Sopralluoghi.scartaScelte()" title="Vanno in _scartate, non si cancellano">🗑 Scarta</button>
          <button class="b piccolo" title="Ruota a sinistra" onclick="Sopralluoghi.ruotaScelte(-90)">⟲</button><button class="b piccolo" title="Ruota a destra" onclick="Sopralluoghi.ruotaScelte(90)">⟳</button>
          <select title="Categoria delle selezionate" style="max-width:170px" onchange="Sopralluoghi.fotoScelte('categoria',this.value)"><option value="__">Categoria…</option><option value="">— nessuna —</option>${(this.categorie || []).map(c => `<option>${U.esc(c)}</option>`).join('')}</select>
          <select title="Sposta le selezionate in un'altra area" style="max-width:190px" onchange="Sopralluoghi.fotoScelte('area',this.value)"><option value="__">Sposta in area…</option>${sp.aree.map(x => `<option value="${x.id}">${U.esc(x.nome)}</option>`).join('')}</select></div>` : ''}
        <div class="sp-griglia" id="sp-griglia">${fotoArea.map((f, i) => `<figure ${chiusa ? '' : `draggable="true" data-fid="${f.fid}" title="Trascina per spostare la foto"`}>
          ${chiusa ? '' : `<label class="sp-sc" style="display:flex;gap:6px;align-items:center;padding:6px 8px;cursor:pointer;font-size:13px"><input type="checkbox" data-sc="${f.fid}" ${this.scelte.has(f.fid) ? 'checked' : ''} onchange="Sopralluoghi.scegli('${f.fid}',this.checked)"> seleziona</label>`}
          <a href="${img(f)}" class="sp-foto" onclick="event.preventDefault();Sopralluoghi.galleria('${f.fid}')"><img loading="lazy" src="${img(f, true)}" alt="" id="spi-${f.fid}"></a>
          ${chiusa ? '' : `<div class="sp-ruota"><button class="b piccolo" title="Sposta a sinistra (prima)" ${i ? '' : 'disabled'} onclick="Sopralluoghi.sposta('${f.fid}',-1)">◀</button>
            <button class="b piccolo" title="Ruota a sinistra" onclick="Sopralluoghi.ruota('${f.fid}',-90)">⟲</button>
            <button class="b piccolo" title="Ruota a destra" onclick="Sopralluoghi.ruota('${f.fid}',90)">⟳</button>
            <button class="b piccolo" title="Sposta a destra (dopo)" ${i < fotoArea.length - 1 ? '' : 'disabled'} onclick="Sopralluoghi.sposta('${f.fid}',1)">▶</button>
            <button class="b piccolo primario" id="spok-${f.fid}" style="display:none" onclick="Sopralluoghi.salvaRotazione('${f.fid}',this)">OK</button></div>`}
          <figcaption><b ${chiusa ? '' : `class="sp-num" title="Tocca per spostarla in un’altra posizione (1–${fotoArea.length})" onclick="Sopralluoghi.aPosizione('${f.fid}')"`}>${U.esc(f.nome.replace(/^.*_(\d{3})(?:_[a-z0-9-]+)?(?:_b)?\.\w+$/, '$1'))}</b>${f.lettaLLM ? ` <span title="Letta dall’LLM (${U.esc(f.lettaLLM.modello || '')}): ${U.esc(f.lettaLLM.oggetto || '')}" style="background:${f.lettaLLM.area === 'altro' ? '#fdeceb' : '#e3f6ec'};border-radius:6px;padding:0 4px;font-size:10px">🤖 ${U.esc(f.lettaLLM.area === 'altro' ? 'altro' : (f.lettaLLM.oggetto || ''))}</span>` : ''} · ${Math.round(f.byte / 1024)} KB${f.distanza != null ? ' · ' + f.distanza + ' m' : ''}<br>
            <small title="${U.esc(f.nome)}">${U.esc(f.nome)}</small>
            <select class="sp-cat ${f.categoria ? 'si' : ''}" title="Categoria della foto" ${chiusa ? 'disabled' : ''} onchange="Sopralluoghi.foto('${f.fid}',{categoria:this.value})"><option value="">— categoria —</option>${(this.categorie || []).map(c => `<option ${f.categoria === c ? 'selected' : ''}>${U.esc(c)}</option>`).join('')}</select>
            <input value="${U.esc(f.didascalia || '')}" placeholder="didascalia" onchange="Sopralluoghi.foto('${f.fid}',{didascalia:this.value})">
            <select onchange="Sopralluoghi.foto('${f.fid}',{area:this.value})">${sp.aree.map(x => `<option value="${x.id}" ${x.id === f.area ? 'selected' : ''}>${U.esc(x.nome)}</option>`).join('')}</select>
            ${chiusa ? '' : `<button class="b piccolo fantasma" onclick="Sopralluoghi.scarta('${f.fid}')" title="Va in _scartate, non si cancella">Scarta</button>`}</figcaption></figure>`).join('')
          || '<p class="cl-origine">Nessuna foto in quest’area.</p>'}</div>
        ${a.tipo !== 'generale' ? `<button class="b piccolo fantasma" onclick="Sopralluoghi.togliArea('${a.id}')">Togli l’area</button>` : ''}
      </div>` : ''}`, true, r.foto + ' foto')}

      ${this.sez('note', '📝 Note del sopralluogo', `
      <div class="campo" style="max-width:420px"><label>Sopralluogo fatto da</label>
        <select onchange="Sopralluoghi.salva({tecnicoId:this.value})">${AZ((this.commerciali || []).filter(c => c.attivo !== false || c.id === sp.tecnicoId), 'nome').map(c =>
          `<option value="${c.id}" ${(sp.tecnicoId || 'vignola') === c.id ? 'selected' : ''}>${U.esc(c.nome)}</option>`).join('')}</select></div>
      <div class="griglia g2">
        <div class="campo"><label>Destinatario del preventivo</label><input value="${U.esc(sp.destinatario || '')}" placeholder="chi riceve il preventivo («Spettabile …»)" onchange="Sopralluoghi.salva({destinatario:this.value})"></div>
        <div class="campo"><label>Referente in loco</label><input value="${U.esc(sp.referente)}" placeholder="es. Gennaro, portiere, 333…" onchange="Sopralluoghi.salva({referente:this.value})"></div>
        <div class="campo"><label>Ora di fine</label><input type="time" value="${U.esc(sp.fine)}" onchange="Sopralluoghi.salva({fine:this.value})"></div></div>
      <div class="campo"><label>Note generali</label><textarea rows="4" onchange="Sopralluoghi.salva({note:this.value})" placeholder="Accessi, chiavi, persone incontrate, impressioni…">${U.esc(sp.note)}</textarea></div>
      <div class="campo"><label>Esito e prossimi passi</label><textarea rows="2" onchange="Sopralluoghi.salva({esito:this.value})" placeholder="es. preventivo cornicione entro venerdì">${U.esc(sp.esito)}</textarea></div>
      <div id="sp-vocali"></div>
      ${this.sezioneRielaborate()}`, false)}
      ${this.sez('mcom2', '📄 Verbale M-COM-2', `<div id="sp-mcom2">${this.sezioneMcom2()}</div>`, false, sp.mcom2Approvato ? 'approvato' : '', true)}
      ${this.sez('mcom25', '📄 M-COM-2,5 · dal sopralluogo al cantiere', `<div id="sp-mcom25">${this.sezioneMcom25()}</div>`, false, '', true)}
      ${this.sez('domande', '❓ Domande del sopralluogo', this.sezioneDomande(), false, '', true)}
      ${this.sez('preventivo', '➡ Preventivo', this.sezionePreventivo(), true, ((sp.preventivo || {}).cicli || []).length ? ((sp.preventivo || {}).cicli.length + ' cicli') : '', true)}
      ${this.sez('dopo', '📑 Dopo il preventivo', '<div id="sp-dopo"></div>', false, '', true)}
      ${this.sez('cartella', '📂 Cartella e archivio', `<div class="azioni"><button class="b" onclick="Sopralluoghi.apriCartella()">📂 Apri cartella nel Finder</button> <button class="b primario" title="Apre VinSore con l'M-COM di riferimento di questa pratica e la bozza del preventivo" onclick="location.hash='guidato~'+Sopralluoghi.sp.id">🧭 VinSore · preventivo</button>
        <a class="b" href="/api/sopralluogo/zip?id=${encodeURIComponent(sp.id)}">⬇ Scarica la cartella (ZIP con foto e verbale)</a></div>
      <p class="cl-origine">Cartella del sopralluogo: <code>${U.esc(sp.cartella)}</code>${sp.archivioPronto ? '' :
        '<br>⚠ L’archivio (Impostazioni → Archivio) non è ancora configurato: la cartella è la copia locale con la stessa struttura anno/mese/cliente/lavoro.'}</p>`, false)}
      <div class="azioni">${sp.stato === 'in_cantiere' ? `<button class="b primario" onclick="Sopralluoghi.chiudiCantiere()">⏹ Finito in cantiere</button>` : ''}
        ${sp.stato === 'da_rifinire' ? `<button class="b primario" onclick="Sopralluoghi.salva({stato:'chiusa'})">✓ Chiudi la scheda</button>` : ''}</div>
    </div>`;
  },

  /* una riga per tipo di foto: nome (sceglie la voce corrente), link facoltativo, carica, incolla, miniature */
  rigaVoce(a, v, chiusa, link){
    const foto = this.sp.foto.filter(f => f.area === a.id && f.voce === v.id), n = foto.length;
    const img = f => `/api/fabbricato/immagine?luogo=${encodeURIComponent(this.sp.luogoId)}&id=${f.fid}&m=1&v=${f.versione || 0}`;
    // trascina qui: le foto vanno in questa voce (come la 📎)
    const dnd = chiusa ? '' : `ondragover="event.preventDefault();event.stopPropagation();this.classList.add('sp-rv-drop')"
      ondragleave="this.classList.remove('sp-rv-drop')"
      ondrop="event.preventDefault();event.stopPropagation();this.classList.remove('sp-rv-drop');Sopralluoghi.aggiungi(event.dataTransfer.files,'${a.id}','${v.id}')"`;
    return `<div class="sp-rv ${n ? 'fatta' : ''} ${this.area === a.id && this.voce === v.id ? 'si' : ''}" ${dnd} title="${chiusa ? '' : 'Trascina qui le foto di questa voce'}">
      <button class="sp-rv-nome" onclick="Sopralluoghi.area='${a.id}';Sopralluoghi.voce=(Sopralluoghi.voce==='${v.id}'?'':'${v.id}');Sopralluoghi.mostra(Sopralluoghi.sp)">${n ? '✓' : '○'} ${U.esc(v.testo)}${n ? ' <b>· ' + n + '</b>' : ''}</button>
      <span class="sp-rv-min">${foto.slice(-3).map(f => `<span class="sp-rv-th"><img src="${img(f)}" onclick="Sopralluoghi.galleria('${f.fid}')" alt="">${chiusa ? '' :
        `<button class="sp-rv-x" title="Rimuovi questa foto (va in _scartate)" onclick="Sopralluoghi.scarta('${f.fid}')">×</button>`}</span>`).join('')}</span>
      ${link ? `<a class="b piccolo" href="${link}" target="_blank" rel="noopener" title="Apri la vista">🔗 Apri</a>` : ''}
      ${chiusa ? '' : `<label class="b piccolo" title="Carica una o più foto in questa voce">📎<input type="file" accept="image/*,.heic" multiple hidden
          onchange="Sopralluoghi.aggiungi(this.files,'${a.id}','${v.id}');this.value=''"></label>
        <button class="b piccolo" title="Incolla l’immagine copiata negli appunti (o premi ⌘V)" onclick="Sopralluoghi.incolla('${a.id}','${v.id}')">📋</button>
        ${n ? `<button class="b piccolo pericolo" title="Rimuovi l’ultima foto di questa voce (va in _scartate, recuperabile). Per una foto precisa usa la × sulla miniatura"
          onclick="Sopralluoghi.scarta('${foto[n - 1].fid}')">🗑 Rimuovi</button>` : ''}`}
    </div>`;
  },

  /* appunti: prima si prova a leggerli direttamente, se il browser non lo permette si aspetta ⌘V */
  async incolla(area, voce){
    this.incollaDest = {area, voce, fino:Date.now() + 30000};
    try {
      if(!navigator.clipboard || !navigator.clipboard.read) throw new Error('no');
      const voci = await navigator.clipboard.read(), files = [];
      for(const it of voci){
        const tipo = it.types.find(t => t.startsWith('image/'));
        if(tipo){ const b = await it.getType(tipo); files.push(this.fileDaAppunti(b)); }
      }
      if(!files.length) return avviso('Negli appunti non c’è un’immagine: fai lo screenshot (sul Mac ⌃⇧⌘4) e riprova', 'err');
      this.incollaDest = null;
      this.aggiungi(files, area, voce);
    } catch(e){
      avviso('Premi ora ⌘V (Ctrl+V): l’immagine va in questa voce', 'ok');
    }
  },
  fileDaAppunti(b){
    const d = new Date(), z = n => String(n).padStart(2, '0');
    const nome = `appunti_${d.getFullYear()}${z(d.getMonth() + 1)}${z(d.getDate())}_${z(d.getHours())}${z(d.getMinutes())}${z(d.getSeconds())}.${(b.type.split('/')[1] || 'png').replace('jpeg', 'jpg')}`;
    return new File([b], nome, {type:b.type || 'image/png', lastModified:Date.now()});
  },
  ascoltaIncolla(){
    if(this._incolla) return; this._incolla = true;
    document.addEventListener('paste', e => {
      if(vistaCorrente !== 'sopralluoghi' || !this.sp || this.sp.stato === 'chiusa') return;
      const files = [...(e.clipboardData && e.clipboardData.files || [])].filter(f => /^image\//.test(f.type));
      if(!files.length) return;                            // testo: si incolla normalmente nei campi
      e.preventDefault();
      const d = this.incollaDest && this.incollaDest.fino > Date.now() ? this.incollaDest : {area:this.area, voce:this.voce};
      this.incollaDest = null;
      this.aggiungi(files.map(f => this.fileDaAppunti(f)), d.area, d.voce);
    });
  },

  /* ---- vista aerea: Google Earth e Maps aperti sul palazzo, gli screenshot tornano nelle due aree aeree ---- */
  linkAerei(){
    const l = this.sp.luogo || {};
    if(l.lat == null || l.lat === '') return null;
    const ll = Number(l.lat).toFixed(6) + ',' + Number(l.lng).toFixed(6);
    // Earth: @lat,lng,quota a,distanza d,campo y,direzione h,inclinazione t,rotazione r
    const earth = (h, t, d) => `https://earth.google.com/web/@${ll},40a,${d}d,35y,${h}h,${t}t,0r`;
    return {
      alto:[['🛰 Dall’alto (Earth)', earth(0, 0, 260)], ['🗺 Satellite (Maps)', `https://www.google.com/maps/@${ll},60m/data=!3m1!1e3`]],
      viste:[['Da nord', earth(180, 62, 170)], ['Da est', earth(270, 62, 170)], ['Da sud', earth(0, 62, 170)], ['Da ovest', earth(90, 62, 170)],
             ['3D in Maps', `https://www.google.com/maps/@${ll},120a,35y,0h,60t/data=!3m1!1e3`]]
    };
  },
  /* v3.34.0 (16/10/2026) — 🤖 lettura delle foto con LLM, in prova e disattivabile */
  boxFotoLLM(){
    const i = this.fotoLLM; if(!i){ API.get('/foto-llm').then(r => { this.fotoLLM = r; const b = document.getElementById('sp-fotollm'); if(b) b.outerHTML = this.boxFotoLLM(); }); return '<div id="sp-fotollm"></div>'; }
    const ok = i.modelli.filter(m => m.configurato);
    return `<div id="sp-fotollm" class="box" style="border:1px dashed #7a8496;border-radius:10px;padding:8px 12px;margin:8px 0">
      <b>🤖 Lettura delle foto con LLM</b> <small class="cl-origine">(in prova)</small>
      <label class="interruttore" style="margin-left:8px"><input type="checkbox" ${i.attiva ? 'checked' : ''} onchange="Sopralluoghi.impFotoLLM({attiva:this.checked})"> attiva (legge le foto appena caricate)</label>
      <div class="sf-riga" style="margin-top:6px;gap:8px;flex-wrap:wrap">
        <select onchange="Sopralluoghi.impFotoLLM({modello:this.value})">${i.modelli.map(m => `<option value="${m.id}" ${m.id === i.modello ? 'selected' : ''} ${m.configurato ? '' : 'disabled'}>${U.esc(m.nome)}${m.configurato ? '' : ' (chiave mancante)'}</option>`).join('')}</select>
        <label class="interruttore"><input type="checkbox" ${i.rinomina ? 'checked' : ''} onchange="Sopralluoghi.impFotoLLM({rinomina:this.checked})"> metti l’oggetto nel nome del file</label>
        <label class="interruttore"><input type="checkbox" ${i.sposta ? 'checked' : ''} onchange="Sopralluoghi.impFotoLLM({sposta:this.checked})"> sposta la foto nell’area suggerita (se sicura)</label>
        <button class="b piccolo giallo" ${ok.length ? '' : 'disabled'} onclick="Sopralluoghi.leggiFoto(this)">🤖 Leggi ${i.attiva ? 'le foto non ancora lette' : 'tutte le foto (una volta)'}</button></div>
      <small class="cl-origine">Per ogni foto: area e voce dell’intervento, oggetto principale e didascalia (se vuota). Se è ambigua: «altro». Solo modelli che leggono immagini${ok.length ? '' : ' — nessuno configurato'}.</small></div>`;
  },
  async impFotoLLM(campi){ this.fotoLLM = await API.post('/foto-llm', campi).then(r => r.impostazioni); this.mostra(this.sp); },
  async leggiFoto(bt){
    bt.disabled = true; const t0 = bt.textContent; bt.textContent = '🤖 Leggo le foto…';
    const r = await API.post('/sopralluogo/leggi-foto', {id:this.sp.id, forza:!this.fotoLLM.attiva}).catch(() => ({errore:'Server non raggiungibile'}));
    bt.disabled = false; bt.textContent = t0;
    if(r.errore) return avviso(r.errore, 'err');
    avviso('🤖 ' + r.lette + ' foto lette' + (r.errori.length ? ' · ' + r.errori.length + ' errori: ' + r.errori[0] : ''), r.errori.length ? 'err' : 'ok');
    this.mostra(r.sopralluogo);
  },
  sezioneAerea(){
    const sp = this.sp, L = this.linkAerei(), chiusa = sp.stato === 'chiusa';
    const blocco = (tipo, titolo, link) => {
      const a = sp.aree.find(x => x.tipo === tipo), cat = this.catalogo.find(c => c.tipo === tipo);
      if(!a || !cat) return '';
      return `<div class="sp-aerea-blocco"><b>${titolo}</b>${cat.voci.map(v => this.rigaVoce(a, v, chiusa, L && link[v.id])).join('')}</div>`;
    };
    return `<div class="sp-aerea"><div class="sp-aerea-testa"><b>🛰 Vista aerea</b>
        <small class="cl-origine">Ogni vista ha la sua riga e si usano tutte insieme: 🔗 apri la vista in Google Earth o Maps, gira fino a quella migliore,
          fai lo screenshot (sul Mac ⌃⇧⌘4 lo mette negli appunti) e premi 📋, oppure carica il file con 📎. Fonte «© Google» già nella didascalia.</small></div>
      ${L ? '' : '<p class="cl-origine">⚠ Il fabbricato non ha ancora la posizione: i link si attivano dopo averlo localizzato (Scheda fabbricato). Carica e incolla funzionano già.</p>'}
      ${blocco('aerea_alto', '1. Inquadramento dall’alto', L ? {pianta:L.alto[0][1], contesto:L.alto[1][1]} : {})}
      ${blocco('aerea_viste', '2. Viste del palazzo', L ? {nord:L.viste[0][1], est:L.viste[1][1], sud:L.viste[2][1], ovest:L.viste[3][1], intervento:L.viste[4][1]} : {})}
      <p class="cl-origine">Nel verbale queste immagini vengono per prime: dall’alto, poi le viste.</p></div>`;
  },

  /* ---- domande della scheda sopralluogo ancora aperte ---- */
  sezioneDomande(){
    const dom = this.sp.domande;
    if(!dom) return '';
    const fatte = dom.totale - dom.aperte;
    const campo = q => {
      const scelte = {sino:['Sì', 'No', 'Non so'], voto:['1', '2', '3', '4', '5'], scelta:q.opzioni, multipla:q.opzioni}[q.tipo];
      return scelte ? `<select onchange="if(this.value)Sopralluoghi.rispondi('${q.id}',this.value)"><option value="">rispondi…</option>${scelte.map(x => `<option value="${U.esc(x)}">${q.tipo === 'voto' ? U.esc(x) + ' · ' + Sopralluoghi.VOTI[x - 1] : U.esc(x)}</option>`).join('')}</select>`
        : `<input placeholder="rispondi (anche con il microfono della tastiera)" onchange="if(this.value.trim())Sopralluoghi.rispondi('${q.id}',this.value.trim())">`;
    };
    return `<h3>Domande del sopralluogo ancora aperte <small class="cl-origine">${dom.aperte} di ${dom.totale} · scheda «${U.esc(dom.titolo)}» v${U.esc(dom.versione)}</small></h3>
      <div class="fb-barra"><i style="width:${Math.round(100 * fatte / (dom.totale || 1))}%"></i></div>
      <div class="azioni">
        <button class="b giallo" onclick="Sopralluoghi.notaVocale()" title="Registra una nota vocale collegata a questo sopralluogo: rispondi alle domande parlando">🎙 Rispondi a voce</button>
        <button class="b primario" onclick="Sopralluoghi.risposteLLM(this)" title="L'LLM legge note, note vocali e aree e propone le risposte: le confermi tu">✨ Ricava le risposte dalle note</button>
        <button class="b" onclick="Intervista.scegli({luogoId:'${this.sp.luogoId}', clienteId:'${this.sp.clienteId}'})">🎤 Intervista guidata</button></div>
      <div class="sp-dom">${dom.sezioni.map(sez => { const ap = sez.domande.filter(q => !q.risposta), ok = sez.domande.filter(q => q.risposta);
        return `<div class="sp-dom-sez"><b>${U.esc(sez.titolo)}</b> <small class="cl-origine">${ap.length ? ap.length + ' aperte' : 'completa ✓'}</small>
          ${ap.map(q => `<div class="sp-dom-q"><div>○ ${U.esc(q.testo)}${q.aiuto ? `<br><small class="cl-origine">💡 ${U.esc(q.aiuto)}</small>` : ''}</div>${campo(q)}</div>`).join('')}
          ${ok.length ? `<details ${ok.some(q => /intervent/i.test(q.testo)) ? 'open' : ''}><summary>${ok.length} già risposte</summary>${ok.map(q => `<div class="sp-dom-ok">✓ ${U.esc(q.testo)}<br><span style="white-space:pre-wrap">${U.esc(q.tipo === 'voto' && /^[1-5]$/.test(String(q.risposta)) ? q.risposta + ' · ' + Sopralluoghi.VOTI[q.risposta - 1] : q.risposta)}</span>
            ${q.tipo !== 'voto' ? `<br><button class="b piccolo fantasma" onclick="Sopralluoghi.modificaRisposta('${q.id}')">✎ modifica</button>${/intervent/i.test(q.testo) ? ` <button class="b piccolo" onclick="Sopralluoghi.modificaRisposta('${q.id}', true)">➕ aggiungi intervento</button>` : ''}` : ''}</div>`).join('')}</details>` : ''}</div>`; }).join('')}</div>`;
  },
  async rispondi(id, valore){
    const q = this.sp.domande.sezioni.flatMap(x => x.domande).find(x => x.id === id);
    const r = await API.post('/sopralluogo/risposte', {id:this.sp.id, risposte:{[id]:{v:valore}}}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    this.salvatoAlle = new Date().toTimeString().slice(0, 5);
    avviso('Risposta salvata' + (q ? ': ' + q.testo.slice(0, 40) + '…' : ''), 'ok');
    this.mostra(r.sopralluogo);
  },
  async risposteLLM(bt){
    bt.disabled = true; bt.textContent = '✨ Leggo le note…';
    const r = await API.post('/sopralluogo/risposte-llm', {id:this.sp.id}).catch(() => ({errore:'Server non raggiungibile'}));
    bt.disabled = false; bt.textContent = '✨ Ricava le risposte dalle note';
    if(r.errore) return avviso(r.errore, 'err');
    if(!r.proposte.length) return avviso(r.messaggio || 'Dalle note non emergono risposte alle domande aperte', 'ok');
    this.propRisp = r.proposte;
    modale(`<div class="m2-prop"><h2>✨ Risposte ricavate dalle note</h2>
      <p class="cl-origine">${r.proposte.length} risposte proposte (${U.esc(r.modello)}). Tieni quelle giuste, <b>correggile o completale</b> qui: le altre domande restano aperte.</p>
      ${r.proposte.map((x, i) => `<div class="m2-riga"><input type="checkbox" class="rr-sel" value="${i}" checked>
        <div style="flex:1"><b>${U.esc(x.domanda)}</b>
          <textarea class="rr-v" data-i="${i}" rows="${/intervent/i.test(x.domanda) ? 4 : 2}" style="width:100%;margin-top:4px">${U.esc(x.v)}${x.n ? ' — ' + U.esc(x.n) : ''}</textarea>
          ${/intervent/i.test(x.domanda) ? `<button type="button" class="b piccolo" onclick="Sopralluoghi.aggiungiIntervento(${i})">➕ Aggiungi intervento</button>
            <small class="cl-origine">es. «Sigillatura — giunti e raccordi delle verande»</small>` : ''}
          ${x.citazione ? `<br><small class="cl-origine">«${U.esc(x.citazione)}»</small>` : ''}</div></div>`).join('')}
      <div class="azioni"><button class="b primario" onclick="Sopralluoghi.applicaRisposte()">Salva le risposte scelte</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div></div>`);
  },
  modificaRisposta(id, aggiungi){
    const q = this.sp.domande.sezioni.flatMap(x => x.domande).find(x => x.id === id); if(!q) return;
    let v;
    if(aggiungi){
      const n = prompt('➕ Intervento da aggiungere (cosa — dove):', 'Sigillatura — '); if(!n || !n.trim()) return;
      const righe = String(q.risposta || '').trim().split('\n').filter(Boolean).map(r => r.startsWith('•') ? r : '• ' + r);
      v = righe.concat(['• ' + n.trim()]).join('\n');
    } else { v = prompt(q.testo, q.risposta || ''); if(v === null) return; }
    this.rispondi(id, v.trim());
  },
  aggiungiIntervento(i){
    const v = prompt('➕ Intervento da aggiungere (cosa — dove):', 'Sigillatura — ');
    if(!v || !v.trim()) return;
    const ta = document.querySelector('.rr-v[data-i="' + i + '"]'); if(!ta) return;
    const righe = ta.value.trim().split('\n').filter(Boolean);
    if(righe.length === 1 && !righe[0].startsWith('•')) righe[0] = '• ' + righe[0];
    righe.push('• ' + v.trim()); ta.value = righe.join('\n'); ta.rows = Math.max(ta.rows, righe.length + 1);
  },
  async applicaRisposte(){
    const ris = {};
    // v3.36.0: vale il testo corretto/completato nel riquadro (anche più interventi, uno per riga)
    document.querySelectorAll('.rr-sel:checked').forEach(x => { const p = this.propRisp[+x.value], ta = document.querySelector('.rr-v[data-i="' + x.value + '"]');
      ris[p.id] = {v:(ta ? ta.value.trim() : p.v), n:''}; });
    chiudiModale();
    if(!Object.keys(ris).length) return;
    const r = await API.post('/sopralluogo/risposte', {id:this.sp.id, risposte:ris}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    avviso(Object.keys(ris).length + ' risposte salvate', 'ok');
    this.mostra(r.sopralluogo);
  },

  /* ---- preventivo: semaforo, commerciale, fascicolo, cicli, poi il compilatore M-COM-4 ---- */
  // aree del sopralluogo -> cicli delle offerte gestionale (da confermare voce per voce)
  CICLI_DA_AREA:{
    generale:['VERIFICA PRELIMINARE DI FATTIBILITÀ DEI LAVORI E VALUTAZIONE DEI RISCHI', 'ALLESTIMENTO CANTIERE'],
    sicurezza:['FACCIATA RIPRISTINO TIPO 1'], tinteggio:['FACCIATA RIPRISTINO TIPO 1'], rasatura:['FACCIATA RIPRISTINO TIPO 1'],
    tonachino:['FACCIATA RIPRISTINO TIPO 1'], cappotto:['FACCIATA RIPRISTINO TIPO 1'], cornicione:['CORNICIONE RIPRISTINO H 0.30'],
    impermeabilizzazione:['IMPERMEABILIZZAZIONE CORNICIONE A CALDO'], volatili:['DISSUASORI'], pulizia:[]},
  semaforo(){
    const sp = this.sp, v = sp.mcom2 || {}, out = [];
    const add = (ok, t, giallo) => out.push({liv:ok ? 'verde' : giallo ? 'giallo' : 'rosso', t});
    const lav = sp.aree.filter(a => !['generale', 'aerea_alto', 'aerea_viste'].includes(a.tipo));
    add(!!sp.clienteId, sp.clienteId ? 'Cliente collegato' : 'Collega il cliente al sopralluogo');
    add(!!(sp.verbale || {}).esiste, (sp.verbale || {}).esiste ? 'Verbale M-COM-2 creato' : 'Crea il verbale M-COM-2 (va compilato in ogni parte)');
    const m2 = ['accessoTetto', 'tipoTetto', 'areeCantiere', 'esigenza', 'subappalto', 'occupazioneSuolo', 'interferenze', 'ponteggi', 'ancoraggi', 'descrizione']
      .filter(k => !(Array.isArray(v[k]) ? v[k].length : v[k]));
    add(!m2.length, m2.length ? 'Verbale: mancano ' + m2.length + ' campi della logistica o la descrizione' : 'Logistica e descrizione compilate');
    const senzaMis = lav.filter(a => !a.misure);
    add(lav.length && !senzaMis.length, !lav.length ? 'Nessuna area di lavorazione' : senzaMis.length ? 'Misure mancanti: ' + senzaMis.map(a => a.nome).join(', ') : 'Misure in tutte le aree');
    const senzaFoto = sp.riepilogo.senzaFoto;
    add(!senzaFoto.length, senzaFoto.length ? 'Aree senza foto: ' + senzaFoto.join(', ') : 'Foto in tutte le aree', true);
    if(sp.domande) add(!sp.domande.aperte, sp.domande.aperte ? sp.domande.aperte + ' domande del sopralluogo aperte' : 'Domande tutte risposte', true);
    const cn = (this.commerciali || []).find(c => c.id === this.commercialeDi(sp));
    add(!!cn, cn ? 'Propone l’offerta: ' + cn.nome + (sp.commercialeId ? '' : ' (chi ha fatto il sopralluogo)') : 'Scegli il commerciale che propone l’offerta');
    return out;
  },
  /* v1.182.0 — parti del fabbricato (facciate, corpi, cortili, scale…): ogni ciclo ha la sua quantità per parte;
     un ciclo senza quantità per parte resta «parti comuni» (es. allestimento). Nell'offerta: una voce per parte. */
  sezioneParti(pv){
    const P = pv.parti || [];
    return `<h4>🏢 Parti del fabbricato <small class="cl-origine">facoltativo · l’offerta si divide per parte (subtotali e casella per parte nella conferma d’ordine)</small></h4>
      <div class="sp-parti">${P.map((p, k) => `<div class="sf-riga" style="gap:6px;margin:3px 0">
        <input value="${U.esc(p.nome)}" onchange="Sopralluoghi.parteSet(${k},'nome',this.value)" style="flex:1">
        <input value="${U.esc(p.misure || '')}" placeholder="misure (es. 25 m × 6 livelli)" onchange="Sopralluoghi.parteSet(${k},'misure',this.value)" style="flex:1">
        <select onchange="Sopralluoghi.parteSet(${k},'priorita',this.value)">${[['', 'priorità —'], ['urgente', '🔴 urgente'], ['programmabile', '🟢 programmabile']]
          .map(([v, n]) => `<option value="${v}" ${(p.priorita || '') === v ? 'selected' : ''}>${n}</option>`).join('')}</select>
        <label class="cl-origine" style="white-space:nowrap"><input type="checkbox" ${p.strada ? 'checked' : ''} onchange="Sopralluoghi.parteSet(${k},'strada',this.checked)"> su strada</label>
        <button class="b piccolo fantasma" onclick="Sopralluoghi.parteTogli(${k})">✕</button></div>`).join('')}
      <div class="sf-riga" style="gap:6px;flex-wrap:wrap;margin-top:4px">${['Nord', 'Sud', 'Est', 'Ovest'].map(n => `<button class="b piccolo" onclick="Sopralluoghi.parteAggiungi('facciata','Facciata ${n}')">+ Facciata ${n}</button>`).join('')}
        <button class="b piccolo fantasma" onclick="Sopralluoghi.parteAggiungi('corpo','')">+ Corpo di fabbrica</button>
        <button class="b piccolo fantasma" onclick="Sopralluoghi.parteAggiungi('cortile','Cortile')">+ Cortile</button>
        <button class="b piccolo fantasma" onclick="Sopralluoghi.parteAggiungi('scala','Vano scala')">+ Vano scala</button>
        <button class="b piccolo fantasma" onclick="Sopralluoghi.parteAggiungi('altro','')">+ Altro</button></div>
      ${this.prioritaSuggerita(P)}</div>`;
  },
  prioritaSuggerita(P){
    // idea 1: dai voti del sopralluogo (1–2 = pessimo/scarso) o dai «pezzi che rischiano di cadere» → priorità urgente
    const r = {};
    ((this.sp.domande || {}).sezioni || []).forEach(s => s.domande.forEach(q => { if(q.risposta) r[q.id] = q.risposta; }));
    const rischio = /^s[iì]/i.test(String(r['pericolanti'] || ''));
    const voti = ['stato-facciata', 'stato-frontalini'].map(k => Number(r[k])).filter(Boolean);
    const urgente = rischio || voti.some(v => v <= 2);
    return P.length && urgente && !P.some(p => p.priorita) ? `<p class="cl-origine">💡 Dal sopralluogo risultano parti a rischio (voto basso o pezzi che rischiano di cadere): indica le facciate <b>urgenti</b>.</p>` : '';
  },
  parteAggiungi(tipo, nome){
    nome = nome || prompt('Nome della parte (es. Corpo B, Scala A)', '') || '';
    if(!nome.trim()) return;
    const pv = this.pvCopia(); (pv.parti = pv.parti || []).push({id:'pt-' + U.id(), tipo, nome:nome.trim(), priorita:'', misure:'', strada:false});
    this.salva({preventivo:pv});
  },
  parteSet(k, campo, val){ const pv = this.pvCopia(); pv.parti[k][campo] = val; this.salva({preventivo:pv}); },
  parteTogli(k){
    const pv = this.pvCopia(), p = pv.parti[k];
    if(!confirm('Togliere «' + p.nome + '»?')) return;
    Object.values(pv.quantitaParti || {}).forEach(q => delete q[p.id]);
    pv.parti.splice(k, 1); this.salva({preventivo:pv});
  },
  quantitaPerParte(pv, titolo){
    const q = (pv.quantitaParti || {})[titolo] || {};
    return `<div class="sp-qparti" onclick="event.stopPropagation()">${(pv.parti || []).map(p => `<label>${U.esc(p.nome)} <input class="sp-q" style="width:110px" placeholder="es. 380 mq"
        value="${U.esc(q[p.id] || '')}" onchange="Sopralluoghi.quantitaParte(this.dataset.t,'${p.id}',this.value)" data-t="${U.esc(titolo)}"></label>`).join(' ')}
      <small class="cl-origine">vuote = parti comuni</small></div>`;
  },
  quantitaParte(titolo, pid, val){
    const pv = this.pvCopia(); pv.quantitaParti = pv.quantitaParti || {}; pv.quantitaParti[titolo] = Object.assign({}, pv.quantitaParti[titolo], {[pid]:val});
    if(!val) delete pv.quantitaParti[titolo][pid];
    this.salva({preventivo:pv});
  },
  commercialeDi(sp){ return sp.commercialeId || sp.tecnicoId || 'vignola'; },
  // v3.84.0 — tipologie di intervento: i cicli con lo stesso «gruppo» (es. Cornicioni, Balconi) stanno in un'unica scheda che si apre con un clic
  //  e da cui si sceglie la soluzione da proporre (una o più); i cicli senza gruppo restano nell'elenco semplice
  // v3.84.0 — regola del 28/10/2026: l'allestimento cantiere vale almeno 800 € per zona (pulizia del cantiere, mantovana aerea, reti e tunnel pedonali, ancoraggi in copertura)
  MIN_ALLESTIMENTO: 800,
  controlloAllestimento(righe, r, PZ, pv){
    const zone = Math.max(1, (pv.parti || []).length), minimo = this.MIN_ALLESTIMENTO * zone;
    const i = righe.findIndex(x => /^ALLESTIMENTO/i.test(x.titolo));
    if(i < 0) return [false, 'Manca l’allestimento cantiere: minimo ' + minimo + ' € (regola degli 800 € per zona)'];
    const imp = +PZ[righe[i].titolo] > 0 ? +PZ[righe[i].titolo] : (r.righe[i] || {}).ricavo || 0;
    return imp >= minimo ? [true, 'Allestimento cantiere ' + Math.round(imp) + ' € ≥ ' + minimo + ' € (regola degli 800 € per zona)']
      : [false, 'Allestimento cantiere sotto il minimo: ' + Math.round(imp) + ' € su ' + minimo + ' € (800 € per zona): scrivi il prezzo a corpo nella riga dell’allestimento'];
  },
  cicloRiga(c, pv, scelti){
    return `<label class="sp-ciclo ${scelti.has(c.titolo) ? 'si' : ''}"><input type="checkbox" ${scelti.has(c.titolo) ? 'checked' : ''}
            onchange="Sopralluoghi.ciclo(this.dataset.t, this.checked)" data-t="${U.esc(c.titolo)}">
          <span>${U.esc(c.gruppo && c.variante ? c.variante : c.titolo.charAt(0) + c.titolo.slice(1).toLowerCase())} <small class="cl-origine">· ${c.offerte} offerte · ${c.fasi.filter(f => f.tipo).length} fasi tipo</small></span>
          ${scelti.has(c.titolo) ? ((pv.parti || []).length ? this.quantitaPerParte(pv, c.titolo)
            : `<input class="sp-q" placeholder="quantità (es. 18 ml)" value="${U.esc((pv.quantita || {})[c.titolo] || '')}" onchange="Sopralluoghi.quantita(this.dataset.t, this.value)" data-t="${U.esc(c.titolo)}">`) : ''}</label>`;
  },
  cicliHtml(tutti, pv, scelti){
    if(!tutti.length) return '<span class="cl-origine">Libreria dei cicli non trovata</span>';
    const gruppi = {}, soli = [];
    tutti.forEach(c => c.gruppo ? (gruppi[c.gruppo] = gruppi[c.gruppo] || []).push(c) : soli.push(c));
    const schede = Object.keys(gruppi).sort((a, b) => (b === 'Allestimento del cantiere') - (a === 'Allestimento del cantiere') || a.localeCompare(b, 'it')).map(g => {
      const lista = gruppi[g], n = lista.filter(c => scelti.has(c.titolo)).length;
      return `<details class="sp-gruppo" ${n || g === 'Allestimento del cantiere' ? 'open' : ''}><summary>${U.esc(g)} <small class="cl-origine">· tipologia di intervento · ${lista.length} soluzioni${n ? ' · <b>' + n + ' scelt' + (n === 1 ? 'a' : 'e') + '</b>' : ''}</small></summary>
        ${g === 'Allestimento del cantiere' ? '<div class="cl-origine" style="padding:0 12px 6px">Regola del 28/10/2026: l’allestimento è sempre <b>almeno 800 € per zona</b> e comprende pulizia del cantiere, aggancio (ancoraggi in copertura), mantovana aerea e reti/orso grill. Si carica su gestionale con difficoltà 100 e quantità 1; mantovana, orso grill e suolo pubblico si aggiungono solo se servono.</div>' : ''}
        <div class="sp-gruppo-lista">${lista.map(c => this.cicloRiga(c, pv, scelti)).join('')}</div></details>`;
    }).join('');
    return schede + soli.map(c => this.cicloRiga(c, pv, scelti)).join('');
  },
  sezionePreventivo(){
    const sp = this.sp, sem = this.semaforo(), rossi = sem.filter(x => x.liv === 'rosso').length;
    const pv = sp.preventivo || this.propostaCicli(), scelti = new Set(pv.cicli);
    const tutti = AZ(this.cicliTutti, 'titolo');
    const comm = (this.commerciali || []).filter(c => c.attivo !== false);
    return `<h3>➡ Preventivo</h3>
      <div class="sp-prev">
        <div class="sp-sem">${sem.map(x => `<div class="sem-${x.liv}">${x.liv === 'verde' ? '✓' : x.liv === 'giallo' ? '!' : '✕'} ${U.esc(x.t)}</div>`).join('')}</div>
        <div class="griglia g2">
          <div class="campo"><label>Commerciale che presenta l’offerta</label>
            <select onchange="Sopralluoghi.salva({commercialeId:this.value})">${AZ(comm, 'nome').map(c =>
              `<option value="${c.id}" ${this.commercialeDi(sp) === c.id ? 'selected' : ''}>${U.esc(c.nome)}${c.ruolo ? ' · ' + U.esc(c.ruolo) : ''}${c.id === (sp.tecnicoId || 'vignola') ? ' — ha fatto il sopralluogo' : ''}</option>`).join('')}</select>
            <small class="cl-origine">Di base chi ha fatto il sopralluogo; puoi scegliere un altro commerciale. La sua email va nell’offerta («Da restituirci a mezzo mail a …»). <a href="#" onclick="Sopralluoghi.gestisciCommerciali();return false">👥 Elenco dei commerciali</a></small></div>
          <div class="campo"><label>Fascicolo del sopralluogo</label><div id="sp-fascicolo" class="sp-fasc"><span class="cl-origine">carico…</span></div></div>
        </div>
        ${this.sezioneParti(pv)}
        <h4>Cicli operativi dell’offerta <small class="cl-origine">tutti i cicli ricavati dalle offerte; quelli spuntati vengono dalle aree del sopralluogo · su gestionale ci si adatta</small></h4>
        <div class="sp-cicli">${this.cicliHtml(tutti, pv, scelti)}</div>
        ${this.boxAuto(pv)}
        <div class="azioni"><button class="b piccolo primario" onclick="Sopralluoghi.cicliAuto()" title="Legge aree, misure, criticità, note del sopralluogo e verbale M-COM-2: propone cicli, quantità, altri lavori e importi">🤖 Ricava dal M-COM-2 e dalle note</button>
          <button class="b piccolo giallo" onclick="Sopralluoghi.nuovoCiclo()" title="Un ciclo operativo nuovo, con le sue fasi: resta nella libreria dei cicli per le prossime offerte">➕ Nuovo ciclo personalizzato</button></div>
        <h4>⚡ Preventivatore rapido <small class="cl-origine">voci di gestionale × quantità per prospetto o piano → prezzi subito (media delle pratiche presentate)</small></h4><div id="rapido-box"></div>
        ${(setTimeout(() => typeof Rapido !== 'undefined' && Rapido.monta(), 0), '')}
        ${this.sezioneAltri(pv)}
        ${this.sezioneCalcolo()}
        ${this.sezioneCosti()}
        <div class="azioni"><button class="b primario sp-grande" onclick="Sopralluoghi.apriCompilatore()" ${rossi ? 'title="Ci sono punti in rosso: puoi procedere, te lo ricordo"' : ''}>➡ Prepara il preventivo (M-COM-4)</button>
          <small class="cl-origine">Si apre il compilatore già compilato con committente, amministratore, cicli e commerciale; l’offerta va in <code>2_Preventivo</code> accanto al sopralluogo.</small></div>
      </div>`;
  },
  /* v1.159.0 — 💶 Costi e resa del preventivo (riservato): ogni ciclo scelto ↔ lavorazione del listino xlsx, quantità, difficoltà,
     ancoraggi → MLC con semaforo al 55%, compenso, controlli del mansionario, promemoria di consegna, scheda per gestionale */
  pvCopia(){ return JSON.parse(JSON.stringify(this.sp.preventivo || this.propostaCicli())); },
  // v3.47.0 — ordine delle lavorazioni: verifica preliminare e allestimento in testa, calo/trasporto a discarica sempre in fondo;
  // con ↑ ↓ l'ordine diventa quello scelto da Vincenzo (ordineManuale) e passa così anche all'offerta
  FINE: /CALO|DISCARICA|SMALTIMENTO|TRASPORTO A RIFIUTO|RIFIUTI/i,
  ordinaCicli(pv){
    const c = [...(pv.cicli || [])];
    if(pv.ordineManuale) return c;
    const peso = t => /^VERIFICA PRELIMINARE/i.test(t) ? 0 : /^ALLESTIMENTO/i.test(t) ? 1 : this.FINE.test(t) ? 3 : 2;
    return c.map((t, i) => [t, i]).sort((a, b) => peso(a[0]) - peso(b[0]) || a[1] - b[1]).map(x => x[0]);
  },
  sposta(t, d){
    const pv = this.pvCopia(), c = this.ordinaCicli(pv).filter(x => !/^VERIFICA PRELIMINARE/i.test(x));
    const i = c.indexOf(t), j = i + d; if(i < 0 || j < 0 || j >= c.length) return;
    [c[i], c[j]] = [c[j], c[i]];
    pv.cicli = (pv.cicli || []).filter(x => /^VERIFICA PRELIMINARE/i.test(x)).concat(c); pv.ordineManuale = true;
    this.salva({preventivo:pv});
  },
  ordineAuto(){ const pv = this.pvCopia(); pv.cicli = this.ordinaCicli(Object.assign({}, pv, {ordineManuale:false})); pv.ordineManuale = false; this.salva({preventivo:pv}); },
  pvSet(campo, t, v){ const pv = this.pvCopia(); if(t == null) pv[campo] = v; else { pv[campo] = pv[campo] || {}; pv[campo][t] = v; } this.salva({preventivo:pv}); },
  numero(s){ const m = String(s || '').replace(/\./g, '').replace(',', '.').match(/[\d.]+/); return m ? parseFloat(m[0]) : 0; },
  abbina(titolo, lav){   // la lavorazione del listino più simile al titolo del ciclo
    const parole = t => new Set(String(t).toLowerCase().replace(/[^a-zà-ù0-9 ]+/g, ' ').split(/\s+/).filter(w => w.length > 3));
    const a = parole(titolo); let best = '', pt = 0;
    lav.forEach(x => { const b = parole(x.nome); let n = 0; a.forEach(w => b.has(w) && n++); if(n > pt){ pt = n; best = x.nome; } });
    return best;
  },
  sezioneCosti(){
    setTimeout(() => this.disegnaCosti(), 0);
    return '<h4>💶 Costi e resa <small class="cl-origine">riservato · listino 2026 dall’xlsx · non entra nell’offerta</small></h4><div id="sp-costi"><span class="cl-origine">calcolo…</span></div>';
  },
  async disegnaCosti(){
    const el = document.getElementById('sp-costi'); if(!el) return;
    if(!this.listino) try { this.listino = await API.get('/listino-xlsx'); } catch(e){ this.listino = {lavorazioni:[]}; }
    const L = this.listino, pv = this.sp.preventivo || this.propostaCicli(), lav = L.lavorazioni || [];
    if(!pv.cicli.length){ el.innerHTML = '<span class="cl-origine">Spunta i cicli dell’offerta per vedere costi e resa.</span>'; return; }
    // la «Verifica preliminare di fattibilità» è il testo fisso dell'M-COM-4: non è una lavorazione con un prezzo
    const righe = this.ordinaCicli(pv).filter(t => !/^VERIFICA PRELIMINARE/i.test(t)).map(t => ({titolo:t, nome:(pv.lavorazioni || {})[t] || this.abbina(t, lav), quantita:this.numero((pv.quantita || {})[t]),
      difficolta:parseFloat((pv.difficolta || {})[t]) || 1}));
    const r = await API.post('/calcolo-costi', {voci:righe.map(x => ({nome:x.nome, quantita:x.quantita, difficolta:x.difficolta})), extra:{ancoraggi:pv.ancoraggi || 0}});
    if(r.errore){ el.innerHTML = '<span class="cl-origine">' + U.esc(r.errore) + '</span>'; return; }
    // v3.88.1 — dove il listino xlsx non dà il prezzo, vale la MEDIA DELLE PRATICHE presentate (motore dei prezzi): ciclo → caso studio → fasi di gestionale
    if(typeof Rapido !== 'undefined'){
      try { await Rapido.carica(); } catch(e){}
      const PZ0 = pv.prezzi || {};
      righe.forEach((x, i) => {
        const c = r.righe[i] || (r.righe[i] = {});
        if(+PZ0[x.titolo] > 0 || (c.ricavo || 0) > 0) return;
        const lib = (this.cicliTutti || []).find(z => z.titolo === x.titolo), m = Rapido.prezzoCiclo(x.titolo, lib && lib.unita);
        if(!m) return;
        if(m.errore){ c.avvisi = (c.avvisi || []).concat(m.errore); return; }
        const q = m.fisso ? (x.quantita || 1) : x.quantita;
        c.ricavo = m.eu * q; c.mediaPratiche = m.fonte + (m.mancano ? ' · ' + m.mancano + ' voci senza prezzo' : ''); c.avvisi = [];
        if(m.costo){ c.costo = m.costo * q; r.totali.costo = (r.totali.costo || 0) + c.costo; }
      });
    }
    const t = r.totali, e = x => (Math.round(x * 100) / 100).toLocaleString('it-IT', {minimumFractionDigits:2, maximumFractionDigits:2}) + ' €';
    // v3.83.1 — prezzi a corpo (dalle note del M-COM-2) e altri lavori entrano nel ricavo; MLC solo se il listino dà i costi
    const PZ = pv.prezzi || {};
    const offerta = righe.reduce((a, x, i) => a + (+PZ[x.titolo] > 0 ? +PZ[x.titolo] : (r.righe[i] || {}).ricavo || 0), 0)
      + (pv.altri || []).reduce((a, x) => a + (+x.importo || 0), 0);
    t.ricavo = offerta; t.margine = offerta - t.costo; t.mlc = t.costo && offerta ? (offerta - t.costo) / offerta : 0;
    t.prezzoMinimo55 = t.costo / 0.45; t.scontoMassimoPct = offerta && t.costo ? Math.max(0, Math.round((1 - t.prezzoMinimo55 / offerta) * 100)) : 0;
    const pagTesto = pv.pagamento || '50% ACCONTO PRE INIZIO LAVORI + 50% FINE LAVORI';
    let pagOp = []; try { pagOp = ((await API.get('/condizioni-pagamento?importo=' + Math.round(offerta))).opzioni || []); } catch(e){}
    if(!pagOp.some(o => o.testo === pagTesto)) pagOp.unshift({codice:'', testo:pagTesto});
    const scad = new Date(this.sp.data + 'T12:00:00'); scad.setDate(scad.getDate() + 2);
    const ctrl = [
      t.costo ? [t.mlc >= 0.55, 'Marginalità ' + (t.mlc * 100).toFixed(1) + '% ' + (t.mlc >= 0.55 ? '≥' : '<') + ' 55% (mansionario)']
              : [false, 'Costi non stimati dal listino: la marginalità (≥55%) va verificata su gestionale'],
      [t.ricavo <= 20000, t.ricavo > 20000 ? 'Oltre 20.000 €: serve il contratto d’appalto M-COM-5 e un SAL intermedio con la data' : 'Sotto 20.000 €: conferma d’ordine M-COM-4'],
      [!r.righe.some(x => x.avvisi && x.avvisi.length), r.righe.some(x => x.avvisi && x.avvisi.length) ? 'Listino incompleto per alcune lavorazioni: il calcolo è parziale' : 'Listino completo per queste lavorazioni'],
      this.controlloAllestimento(righe, r, PZ, pv),
      ...(r.avvisi || []).filter(a => a.includes('5 giorni')).map(a => [false, a]),
      [true, 'Consegna a mano entro il ' + U.data(scad.toISOString().slice(0, 10)) + ' (2 giorni dal sopralluogo)']];
    el.innerHTML = `<div class="cl-origine" style="margin-bottom:4px">Ordine delle lavorazioni: ${pv.ordineManuale ? 'scelto da te con ↑ ↓ · <a href="#" onclick="Sopralluoghi.ordineAuto();return false">rimetti l’ordine automatico</a>' : 'automatico (calo e trasporto a discarica sempre in fondo) · usa ↑ ↓ per cambiarlo'}; vale anche per l’offerta.</div><table class="tabdati sp-costi"><thead><tr><th>Ciclo</th><th>Lavorazione del listino</th><th>Q.tà</th><th>Diff.</th><th>Giorni</th><th>Ricavo</th><th>Prezzo a corpo €</th><th>Costo</th><th>MLC</th></tr></thead><tbody>
      ${righe.map((x, i) => { const c = r.righe[i] || {}; return `<tr data-t="${U.esc(x.titolo)}">
        <td><div class="sp-ord"><span><button class="b piccolo" ${i ? '' : 'disabled'} title="Sposta su" onclick="Sopralluoghi.sposta(this.closest('tr').dataset.t,-1)">↑</button><button class="b piccolo" ${i < righe.length - 1 ? '' : 'disabled'} title="Sposta giù" onclick="Sopralluoghi.sposta(this.closest('tr').dataset.t,1)">↓</button></span>
          <small>${i + 1}. ${U.esc(x.titolo.charAt(0) + x.titolo.slice(1).toLowerCase())}</small></div></td>
        <td><select onchange="Sopralluoghi.pvSet('lavorazioni', this.dataset.t, this.value)" data-t="${U.esc(x.titolo)}"><option value="">—</option>
          ${AZ(lav, 'nome').map(l => `<option ${l.nome === x.nome ? 'selected' : ''}>${U.esc(l.nome)}</option>`).join('')}</select>
          ${c.avvisi && c.avvisi.length ? '<small class="cl-origine">⚠️ ' + U.esc(c.avvisi.join('; ')) + '</small>' : ''}</td>
        <td class="num">${x.quantita || '<small>manca</small>'}</td>
        <td><input type="number" step="0.1" min="0.1" max="3" style="width:52px" value="${x.difficolta}" onchange="Sopralluoghi.pvSet('difficolta', this.dataset.t, this.value)" data-t="${U.esc(x.titolo)}"></td>
        <td class="num">${c.giorni ?? ''}</td><td class="num">${c.ricavo != null ? e(c.ricavo) : ''}${c.mediaPratiche ? '<br><small class="cl-origine" title="' + U.esc(c.mediaPratiche) + '">media pratiche</small>' : ''}</td>
        <td><input type="number" step="any" min="0" style="width:90px" value="${U.esc((pv.prezzi || {})[x.titolo] || '')}" placeholder="dal listino"
          title="Prezzo a corpo (es. dalle note del M-COM-2): sostituisce il ricavo del listino" onchange="Sopralluoghi.pvSet('prezzi', this.dataset.t, this.value)" data-t="${U.esc(x.titolo)}"></td>
        <td class="num">${c.costo != null ? e(c.costo) : ''}</td>
        <td class="num ${c.mlc != null && c.mlc < 0.55 ? 'cs-rosso' : 'cs-verde'}">${c.mlc != null ? (c.mlc * 100).toFixed(1) + '%' : ''}</td></tr>`; }).join('')}
      ${(pv.altri || []).filter(x => (x.titolo || '').trim()).map(x => `<tr><td><small>➕ ${U.esc(x.titolo.charAt(0) + x.titolo.slice(1).toLowerCase())}</small></td>
        <td><small class="cl-origine">altro lavoro (fuori listino)</small></td><td class="num">${U.esc(x.quantita || '')}</td><td></td><td></td><td></td>
        <td><input type="number" step="any" min="0" style="width:90px" value="${U.esc(x.importo || '')}" placeholder="importo" onchange="Sopralluoghi.altro('${x.id}','importo',this.value)"></td>
        <td></td><td></td></tr>`).join('')}
      </tbody></table>
      <div class="sp-costi-tot"><div class="cs-mlc ${t.semaforo}">${(t.mlc * 100).toFixed(1)}%<small>MLC</small></div>
        <div>Ancoraggi <input type="number" min="0" style="width:60px" value="${U.esc(pv.ancoraggi || '')}" onchange="Sopralluoghi.pvSet('ancoraggi', null, this.value)"><br>
          Ricavo <b>${e(t.ricavo)}</b> · costi ${e(t.costo)} · margine <b>${e(t.margine)}</b><br>
          Prezzo minimo per il 55%: ${e(t.prezzoMinimo55)} · sconto massimo ${t.scontoMassimoPct}% · <b>compenso stimato ${e(t.compenso)}</b> (${Math.round(t.compensoPct * 100)}%)</div></div>
      <div class="sp-sem">${ctrl.map(([ok, testo]) => `<div class="sem-${ok ? 'verde' : 'rosso'}">${ok ? '✓' : '✕'} ${U.esc(testo)}</div>`).join('')}</div>
      <div class="campo" style="margin:8px 0"><label>💳 Modalità di pagamento <small class="cl-origine">di base 50% + 50%; le altre ammesse per ${e(offerta)} dalla tabella del mansionario · passa all’M-COM-4</small></label>
        <select onchange="Sopralluoghi.pvSet('pagamento', null, this.value)">${pagOp.map(o => `<option ${o.testo === pagTesto ? 'selected' : ''} value="${U.esc(o.testo)}">${o.codice ? o.codice + ' · ' : ''}${U.esc(o.testo)}</option>`).join('')}</select></div>
      <div class="azioni"><button class="b piccolo" onclick="Sopralluoghi.promemoriaConsegna('${scad.toISOString().slice(0, 10)}')">📅 Promemoria di consegna in Agenda</button>
        <button class="b piccolo primario" onclick="Dimensiona.apri(Sopralluoghi.sp.id)">📐 Dimensiona (verso M-COM-4)</button>
        <button class="b piccolo" onclick="Sopralluoghi.schedaAlbert()">📋 Scheda per gestionale</button>
        <button class="b piccolo fantasma" onclick="vaiA('costi')">🧮 Apri il calcolatore completo</button></div>`;
    this._costi = {righe, r};
  },
  async promemoriaConsegna(data){
    if(!Agenda.dati) await Agenda.carica();
    const cl = (STATO.clienti || []).find(c => c.id === this.sp.clienteId) || {};
    Agenda.dati.voci.push({id:'pv-' + U.id(), t:'Consegnare il preventivo a mano — ' + (cl.nome || this.sp.destinatario || this.sp.id), area:'Commerciale', q:1, tipo:'una',
      data, ora:'', durata:30, avviso:60, clienteId:this.sp.clienteId || undefined, scadenza:data,
      nota:'Mansionario: preventivo consegnato a mano entro 2 giorni dal sopralluogo ' + this.sp.id + '. Se non si può: mail e poi telefonata.', origine:{sopralluogo:this.sp.id}});
    await Agenda.salva(); avviso('📅 In agenda: consegna entro il ' + U.data(data), 'ok');
  },
  schedaAlbert(){
    const x = this._costi; if(!x) return;
    const cicli = (this.cicliTutti || []);
    const testo = 'PREVENTIVO ' + this.sp.id + ' — ' + (this.sp.destinatario || '') + '\n\n' + x.righe.map((v, i) => {
      const c = cicli.find(y => y.titolo === v.titolo) || {fasi:[]}, q = (this.sp.preventivo || {}).quantita || {};
      return (i + 1) + ') ' + v.titolo + ' — ' + (q[v.titolo] || '') + '\n' + c.fasi.filter(f => f.tipo).map(f => '   - ' + f.testo.slice(0, 140)).join('\n');
    }).join('\n\n') + '\n\nTotale indicativo: ' + Math.round(x.r.totali.ricavo) + ' € · condizioni di pagamento dalla tabella del mansionario.';
    modale(`<h3>📋 Scheda per gestionale</h3><p class="cl-origine">Nell’ordine della preventivazione su gestionale: macrofasi e quantità. Il preventivo ufficiale (M-COM-4) lo genera Albert.</p>
      <textarea style="width:100%;min-height:340px;font-size:12.5px">${U.esc(testo)}</textarea>
      <div class="azioni"><button class="b primario" onclick="navigator.clipboard.writeText(this.closest('div').previousElementSibling.value).then(()=>avviso('Copiata','ok'))">Copia</button></div>`);
  },
  /* misure per il calcolatore incidenze (xlsx): voci del Listino per tipologia, poi copia compilata nella cartella */
  sezioneCalcolo(){
    const cal = this.sp.calcolo || {}, v = cal.voci || {}, cv = this.calcVoci || {voci:[]};
    if(cv.errore) return `<h4>📐 Misure per il calcolatore</h4><p class="cl-origine">${U.esc(cv.errore)}</p>`;
    const gruppi = {};
    cv.voci.forEach(x => (gruppi[x.tipologia || 'Altro'] = gruppi[x.tipologia || 'Altro'] || []).push(x));
    const piene = Object.keys(v).filter(k => v[k].ml || v[k].larg).length;
    const inp = (nome, k, ph, w) => `<input style="width:${w}px" value="${U.esc((v[nome] || {})[k] || '')}" placeholder="${ph}"
      onchange="Sopralluoghi.misura(this.dataset.n, '${k}', this.value)" data-n="${U.esc(nome)}">`;
    return `<h4>📐 Misure per il calcolatore <small class="cl-origine">${U.esc(cv.file || '')} · ${piene} voci compilate</small></h4>
      <details ${piene ? 'open' : ''}><summary class="cl-origine" style="cursor:pointer">ml o pezzi, larghezza e difficoltà (1 = standard, da 0,1 a 3) per ogni lavorazione</summary>
      <div class="sf-riga" style="margin:8px 0"><b>Ancoraggi</b>
        <input style="width:70px" value="${U.esc(cal.ancoraggi || '')}" placeholder="n." onchange="Sopralluoghi.misura('', 'ancoraggi', this.value)">
        <input style="width:70px" value="${U.esc(cal.diffAncoraggi || '')}" placeholder="diff. 1" onchange="Sopralluoghi.misura('', 'diffAncoraggi', this.value)"></div>
      ${Object.entries(gruppi).map(([t, vv]) => `<div class="sp-calc-gr"><b>${U.esc(t)}</b>
        <table class="tab">${vv.map(x => `<tr><td>${U.esc(x.nome)} <small class="cl-origine">${U.esc(x.unita)}</small></td>
          <td>${inp(x.nome, 'ml', x.unita === 'cad' ? 'n.' : 'ml', 70)}</td><td>${x.unita === 'mq' ? inp(x.nome, 'larg', 'largh. m', 70) : ''}</td>
          <td>${inp(x.nome, 'diff', 'diff. 1', 60)}</td></tr>`).join('')}</table></div>`).join('')}
      <div class="azioni"><button class="b" onclick="Sopralluoghi.creaCalcolo(this)">📊 Crea il calcolatore .xlsx compilato</button>
        <small class="cl-origine">Copia del calcolatore con listino più recente, salvata nella cartella del sopralluogo: prezzi, costi e margine si calcolano in Excel.</small></div></details>`;
  },
  misura(nome, k, val){
    const c = JSON.parse(JSON.stringify(this.sp.calcolo || {}));
    if(!nome) c[k] = val.trim();
    else { c.voci = c.voci || {}; c.voci[nome] = Object.assign({}, c.voci[nome], {[k]:val.trim()}); }
    this.sp.calcolo = c;
    API.post('/sopralluogo/modifica', {id:this.sp.id, calcolo:c}).catch(() => avviso('Misura non salvata: server non raggiungibile', 'err'));
  },
  async creaCalcolo(bt){
    bt.disabled = true;
    const r = await API.post('/sopralluogo/calcolatore', {id:this.sp.id}).catch(() => ({errore:'Server non raggiungibile'}));
    bt.disabled = false;
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Calcolatore creato: ' + r.nome + ' (' + r.valori + ' valori)' + (r.ignote.length ? ' · voci non più nel listino: ' + r.ignote.join(', ') : ''), r.ignote.length ? 'err' : 'ok');
    this.fascicolo();
  },
  /* v3.83.0 — cicli ricavati in automatico dal M-COM-2 e dalle note (LLM con riserva a regole): proposta da applicare */
  async cicliAuto(auto){
    if(!auto) avviso('Leggo il M-COM-2 e le note…', 'ok');
    const r = await API.post('/sopralluogo/cicli-auto', {id:this.sp.id}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore){ if(!auto) avviso(r.errore, 'err'); return; }
    this._auto = r;
    if(auto && !this.sp.preventivo) return this.applicaAuto(true);
    const li = (a, f) => a.length ? '<ul>' + a.map(f).join('') + '</ul>' : '<p class="cl-origine">—</p>';
    modale(`<h3>🤖 Cicli ricavati dal M-COM-2 e dalle note</h3><p class="cl-origine">Motore: ${U.esc(r.motore || '')}${r.riserva ? ' · ' + U.esc(r.riserva) : ''}. È una proposta: controlla e applica.</p>
      <h4>Cicli della libreria</h4>${li(r.cicli, c => `<li><b>${U.esc(c.titolo)}</b> ${c.quantita ? '— ' + U.esc(c.quantita) : ''} <small class="cl-origine">${U.esc(c.nota || '')}</small></li>`)}
      <h4>Altri lavori (fuori libreria)</h4>${li(r.altri, a => `<li><b>${U.esc(a.titolo)}</b> ${a.quantita ? '— ' + U.esc(a.quantita) : ''}${+a.importo ? ' · ' + U.euro(+a.importo) : ''}<br><small style="white-space:pre-line">${U.esc(a.descrizione || '')}</small></li>`)}
      <h4>Costi e importi indicati</h4>${li(r.costi, c => `<li>${U.esc(c.voce)} — <b>${U.euro(+c.importo || 0)}</b> ${U.esc(c.per || '')} <small class="cl-origine">${U.esc(c.nota || '')}</small></li>`)}
      ${r.dubbi.length ? '<h4>Da verificare</h4>' + li(r.dubbi, d => `<li>${U.esc(d)}</li>`) : ''}
      <div class="azioni"><button class="b primario" onclick="Sopralluoghi.applicaAuto();chiudiModale()">✓ Applica (aggiunge, non toglie)</button><button class="b" onclick="chiudiModale()">Annulla</button></div>`);
  },
  applicaAuto(auto){
    const r = this._auto; if(!r) return;
    const pv = this.pvCopia(); pv.cicli = pv.cicli || []; pv.quantita = pv.quantita || {}; pv.noteCicli = pv.noteCicli || {}; pv.altri = pv.altri || [];
    r.cicli.forEach(c => { if(!pv.cicli.includes(c.titolo)) pv.cicli.push(c.titolo); if(c.quantita && !pv.quantita[c.titolo]) pv.quantita[c.titolo] = c.quantita; if(c.nota) pv.noteCicli[c.titolo] = c.nota; });
    r.altri.forEach(a => { if(!a.titolo || pv.altri.some(x => (x.titolo || '').toUpperCase() === a.titolo.toUpperCase())) return;
      pv.altri.push({id:'al-' + U.id(), titolo:a.titolo, descrizione:a.descrizione || '', quantita:a.quantita || '', importo:+a.importo || '', nota:a.nota || ''}); });
    // importi delle note → prezzi: «2.700 € per lucernaio» × quantità del lavoro che nomina il lucernaio; «allestimento» → ALLESTIMENTO CANTIERE
    const n = q => this.numero(q) || 1, rad = w => (w || '').toUpperCase().replace(/[^A-ZÀ-Ù ]/g, ' ').split(/\s+/).filter(x => x.length > 4).map(x => x.slice(0, 6));
    pv.prezzi = pv.prezzi || {};
    (r.costi || []).forEach(c => {
      const imp = +c.importo || 0; if(!imp) return;
      const parole = rad(c.voce), perW = rad(c.per);
      const per = perW.length ? pv.altri.find(a => perW.some(w => a.titolo.toUpperCase().includes(w))) : null, molt = per ? n(per.quantita) : 1;
      const al = pv.altri.find(a => !(+a.importo) && parole.some(w => a.titolo.toUpperCase().includes(w)));
      if(al){ al.importo = imp * n(al.quantita); return; }
      const ci = pv.cicli.find(t => parole.some(w => t.includes(w)));
      if(ci && !pv.prezzi[ci]) pv.prezzi[ci] = imp * molt;
    });
    if(!pv.pagamento) pv.pagamento = '50% ACCONTO PRE INIZIO LAVORI + 50% FINE LAVORI';
    pv.costiIndicati = r.costi; pv.dubbiAuto = r.dubbi; pv.auto = {il:new Date().toISOString(), motore:r.motore};
    this.salva({preventivo:pv});
    avviso((auto ? '🤖 Cicli ricavati in automatico dal M-COM-2 e dalle note' : 'Proposta applicata') + ': ' + r.cicli.length + ' cicli, ' + r.altri.length + ' altri lavori', 'ok');
  },
  boxAuto(pv){
    const c = pv.costiIndicati || [], d = pv.dubbiAuto || [];
    if(!pv.auto && !c.length && !d.length) return '';
    return `<div class="box giallo" style="margin:8px 0"><div class="tit">🤖 Dal M-COM-2 e dalle note ${pv.auto ? '<small class="cl-origine">(' + U.esc(pv.auto.motore || '') + ', ' + U.data(pv.auto.il.slice(0, 10)) + ')</small>' : ''}</div>
      ${c.length ? '<b>Costi e importi indicati:</b><ul>' + c.map(x => `<li>${U.esc(x.voce)} — <b>${U.euro(+x.importo || 0)}</b> ${U.esc(x.per || '')}${x.nota ? ' · ' + U.esc(x.nota) : ''}</li>`).join('') + '</ul>' : ''}
      ${Object.keys(pv.noteCicli || {}).length ? '<b>Note sui cicli:</b><ul>' + Object.entries(pv.noteCicli).filter(([t]) => (pv.cicli || []).includes(t)).map(([t, n]) => `<li>${U.esc(t)}: ${U.esc(n)}</li>`).join('') + '</ul>' : ''}
      ${d.length ? '<b>Da verificare:</b><ul>' + d.map(x => `<li>${U.esc(x)}</li>`).join('') + '</ul>' : ''}</div>`;
  },
  propostaCicli(){
    const sp = this.sp, cicli = [], q = {};
    const metti = (t, mis) => { if(!cicli.includes(t)) cicli.push(t); if(mis && !q[t]) q[t] = mis; };
    this.CICLI_DA_AREA.generale.forEach(t => metti(t));
    sp.aree.forEach(a => (this.CICLI_DA_AREA[a.tipo] || []).forEach(t => metti(t, a.misure)));
    return {cicli, quantita:q};
  },
  /* v1.198.0 — lavori «altro» non presenti nella libreria dei cicli: titolo, descrizione e quantità; vanno nell'offerta come voci */
  sezioneAltri(pv){
    const al = pv.altri || [];
    return `<h4>➕ Altri lavori <small class="cl-origine">lavori non presenti tra i cicli: scrivi titolo e descrizione, entrano nell’offerta come voci</small></h4>
      <div class="sp-cicli">${al.map(x => `<div class="sp-ciclo si" style="flex-direction:column;align-items:stretch;gap:4px">
          <div style="display:flex;gap:6px"><input style="flex:1" placeholder="Titolo del lavoro (es. Sostituzione lucernario)" value="${U.esc(x.titolo)}"
            onchange="Sopralluoghi.altro('${x.id}','titolo',this.value)">
            <button class="b piccolo fantasma" title="Togli" onclick="Sopralluoghi.altroVia('${x.id}')">🗑</button></div>
          <textarea rows="2" placeholder="Descrizione: cosa si fa, materiali, modalità…" onchange="Sopralluoghi.altro('${x.id}','descrizione',this.value)">${U.esc(x.descrizione)}</textarea>
          <input class="sp-q" placeholder="quantità (es. 2 pz, 18 ml, a corpo)" value="${U.esc(x.quantita)}" onchange="Sopralluoghi.altro('${x.id}','quantita',this.value)">
          <input class="sp-q" placeholder="importo € (se indicato)" value="${U.esc(x.importo || '')}" onchange="Sopralluoghi.altro('${x.id}','importo',this.value)">
          ${(pv.parti || []).length ? `<select onchange="Sopralluoghi.altro('${x.id}','parte',this.value)"><option value="">parti comuni</option>${pv.parti.map(p => `<option value="${p.id}" ${x.parte === p.id ? 'selected' : ''}>${U.esc(p.nome)}</option>`).join('')}</select>` : ''}
          ${x.nota ? `<small class="cl-origine">${U.esc(x.nota)}</small>` : ''}</div>`).join('')}
        <button class="b piccolo" onclick="Sopralluoghi.altroNuovo()">➕ Aggiungi altro lavoro</button></div>`;
  },
  // v3.56.0 — ciclo operativo personalizzato (es. «Pulizia superfici e applicazione vernice protettiva verde»):
  // titolo, unità e fasi; va nella libreria dei cicli (versionata, stato «bozza») e si spunta subito in questo sopralluogo
  nuovoCiclo(){
    modale(`<h2>➕ Nuovo ciclo operativo</h2>
      <p class="cl-origine">Resta nella libreria dei cicli (Cicli operativi) come <b>bozza</b>: lo ritrovi nelle prossime offerte e lo puoi rifinire lì.</p>
      <div class="campo"><label>Titolo del ciclo</label><input id="nc-titolo" placeholder="es. Pulizia superfici e applicazione vernice protettiva verde"></div>
      <div class="campo"><label>Unità di misura</label><select id="nc-unita">${['mq', 'ml', 'cad', 'a corpo'].map(u => `<option>${u}</option>`).join('')}</select></div>
      <div class="campo"><label>Fasi (una per riga, nell’ordine di esecuzione)</label><textarea id="nc-fasi" rows="7" placeholder="Pulizia accurata delle superfici mediante spazzolatura e idrolavaggio a bassa pressione&#10;Asciugatura e verifica del supporto&#10;Applicazione di una mano di fondo aggrappante&#10;Applicazione a pennello/rullo di due mani di vernice protettiva colore verde"></textarea></div>
      <div class="campo"><label>Quantità in questo sopralluogo</label><input id="nc-q" placeholder="es. 25 mq"></div>
      <div class="azioni"><button class="b primario" onclick="Sopralluoghi.salvaNuovoCiclo()">💾 Salva e aggiungi al preventivo</button><button class="b" onclick="chiudiModale()">Annulla</button></div>`);
    setTimeout(() => document.getElementById('nc-titolo').focus(), 50);
  },
  async salvaNuovoCiclo(){
    const titolo = document.getElementById('nc-titolo').value.trim(), unita = document.getElementById('nc-unita').value;
    const fasi = document.getElementById('nc-fasi').value.split('\n').map(x => x.trim()).filter(Boolean), q = document.getElementById('nc-q').value.trim();
    if(!titolo) return avviso('Scrivi il titolo del ciclo', 'err');
    if(!fasi.length) return avviso('Scrivi almeno una fase', 'err');
    if((this.cicliTutti || []).some(c => c.titolo === titolo.toUpperCase()) && !confirm('Esiste già un ciclo con questo titolo: lo aggiorno con queste fasi (la versione precedente resta in archivio)?')) return;
    const r = await API.post('/cicli-lib/salva', {ciclo:{titolo, unita, macro:'Personalizzati', stato:'bozza', fasi:fasi.map(t => ({testo:t, tipo:true}))}}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale();
    const T = titolo.toUpperCase(), pv = this.pvCopia();
    pv.cicli = [...new Set([...(pv.cicli || []), T])];
    if(q){ pv.quantita = pv.quantita || {}; pv.quantita[T] = q; }
    this.cicliTutti = null;                              // si rilegge la libreria con il ciclo nuovo
    await this.salva({preventivo:pv});
    avviso('Ciclo «' + titolo + '» salvato in libreria (v' + r.versione + ', bozza) e aggiunto al preventivo', 'ok');
  },
  altroNuovo(){ const pv = this.pvCopia(); pv.altri = (pv.altri || []).concat([{id:'al-' + U.id(), titolo:'', descrizione:'', quantita:''}]); this.salva({preventivo:pv}); },
  altro(id, k, v){ const pv = this.pvCopia(); const x = (pv.altri || []).find(a => a.id === id); if(x){ x[k] = v; this.salva({preventivo:pv}); } },
  altroVia(id){ if(!confirm('Togliere questo lavoro?')) return; const pv = this.pvCopia(); pv.altri = (pv.altri || []).filter(a => a.id !== id); this.salva({preventivo:pv}); },

  ciclo(t, on){
    const pv = JSON.parse(JSON.stringify(this.sp.preventivo || this.propostaCicli()));
    pv.cicli = on ? [...new Set([...pv.cicli, t])] : pv.cicli.filter(x => x !== t);
    this.salva({preventivo:pv});
  },
  quantita(t, v){
    const pv = JSON.parse(JSON.stringify(this.sp.preventivo || this.propostaCicli()));
    pv.quantita = pv.quantita || {}; pv.quantita[t] = v;
    this.salva({preventivo:pv});
  },
  async caricaPreventivo(){
    if(!this.commerciali) try { this.commerciali = (await API.get('/commerciali')).commerciali || []; } catch(e){ this.commerciali = []; }
    if(!this.calcVoci) try { this.calcVoci = await API.get('/calcolatore/voci'); } catch(e){ this.calcVoci = {voci:[]}; }
    if(!this.cicliTutti) try { this.cicliTutti = ((await API.get('/offerte')).cicli || {}).cicli || []; } catch(e){ this.cicliTutti = []; }
    if(this.sp && !this.sp.preventivo && this._autoFatto !== this.sp.id && (this.sp.note || (this.sp.aree || []).some(a => a.misure || a.note || a.criticita))){
      this._autoFatto = this.sp.id; this.cicliAuto(true);                       // v3.83.0: la prima volta si ricava da solo
    }
  },
  async fascicolo(){
    const box = document.getElementById('sp-fascicolo'); if(!box) return;
    let r; try { r = await API.get('/sopralluogo/file?id=' + encodeURIComponent(this.sp.id)); } catch(e){ r = {file:[]}; }
    const conta = t => r.file.filter(f => f.tipo === t).length;
    const ico = {foto:'🖼', verbale:'📄', 'nota vocale':'🎙'};
    box.innerHTML = r.file.length ? `<small class="cl-origine">${conta('verbale')} verbale · ${conta('foto')} foto · ${conta('nota vocale')} note vocali</small>
      <ul>${r.file.map(f => `<li>${ico[f.tipo] || '📎'} ${f.notaId ? `<a href="#" onclick="NoteVocali.nuova({});setTimeout(()=>NoteVocali.apri('${f.notaId}'),900);return false">${U.esc(f.nome)}</a>`
        : `<span title="${U.esc(f.rel)}">${U.esc(f.nome)}</span>`} <small class="cl-origine">${f.byte ? Math.round(f.byte / 1024) + ' KB' : ''}</small></li>`).join('')}</ul>
      <button class="b piccolo" onclick="Sopralluoghi.apriCartella()">📂 Apri nel Finder</button>` : '<span class="cl-origine">Cartella ancora vuota</span>';
  },
  async apriCompilatore(){
    const sp = this.sp;
    if(typeof Offerte === 'undefined' || typeof PrevListini === 'undefined') return avviso('Compilatore offerte non disponibile', 'err');
    await Offerte.carica();
    // un'offerta di questo sopralluogo gia' salvata: si riprende quella, con tutte le scelte fatte
    const gia = (Offerte.bozze || []).find(b => b.sopralluogoId === sp.id);
    if(gia && confirm('Per questo sopralluogo c’è già un’offerta salvata il ' + (gia.salvata || '').replace('T', ' ').slice(0, 16)
        + '.\n\nOK = la riprendo · Annulla = ne preparo una nuova dal sopralluogo')){
      PrevListini.scheda = 'offerta';
      return Offerte.riprendiBozza(gia.id);
    }
    const pv = sp.preventivo || this.propostaCicli();
    // v3.89.0 — i conti di «Costi e resa» (quantità, difficoltà, ricavo di ogni lavorazione) passano nel M-COM-4
    if(!this._costi) try { await this.disegnaCosti(); } catch(e){}
    const CX = {}; ((this._costi || {}).righe || []).forEach((x, i) => { const c = ((this._costi.r || {}).righe || [])[i] || {}; if(+c.ricavo > 0) CX[x.titolo] = Math.round(c.ricavo); });
    const prezzoDi = t => +(pv.prezzi || {})[t] > 0 ? Math.round(+pv.prezzi[t]) : (CX[t] || 0);
    // v1.182.0: con le parti del fabbricato, una voce per ogni parte che ha una quantità; senza quantità per parte = parti comuni
    const P = pv.parti || [], QP = pv.quantitaParti || {};
    const voci = this.ordinaCicli(pv).flatMap(t => {
      const per = P.filter(p => (QP[t] || {})[p.id]);
      if(!P.length || !per.length) return [Offerte.voceDaCiclo(t)];
      // v3.83.3: il prezzo a corpo del ciclo si divide tra le parti in proporzione alla quantità (uguale se non numerica)
      const pz = prezzoDi(t), qn = per.map(p => this.numero(QP[t][p.id]) || 1), tot = qn.reduce((a, b) => a + b, 0);
      return per.map((p, k) => Object.assign(Offerte.voceDaCiclo(t) || {}, {parte:p.id, quantitaSopralluogo:QP[t][p.id]},
        pz > 0 ? {importo:String(Math.round(pz * qn[k] / tot)), importoManuale:true} : {}));
    }).filter(v => v && v.titolo);
    voci.forEach(v => { const pz = prezzoDi(v.titolo); if(pz > 0 && !v.parte){ v.importo = String(Math.round(pz)); v.importoManuale = true; } });   // v3.83.1 · v3.89.0: anche il ricavo calcolato
    // v3.89.5 — frasi scritte dal sopralluogo (es. prezzo a mq delle superfici ulteriormente ammalorate): righe accese in coda alla voce
    voci.forEach(v => { if(!v.parte) ((pv.righeExtra || {})[v.titolo] || []).forEach(t => (v.righe = v.righe || []).push({testo:t, on:true, tipo:false, offerte:0, lib:false})); });
    voci.forEach(v => { if((pv.varianti || []).includes(v.titolo)) v.variante = true; });   // v3.89.3: opzione B in alternativa all'A, fuori dal totale
    // v3.89.0 — quantità e difficoltà nel «2b · Calcolo» dell'offerta; ancoraggi nell'allestimento
    voci.forEach(v => {
      if(v.altro) return;
      const q = v.parte ? this.numero(v.quantitaSopralluogo) : this.numero((pv.quantita || {})[v.titolo]), d = parseFloat((pv.difficolta || {})[v.titolo]) || 0, c = {};
      if(/^ALLESTIMENTO/.test(v.titolo)){ if(+pv.ancoraggi > 0) c.a = String(pv.ancoraggi); }
      else if(q > 0){ c.a = String(q); const l = Offerte.lav ? Offerte.lav(v.titolo) : null; if(((l || {}).unita || v.unita) === 'mq') c.b = '1'; }
      if(d && d !== 1) c.diff = String(d);
      if(Object.keys(c).length) v.calc = Object.assign({}, v.calc, c);
    });
    (pv.altri || []).filter(x => (x.titolo || '').trim()).forEach(x => voci.push({titolo:x.titolo.trim().toUpperCase(), importo:+x.importo > 0 ? String(Math.round(+x.importo)) : '', importoManuale:+x.importo > 0, unita:'', prezzo:'', quantita:'',
      quantitaSopralluogo:x.quantita || '', altro:true, parte:x.parte || undefined,
      righe:(x.descrizione || '').split(/\n+/).map(s => s.trim()).filter(Boolean).map(s => ({testo:s, on:true, tipo:false, offerte:0, lib:false}))}));
    // v3.84.0 — M-COM-4 sintetico, come le offerte dell'archivio: al massimo 4 fasi accese per voce (le altre restano spegnibili),
    // smaltimento solo nella voce «calo e trasporto a discarica», pulizia del cantiere sempre accesa nell'allestimento
    voci.forEach(v => { let k = 0; (v.righe || []).forEach(r => {
      if(/ALLESTIMENTO/.test(v.titolo) && /pulizia del cantiere/i.test(r.testo)){ r.on = true; return; }
      if(!r.on) return;
      if(this.FINE.test(r.testo) && !this.FINE.test(v.titolo)){ r.on = false; return; }
      if(++k > 4) r.on = false; }); });
    // v3.89.10 — etichette delle opzioni (es. «OPZIONE A – …»): davanti al titolo della voce
    voci.forEach(v => { const e = (pv.etichette || {})[v.titolo]; if(e) v.titolo = e + ' – ' + v.titolo; });
    const comm = (this.commerciali || []).find(c => c.id === this.commercialeDi(sp));
    Offerte.o = {id:'of-' + U.id(), cliente:{nome:(sp.mcom2 || {}).committente || '', indirizzo:sp.luogo.indirizzo || ''}, destinatario:sp.destinatario ? {nome:sp.destinatario} : {}, praticaId:sp.praticaId || '',
      protocollo:'', data:U.oggi(), luogo:'NAPOLI', voci, pagamento:pv.pagamento || '50% ACCONTO PRE INIZIO LAVORI + 50% FINE LAVORI', pagamentoAuto:false, inizio:'Da concordarsi', durata:'60 giorni dalla sua emissione;',
      versioni:{}, escludiClausole:[], sopralluogoId:sp.id, quantitaSopralluogo:pv.quantita || {},
      parti:P.map(p => ({id:p.id, tipo:p.tipo, nome:p.nome, priorita:p.priorita || '', stato:'proposta', misure:p.misure || '', strada:!!p.strada})),
      commerciale:comm ? {id:comm.id, titolo:comm.titolo || '', nome:comm.nome, email:comm.email, telefono:comm.telefono, ruolo:comm.ruolo} : null};
    Offerte.esito = null; Offerte.vista = 'editor'; PrevListini.scheda = 'offerta';
    // i dati del committente dalla scheda cliente: il condominio del palazzo, se c'è, altrimenti il cliente del sopralluogo
    const cond = STATO.clienti.find(c => c.ruolo === 'condominio' && c.luogoId === sp.luogoId);
    const cid = (cond || STATO.clienti.find(c => c.id === sp.clienteId) || {}).id;
    Offerte.memorizza();
    if(cid) await Offerte.scegliCliente(cid, true); else await vaiA('preventivi');
    avviso('Offerta preparata dal sopralluogo ' + sp.id + (comm ? ' · presenta ' + comm.nome : ''), 'ok');
    this.verificaMcom4();
  },
  /* v3.89.2 — prima di dare per pronto il M-COM-4: compila da solo gli spazi ____ dalle misure, poi CHIEDE i dati che mancano davvero
     (porzione di ____ , condizione di pagamento ammessa per l'importo, CF/P.IVA e PEC, protocollo gestionale) invece di lasciare i rossi nel pannello */
  async verificaMcom4(){
    const o = Offerte.o; if(!o) return;
    (o.voci || []).forEach(v => (v.righe || []).forEach(r => { if(r.on !== false && /_{3,}/.test(r.testo)) r.testo = Offerte.riempiSpazi(r.testo, v); }));
    const vuote = [];
    (o.voci || []).forEach((v, i) => (v.righe || []).forEach((r, j) => { if(r.on !== false && /_{3,}/.test(r.testo)) vuote.push({i, j, v:v.titolo, t:r.testo}); }));
    const imp = (o.voci || []).reduce((a, v) => a + (Offerte.num(v.importo) || 0), 0), tot = Math.round(imp * 1.03);
    let opz = []; try { opz = (await API.get('/condizioni-pagamento?importo=' + tot)).opzioni || []; } catch(e){}
    const pagOk = !opz.length || opz.some(x => x.testo === o.pagamento);
    const c = o.cliente || {}, mCf = !(c.cf || '').trim(), mPec = !(c.pec || '').trim(), mProt = !(o.protocollo || '').trim();
    if(!vuote.length && pagOk && !mCf && !mPec && !mProt){ Offerte.memorizza(); return; }
    const sp = this.sp, parti = (o.parti || []).map(p => p.nome);
    modale(`<h3>📝 Prima del M-COM-4: mancano alcuni dati</h3>
      <p class="cl-origine">Ho compilato da solo quello che si ricava dalle misure. Questi dati non li trovo né nel sopralluogo né nella scheda del cliente: scrivili qui (o lascia vuoto e li completi nell’offerta).</p>
      ${vuote.map((x, k) => `<div class="campo"><label>${U.esc(x.v.charAt(0) + x.v.slice(1).toLowerCase())} — <small>${U.esc(x.t.replace(/_{3,}/g, '____').slice(0, 130))}</small></label>
        <input id="vm-v${k}" placeholder="cosa scrivere al posto di ____ (es. ${U.esc(parti[0] || 'cornicione lato strada')})"></div>`).join('')}
      ${pagOk ? '' : `<div class="campo"><label>💳 Condizione di pagamento: «${U.esc(o.pagamento || '')}» non è ammessa per ${tot.toLocaleString('it-IT')} € — scegli</label>
        <select id="vm-pag">${opz.map(x => `<option value="${U.esc(x.testo)}">${x.codice ? x.codice + ' · ' : ''}${U.esc(x.testo)}</option>`).join('')}</select></div>`}
      ${mCf ? '<div class="campo"><label>Codice fiscale / P.IVA del condominio</label><input id="vm-cf"></div>' : ''}
      ${mPec ? '<div class="campo"><label>PEC o codice SDI</label><input id="vm-pec"></div>' : ''}
      ${mProt ? '<div class="campo"><label>Protocollo gestionale (se già aperto)</label><input id="vm-prot" placeholder="26IT00…-2"></div>' : ''}
      <div class="azioni"><button class="b primario" onclick="Sopralluoghi.applicaMcom4(${vuote.length})">✓ Applica</button><button class="b" onclick="chiudiModale()">Completo dopo</button></div>`);
    this._vuote = vuote;
  },
  applicaMcom4(n){
    const o = Offerte.o, val = id => ((document.getElementById(id) || {}).value || '').trim();
    (this._vuote || []).forEach((x, k) => { const t = val('vm-v' + k); if(t){ const r = o.voci[x.i].righe[x.j]; r.testo = r.testo.replace(/_{3,}/, t); } });
    if(val('vm-pag')) o.pagamento = val('vm-pag');
    o.cliente = Object.assign({}, o.cliente, val('vm-cf') ? {cf:val('vm-cf')} : {}, val('vm-pec') ? {pec:val('vm-pec')} : {});
    if(val('vm-prot')) o.protocollo = val('vm-prot');
    chiudiModale(); Offerte.memorizza(); if(Offerte.salvaEDisegna) Offerte.salvaEDisegna(); else vaiA(vistaCorrente);
    avviso('Dati aggiunti al M-COM-4', 'ok');
  },
  gestisciCommerciali(){
    const c = this.commerciali || [];
    const riga = (x, i) => `<tr data-i="${i}">${['titolo', 'nome', 'ruolo', 'email', 'telefono', 'filiale', 'note'].map(k =>
      `<td><input data-k="${k}" value="${U.esc(x[k] || '')}"></td>`).join('')}
      <td><input type="checkbox" data-k="attivo" ${x.attivo !== false ? 'checked' : ''}></td><td class="num">${x.offerteStorico || ''}</td></tr>`;
    modale(`<div class="m2-prop"><h2>👥 Commerciali</h2>
      <p class="cl-origine">Chi presenta le offerte. Primo elenco ricavato dalle offerte gestionale (email dalla riga «Da restituirci…») più i tuoi dati; completa telefono e ruolo.</p>
      <div class="tab-scroll"><table class="tabdati sp-comm"><thead><tr><th>Titolo</th><th>Nome</th><th>Ruolo</th><th>Email</th><th>Telefono</th><th>Filiale</th><th>Note</th><th>Attivo</th><th>Offerte</th></tr></thead>
        <tbody id="comm-righe">${c.map(riga).join('')}</tbody></table></div>
      <div class="azioni"><button class="b" onclick="document.getElementById('comm-righe').insertAdjacentHTML('beforeend', '<tr data-i=&quot;n&quot;>' + ['titolo','nome','ruolo','email','telefono','filiale','note'].map(k => '<td><input data-k=&quot;' + k + '&quot;></td>').join('') + '<td><input type=&quot;checkbox&quot; data-k=&quot;attivo&quot; checked></td><td></td></tr>')">+ Commerciale</button>
        <button class="b primario" onclick="Sopralluoghi.salvaCommerciali()">Salva</button></div></div>`);
  },
  async salvaCommerciali(){
    const vecchi = this.commerciali || [];
    const elenco = [...document.querySelectorAll('#comm-righe tr')].map(tr => {
      const x = Object.assign({}, vecchi[+tr.dataset.i] || {});
      tr.querySelectorAll('input').forEach(i => x[i.dataset.k] = i.type === 'checkbox' ? i.checked : i.value.trim());
      return x;
    }).filter(x => x.nome);
    const r = await API.post('/commerciali', {commerciali:elenco}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    this.commerciali = r.commerciali; chiudiModale(); avviso('Elenco dei commerciali salvato', 'ok'); this.mostra(this.sp);
  },

  /* ---- note rielaborate: l'LLM legge tutto e riordina per area ---- */
  sezioneRielaborate(){
    const sp = this.sp, ri = sp.rielaborazione;
    const lista = (t, v, cls) => v && v.length ? `<h4>${t}</h4><ul class="${cls || ''}">${v.map(x => '<li>' + U.esc(x) + '</li>').join('')}</ul>` : '';
    return `<h3>Note rielaborate dall’LLM</h3>
      <p class="cl-origine">L’LLM legge note scritte, note vocali, dati delle aree, didascalie e risposte alle domande, e le riordina:
        sintesi, dati per area, cose da ricordare, prossimi passi e cosa manca. Nulla cambia nella scheda finché non lo applichi tu.</p>
      <div class="azioni"><button class="b giallo" onclick="Sopralluoghi.rielabora(this)">✨ ${ri ? 'Rileggi le note' : 'Rielabora le note'}</button>
        ${ri ? `<small class="cl-origine">ultima lettura ${U.esc(ri.creata.replace('T', ' ').slice(0, 16))} · ${U.esc(ri.modello)}</small>` : ''}</div>
      ${ri ? `<div class="sp-riel">
        ${ri.sintesi ? `<h4>Sintesi</h4><p class="nv-sintesi">${U.esc(ri.sintesi)}</p>` : ''}
        ${ri.aree.length ? '<h4>Per area</h4>' + ri.aree.map(x => { const a = sp.aree.find(y => y.id === x.id); if(!a) return '';
          const righe = [['Stato', x.stato], ['Misure', x.misure], ['Criticità', x.criticita], ['Note', x.note]].filter(y => y[1]);
          return `<div class="sp-riel-area"><b>${U.esc(a.nome)}</b>${righe.map(([t, val]) => `<div><small>${t}:</small> ${U.esc(val)}</div>`).join('')}
            <button class="b piccolo" onclick="Sopralluoghi.applicaArea('${x.id}')">Riporta nell’area</button></div>`; }).join('') : ''}
        ${lista('Da ricordare', ri.da_ricordare)}
        ${ri.prossimi_passi.length ? lista('Prossimi passi', ri.prossimi_passi) + `<button class="b piccolo" onclick="Sopralluoghi.passiInEsito()">Aggiungi all’esito</button>` : ''}
        ${lista('Mancano ancora', ri.mancano, 'sp-mancano')}
        ${ri.sintesi ? `<div class="azioni"><button class="b" onclick="Sopralluoghi.sintesiInNote()">Aggiungi la sintesi alle note generali</button></div>` : ''}
      </div>` : ''}`;
  },
  async rielabora(bt){
    bt.disabled = true; bt.textContent = '✨ Leggo le note…';
    const r = await API.post('/sopralluogo/rielabora', {id:this.sp.id}).catch(() => ({errore:'Server non raggiungibile'}));
    bt.disabled = false;
    if(r.errore){ bt.textContent = '✨ Rielabora le note'; return avviso(r.errore, 'err'); }
    this.mostra(r.sopralluogo);
  },
  /* riempie i campi vuoti dell'area; la nota si aggiunge in coda a quella già scritta */
  async applicaArea(id){
    const x = this.sp.rielaborazione.aree.find(y => y.id === id), a = this.sp.aree.find(y => y.id === id);
    const campi = {id};
    ['stato', 'misure', 'criticita'].forEach(k => { if(x[k] && !a[k]) campi[k] = x[k]; });
    if(x.note && !(a.note || '').includes(x.note)) campi.note = ((a.note || '').trim() ? a.note.trim() + '\n' : '') + x.note;
    if(Object.keys(campi).length === 1) return avviso('L’area ha già questi dati', 'ok');
    await this.salva({area:campi});
    avviso('Riportato in «' + a.nome + '»' + (['stato', 'misure', 'criticita'].some(k => x[k] && a[k] && x[k] !== a[k]) ? ' (i campi già compilati non li ho toccati)' : ''), 'ok');
  },
  passiInEsito(){
    const e = (this.sp.esito || '').trim(), nuovi = this.sp.rielaborazione.prossimi_passi.filter(p => !e.includes(p));
    if(!nuovi.length) return avviso('Già nell’esito', 'ok');
    this.salva({esito:(e ? e + '\n' : '') + nuovi.map(p => '- ' + p).join('\n')});
  },
  sintesiInNote(){
    const n = (this.sp.note || '').trim(), s = this.sp.rielaborazione.sintesi;
    if(n.includes(s)) return avviso('Già nelle note', 'ok');
    this.salva({note:(n ? n + '\n\n' : '') + 'Sintesi: ' + s});
  },

  /* v3.26.0 (16/10/2026) — redazione tecnica dei testi del verbale (LLM): il Word la usa al posto degli appunti, che restano nelle FONTI */
  async redigi(bt){
    bt.disabled = true; const t0 = bt.textContent; bt.textContent = '✍️ Redazione in corso…';
    const r = await API.post('/sopralluogo/redigi', {id:this.sp.id}).catch(() => ({errore:'Server non raggiungibile'}));
    bt.disabled = false; bt.textContent = t0;
    if(r.errore) return avviso(r.errore, 'err');
    avviso('✍️ Testi redatti: controllali qui sotto, poi «Rifai il verbale Word»', 'ok'); this.mostra(r.sopralluogo);
  },
  async togliRedazione(){
    if(!confirm('Togliere la redazione tecnica? Il verbale tornerà a usare gli appunti così come sono.')) return;
    const r = await API.post('/sopralluogo/redigi', {id:this.sp.id, togli:true}); this.mostra(r.sopralluogo);
  },
  boxRedazione(){
    const r = this.sp.redazione; if(!r) return '';
    const de = r.descrizione || {}, nomi = Object.fromEntries((this.sp.aree || []).map(a => [a.id, a.nome]));
    return `<div class="box" style="border:2px solid #002D72;border-radius:12px;padding:10px 14px;margin:10px 0;background:#fffef2">
      <b>✍️ Redazione tecnica (LLM${r.modello ? ' · ' + U.esc(r.modello) : ''}, ${U.esc(r.il || '')}) — è quella che va nel verbale</b>
      <p style="margin:6px 0"><b>1. Quanto richiesto dal cliente</b><br>${U.esc(de.richiesta || '—')}</p>
      <p style="margin:6px 0"><b>2. Cosa si propone</b><br>${U.esc(de.proposta || '—')}</p>
      ${(de.particolari || []).length ? `<p style="margin:6px 0"><b>3. Casi particolari e passaggi procedurali</b></p><ul>${de.particolari.map(x => `<li>${U.esc(x)}</li>`).join('')}</ul>` : ''}
      ${(r.interventi || []).length ? `<p style="margin:6px 0"><b>Interventi e quantità</b></p><ul>${r.interventi.map(x => `<li>${U.esc(x.voce)} — <b>${U.esc(x.quantita || 'da rilevare')}</b>${nomi[x.area] ? ' <small>(' + U.esc(nomi[x.area]) + ')</small>' : ''}</li>`).join('')}</ul>` : ''}
      ${(r.aree || []).length ? `<table class="tabdati" style="font-size:12px"><thead><tr><th>Area</th><th>Stato</th><th>Misure</th><th>Criticità</th><th>Note</th></tr></thead><tbody>
        ${r.aree.map(a => `<tr><td>${U.esc(nomi[a.id] || a.id)}</td><td>${U.esc(a.stato || '')}</td><td>${U.esc(a.misure || '')}</td><td>${U.esc(a.criticita || '')}</td><td>${U.esc(a.note || '')}</td></tr>`).join('')}</tbody></table>` : ''}
      <p style="margin:6px 0"><b>Note del sopralluogo</b><br>${U.esc(r.note || '—')}</p>
      <p style="margin:6px 0"><b>Esito e prossimi passi</b><br>${U.esc(r.esito || '—')}</p>
      ${(r.dubbi || []).length ? `<p style="margin:6px 0;color:#c0392b"><b>Da verificare:</b> ${r.dubbi.map(U.esc).join(' · ')}</p>` : ''}
      <details><summary class="cl-origine" style="cursor:pointer">Fonti (${(r.fonti || []).length})</summary><ul>${(r.fonti || []).map(x => `<li><b>${U.esc(x.testo || '')}</b> ← <i>${U.esc(x.da || '')}</i></li>`).join('')}</ul></details>
      <div class="azioni"><button class="b piccolo fantasma" onclick="Sopralluoghi.togliRedazione()">✕ Togli la redazione (usa gli appunti originali)</button></div></div>`;
  },
  /* ---- verbale M-COM-2: campi del modulo, compilazione dalle note, Word ---- */
  // v3.49.0 — M-COM-2,5: scheda informativa per il cliente (nessuna firma), dal verbale M-COM-2 compilato; versioni numerate e versione approvata
  sezioneMcom25(){
    const sp = this.sp, m = sp.mcom25 || {}, vv = [...(m.versioni || [])].reverse(), ok = (sp.verbale || {}).esiste;
    const app = (m.approvata || {}).n, data = t => U.esc((t || '').replace('T', ' ').slice(0, 16));
    return `<h3>M-COM-2,5 · Dal sopralluogo al cantiere <small class="cl-origine">scheda solo informativa per il cliente · non richiede firma</small></h3>
      <p class="cl-origine">Si prepara <b>dal verbale M-COM-2 compilato</b>: riepilogo di quanto visto e richiesto, <b>percorso più veloce</b> (passi, chi, cosa, tempi),
        <b>cosa preparare subito</b> (condominio, privato, per tutti), <b>pagamenti</b> per fascia d’importo e <b>obblighi e informazioni</b>
        (sgombero, suolo pubblico con costi di Napoli, garanzie, varianti, contratto, sicurezza, privacy). Ogni creazione è una nuova versione: segna come
        <b>approvata</b> quella che consegni.</p>
      ${ok ? '' : '<p class="sem-rosso">✕ Prima crea il verbale M-COM-2 (sezione sopra): l’M-COM-2,5 si prepara dal verbale compilato.</p>'}
      <div class="azioni"><button class="b primario" ${ok ? '' : 'disabled'} onclick="Sopralluoghi.mcom25(this)">📘 ${vv.length ? 'Crea una nuova versione' : 'Crea l’M-COM-2,5'}</button>
        ${vv.length ? `<label class="b giallo" style="cursor:pointer" title="Il Word che hai corretto: diventa la nuova versione approvata, con l'elenco delle differenze">📥 Carica la versione corretta
          <input type="file" accept=".docx" style="display:none" onchange="Sopralluoghi.caricaM25(this)"></label>` : ''}
        <a class="b" href="#" onclick="vaiA('stampabili');return false" title="Modello vuoto e registro delle versioni del modello">🖨️ Modello e versioni del modello</a></div>
      ${vv.length ? `<table class="tabdati"><thead><tr><th>Versione</th><th>Creata</th><th>Modello</th><th>Stato</th><th></th></tr></thead><tbody>
        ${vv.map(x => `<tr ${x.n === app ? 'style="background:#e3f6ec"' : ''}><td><b>v${x.n}</b>${x.manuale ? ' <small class="cl-origine">✍ modificata a mano (da v' + x.da + ')</small>' : ''}${x.n === m.corrente ? ' <small class="cl-origine">ultima</small>' : ''}</td>
          <td>${data(x.creato)}</td><td><small>${U.esc(x.modello || '')}</small>${(x.differenze || []).length ? `<br><a href="#" onclick="Sopralluoghi.diffM25(${x.n});return false">🔍 ${x.differenze.length} differenze</a>` : ''}</td>
          <td>${x.n === app ? `<b style="color:#127a4b">✔ approvata</b> <small class="cl-origine">${data(m.approvata.il)}</small>` : (x.esiste ? '' : '<small class="rosso">file non trovato</small>')}</td>
          <td><button class="b piccolo" ${x.esiste ? '' : 'disabled'} onclick="Sopralluoghi.m25(${x.n},'apri')">📝 Word</button>
            <button class="b piccolo" ${x.esiste ? '' : 'disabled'} title="Rilegge questo Word corretto a mano: le correzioni valgono per le versioni future e il file diventa una nuova versione" onclick="Sopralluoghi.m25Word(${x.n})">⤵ Riprendi</button>
            <button class="b piccolo" ${x.esiste ? '' : 'disabled'} onclick="Sopralluoghi.m25(${x.n},'finder')">📁 Finder</button>
            <button class="b piccolo giallo" ${x.esiste ? '' : 'disabled'} onclick='Condividi.apri({percorso:${U.esc(JSON.stringify(x.percorso || ''))}, titolo:"M-COM-2,5 v${x.n}", clienteId:${U.esc(JSON.stringify(sp.clienteId || ''))}, testo:"Buongiorno, le invio il riepilogo del sopralluogo e i prossimi passi (documento solo informativo)."})'>📤</button>
            <button class="b piccolo ${x.n === app ? '' : 'giallo'}" onclick="Sopralluoghi.m25(${x.n},'approva')">${x.n === app ? 'Togli approvazione' : '✔ Approva questa'}</button></td></tr>`).join('')}
        </tbody></table>
        <p class="cl-origine sp-dove">${app ? `In uso: <b>v${app}</b> (approvata)` : '⚠ Nessuna versione approvata: approva quella che consegni al cliente'} · salvate in <code>${U.esc(sp.cartella || '')}</code></p>` : ''}`;
  },
  async caricaM25(inp){
    const f = inp.files[0]; if(!f) return;
    const dati = await new Promise(ok => { const r = new FileReader(); r.onload = () => ok(r.result); r.readAsDataURL(f); });
    const r = await API.post('/sopralluogo/mcom25/carica', {id:this.sp.id, dati}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    if(r.sopralluogo) this.mostra(r.sopralluogo);
    avviso('📥 Versione corretta salvata come v' + r.n + ' (approvata) · ' + r.differenze.length + ' differenze', 'ok');
    this.diffM25(r.n);
  },
  diffM25(n){
    const x = ((this.sp.mcom25 || {}).versioni || []).find(v => v.n === n); if(!x) return;
    modale(`<h3>🔍 v${n}: cosa hai cambiato rispetto alla versione precedente</h3>
      ${x.evidenziati ? `<div class="box giallo"><b>Evidenziato in giallo:</b> ${U.esc(x.evidenziati)}</div>` : ''}
      <table class="tab"><tr><th>Prima</th><th>Dopo</th></tr>${(x.differenze || []).map(dd => `<tr><td><small>${U.esc(dd.prima || '—')}</small></td><td><small><b>${U.esc(dd.dopo || '—')}</b></small></td></tr>`).join('')}</table>
      <p class="cl-origine">Per ogni differenza decidi: <b>dato della pratica</b> (correggilo nel sopralluogo e ricrea i documenti), <b>regola del modello</b> (dimmelo e la metto nel modello per tutte le prossime), oppure <b>solo questo documento</b> (resta così).</p>
      <div class="azioni"><button class="b" onclick="chiudiModale()">Chiudi</button></div>`);
  },
  async m25Word(n){
    const r = await API.post('/sopralluogo/mcom25/azione', {id:this.sp.id, n, azione:'confronto'}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    if(!(r.modifiche || []).length) return avviso('Riletto alle ' + r.letto + ': nessuna differenza nel Word v' + n + (r.apertoInWord ? ' · ⚠ il Word è ancora aperto: salva e riprova' : ''), r.apertoInWord ? 'err' : 'ok');
    this._applica = tags => API.post('/sopralluogo/mcom25/azione', {id:this.sp.id, n, azione:'applica', tags}); this._dopo = null;
    this.finestraModifiche(r, r.modifiche, 'Le modifiche scelte valgono per le prossime versioni dell’M-COM-2,5 (non cambiano il verbale M-COM-2) e il Word corretto diventa una nuova versione «modificata a mano», da approvare.');
  },
  async m25(n, azione){
    const r = await API.post('/sopralluogo/mcom25/azione', {id:this.sp.id, n, azione}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    if(r.sopralluogo) this.mostra(r.sopralluogo);
  },
  sezioneMcom2(){
    const sp = this.sp, v = sp.mcom2 || {}, C = sp.campiMcom2 || {};
    const campo = k => {
      const c = C[k]; if(!c) return '';
      if(k === 'effettuataDa'){                 // i T.C. della piattaforma (elenco dei commerciali)
        const nomi = (this.commerciali || []).filter(x => x.attivo !== false).map(x => [x.titolo, x.nome].filter(Boolean).join(' '));
        if(v[k] && !nomi.includes(v[k])) nomi.unshift(v[k]);
        return `<div class="campo"><label>${U.esc(c.etichetta)}</label><select onchange="Sopralluoghi.m2('${k}',this.value)">
          <option value="">— scegli il T.C. —</option>${nomi.map(n => `<option ${n === v[k] ? 'selected' : ''}>${U.esc(n)}</option>`).join('')}</select>
          <small class="cl-origine"><a href="#" onclick="Sopralluoghi.gestisciCommerciali();return false">👥 Elenco dei commerciali</a></small></div>`;
      }
      if(c.tipo === 'testo') return k === 'descrizione'
        ? `<div class="campo"><label>${U.esc(c.etichetta)}</label><textarea rows="7" onchange="Sopralluoghi.m2('${k}',this.value)">${U.esc(v[k] || '')}</textarea></div>`
        : `<div class="campo"><label>${U.esc(c.etichetta)}</label><input value="${U.esc(v[k] || '')}" onchange="Sopralluoghi.m2('${k}',this.value)"></div>`;
      const scelti = Array.isArray(v[k]) ? v[k] : [v[k]];
      return `<div class="campo m2-caselle"><label>${U.esc(c.etichetta)}</label><div>${c.opzioni.map(([o, t]) =>
        `<label class="interruttore"><input type="${c.tipo === 'una' ? 'radio' : 'checkbox'}" name="m2-${k}" value="${o}" ${scelti.includes(o) ? 'checked' : ''}
          onchange="Sopralluoghi.m2Caselle('${k}','${c.tipo}')"> ${U.esc(t)}</label>`).join('')}</div></div>`;
    };
    const ver = sp.verbale || {};
    return `<h3>Verbale di sopralluogo M-COM-2</h3>
      <p class="cl-origine">I campi del modulo. «Compila dalle note» fa leggere all’LLM note scritte, note vocali, aree e risposte alle domande
        e propone i valori: scegli tu quali tenere. Poi «Crea il verbale Word» lo salva nella cartella del sopralluogo, con le foto.</p>
      <div class="azioni"><button class="b giallo" onclick="Sopralluoghi.compila(this)">✨ Compila dalle note</button>
        <button class="b giallo" onclick="Sopralluoghi.redigi(this)" title="L’LLM riscrive appunti e note in testo tecnico semplice: descrizione (richiesta · proposta · casi particolari), aree con quantità, note, esito e FONTI">✍️ ${sp.redazione ? 'Rifai la redazione tecnica' : 'Redazione tecnica dei testi'}</button>
        <button class="b primario" onclick="Sopralluoghi.verbale(this)">📄 ${ver.esiste ? 'Rifai il verbale Word' : 'Crea il verbale Word'}</button>
        <button class="b" onclick="Sopralluoghi.apriCartella()" title="Apre sul Mac la cartella con il verbale e le foto">📂 Apri cartella nel Finder</button>
        ${ver.esiste ? (sp.mcom2Approvato
          ? `<button class="b" style="background:#e3f6ec;color:#127a4b" title="Approvato il ${U.esc(sp.mcom2Approvato.il.replace('T', ' ').slice(0, 16))}: ora puoi procedere con l’M-COM-4" onclick="if(confirm('Togliere l’approvazione del verbale M-COM-2?'))Sopralluoghi.salva({mcom2Approvato:false})">✔ Verbale approvato</button>`
          : `<button class="b giallo" title="Serve per generare l’offerta M-COM-4" onclick="Sopralluoghi.salva({mcom2Approvato:true})">✔ Approva il verbale</button>`) : ''}
        ${ver.esiste ? `<button class="b" onclick="Sopralluoghi.riprendiWord()" title="Rilegge il verbale Word che hai corretto a mano e allinea VinS: le correzioni valgono anche per M-COM-2,5 e offerta">⤵ Riprendi le modifiche dal Word</button>` : ''}
        ${ver.esiste ? `<a class="b" href="/api/sopralluogo/verbale-file?id=${encodeURIComponent(sp.id)}">⬇ Scarica il Word</a>
` : ''}</div>
      ${ver.esiste ? `<p class="cl-origine sp-dove">📄 <b>${U.esc(ver.nome)}</b> · creato il ${U.esc((ver.creato || '').replace('T', ' ').slice(0, 16))} · ${ver.foto} foto
        <br>salvato in <code>${U.esc(sp.cartella)}</code>, accanto alla cartella <code>Foto</code></p>` : ''}
      ${this.boxRedazione()}
      <div class="m2">
        <div class="griglia g2">${['committente', 'numeroPratica', 'indirizzo', 'referenti', 'dataVisita', 'effettuataDa', 'unita'].map(campo).join('')}</div>
        <h4>Logistica di cantiere</h4>
        ${campo('accessoTetto')}${campo('accessoPrivatoNome')}${campo('tipoTetto')}${campo('areeCantiere')}${campo('esigenza')}${campo('subappalto')}
        ${campo('occupazioneSuolo')}${campo('occupazioneNote')}${campo('interferenze')}${campo('ponteggi')}${campo('ponteggiNote')}
        ${campo('ancoraggi')}${campo('ancoraggiAltro')}
        ${campo('descrizione')}
      </div>`;
  },
  /* apre nel Finder del Mac la cartella del sopralluogo; se c'è il verbale lo evidenzia */
  async apriCartellaDi(id){                               // v3.89.12: dalla tabella «Pratiche · a che punto sono»
    const p = ((await API.get('/pratiche-percorso').catch(() => ({}))).pratiche || []).find(x => x.id === id);
    const r = p && p.cartella ? await API.post('/apri', {percorso:p.cartella}).catch(() => ({errore:'Server non raggiungibile'})) : {errore:'Cartella non trovata per questa pratica'};
    avviso(r.errore || 'Cartella aperta nel Finder del Mac', r.errore ? 'err' : 'ok');
  },
  async apriCartella(){
    const sp = this.sp, ver = sp.verbale || {};
    const r = await API.post('/apri', ver.esiste ? {percorso:ver.percorso, rivela:true} : {percorso:sp.cartella}).catch(() => ({errore:'Server non raggiungibile'}));
    avviso(r.errore || (ver.esiste ? 'Cartella aperta nel Finder del Mac, con il verbale selezionato' : 'Cartella aperta nel Finder del Mac'), r.errore ? 'err' : 'ok');
  },
  m2(k, val){ this.salva({mcom2:{[k]:val}}); },
  m2Caselle(k, tipo){
    const sel = [...document.querySelectorAll(`input[name="m2-${k}"]:checked`)].map(x => x.value);
    this.salva({mcom2:{[k]:tipo === 'una' ? (sel[0] || '') : sel}});
  },

  async compila(bt){
    bt.disabled = true; bt.textContent = '✨ Leggo le note…';
    const r = await API.post('/sopralluogo/compila', {id:this.sp.id}).catch(() => ({errore:'Server non raggiungibile'}));
    bt.disabled = false; bt.textContent = '✨ Compila dalle note';
    if(r.errore) return avviso(r.errore, 'err');
    const C = this.sp.campiMcom2, att = this.sp.mcom2 || {};
    const testo = (k, x) => { const c = C[k]; if(c.tipo === 'testo') return x || '—';
      const l = Array.isArray(x) ? x : [x]; return c.opzioni.filter(o => l.includes(o[0])).map(o => o[1]).join(', ') || '—'; };
    const voci = Object.keys(r.proposta);
    if(!voci.length) return avviso('Dalle note non emerge nulla da aggiungere al verbale', 'ok');
    this.proposta = r.proposta;
    modale(`<div class="m2-prop"><h2>✨ Proposta per il verbale</h2>
      <p class="cl-origine">Ricavata dalle note (${U.esc(r.modello)}). Spunta quello che vuoi tenere: i campi che avevi già compilato sono deselezionati.</p>
      ${voci.map(k => { const uguale = JSON.stringify(att[k] || '') === JSON.stringify(r.proposta[k]), pieno = att[k] && att[k].length;
        return `<label class="m2-riga ${uguale ? 'uguale' : ''}"><input type="checkbox" class="m2-sel" value="${k}" ${!uguale && !pieno ? 'checked' : ''} ${uguale ? 'disabled' : ''}>
          <div><b>${U.esc(C[k].etichetta)}</b>${uguale ? ' <small>(già così)</small>' : ''}
            <div class="m2-nuovo">${U.esc(testo(k, r.proposta[k]))}</div>
            ${pieno && !uguale ? `<div class="m2-vecchio">ora: ${U.esc(testo(k, att[k]))}</div>` : ''}
            ${r.motivi[k] ? `<small class="cl-origine">«${U.esc(r.motivi[k])}»</small>` : ''}</div></label>`; }).join('')}
      <div class="azioni"><button class="b primario" onclick="Sopralluoghi.applica()">Applica i selezionati</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div></div>`);
  },
  async applica(){
    const m = {};
    document.querySelectorAll('.m2-sel:checked').forEach(x => m[x.value] = this.proposta[x.value]);
    chiudiModale();
    if(Object.keys(m).length) await this.salva({mcom2:m});
    avviso(Object.keys(m).length + ' campi aggiornati', 'ok');
  },
  // v3.51.0 — riprendi le modifiche fatte a mano nel Word del verbale
  async riprendiWord(prima){
    const r = await API.post('/sopralluogo/word-confronto', {id:this.sp.id}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore){ if(prima) return true; return avviso(r.errore, 'err'); }
    const M = r.modifiche || [];
    if(!M.length){ if(prima) return true; return avviso('Riletto alle ' + r.letto + ' (salvato ' + r.salvato + '): nessuna differenza' + (r.apertoInWord ? ' · ⚠ il Word è ancora aperto: salva e riprova' : ''), r.apertoInWord ? 'err' : 'ok'); }
    this._applica = tags => API.post('/sopralluogo/word-applica', {id:this.sp.id, tags}); this._dopo = null;
    return this.finestraModifiche(r, M);
  },
  // finestra comune di confronto (verbale M-COM-2, M-COM-2,5, offerta M-COM-4)
  finestraModifiche(r, M, nota){
    const punt = M.filter(m => m.punteggiatura), altre = M.filter(m => !m.punteggiatura);
    this._mod = M;
    const corto = t => U.esc((t || '—').length > 600 ? t.slice(0, 600) + '…' : (t || '—'));
    modale(`<h2>⤵ Modifiche fatte a mano nel Word</h2>
      <p class="cl-origine">🔄 Letto ora dal disco alle <b>${U.esc(r.letto || '')}</b> · ultimo salvataggio del Word: <b>${U.esc(r.salvato || '')}</b></p>
      ${r.apertoInWord ? '<p class="sem-rosso">⚠ Il documento è ancora aperto in Word: le modifiche non salvate non si vedono. Salvalo (⌘S) e premi di nuovo «Riprendi».</p>' : ''}
      <p class="cl-origine">${U.esc(r.file || '')} · ${M.length} differenze. ${nota || 'Le modifiche scelte diventano i testi di VinS e valgono anche per «Rifai il verbale», M-COM-2,5 e offerta. Il Word non viene toccato.'}</p>
      ${punt.length ? `<label class="interruttore rw-blocco"><input type="checkbox" id="rw-punt" checked> <b>Solo punteggiatura, accenti e spazi: ${punt.length}</b>
        <small class="cl-origine">${punt.map(m => U.esc(m.etichetta)).join(' · ')}</small></label>` : ''}
      ${altre.map((m, i) => `<div class="rw-mod ${m.prezzo ? 'rw-prezzo' : ''}"><label class="interruttore"><input type="checkbox" data-rw="${U.esc(m.tag)}" checked> <b>${m.prezzo ? '💶 ' : ''}${U.esc(m.etichetta)}</b></label>
        <div class="rw-due"><div><small>Prima (VinS)</small><p>${corto(m.prima)}</p></div><div><small>Ora (Word)</small><p>${corto(m.ora)}</p></div></div></div>`).join('')}
      <div class="azioni"><button class="b primario" onclick="Sopralluoghi.applicaWord()">✔ Applica le modifiche scelte</button>
        <button class="b" onclick="chiudiModale()">Annulla</button></div>`);
    return false;
  },
  async applicaWord(){
    const M = this._mod || [], tags = [];
    if((document.getElementById('rw-punt') || {}).checked) M.filter(m => m.punteggiatura).forEach(m => tags.push(m.tag));
    document.querySelectorAll('[data-rw]').forEach(x => x.checked && tags.push(x.dataset.rw));
    if(!tags.length) return avviso('Nessuna modifica scelta', 'err');
    const prezzi = M.filter(m => m.prezzo && tags.includes(m.tag));
    if(prezzi.length && !confirm('Stai riprendendo ' + prezzi.length + ' importi o quantità dal Word.\nAlbert è la fonte ufficiale: ricordati di correggerli anche lì.\n\nConfermi?')) return;
    const r = await this._applica(tags).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); if(r.sopralluogo) this.mostra(r.sopralluogo); if(this._dopo) this._dopo(r);
    avviso(r.applicate + ' modifiche riprese dal Word' + (r.nuova ? ': creata la versione v' + r.nuova + ' «modificata a mano»' : ': ora VinS è allineato'), 'ok');
  },

  async verbale(bt){
    if((this.sp.verbale || {}).esiste){                  // v3.51.0: prima di rifare, non perdere le correzioni fatte a mano
      const c = await API.post('/sopralluogo/word-confronto', {id:this.sp.id}).catch(() => ({}));
      if((c.modifiche || []).length){
        if(confirm('Nel Word ci sono ' + c.modifiche.length + ' modifiche fatte a mano non ancora riprese.\n\nOK = le vedo e le riprendo prima · Annulla = rifaccio il verbale da VinS (le correzioni del Word non entrano)')){
          return this.riprendiWord();
        }
      }
    }
    bt.disabled = true; bt.textContent = '📄 Creo il Word…';
    const r = await API.post('/sopralluogo/verbale', {id:this.sp.id}).catch(() => ({errore:'Server non raggiungibile'}));
    bt.disabled = false;
    if(r.errore) return avviso(r.errore, 'err');
    this.mostra(r.sopralluogo);
    avviso('Verbale salvato nella cartella del sopralluogo', 'ok');
  },

  async mcom25(bt){
    bt.disabled = true; bt.textContent = '✍ Creo l’M-COM-2,5…';
    const r = await API.post('/sopralluogo/mcom25', {id:this.sp.id}).catch(() => ({errore:'Server non raggiungibile'}));
    bt.disabled = false;
    if(r.errore) return avviso(r.errore, 'err');
    this.mostra(r.sopralluogo);
    avviso('M-COM-2,5 creato come nuova versione e aperto in Word: rivedilo e, se va bene, segnalo come approvato', 'ok');
  },

  async salva(campi){
    const r = await API.post('/sopralluogo/modifica', Object.assign({id:this.sp.id}, campi)).catch(() => ({errore:'Non salvato: server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    this.salvatoAlle = new Date().toTimeString().slice(0, 5);
    this.mostra(r.sopralluogo);
  },
  campoArea(k, v){ this.salva({area:{id:this.area, [k]:v}}); },
  foto(fid, campi){ this.salva({foto:Object.assign({fid}, campi)}); },
  nuovaArea(tipo){
    let nome = '';
    if(tipo === 'personalizzata'){ nome = prompt('Nome dell’area (es. Facciata cortile, Balconi lato mare)'); if(!nome) return; }
    const prima = new Set(this.sp.aree.map(a => a.id));
    this.salva({nuovaArea:tipo, nomeArea:nome}).then(() => { const n = this.sp.aree.find(a => !prima.has(a.id)); if(n){ this.area = n.id; this.mostra(this.sp); } });
  },
  togliArea(id){ if(confirm('Togliere quest’area dalla scheda?')) this.salva({togliArea:id}); },
  /* ---- galleria a tutto schermo: tutte le foto del sopralluogo in ordine di numero ---- */
  galleria(fid){
    const sp = this.sp; if(!sp || !sp.foto.length) return;
    this.gv = {i:Math.max(0, sp.foto.findIndex(f => f.fid === fid)), foto:sp.foto.slice()};
    let el = document.getElementById('sp-gal');
    if(!el){
      el = document.createElement('div'); el.id = 'sp-gal'; document.body.appendChild(el);
      // una dita (telefono): scorrimento orizzontale; due dita (trackpad): rotellina orizzontale
      let x0 = null, y0 = null;
      el.addEventListener('touchstart', e => { if(e.touches.length === 1){ x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; } else x0 = null; }, {passive:true});
      el.addEventListener('touchend', e => { if(x0 == null) return; const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0; x0 = null;
        if(Math.abs(dx) > 50 && Math.abs(dx) > 1.5 * Math.abs(dy)) this.galVai(dx < 0 ? 1 : -1); }, {passive:true});
      let acc = 0, blocco = 0;
      el.addEventListener('wheel', e => {
        if(Math.abs(e.deltaX) <= Math.abs(e.deltaY)) return;
        e.preventDefault();
        if(Date.now() < blocco) return;                      // un gesto = una foto
        acc += e.deltaX;
        if(Math.abs(acc) > 60){ this.galVai(acc > 0 ? 1 : -1); acc = 0; blocco = Date.now() + 450; }
      }, {passive:false});
      document.addEventListener('keydown', e => {
        if(!document.getElementById('sp-gal') || document.getElementById('sp-gal').hidden) return;
        if(e.key === 'ArrowRight') this.galVai(1);
        if(e.key === 'ArrowLeft') this.galVai(-1);
        if(e.key === 'Escape') this.galChiudi();
      });
    }
    el.hidden = false;
    document.body.style.overflow = 'hidden';
    this.galDisegna();
  },
  galImg(f, m){ return `/api/fabbricato/immagine?luogo=${encodeURIComponent(this.sp.luogoId)}&id=${f.fid}${m ? '&m=1' : ''}&v=${f.versione || 0}`; },
  galDisegna(){
    const g = this.gv, f = g.foto[g.i], el = document.getElementById('sp-gal');
    const a = this.sp.aree.find(x => x.id === f.area) || {}, cat = this.catalogo.find(c => c.tipo === a.tipo) || {voci:[]};
    const voce = (cat.voci.find(v => v.id === f.voce) || {}).testo || '';
    el.innerHTML = `<div class="gal-testa"><b>${g.i + 1} / ${g.foto.length}</b>
        <span class="gal-nome" title="${U.esc(f.nome)}">${U.esc(f.nome)}</span>
        <a class="gal-bt" href="${this.galImg(f)}" target="_blank" rel="noopener" title="Apri l’originale">⤢</a>
        <button class="gal-bt" onclick="Sopralluoghi.galChiudi()" title="Chiudi (Esc)">✕</button></div>
      <div class="gal-scena"><button class="gal-freccia" onclick="Sopralluoghi.galVai(-1)" ${g.i ? '' : 'disabled'}>‹</button>
        <img src="${this.galImg(f)}" alt="${U.esc(f.nome)}">
        <button class="gal-freccia" onclick="Sopralluoghi.galVai(1)" ${g.i < g.foto.length - 1 ? '' : 'disabled'}>›</button></div>
      <div class="gal-info"><b>${U.esc(a.nome || '')}</b>${voce ? ' · ' + U.esc(voce) : ''}${f.didascalia ? ' · «' + U.esc(f.didascalia) + '»' : ''}
        · ${Math.round(f.byte / 1024)} KB${f.distanza != null ? ' · ' + f.distanza + ' m dal palazzo' : ''}${f.quando ? ' · scattata ' + U.esc(f.quando.replace('T', ' ').slice(0, 16)) : ''}
        ${f.nomeOriginale ? '<br><small>file originale: ' + U.esc(f.nomeOriginale) + '</small>' : ''}</div>
      <div class="gal-strip">${g.foto.map((x, k) => `<img src="${this.galImg(x, true)}" class="${k === g.i ? 'si' : ''}" onclick="Sopralluoghi.gv.i=${k};Sopralluoghi.galDisegna()" title="${U.esc(x.nome)}">`).join('')}</div>`;
    const si = el.querySelector('.gal-strip .si'); if(si) si.scrollIntoView({inline:'center', block:'nearest'});
    // la foto successiva si carica in anticipo
    const dopo = g.foto[g.i + 1]; if(dopo){ const pre = new Image(); pre.src = this.galImg(dopo); }
  },
  galVai(n){ const g = this.gv; if(!g) return; const k = g.i + n; if(k < 0 || k >= g.foto.length) return; g.i = k; this.galDisegna(); },
  galChiudi(){ const el = document.getElementById('sp-gal'); if(el){ el.hidden = true; el.innerHTML = ''; } document.body.style.overflow = ''; this.gv = null; },

  /* rotazione: le frecce girano l'anteprima, OK la scrive nel file */
  giri:{},
  ruota(fid, g){
    this.giri[fid] = ((this.giri[fid] || 0) + g + 360) % 360;
    const im = document.getElementById('spi-' + fid), ok = document.getElementById('spok-' + fid);
    if(im) im.style.transform = 'rotate(' + this.giri[fid] + 'deg)';
    if(ok){ ok.style.display = this.giri[fid] ? '' : 'none'; ok.textContent = 'OK ' + this.giri[fid] + '°'; }
    // si salva da sola dopo un attimo senza tocchi: OK serve solo a non aspettare
    this.tGiri = this.tGiri || {};
    clearTimeout(this.tGiri[fid]);
    if(this.giri[fid]) this.tGiri[fid] = setTimeout(() => { const b = document.getElementById('spok-' + fid); if(b) this.salvaRotazione(fid, b); }, 1800);
  },
  async salvaRotazione(fid, bt){
    if(this.tGiri) clearTimeout(this.tGiri[fid]);
    const g = this.giri[fid] || 0; if(!g || bt.disabled) return;
    bt.disabled = true; bt.textContent = 'salvo…';
    const r = await API.post('/sopralluogo/ruota', {id:this.sp.id, fid, gradi:g}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore){ bt.disabled = false; bt.textContent = 'OK'; return avviso(r.errore, 'err'); }
    delete this.giri[fid];
    // se nel frattempo si sta ruotando un'altra foto, non si ridisegna per non perdere l'anteprima
    if(Object.keys(this.giri).some(k => this.giri[k])){ this.sp = r.sopralluogo; const im = document.getElementById('spi-' + fid);
      if(im){ im.style.transform = ''; im.src = im.src.replace(/&v=\d+/, '&v=' + ((r.sopralluogo.foto.find(x => x.fid === fid) || {}).versione || 0)); }
      bt.disabled = false; bt.style.display = 'none'; }
    else this.mostra(r.sopralluogo);
    avviso('Foto ruotata e salvata', 'ok');
  },

  async sposta(fid, verso){
    const r = await API.post('/sopralluogo/sposta', {id:this.sp.id, fid, verso}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'errore');
    this.mostra(r.sopralluogo);
  },
  async raggruppa(){
    const a = this.sp.aree.find(x => x.id === this.area) || {};
    const senza = this.sp.foto.filter(f => f.area === a.id && !f.categoria).length;
    if(!confirm('Raggruppare per categoria le foto di «' + (a.nome || '') + '»?' + (senza ? '\n' + senza + ' foto senza categoria andranno in fondo.' : '') + '\nI file si rinumerano.')) return;
    const r = await API.post('/sopralluogo/raggruppa', {id:this.sp.id, area:this.area}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'errore');
    this.mostra(r.sopralluogo);
    avviso('Foto raggruppate per categoria e rinumerate', 'ok');
  },
  /* v3.95.0 — comandi su più foto insieme, sull'area visibile */
  scelte:new Set(),
  scelteArea(){ return [...document.querySelectorAll('#sp-griglia input[data-sc]:checked')].map(x => x.dataset.sc); },
  contaScelte(){ const n = document.getElementById('sp-multi-n'); if(n) n.textContent = this.scelteArea().length + ' selezionate'; },
  scegli(fid, si){ si ? this.scelte.add(fid) : this.scelte.delete(fid); this.contaScelte(); },
  scegliTutte(si){ document.querySelectorAll('#sp-griglia input[data-sc]').forEach(x => { x.checked = si; this.scegli(x.dataset.sc, si); }); },
  async scartaScelte(){
    const fids = this.scelteArea(); if(!fids.length) return avviso('Seleziona prima le foto', 'err');
    if(!confirm('Scartare ' + fids.length + ' foto? Vanno nella cartella _scartate, le altre si rinumerano.' + (this.sp.gemellaDi ? '\nEscono anche dalla pratica gemella: i file sono gli stessi.' : ''))) return;
    const r = await API.post('/sopralluogo/scarta', {id:this.sp.id, fids}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    this.scelte.clear(); this.mostra(r.sopralluogo); avviso(fids.length + ' foto scartate', 'ok');
  },
  async ruotaScelte(gradi){
    const fids = this.scelteArea(); if(!fids.length) return avviso('Seleziona prima le foto', 'err');
    let r = null; avviso('Ruoto ' + fids.length + ' foto…');
    for(const fid of fids){ r = await API.post('/sopralluogo/ruota', {id:this.sp.id, fid, gradi}).catch(() => ({errore:'Server non raggiungibile'})); if(r.errore) return avviso(r.errore, 'err'); }
    this.mostra(r.sopralluogo); avviso('Foto ruotate e salvate', 'ok');
  },
  async fotoScelte(campo, valore){
    if(valore === '__') return;
    const fids = this.scelteArea(); if(!fids.length){ this.mostra(this.sp); return avviso('Seleziona prima le foto', 'err'); }
    for(const fid of fids) await this.salva({foto:{fid, [campo]:valore}});
    this.scelte.clear(); this.mostra(this.sp); avviso(fids.length + ' foto aggiornate', 'ok');
  },
  async scarta(fid){
    if(!confirm('Scartare la foto? Va nella cartella _scartate, le altre si rinumerano.')) return;
    const r = await API.post('/sopralluogo/scarta', {id:this.sp.id, fid}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    this.mostra(r.sopralluogo);
  },

  chiudiCantiere(){
    const r = this.sp.riepilogo;
    if(r.senzaFoto.length && !confirm('Aree senza foto: ' + r.senzaFoto.join(', ') + '.\nChiudo lo stesso il lavoro in cantiere?')) return;
    this.salva({stato:'da_rifinire', fine:this.sp.fine || new Date().toTimeString().slice(0, 5)});
  },

  notaVocale(){
    const sp = this.sp;
    NoteVocali.nuova({clienteId:sp.clienteId, luogoId:sp.luogoId, sopralluogoId:sp.id, tipo:'sopralluogo', agendaId:sp.agendaId});
  },

  async noteVocali(){
    const box = document.getElementById('sp-vocali'); if(!box) return;
    let n = [];
    try { const tutte = (await API.get('/note-vocali')).note || []; NoteVocali.note = tutte; n = tutte.filter(x => x.sopralluogoId === this.sp.id); } catch(e){}
    box.innerHTML = n.length ? '<h3>Note vocali</h3>' + n.map(x => `<div class="nv-carta" onclick="NoteVocali.apri('${x.id}')">
      <div class="nv-carta-testa">🎙 <b>${U.esc(x.titolo || 'Nota delle ' + x.ora)}</b><small>${U.esc(x.ora)}</small></div>
      ${x.analisi && x.analisi.sintesi ? '<p>' + U.esc(x.analisi.sintesi.slice(0, 220)) + '</p>' : ''}</div>`).join('') : '';
  },

  /* ------------------------------------------------ caricamento foto, una alla volta */
  attivaTrascina(){
    const z = document.getElementById('sp-zona'); if(!z) return;
    ['dragenter', 'dragover'].forEach(ev => z.addEventListener(ev, e => { e.preventDefault(); z.classList.add('sopra'); }));
    ['dragleave', 'drop'].forEach(ev => z.addEventListener(ev, e => { e.preventDefault(); z.classList.remove('sopra'); }));
    z.addEventListener('drop', e => this.aggiungi(e.dataTransfer.files));
    this.attivaRiordino();
  },

  /* trascina e rilascia fra le miniature: la foto va prima (metà sinistra) o dopo (metà destra) di quella su cui la lasci */
  attivaRiordino(){
    const g = document.getElementById('sp-griglia'); if(!g) return;
    let presa = null;
    const pulisci = () => g.querySelectorAll('.sp-prima,.sp-dopo').forEach(x => x.classList.remove('sp-prima', 'sp-dopo'));
    g.querySelectorAll('figure[draggable]').forEach(fig => {
      fig.addEventListener('dragstart', e => { presa = fig.dataset.fid; fig.classList.add('sp-presa'); e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/x-sp-foto', presa); });
      fig.addEventListener('dragend', () => { fig.classList.remove('sp-presa'); pulisci(); presa = null; });
      fig.addEventListener('dragover', e => {
        if(!presa || fig.dataset.fid === presa) return;
        e.preventDefault(); e.stopPropagation();
        const r = fig.getBoundingClientRect(), dopo = e.clientX > r.left + r.width / 2;
        pulisci(); fig.classList.add(dopo ? 'sp-dopo' : 'sp-prima');
      });
      fig.addEventListener('drop', e => {
        if(!presa || fig.dataset.fid === presa) return;
        e.preventDefault(); e.stopPropagation();
        const r = fig.getBoundingClientRect(), dopo = e.clientX > r.left + r.width / 2;
        const ids = [...g.querySelectorAll('figure[draggable]')].map(x => x.dataset.fid).filter(x => x !== presa);
        ids.splice(ids.indexOf(fig.dataset.fid) + (dopo ? 1 : 0), 0, presa);
        pulisci(); this.ordina(ids);
      });
    });
  },
  async ordina(fids){
    const r = await API.post('/sopralluogo/ordina', {id:this.sp.id, area:this.area, fids}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'errore');
    this.mostra(r.sopralluogo);
    avviso('Foto spostata e rinumerata', 'ok');
  },
  aPosizione(fid){
    const ids = this.sp.foto.filter(f => f.area === this.area).map(f => f.fid), da = ids.indexOf(fid) + 1;
    const n = parseInt(prompt('Sposta la foto dalla posizione ' + da + ' alla posizione (1–' + ids.length + '):', da), 10);
    if(!n || n === da || n < 1 || n > ids.length) return;
    ids.splice(da - 1, 1); ids.splice(n - 1, 0, fid);
    this.ordina(ids);
  },

  // v3.55.0 — invio veloce: la foto si riduce sul telefono a 2560 px (JPEG 85%, ~0,5–1 MB invece di 5–8 MB).
  // È già più del verbale (che le porta sotto 1 MB). «Originali» (casella sopra le foto) manda il file intero.
  ORIGINALI: false,
  async leggiFoto(f){
    const comeDataUrl = b => new Promise((ok, ko) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = ko; r.readAsDataURL(b); });
    if(this.ORIGINALI || !window.createImageBitmap || /heic|heif/i.test(f.type + f.name) || f.size < 900000) return comeDataUrl(f);
    try {
      const bm = await createImageBitmap(f, {imageOrientation:'from-image'});
      const k = Math.min(1, 2560 / Math.max(bm.width, bm.height));
      const c = document.createElement('canvas'); c.width = Math.round(bm.width * k); c.height = Math.round(bm.height * k);
      c.getContext('2d').drawImage(bm, 0, 0, c.width, c.height); bm.close && bm.close();
      const b = await new Promise(ok => c.toBlob(ok, 'image/jpeg', 0.85));
      return b ? comeDataUrl(b) : comeDataUrl(f);
    } catch(e){ return comeDataUrl(f); }
  },
  riprovaFoto(){
    const f = this.falliti || []; this.falliti = [];
    if(!f.length) return;
    this.totali = f.length; this.fatte = 0; this.errori = 0;
    f.forEach(x => this.coda.push(Object.assign(x, {url:URL.createObjectURL(x.f)})));
    this.mostraCoda('riprovo'); this.scorri();
  },
  aggiungi(files, area, voce){
    area = area || this.area; voce = voce == null ? this.voce : voce;
    const lista = [...(files || [])].filter(f => /^image\//.test(f.type) || /\.(jpe?g|png|webp|tiff?|heic)$/i.test(f.name));
    if(!lista.length) return avviso('Nessuna foto tra i file scelti', 'err');
    if(!this.inCarico){ this.totali = 0; this.fatte = 0; this.errori = 0; }
    if(lista.length > 5) avviso('📱 ' + lista.length + ' foto: tieni lo schermo acceso e VinS in primo piano finché non finisce il caricamento', 'ok');
    lista.forEach(f => this.coda.push({f, sid:this.sp.id, area, voce, url:URL.createObjectURL(f)}));
    const nomeArea = (this.sp.aree.find(x => x.id === area) || {}).nome;
    if(area !== this.area) avviso(lista.length + ' foto → «' + nomeArea + '»', 'ok');
    this.totali += lista.length;
    this.mostraCoda('in coda');
    this.scorri();
  },

  mostraCoda(msg){
    const el = document.getElementById('sp-coda'); if(!el) return;
    if(!this.inCarico && !this.coda.length){ el.innerHTML = ''; return; }
    const pct = this.totali ? Math.round(100 * (this.fatte + this.errori) / this.totali) : 0;
    el.innerHTML = `<div class="sp-avanz"><i style="width:${pct}%"></i></div>
      <span class="nv-giro"></span> ${this.fatte + this.errori} di ${this.totali}${this.errori ? ' · ' + this.errori + ' non riuscite' : ''} · ${U.esc(msg || '')}
      <div class="sp-anteprime">${this.coda.slice(0, 24).map(x => `<img src="${x.url}" alt="">`).join('')}${this.coda.length > 24 ? '<span>+' + (this.coda.length - 24) + '</span>' : ''}</div>`;
  },

  async scorri(){
    if(this.inCarico) return;
    this.inCarico = true;
    let ultimo = null;
    const lavora = async () => { while(this.coda.length){
      const x = this.coda.shift();
      URL.revokeObjectURL(x.url);
      this.mostraCoda('Carico e ottimizzo ' + x.f.name);
      // v3.54.0: fino a 4 tentativi con pausa crescente (5G e Tailscale perdono a volte la connessione per qualche secondo);
      // le foto che non passano restano nell'elenco «da riprovare», non si perdono
      let fatto = false, ultimoErr = '';
      for(let t = 1; t <= 4 && !fatto; t++){
        try {
          if(t > 1){ this.mostraCoda('Rete instabile: riprovo ' + x.f.name + ' (' + t + '/4)…'); await new Promise(z => setTimeout(z, [0, 0, 3000, 8000, 15000][t])); }
          const dati = await this.leggiFoto(x.f);
          const ctl = new AbortController(), tm = setTimeout(() => ctl.abort(), 180000);
          const rr = await fetch('/api/sopralluogo/foto', {method:'POST', headers:{'Content-Type':'application/json'}, signal:ctl.signal,
            body:JSON.stringify({id:x.sid, area:x.area, voce:x.voce, nome:x.f.name, dati,
              quando:x.f.lastModified ? new Date(x.f.lastModified - new Date().getTimezoneOffset() * 6e4).toISOString().slice(0, 19) : ''})});
          clearTimeout(tm);
          const r = await rr.json();
          fatto = true;
          if(r.errore){ this.errori++; avviso(x.f.name + ': ' + r.errore, 'err'); }
          else { this.fatte++; if(r.doppione) avviso(x.f.name + ': già caricata', 'ok'); ultimo = r.sopralluogo; }
        } catch(e){ ultimoErr = e.name === 'AbortError' ? 'troppo lenta' : 'rete'; }
      }
      if(!fatto){ this.errori++; (this.falliti = this.falliti || []).push(x); }
      this.mostraCoda('');
    } };
    await Promise.all([lavora(), lavora()]);          // v3.55.0: due foto alla volta
    this.inCarico = false;
    if((this.falliti || []).length){
      const el = document.getElementById('sp-coda');
      if(el) el.insertAdjacentHTML('beforeend', `<div class="sem-rosso" style="margin-top:6px">✕ ${this.falliti.length} foto non caricate dopo 4 tentativi (rete).
        Tieni lo schermo acceso e VinS aperto, poi <button class="b piccolo primario" onclick="Sopralluoghi.riprovaFoto()">↻ Riprova le ${this.falliti.length} foto</button></div>`);
    }
    if(ultimo && this.sp && ultimo.id === this.sp.id) this.mostra(ultimo); else this.mostraCoda('');
    avviso(this.fatte + ' foto caricate e rinominate' + (this.errori ? ' · ' + this.errori + ' non riuscite' : ''), this.errori ? 'err' : 'ok');
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `
  .sp-indice{position:sticky;top:0;z-index:6;display:flex;flex-wrap:wrap;gap:6px;align-items:center;background:var(--fondo,#fff);padding:6px 0;border-bottom:1px solid #d6deee;margin:6px 0}
  .sp-uno{font-size:12.5px;color:#475569;display:inline-flex;gap:4px;align-items:center}
  details.sp-sez{border:1px solid #c8d3e6;border-radius:12px;margin:10px 0;background:#fff}
  details.sp-sez>summary{cursor:pointer;padding:11px 14px;font-weight:800;font-size:16px;list-style:none;display:flex;gap:8px;align-items:center;background:#eef3ff;border-radius:12px}
  details.sp-sez[open]>summary{border-bottom:1px solid #c8d3e6;border-radius:12px 12px 0 0}
  details.sp-sez>summary::before,details.sp-sub>summary::before{content:'▸';color:#0b2a6f;font-size:13px}
  details.sp-sez[open]>summary::before,details.sp-sub[open]>summary::before{content:'▾'}
  details.sp-sez>summary::-webkit-details-marker,details.sp-sub>summary::-webkit-details-marker{display:none}
  .sp-sez-b{background:#0b2a6f;color:#fff;border-radius:10px;padding:1px 8px;font-weight:600}
  .sp-sez-corpo{padding:10px 14px 14px}
  details.sp-sub{border:1px solid #dbe3f2;border-radius:10px;margin:8px 0;background:#fafcff}
  details.sp-sub>summary{cursor:pointer;padding:8px 12px;font-weight:700;list-style:none;display:flex;gap:6px;align-items:center}
  .sp-sub-corpo{padding:4px 12px 12px}.sp-sub-hint{margin:0 0 6px}
  .sp-grande{font-size:17px;padding:13px 22px}
  .sp-chip{display:inline-block;background:#eef2f7;border-radius:10px;padding:1px 8px;font-size:12.5px;margin:2px 2px 0 0}
  .nv-stato.sp-in_cantiere{background:#fee2e2;color:#991b1b}.nv-stato.sp-da_rifinire{background:#fef3c7;color:#92400e}.nv-stato.sp-chiusa{background:#dcfce7;color:#166534}
  .modale:has(.sp-nuovo){max-width:760px}
  .sp-aree-scelta{display:flex;flex-wrap:wrap;gap:6px 14px}
  .sp-luogo{display:flex;gap:8px;align-items:flex-start;border:1px solid var(--bordo);border-radius:10px;padding:8px 10px;margin:5px 0;cursor:pointer;background:#fff}
  .sp-luogo.si{border-color:var(--blu);background:#eef4ff}
  .sp-cambia{display:flex;gap:8px;flex-wrap:wrap;align-items:center}.sp-cambia select{flex:1 1 260px;max-width:520px}
  .sp-riprendi{margin-left:auto}
  .sp-box{flex:1 1 320px;display:flex;flex-direction:column;align-items:center;gap:4px;text-align:center;padding:26px 14px;border-radius:12px;background:#fafbfc;cursor:pointer}
  .sp-box:hover{background:#eef4ff}.sp-box b{font-size:17px;color:var(--blu)}.sp-box span{color:var(--tenue)}.sp-box small{color:var(--tenue);font-size:12px}
  .sp-box-ico{font-size:34px}
  .sp-avanz{height:8px;background:#eef2f7;border-radius:4px;overflow:hidden;margin:6px 0}.sp-avanz i{display:block;height:100%;background:#16a34a;transition:width .2s}
  .sp-anteprime{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}.sp-anteprime img{width:54px;height:54px;object-fit:cover;border-radius:6px;opacity:.75}
  .sp-anteprime span{align-self:center;color:var(--tenue)}
  .sp-riel{background:#fff;border:1px solid var(--bordo);border-radius:12px;padding:10px 14px;margin-top:8px}
  .sp-riel-area{border-left:3px solid var(--giallo,#f5d000);padding:6px 10px;margin:8px 0;background:#fafbfc}
  .sp-riel-area small{color:var(--tenue)}.sp-riel-area button{margin-top:6px}
  .sp-mancano li{color:#b45309}
  #sp-gal{position:fixed;inset:0;z-index:3000;background:#0b1220;color:#e5e7eb;display:flex;flex-direction:column;touch-action:pan-y}
  #sp-gal[hidden]{display:none}
  .gal-testa{display:flex;gap:12px;align-items:center;padding:10px 14px;font-size:14px}
  .gal-nome{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-family:ui-monospace,Menlo,monospace;font-size:13px;color:#fde68a}
  .gal-bt{background:#ffffff1a;border:0;color:#fff;font-size:18px;width:38px;height:38px;border-radius:10px;cursor:pointer;display:flex;align-items:center;justify-content:center;text-decoration:none}
  .gal-scena{flex:1;min-height:0;display:flex;align-items:center;gap:8px;padding:0 8px}
  .gal-scena img{flex:1;min-width:0;max-height:100%;height:100%;object-fit:contain;user-select:none;-webkit-user-drag:none}
  .gal-freccia{background:#ffffff1a;border:0;color:#fff;font-size:34px;width:48px;height:80px;border-radius:12px;cursor:pointer}
  .gal-freccia:disabled{opacity:.2}
  .gal-info{padding:8px 16px;font-size:13.5px;text-align:center}.gal-info small{color:#9ca3af}
  .gal-strip{display:flex;gap:6px;overflow-x:auto;padding:8px 12px 12px}
  .gal-strip img{height:58px;width:58px;object-fit:cover;border-radius:6px;opacity:.55;cursor:pointer;flex:none;border:2px solid transparent}
  .gal-strip img.si{opacity:1;border-color:#facc15}
  @media(max-width:700px){.gal-freccia{display:none}.gal-scena{padding:0}}
  .sp-interr{display:inline-flex;gap:6px;align-items:center;border:1px solid var(--bordo);border-radius:16px;padding:5px 12px;cursor:pointer;background:#fff;font-size:14px}
  .sp-interr.on{background:#e0f2fe;border-color:#0284c7;font-weight:700}
  .sp-aerea{border:1px solid #7dd3fc;background:#f0f9ff;border-radius:12px;padding:10px 14px;margin:0 0 12px}
  .sp-aerea-riga{display:flex;gap:10px;align-items:center;justify-content:space-between;flex-wrap:wrap;border-top:1px dashed #bae6fd;padding:8px 0}
  .sp-aerea-riga .b{margin-top:4px}
  .sp-salvato{font-size:12.5px;color:#15803d;background:#dcfce7;border-radius:12px;padding:3px 10px}
  .sp-dom{background:#fff;border:1px solid var(--bordo);border-radius:12px;padding:6px 14px;margin-top:8px}
  .sp-dom-sez{border-bottom:1px solid var(--bordo);padding:8px 0}.sp-dom-sez:last-child{border:0}
  .sp-dom-q{display:grid;grid-template-columns:1fr minmax(160px,38%);gap:10px;align-items:start;padding:6px 0 6px 10px;font-size:14px}
  .sp-dom-q input,.sp-dom-q select{width:100%;box-sizing:border-box}
  .sp-dom-ok{padding:4px 0 4px 10px;font-size:13px;color:var(--tenue)}.sp-dom-ok span{color:#1f4eb4}
  .sp-prev{background:#fff;border:2px solid var(--blu);border-radius:14px;padding:12px 16px}
  .sp-sem{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px}.sp-sem div{font-size:13px;border-radius:10px;padding:3px 10px}
  .sem-verde{background:#dcfce7;color:#166534}.sem-giallo{background:#fef3c7;color:#92400e}.sem-rosso{background:#fee2e2;color:#991b1b}
  .sp-fasc ul{margin:4px 0;padding-left:0;list-style:none;max-height:180px;overflow:auto;font-size:13px}.sp-fasc li{padding:2px 0}
  .sp-cicli{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:6px}
  .sp-gruppo{grid-column:1/-1;border:1px solid var(--bordo,#c8d3e6);border-radius:10px;background:#f6f9ff}
  .sp-gruppo>summary{cursor:pointer;padding:9px 12px;font-weight:700;list-style:none}
  .sp-gruppo>summary::before{content:'▸ ';color:#0b2a6f}.sp-gruppo[open]>summary::before{content:'▾ '}
  .sp-gruppo-lista{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:6px;padding:0 10px 10px}
  .sp-ciclo{display:flex;gap:8px;align-items:center;flex-wrap:wrap;border:1px solid var(--bordo);border-radius:10px;padding:6px 10px;cursor:pointer;font-size:13.5px}
  .sp-ciclo.si{background:#eef4ff;border-color:var(--blu)}.sp-ciclo span{flex:1 1 200px}.sp-q{flex:1 1 100%;font-size:13px}
  .sp-comm input{width:100%;min-width:90px;box-sizing:border-box;font-size:13px}
  @media(max-width:700px){.sp-dom-q{grid-template-columns:1fr}}
  .m2{background:#fff;border:1px solid var(--bordo);border-radius:12px;padding:12px 14px;margin-top:8px}
  .m2-caselle>div{display:flex;flex-wrap:wrap;gap:6px 14px}
  .modale:has(.m2-prop){max-width:820px}
  .m2-riga{display:flex;gap:10px;align-items:flex-start;border-bottom:1px solid var(--bordo);padding:8px 0}
  .m2-riga.uguale{opacity:.55}.m2-nuovo{white-space:pre-wrap;margin:3px 0}.m2-vecchio{color:#b45309;font-size:13px}
  .sp-crea{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:6px 0}.sp-crea select{width:auto}
  .sp-google{width:100%}.sp-g{display:block;width:100%;text-align:left;border:1px solid var(--bordo);background:#fff;border-radius:10px;padding:8px 10px;margin:5px 0;font:inherit;cursor:pointer}
  .sp-g:hover{border-color:var(--blu);background:#eef4ff}.sp-g-avv{display:block;color:#b45309}
  .sp-barra{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:8px 0 14px}
  .sp-barra select{width:auto}
  .sp-schede{display:flex;flex-wrap:wrap;gap:6px;border-bottom:2px solid var(--bordo);padding-bottom:8px;margin-bottom:10px}
  .sp-schede button{border:1px solid var(--bordo);background:#fff;border-radius:18px;padding:8px 14px;font:inherit;cursor:pointer}
  .sp-schede button.si{background:var(--blu);color:#fff;border-color:var(--blu)}
  .sp-schede button small{opacity:.7;margin-left:4px}.sp-schede select{width:auto}
  .sp-area{background:#fff;border:1px solid var(--bordo);border-radius:12px;padding:12px 14px}
  .sp-largo{grid-column:span 2}
  .sp-rv{display:flex;gap:6px;align-items:center;flex-wrap:wrap;border:1px solid var(--bordo);background:#fafbfc;border-radius:10px;padding:5px 8px;margin:5px 0}
  .sp-rv.fatta{background:#ecfdf5;border-color:#86efac}.sp-rv.si{outline:2px solid var(--blu)}
  .sp-rv-nome{flex:1 1 220px;text-align:left;border:0;background:none;font:inherit;font-size:13.5px;cursor:pointer;padding:4px 2px}
  .sp-rv-min{display:flex;gap:3px}.sp-rv-min img{width:34px;height:34px;object-fit:cover;border-radius:5px;cursor:pointer}
  .sp-rv .b{margin:0}.sp-rv label.b{cursor:pointer}
  .sp-aerea-blocco{border-top:1px dashed #bae6fd;padding:8px 0}
  .sp-voci{margin:8px 0}.sp-voci button{border:1px solid var(--bordo);background:#fafbfc;border-radius:14px;padding:6px 11px;margin:4px 4px 0 0;font:inherit;font-size:13.5px;cursor:pointer;text-align:left}
  .sp-voci button.fatta{background:#ecfdf5;border-color:#86efac}.sp-voci button.si{outline:2px solid var(--blu);background:#eef4ff}
  .sp-carica{display:flex;flex-wrap:wrap;gap:8px;align-items:center;border:2px dashed var(--bordo);border-radius:12px;padding:12px;margin:10px 0}
  .sp-carica.sopra{border-color:var(--blu);background:#eef4ff}.sp-carica label{cursor:pointer}
  .sp-coda{width:100%;font-size:13.5px;color:var(--tenue)}
  .sp-griglia{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px;margin:10px 0}
  .sp-griglia figure{margin:0;border:1px solid var(--bordo);border-radius:10px;overflow:hidden;background:#fafbfc}
  .sp-griglia img{width:100%;aspect-ratio:4/3;object-fit:cover;display:block}
  .sp-griglia figcaption{padding:6px 8px;font-size:12.5px}
  .sp-griglia .sp-foto{display:flex;align-items:center;justify-content:center;aspect-ratio:1;overflow:hidden;background:#1f2937}
  .sp-griglia .sp-foto img{width:100%;height:100%;aspect-ratio:auto;object-fit:contain;transition:transform .25s}
  .sp-ruota{display:flex;gap:6px;padding:6px 8px 0}.sp-ruota .b[disabled]{opacity:.3}.sp-ordina{display:flex;gap:10px;align-items:center;margin:10px 0}.sp-cat{width:100%;margin:4px 0}.sp-griglia figure[draggable]{cursor:grab}.sp-griglia figure.sp-presa{opacity:.4}.sp-griglia figure.sp-prima{box-shadow:-5px 0 0 #f5c400}.sp-griglia figure.sp-dopo{box-shadow:5px 0 0 #f5c400}.sp-num{cursor:pointer;text-decoration:underline dotted}.sp-cat.si{background:#fff7cc;font-weight:600}.sp-ruota .b{flex:1;justify-content:center;font-size:16px;padding:4px 0}
  .sp-griglia figcaption small{display:block;color:var(--tenue);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .sp-griglia figcaption input,.sp-griglia figcaption select{width:100%;font-size:12.5px;margin-top:4px;box-sizing:border-box}
  @media(max-width:700px){.sp-largo{grid-column:auto}.sp-griglia{grid-template-columns:repeat(2,1fr)}}`;
  document.head.appendChild(st);
  // v3.88.0 — ricorda quali sezioni sono aperte; con «una alla volta» aprendone una si chiudono le altre; ristruttura quando arriva contenuto asincrono
  document.addEventListener('toggle', e => {
    const d = e.target; if(!d || !d.matches || !d.matches('details.sp-sez, details.sp-sub') || !d.dataset.k) return;
    Sopralluoghi.salvaSez(d.dataset.k, d.open);
    if(d.open && d.classList.contains('sp-sez') && localStorage.getItem('vins.sp.uno') === '1')
      document.querySelectorAll('.sp details.sp-sez[open]').forEach(x => { if(x !== d) x.open = false; });
  }, true);
  let tt = null;
  new MutationObserver(() => { clearTimeout(tt); tt = setTimeout(() => { try { Sopralluoghi.struttura(); } catch(e){} }, 60); }).observe(document.body, {childList:true, subtree:true});
})();
