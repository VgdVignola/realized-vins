/* Nucleo — comunicazione col backend, stato condiviso, regole del mansionario */

/* v3.5 fase 7 — salvataggio dei clienti «a pezzi»: si ricorda com'era ogni scheda quando è arrivata dal server e,
   quando una pagina salva l'elenco intero, al server vanno SOLO le schede cambiate, nuove o tolte.
   Così una pagina vecchia rimasta aperta non riscrive più le schede cambiate altrove. */
const FotoClienti = {
  m:null,
  prendi(lista){ this.m = new Map((lista || []).map(c => [c.id, JSON.stringify(c)])); },
  diff(lista){
    const mod = [], visti = new Set();
    (lista || []).forEach(c => { visti.add(c.id); const j = JSON.stringify(c); if(this.m.get(c.id) !== j) mod.push(c); });
    const via = [...this.m.keys()].filter(id => !visti.has(id));
    return {mod, via};
  },
};
const API = {
  async get(rotta){
    const r = await fetch('/api' + rotta, {headers:{'Accept':'application/json'}});
    const j = await r.json();
    if(rotta === '/clienti' && j && Array.isArray(j.clienti)) FotoClienti.prendi(j.clienti);
    return j;
  },
  async post(rotta, corpo){
    if(rotta === '/clienti' && corpo && Array.isArray(corpo.clienti) && FotoClienti.m){
      const {mod, via} = FotoClienti.diff(corpo.clienti);
      if(!mod.length && !via.length) return {ok:true, totale:corpo.clienti.length, invariato:true};
      const r = await fetch('/api/clienti', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({parziale:true, modifiche:mod, elimina:via})});
      const j = await r.json();
      if(j && !j.errore){ mod.forEach(c => FotoClienti.m.set(c.id, JSON.stringify(c))); via.forEach(id => FotoClienti.m.delete(id)); }
      return j;
    }
    const r = await fetch('/api' + rotta, {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify(corpo || {})});
    return r.json();
  }
};

const STATO = {
  online:false, chiavi:{}, pdf:false, cartelle:{},
  config:{profilo:{}}, clienti:[], attivita:{settimane:{}, incassi:[]}, proposte:[],
  modelli:{gemini:[], nvidia:[]}
};

/* ------------------------------------------------------------ utilita' */
const U = {
  euro(n){
    n = Number(n) || 0;
    return n.toLocaleString('it-IT', {style:'currency', currency:'EUR',
      minimumFractionDigits:0, maximumFractionDigits:0, useGrouping:'always'});
  },
  euro2(n){
    n = Number(n) || 0;
    return n.toLocaleString('it-IT', {style:'currency', currency:'EUR',
      useGrouping:'always'});
  },
  data(d){
    if(!d) return '—';
    const x = new Date(d);
    return isNaN(x) ? '—' : x.toLocaleDateString('it-IT',
      {day:'2-digit', month:'short', year:'numeric'});
  },
  oggi(){ return new Date().toISOString().slice(0,10); },
  adesso(){   // data e ora locali leggibili, per i bolli tipo "immagine incollata il…"
    return new Date().toLocaleString('it-IT', {day:'2-digit', month:'2-digit', year:'numeric', hour:'2-digit', minute:'2-digit'});
  },
  giorniDa(d){
    if(!d) return null;
    return Math.floor((Date.now() - new Date(d).getTime()) / 86400000);
  },
  /* lunedi' della settimana, come chiave "2026-W36" */
  settimana(data){
    const d = data ? new Date(data) : new Date();
    const g = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()));
    const gs = g.getUTCDay() || 7;
    g.setUTCDate(g.getUTCDate() + 4 - gs);
    const inizio = new Date(Date.UTC(g.getUTCFullYear(), 0, 1));
    const n = Math.ceil((((g - inizio) / 86400000) + 1) / 7);
    return g.getUTCFullYear() + '-W' + String(n).padStart(2, '0');
  },
  settimanaPrec(chiave){
    const [a, s] = chiave.split('-W').map(Number);
    return s > 1 ? a + '-W' + String(s - 1).padStart(2, '0') : (a - 1) + '-W52';
  },
  esc(t){
    return String(t == null ? '' : t)
      .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
      .replace(/"/g,'&quot;');
  },
  id(){ return Date.now().toString(36) + Math.random().toString(36).slice(2,7); },
  scarica(nome, contenuto, tipo){
    const b = new Blob([contenuto], {type: tipo || 'text/plain;charset=utf-8'});
    const a = document.createElement('a');
    a.href = URL.createObjectURL(b); a.download = nome; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  },
  async copia(testo){
    try { await navigator.clipboard.writeText(testo); avviso('Copiato negli appunti','ok'); }
    catch(e){
      const t = document.createElement('textarea');
      t.value = testo; document.body.appendChild(t); t.select();
      document.execCommand('copy'); t.remove();
      avviso('Copiato negli appunti','ok');
    }
  },
  telPulito(t){
    let x = String(t || '').replace(/[^\d+]/g,'');
    if(x.startsWith('00')) x = '+' + x.slice(2);
    if(!x.startsWith('+')) x = '+39' + x.replace(/^0039/,'');
    return x.replace('+','');
  }
};

function avviso(testo, tipo){
  const d = document.createElement('div');
  d.className = 'toast ' + (tipo || '');
  d.textContent = testo;
  document.getElementById('brindisi').appendChild(d);
  setTimeout(() => { d.style.opacity = '0'; d.style.transition = 'opacity .3s';
                     setTimeout(() => d.remove(), 320); }, 3400);
}

function modale(html){
  const h = window._alChiudereModale; window._alChiudereModale = null;
  if(h) h();
  const v = document.getElementById('velo');
  document.getElementById('modale').innerHTML =
    '<button class="chiudi" onclick="chiudiModale()">×</button>' + html;
  v.classList.add('aperto');
}
function chiudiModale(){
  document.getElementById('velo').classList.remove('aperto');
  const h = window._alChiudereModale; window._alChiudereModale = null;
  if(h) h();
}
document.addEventListener('keydown', e => {
  if(e.key !== 'Escape') return;
  // Esc chiude prima la finestra in primo piano, poi i pannelli VgdV e piramide
  if(document.getElementById('velo').classList.contains('aperto')) return chiudiModale();
  if(typeof Assistente !== 'undefined' && Assistente.aperto) return Assistente.commuta();
  if(typeof Piramide !== 'undefined' && Piramide.aperto) Piramide.commuta();
});
document.addEventListener('click', e => {
  if(e.target.id === 'velo') chiudiModale();
});

/* ============================================================
   REGOLE DEL MANSIONARIO — la logica di dominio in un posto solo
   ============================================================ */
const REGOLE = {

  /* Cap. 5 — stati cliente in base alle delibere */
  /* stato scelto a mano (clic sull'etichetta) oppure calcolato dalle delibere */
  statoCliente(c){
    if(c.statoManuale && this.etichettaStato[c.statoManuale]) return c.statoManuale;
    return this.statoDaDelibere(c);
  },
  statoDaDelibere(c){
    const del = (c.delibere || []).slice().sort((a,b) =>
      new Date(b.data) - new Date(a.data));
    if(!del.length) return 'potenziale';
    const g = U.giorniDa(del[0].data);
    if(del.length >= 3 && g <= 120) return 'fidelizzato';   // delibera con continuita'
    if(g <= 120) return 'attivo';                            // entro 4 mesi
    if(g <= 180) return 'semiattivo';                        // sta per diventare inattivo
    return 'inattivo';                                       // oltre 4 mesi
  },
  // prima della delibera: potenziale → contattato → incontrato; dopo: le regole del Cap. 5
  ordineStati:['potenziale','contattato','incontrato','attivo','fidelizzato','semiattivo','inattivo','perso','non_valutabile'],
  etichettaStato:{potenziale:'Potenziale', contattato:'Contattato', incontrato:'Incontrato',
    inattivo:'Inattivo', semiattivo:'Semi-attivo', attivo:'Attivo', fidelizzato:'Fidelizzato', perso:'Non interessato', non_valutabile:'Non valutabile'},
  azioneStato:{
    potenziale:'Non ci conosce ancora: contattarlo e soprattutto incontrarlo.',
    contattato:'Ci ha sentito ma non ci ha ancora incontrato: fissare il primo appuntamento.',
    incontrato:'Ci conosce: seguirlo fino al primo sopralluogo e al primo preventivo.',
    non_valutabile:'Non valutabile (es. fuori area, dati insufficienti): il motivo è nella nota dello stato.',
    perso:'Per ora non interessato: annotare il motivo e ricontattarlo più avanti.',
    inattivo:'Non delibera da oltre 4 mesi. Contattarlo subito per capire le motivazioni e riattivarlo.',
    semiattivo:'Sta per diventare inattivo. Offerta dedicata sull’ultimo preventivo non deliberato.',
    attivo:'Mantenere vivo il rapporto: sentirlo ogni settimana, vederlo una volta al mese.',
    fidelizzato:'Chiedere la lista condomini e proporre lavori a cui non ha pensato.'
  },

  /* Cap. 6 — time-line della commessa */
  scadenze(dataRichiesta){
    if(!dataRichiesta) return [];
    const d = new Date(dataRichiesta);
    const piu = (h) => new Date(d.getTime() + h * 3600000);
    return [
      {cosa:'Contatto con il cliente', entro: piu(12),  regola:'entro 12 ore dalla richiesta'},
      {cosa:'Sopralluogo',             entro: piu(72),  regola:'entro 3 giorni dalla richiesta'},
      {cosa:'Preventivo consegnato',   entro: piu(240), regola:'entro 7 giorni dal sopralluogo'}
    ];
  },

  /* Cap. 6 — condizioni di pagamento per fascia di importo */
  /* v3.11.0 — dalla tabella aziendale (REGOLE.json → condizioni_pagamento, caricata all'avvio): condizione A della fascia.
     Le regole qui sotto restano solo come riserva se la tabella non è ancora arrivata. */
  _tabPag:null,
  pagamento(importo){
    const i = Number(importo) || 0;
    const t = this._tabPag;
    if(t && t.fasce){
      const f = t.fasce.find(x => i >= x.da - 0.005 && (x.a === null || i <= x.a + 0.005));
      if(f){
        const rate = f.A.split(/\s*\+\s*/).map(p => { const m = p.match(/^(\d+(?:[.,]\d+)?)\s*%\s*(.*)$/); return m ? {pct:+m[1].replace(',', '.'), voce:m[2]} : {pct:0, voce:p}; });
        return {documento: i > 20000 ? 'M-COM-5 Contratto d’appalto' : 'M-COM-4 Offerta economica + Conferma d’ordine', rate,
                nota:'Tabella aziendale delle condizioni di pagamento: A = ' + f.A + (f.B ? ' · B = ' + f.B : '') + (f.C ? ' · C = ' + f.C : '') + ' · oppure finanziamento.'};
      }
    }
    // fino a 10.000 €: condizione di base decisa da Vincenzo il 2026-09-23
    // (il mansionario per tutta la fascia sotto i 20K indica 30% + 70%)
    if(i <= 10000) return {
      documento:'M-COM-4 Offerta economica + Conferma d’ordine',
      rate:[{voce:'Acconto', pct:50},
            {voce:'Fine lavori', pct:50}],
      nota:'Fino a 10K: 50% di acconto e 50% a fine lavori (condizione di base). Conferma d’ordine ' +
           'compilata e firmata in ogni sua parte, con condizioni di pagamento per esteso.'
    };
    if(i < 20000) return {
      documento:'M-COM-4 Offerta economica + Conferma d’ordine',
      rate:[{voce:'Acconto all’inizio lavori', pct:30},
            {voce:'Saldo a fine lavori',       pct:70}],
      nota:'Delibera sotto i 20K: conferma d’ordine compilata e firmata in ogni sua parte, ' +
           'con dati condominio, codice fiscale e condizioni di pagamento per esteso.'
    };
    if(i <= 50000) return {
      documento:'M-COM-5 Contratto d’appalto',
      rate:[{voce:'Acconto prima inizio lavori', pct:30},
            {voce:'SAL intermedio al 50% dei lavori', pct:40},
            {voce:'Fine lavori', pct:20},
            {voce:'Saldo a 30 gg dal fine lavori', pct:10}],
      nota:'Da 20K a 50K: raggiunta la soglia del 70% con SAL intermedio e 30% a fine lavori, ' +
           'si può chiudere con il restante 10% a 30 gg. Contratto d’appalto obbligatorio, ' +
           'non modificabile, siglato in ogni pagina.'
    };
    if(i <= 101000) return {
      documento:'M-COM-5 Contratto d’appalto',
      rate:[{voce:'Acconto prima inizio lavori', pct:30},
            {voce:'SAL cadenzati durante i lavori', pct:30},
            {voce:'SAL secondo stato avanzamento', pct:15},
            {voce:'Fine lavori', pct:20},
            {voce:'Saldo a 30 gg dal fine lavori', pct:5}],
      nota:'Oltre 50K: acconto 30% prima dell’inizio, SAL cadenzati del 20-30%, ' +
           '20% a fine lavori e 5% di saldo a 30 gg dal fine lavori.'
    };
    return {
      documento:'M-COM-5 Contratto d’appalto + accordo Direzione Commerciale',
      rate:[{voce:'Acconto prima inizio lavori', pct:30},
            {voce:'Rateazione da concordare con la Direzione Commerciale', pct:70}],
      nota:'Oltre 101K: acconto del 30% e successiva rateazione concordata ' +
           'con la Direzione Commerciale. Non definire le rate da solo.'
    };
  },

  /* Cap. 12 — compenso sulla marginalita' lorda di commessa */
  compenso(deliberato, costi, livello){
    const d = Number(deliberato) || 0, c = Number(costi) || 0;
    const mlc = d - c;
    const pct = d > 0 ? mlc / d : 0;
    const sopra = pct > 0.55;
    const quota = livello === 'senior' ? (sopra ? 0.13 : 0.10)
                                       : (sopra ? 0.11 : 0.09);
    return {mlc, pctMlc: pct, quota, premio: mlc * quota, sopraSoglia: sopra};
  },

  /* Cap. 11 — dal netto desiderato al venduto necessario */
  budget(nettoDesiderato, livello){
    const prov = livello === 'senior' ? 0.13 : 0.11;
    const mlcNecessaria = 1.66 * (Number(nettoDesiderato) || 0) / prov;
    return {provvigione: prov, mlcNecessaria, vendutoStimato: mlcNecessaria / 0.60};
  },

  /* Cap. 9 — condizione operativa dal confronto fra due settimane */
  condizione(ora, prima){
    const somma = s => ['telefonateNuovi','incontriNuovi','incontriClienti',
                        'ispezioni','preventivi','chiusure']
      .reduce((t,k) => t + (Number((s || {})[k]) || 0), 0);
    const a = somma(ora), b = somma(prima);
    if(a === 0) return {tipo:'startup', nome:'Start up o invisibilità',
      testo:'Nessun sottoprodotto registrato: instaura le linee di comunicazione. ' +
            'Telefonate su nuovi e promo mail, il terminale corretto è l’amministratore.', icona:'0'};
    if(b === 0) return {tipo:'ritmo', nome:'Prima settimana misurata',
      testo:'Non c’è ancora una settimana precedente da confrontare. ' +
            'Registra i sottoprodotti anche la prossima settimana per leggere il trend.', icona:'~'};
    const var_ = (a - b) / b;
    if(var_ <= -0.30) return {tipo:'allarme', nome:'Allarme',
      testo:'Caduta marcata rispetto alla settimana scorsa. Aumenta produttività e visibilità, ' +
            'verifica gli sprechi di tempo e applica disciplina: i preventivi e gli ' +
            'appuntamenti si fanno costi quel che costi.', icona:'!'};
    if(var_ < -0.05) return {tipo:'rischio', nome:'Rischio',
      testo:'Le performance stanno calando. Chiediti: qual è l’azione di routine che ' +
            'ostacola la mia crescita? Cosa devo smettere di fare nel modo in cui lo sto facendo?', icona:'▽'};
    if(var_ > 0.40) return {tipo:'prosperita', nome:'Prosperità o abbondanza',
      testo:'Aumento improvviso e notevole. Economizza sulle azioni non determinanti, ' +
            'concentrati su nuove azioni della stessa natura e consolida ogni miglioramento.', icona:'★'};
    return {tipo:'ritmo', nome:'Ritmo desiderato',
      testo:'Miglioramento normale e lieve: non apportare cambiamenti di nessun genere ' +
            'al modo di operare. Continua a monitorare e prendi nota di cosa funziona.', icona:'✓'};
  },

  /* Cap. 4 e 10 — obiettivi settimanali di riferimento */
  obiettivi:{
    telefonateNuovi:{nome:'Telefonate su nuovi',   meta:40, fonte:'3 ore di telefonate, mar e gio'},
    appuntamentiNuovi:{nome:'Appuntamenti presi',  meta:10, fonte:'obiettivo 5 il martedì + 5 il giovedì'},
    incontriNuovi:{nome:'Incontri su nuovi',       meta:10, fonte:'obiettivo start: 10 incontri a settimana'},
    telefonateClienti:{nome:'Telefonate su clienti',meta:20, fonte:'ogni cliente attivo va sentito 1 volta a settimana'},
    incontriClienti:{nome:'Incontri su clienti',   meta:10, fonte:'2 incontri al giorno da agenda tipo'},
    richieste:{nome:'Richieste ottenute',          meta:10, fonte:'indotto, cantiere, eventi, point, web'},
    ispezioni:{nome:'Ispezioni / sopralluoghi',    meta:10, fonte:'2 sopralluoghi al giorno'},
    preventivi:{nome:'Preventivi consegnati',      meta:10, fonte:'2 preventivi al giorno — i famosi 10-10-10'},
    chiusure:{nome:'Chiusure',                     meta:3,  fonte:'conferme d’ordine ottenute'}
  },

  /* Cap. 1 — cicli di lavorazione, per proposte e preventivi */
  lavorazioni:[
    {id:'messa-sicurezza', nome:'Messa in sicurezza facciata', fasi:[
      'Controllo di stabilità della porzione di intonaco/c.a. eseguito tramite calate verticali con verifica della stabilità delle stesse: picchettatura, con annessa eventuale demolizione delle porzioni pericolanti e relativo trasporto e smaltimento del materiale di risulta alla pubblica discarica',
      'Spazzolatura (dove vi è la presenza) dei ferri di armatura',
      'Passivazione delle armature eseguita con Kerakoll tipo Geolite o in alternativa Kerakoll tipo Kerabuild Eco Steel P',
      'Applicazione a pennello di una boiacca formata da una parte di Kerakoll Geolite e una parte di acqua']},
    {id:'ripristino-tinteggio', nome:'Ripristino e decorazione con tinteggio', fasi:[
      'Controllo di stabilità della porzione di intonaco/c.a. tramite calate verticali: picchettatura, demolizione delle porzioni in CLS e/o intonaco pericolanti, trasporto e smaltimento alla pubblica discarica',
      'Spazzolatura dei ferri di armatura e passivazione con Kerakoll tipo Geolite o Kerabuild Eco Steel P',
      'Ricostruzione delle parti demolite mediante malta tixotropica premiscelata fibrorinforzata tipo Kerakoll Geolite (parti in CLS) o in alternativa Geocalce intonaco',
      'Applicazione di una mano di uniformante Kerakoll tipo Kerakover Eco Acrilex Fondo',
      'Tinteggiatura in scala di colore simile all’originale Kerakoll tipo Kerakover Eco Acrilex, Quarzite, Kompact (linea acrilici) o Kerakover Eco Silox (linea silossanici)']},
    {id:'rasatura-armata', nome:'Ripristino con rasatura armata e decorazione con tinteggio', fasi:[
      'Controllo di stabilità tramite calate verticali: picchettatura, demolizione delle porzioni pericolanti e smaltimento alla pubblica discarica',
      'Spazzolatura dei ferri di armatura e passivazione con Kerakoll tipo Geolite o Kerabuild Eco Steel P',
      'Ricostruzione delle parti demolite mediante malta tixotropica premiscelata fibrorinforzata tipo Kerakoll Geolite o Geocalce intonaco',
      'Applicazione di due mani di rasante tipo Kerakoll Rasobuild Eco Top con interposta rete Kerakoll Rinforzo V50',
      'Tinteggiatura in scala di colore simile all’originale (linea acrilici o silossanici)']},
    {id:'tonachino', nome:'Ripristino e decorazione con tonachino o graffiato', fasi:[
      'Controllo di stabilità tramite calate verticali: picchettatura, demolizione e smaltimento alla pubblica discarica',
      'Spazzolatura dei ferri di armatura e passivazione con Kerakoll tipo Geolite o Kerabuild Eco Steel P',
      'Ricostruzione delle parti demolite mediante malta tixotropica premiscelata fibrorinforzata',
      'Applicazione di una mano di fissativo Kerakoll tipo Kerakover Acrilex Fondo',
      'Realizzazione di finitura in graffiato mediante rivestimento Kerakoll fibrato organico minerale eco-compatibile, colorato in massa, a base di resine acriliche all’acqua e silossani idrofobizzanti tipo Kerakover Eco Kompact fine o medio']},
    {id:'cappotto', nome:'Ripristino e realizzazione cappotto isolamento termico', fasi:[
      'Controllo di stabilità tramite calate verticali: picchettatura, demolizione e smaltimento alla pubblica discarica',
      'Spazzolatura dei ferri di armatura e passivazione con Kerakoll tipo Geolite o Kerabuild Eco Steel P',
      'A demolizione ultimata, pulizia delle superfici per eliminare ogni residuo polveroso',
      'Ricostruzione mediante geomalta naturale strutturale traspirante certificata, eco-compatibile, a base di pura calce naturale e geolegante minerale tipo Kerakoll Geocalce',
      'Fornitura e posa di pannelli isolanti Kerakoll tipo Klima Air in polistirene espanso sinterizzato a vapore (EPS) per applicazione a cappotto esterno ETICS, conforme EN 13163 e ETAG004, spessore tra 6 e 12 cm, fissati con collanti e tasselli ad avvitamento',
      'Rasatura armata mediante due mani di rasante tipo Kerakoll KeraKlima Eco con interposta rete porta intonaco in fibra di vetro alcali resistente tipo Kerakoll Rinforzo V50',
      'Tinteggiatura in scala di colore simile all’originale',
      'Fornitura e posa di scossalina di raccordo in acciaio pre-verniciato T.D.M. tra la struttura del frontespizio e la nuova parete a cappotto']},
    {id:'impermeabilizzazione', nome:'Impermeabilizzazione a caldo', fasi:[
      'Trattamento a fiamma del vecchio strato di impermeabilizzazione',
      'Fornitura e posa in opera di doppio strato di guaina, di cui il secondo di tipo ardesiato']},
    {id:'personalizzata', nome:'Lavorazione personalizzata', fasi:[]}
  ],

  /* Cap. 1 — i vantaggi da usare in proposta e in assemblea */
  vantaggi:[
    'Nessun ponteggio: impegniamo solo la zona d’intervento, senza occupare l’intera facciata per mesi',
    'Iter più rapido: l’occupazione di suolo pubblico, dove prevista (anche solo la mantovana contro la caduta di calcinacci), si limita all’area d’intervento e a pochi giorni',
    'Totale accessibilità degli spazi esterni durante i lavori: balconi, terrazzi e giardini restano fruibili',
    'Nessun ostacolo all’illuminazione naturale: le finestre restano libere',
    'Eliminazione del rischio di intrusione in casa, tipico dei cantieri con ponteggio',
    'Ordine e pulizia nell’area di cantiere per tutta la durata dei lavori',
    'Costi abbattuti rispetto al ricambio nuovo',
    'Azienda certificata ISO 9001 e ISO 45001 (Bureau Veritas), operatori ultra specializzati e continuamente formati',
    'S.p.A. quotata in Borsa: esistiamo oggi ed esisteremo domani, anche per la garanzia'
  ]
};

/* v3.11.0 — tabella delle condizioni di pagamento per REGOLE.pagamento */
try { API.get('/regole').then(r => { REGOLE._tabPag = (r || {}).condizioni_pagamento || null; }).catch(() => {}); } catch(e){}
