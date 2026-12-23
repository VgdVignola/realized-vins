/* Router — unisce i moduli operativi e i capitoli del manuale */

let vistaCorrente = 'dashboard';
let indiceCapitolo = 0;

const VISTE = {
  oggi:             {titolo:'Oggi',                   render:() => Oggi.render()},
  messaggi:         {titolo:'Messaggi',               render:() => Messaggi.render()},
  bigliettini:      {titolo:'Bigliettini',            render:() => Card.render()},
  gesti:            {titolo:'Gesti sul telefono',     render:() => Gesti.render()},
  dashboard:        {titolo:'Dashboard',              render:() => Dashboard.render()},
  settimane:        {titolo:'Settimane',              render:() => Settimane.render()},   // v3.63.0   // v3.16.0
  agenda:           {titolo:'Agenda',                 render:() => Agenda.render()},
  vocali:           {titolo:'Note vocali',            render:() => NoteVocali.render()},
  info:             {titolo:'Info di lavoro',         render:() => InfoLavoro.render()},
  brain:            {titolo:'Brain',                  render:() => Brain.render()},
  voce:             {titolo:'Voce di VgdV',           render:() => Voce.render()},
  rubrica:          {titolo:'Rubrica',                render:() => Rubrica.render()},
  funnel:           {titolo:'Funnel',                 render:() => Funnel.render()},
  punti:            {titolo:'Punti aperti VinS',      render:() => PuntiAperti.render()},
  lavoro:           {titolo:'Sessione di lavoro',     render:() => Lavoro.render()},
  clienti:          {titolo:'Clienti',                render:() => Clienti.render()},
  comunicazioni:    {titolo:'Comunicazioni',           render:() => Comunicazioni.render()},
  proposte:         {titolo:'Proposte commerciali',   render:() => Proposte.render()},
  'proposta-editor':{titolo:'Proposta',               render:() => Proposte.editor()},
  locandine:        {titolo:'Materiale promozionale', render:() => Locandine.render()},
  stampabili:       {titolo:'Modelli stampabili',     render:() => Stampabili.render()},
  documenti:        {titolo:'Documenti',              render:() => Documenti.render()},
  collegamenti:     {titolo:'Collegamenti',            render:() => Collegamenti.render()},
  materiale:        {titolo:'Materiale Realized',     render:() => Realized.materiale()},
  mappacomuni:      {titolo:'Mappa dei Comuni',       render:() => MappaComuni.render()},
  diariorealized:   {titolo:'Diario Realized',       render:() => DiarioR.render()},
  chiedi:           {titolo:'Chiedi',                 render:() => Chiedi.render()},   // v2.50.0: un solo posto per le domande
  chiedienergia:    {titolo:'Chiedi · energia PA',    render:() => ChiediEnergia.render()},
  mansionario:      {titolo:'Mansionario',            render:() => Mansionario.render()},
  mansionariosez:   {titolo:'Mansionario · Sezione',          render:() => Mansionario.renderSezione()},
  mansionariobacheca:{titolo:'Mansionario · Bacheca',          render:() => Mansionario.renderBacheca()},
  mansionarioversioni:{titolo:'Mansionario · Versioni',        render:() => Mansionario.renderVersioni()},
  mansionariofaq:   {titolo:'Mansionario · FAQ',              render:() => Mansionario.renderFaq()},
  mansionarioappunti:{titolo:'Mansionario · Appunti e idee',  render:() => Mansionario.renderAppunti()},
  mansionariofonti: {titolo:'Mansionario · Fonti',            render:() => Mansionario.renderFonti()},
  mansionarioglossario:{titolo:'Mansionario · Glossario',     render:() => Mansionario.renderGlossario()},
  normativa:        {titolo:'Normativa · Fonti',             render:() => Normativa.render()},
  normativacerca:   {titolo:'Normativa · Cerca nei testi',   render:() => Normativa.renderCerca()},
  normativachiedi:  {titolo:'Normativa · Interpreta e cita', render:() => Normativa.renderChiedi()},
  monitoraggio:     {titolo:'Monitoraggio dati',      render:() => Monitoraggio.render()},
  comunimese:       {titolo:'Comuni del mese', render:() => ComuniMese.render()},
  modulifornitori:  {titolo:'Moduli fornitori · Compilazione moduli', render:() => '<iframe src="/moduli-fornitori.html" style="width:100%;height:calc(100vh - 170px);border:0;border-radius:10px;background:#fff"></iframe><p style="font-size:12px;margin-top:6px"><a href="/moduli-fornitori.html" target="_blank">Apri in una scheda a parte ↗</a></p>'},
  energia:          {titolo:'Energia',                render:() => EnergiaGare.render()},   // v2.48.0
  comparazioni:     {titolo:'Moduli fornitori · Comparazioni e preventivi', render:() => '<h1>⚖ Comparazioni e preventivi</h1><p><b>Sezione da attivare.</b> Qui arriveranno il confronto tra le offerte dei fornitori di energia e la preparazione dei preventivi per i Comuni.</p>'},
  mancanti:         {titolo:'Dati mancanti',          render:() => Monitoraggio.mancanti()},
  rubricacomuni:    {titolo:'Rubrica Comuni',         render:() => RubricaComuni.render()},
  pipeline:         {titolo:'Pipeline Comuni',        render:() => Realized.pipeline()},
  formazione:       {titolo:'Formazione',             render:() => Realized.formazione()},
  affiancamento:    {titolo:'Affiancamento',          render:() => Realized.affiancamento()},
  manutenzione:     {titolo:'Manutenzione file',      render:() => Manutenzione.render()},
  'com-giorno':     {titolo:'Comunicazioni del giorno', render:() => ComGiorno.render()},   // v3.65.0
  impostazioni:     {titolo:'Impostazioni',           render:() => Impostazioni.render()},
  salute:           {titolo:'Salute di VinS',         render:() => Salute.render()},
  uso:              {titolo:'Uso delle funzioni',     render:() => Uso.render()}
};

/* v2.48.0 — «Energia»: fatture (9003) e moduli; 9904, 9905 e 9906 sono voci principali della barra (v2.54.2) */
const EnergiaGare = {
  link(p){ return {9003:'/fatture/'}[p]; },   // v2.49.0: tutto passa dal 9903
  render(){
    const c = (href, ic, t, s, nuova) => `<a class="en-card" href="${href}" ${nuova ? 'target="_blank"' : ''}><span style="font-size:26px">${ic}</span><b>${t}</b><small>${s}</small></a>`;
    return `<h1>⚡ Energia</h1>
      <p class="occhiello">Fatture, confronto offerte e moduli dei fornitori. Radar gare ed Excel dei Comuni sono voci del menu a sinistra.</p>
      <div class="en-griglia">
        ${c(this.link(9003), '🧾', 'Fatture e confronto offerte', 'Carica le bollette, crea il modulo EE, confronta le offerte', true)}
        ${c('#modulifornitori', '🖊', 'Moduli fornitori', 'Compila i moduli dei fornitori per un Comune', false)}
      </div>`;
  }
};

const contenuto = document.getElementById('contenuto');
const briciole  = document.getElementById('briciole');
const navbt     = document.getElementById('navbt');
const CHIAVE_CHECK = 'guida-tc-check-v1';

/* ------------------------------------------------------------ riavvio server
   Dopo una modifica ai file .py il server va riletto da capo: prima si faceva
   dal terminale, ora dal pulsante in alto a destra. Il server si sostituisce da
   solo (os.execv) e questa pagina aspetta che torni a rispondere, poi si ricarica
   da sola cosi' anche il codice del browser e' quello nuovo. */
async function riavviaServer(bt){
  if(!confirm('Riavviare il server della dashboard?\n\nServe dopo una modifica al codice. '
      + 'Ci vogliono pochi secondi; il ponte WhatsApp resta collegato.')) return;
  const etichetta = bt ? bt.textContent : '';
  if(bt){ bt.disabled = true; bt.textContent = '⟳ Riavvio…'; }
  try { await API.post('/server/riavvia', {}); }
  catch(e){ /* la risposta puo' arrivare monca: il processo si sta gia' sostituendo */ }

  // il server torna su in un attimo, ma non subito: si prova per ~20 secondi
  for(let i = 0; i < 40; i++){
    await new Promise(r => setTimeout(r, 500));
    try {
      const r = await fetch('/api/stato', {cache:'no-store'});
      if(r.ok){
        if(bt) bt.textContent = '✓ Riavviato';
        avviso('Server riavviato: ricarico la pagina', 'ok');
        return setTimeout(() => location.reload(), 600);
      }
    } catch(e){ /* ancora giu': si riprova */ }
  }
  if(bt){ bt.disabled = false; bt.textContent = etichetta || '⟳ Riavvia server'; }
  avviso('Il server non è tornato su: controlla il terminale', 'err');
}

/* v2.53.0 — pagine unite (richiesta di Vincenzo 22/12/2026: «troppe schermate»). La prima vista di ogni gruppo è la voce del menu;
   le altre sono schede sopra la pagina. Gli indirizzi di prima (#rubricacomuni, #pipeline…) continuano a funzionare. */
const PAGINE_UNITE = [
  {viste:[['mappacomuni', '🗺 Mappa'], ['rubricacomuni', '📋 Elenco']], fuori:[['/excel/', '📊 Excel dei Comuni']]},
  {viste:[['comunimese', '🗂 Comuni del mese'], ['pipeline', '📈 Tutti i Comuni per fase']]},
  {viste:[['diariorealized', '📒 Appunti e azioni'], ['vocali', '🎙 Note vocali'], ['com-giorno', '📨 Messaggi e mail del giorno']]},
  // v2.63.0: secondo gruppo. Messaggi 1 voce, Sapere 3 (erano 12), Impostazioni 2 (erano 7). «nascoste» = pagine senza scheda propria.
  {viste:[['messaggi', '📤 Da inviare'], ['comunicazioni', '☎ Conversazioni e canali']]},
  {viste:[['mansionario', '🗺 Sezioni'], ['mansionariobacheca', '🗂 Bacheca'], ['mansionarioappunti', '📝 Appunti e idee'], ['mansionarioglossario', '📖 Glossario'], ['mansionariofonti', '⚖ Fonti'], ['mansionarioversioni', '🧊 Versioni']], nascoste:['mansionariosez', 'mansionariofaq']},
  {viste:[['chiedi', '💬 Fai una domanda'], ['normativa', '📚 Leggi e delibere']], fuori:[['/libreria/guida-mepa', '🛒 Procedure MePA']], nascoste:['normativacerca']},
  {viste:[['materiale', '📨 Materiale Realized'], ['stampabili', '🖨 Modelli stampabili'], ['formazione', '🎓 Formazione'], ['affiancamento', '🤝 Affiancamento']]},
  {viste:[['impostazioni', '🔑 Chiavi e motori'], ['collegamenti', '🔗 Bot, WhatsApp e mail']], fuori:[['/scheda-config.html', '🏛 Scheda dei Comuni']]},
  {viste:[['salute', '🩺 Salute e regole'], ['mancanti', '❓ Dati mancanti'], ['monitoraggio', '📡 Freschezza dei dati'], ['manutenzione', '🗜 Manutenzione file'], ['uso', '📊 Uso delle funzioni']]}
];
const paginaUnita = vista => PAGINE_UNITE.find(p => p.viste.some(([v]) => v === vista) || (p.nascoste || []).includes(vista));
const voceDelMenu = vista => { const p = paginaUnita(vista); return p ? p.viste[0][0] : vista; };
function disegnaSchedePagina(vista){
  const el = document.getElementById('schede-pagina'); if(!el) return;
  const p = paginaUnita(vista); el.hidden = !p; el.innerHTML = '';
  if(!p) return;
  p.viste.forEach(([v, t]) => {
    const a = document.createElement('a'); a.textContent = t; a.href = '#' + v; a.className = v === vista ? 'attiva' : '';
    if(v === vista) a.setAttribute('aria-current', 'page');
    apriLink(a, () => vaiA(v)); el.appendChild(a);
  });
  const att = el.querySelector('.attiva'); if(att) el.scrollLeft = att.offsetLeft - el.offsetLeft - 18;   // sul telefono la riga scorre: la scheda aperta resta in vista
  (p.fuori || []).forEach(([u, t]) => {
    const a = document.createElement('a'); a.textContent = t; a.href = u; a.target = '_blank'; a.rel = 'noopener'; a.className = 'fuori'; el.appendChild(a);
  });
}

/* ------------------------------------------------------------ navigazione */
async function vaiA(vista, ancora){
  // Realized: niente Contatti di EdiliziAcrobatica (condomini, amministratori, Capasso…): solo i Comuni
  if(vista === 'clienti') vista = (typeof Clienti !== 'undefined' && Clienti.modo === 'mappa') ? 'mappacomuni' : 'rubricacomuni';
  // v2.50.0: un solo «Chiedi» — i vecchi ingressi aprono la pagina unica sulla fonte giusta
  if((vista === 'chiedienergia' || vista === 'normativachiedi') && typeof Chiedi !== 'undefined'){ Chiedi.fonte = vista === 'normativachiedi' ? 'norme' : 'energia'; vista = 'chiedi'; }
  // v1.164.0: entrando in Agenda da un'altra sezione si apre sempre il calendario della settimana
  if(vista === 'agenda' && vistaCorrente !== 'agenda' && !ancora && typeof Agenda !== 'undefined'){ Agenda.vista = 'calendario'; Agenda.calScala = 'settimana'; }
  vistaCorrente = vista;
  disegnaSchedePagina(vista);
  if(typeof Uso !== 'undefined') Uso.conta('vista:' + vista);
  if(typeof Aiuto !== 'undefined') Aiuto.aggiorna(vista);

  if(VISTE[vista]){
    // v1.119.5: ridisegno della stessa vista dopo un'operazione (vaiA(vista, true)):
    // niente «Carico…», stessa posizione di scorrimento e mappe ferme sullo zoom di prima
    const stessa = ancora === true && contenuto.dataset.vista === vista;
    const scorri = stessa ? [window.scrollY, contenuto.scrollTop, (document.scrollingElement || {}).scrollTop] : null;
    if(stessa){ if(typeof Clienti !== 'undefined') Clienti._tieniVista = true; if(typeof ProspMappa !== 'undefined') ProspMappa._tieniVista = true; }
    navbt.style.display = 'none';
    briciole.textContent = VISTE[vista].titolo;
    aggiornaFinder(vista);
    if(!stessa) contenuto.innerHTML = '<p style="color:var(--tenue)">Carico…</p>';
    const html = await VISTE[vista].render();
    contenuto.innerHTML = html;
    contenuto.dataset.vista = vista;
    aggiornaFinder(vista); setTimeout(() => aggiornaFinder(vista), 800);
    if(scorri){ const rimetti = () => { window.scrollTo(0, scorri[0]); contenuto.scrollTop = scorri[1];
      if(document.scrollingElement) document.scrollingElement.scrollTop = scorri[2]; };
      rimetti(); requestAnimationFrame(rimetti); setTimeout(rimetti, 120); }
    if(vista === 'locandine') Locandine.aggiorna();
    if(vista === 'lavoro' && typeof Lavoro !== 'undefined') Lavoro.avvia();
    if(vista === 'dashboard') Dashboard.avvisoDocumenti();
    if(vista === 'prospetti' && Prospetti.vista === 'mappa' && typeof ProspMappa !== 'undefined') ProspMappa.disegna();
    if(vista === 'archivio'){
      const dl = document.getElementById('arch-clienti');
      if(dl) dl.innerHTML = (STATO.clienti||[]).map(c =>
        '<option value="' + U.esc(c.nome) + '">').join('');
    }
    if(vista === 'proposta-editor' && Proposte.bozza && Proposte.bozza.importo)
      Proposte.anteprima();
  } else {
    const i = CAPITOLI.findIndex(c => c.id === vista);
    if(i < 0) return vaiA('oggi');
    indiceCapitolo = i;
    renderCapitolo(i, ancora);
  }

  // v3.19.3 — area del menu: la voce principale resta evidenziata e sotto compaiono le sue pagine
  const voce = voceDelMenu(vista);   // v2.53.0: una scheda evidenzia la voce della sua pagina
  const voceArea = document.querySelector('#menu a.cap[data-vista="' + voce + '"][data-area]');
  document.body.dataset.area = voceArea ? voceArea.dataset.area : '';
  document.querySelectorAll('#menu a.cap.area').forEach(x => x.classList.toggle('area-aperta', x.dataset.area === document.body.dataset.area));
  document.querySelectorAll('#sidebar .cap').forEach(a => {
    a.classList.toggle('attivo',
      a.dataset.vista === voce || a.dataset.capitolo === vista);
  });
  document.body.classList.remove('menu');
  if(typeof Menu !== 'undefined') Menu.apriAttivo();
  if(location.hash.slice(1).split('~')[0] !== vista) location.hash = vista;
  if(!ancora) window.scrollTo({top:0});
}

function renderCapitolo(i, ancora){
  const c = CAPITOLI[i];
  navbt.style.display = 'flex';
  briciole.textContent = c.num + ' — ' + c.titolo;
  contenuto.innerHTML =
    '<h1><span class="cnum">' + (i + 1) + '</span>' + c.titolo + '</h1>' +
    '<p class="occhiello">' + c.occhiello + '</p>' + c.html +
    '<div class="pie"><span>Mansionario del Consulente Commerciale · revisione 29/10/2024</span>' +
    '<span>Capitolo ' + (i + 1) + ' di ' + CAPITOLI.length + '</span></div>';
  document.getElementById('prec').disabled = (i === 0);
  document.getElementById('succ').disabled = (i === CAPITOLI.length - 1);
  ripristinaCheck();
  if(ancora){
    const el = trovaTesto(ancora);
    if(el) return el.scrollIntoView({behavior:'smooth', block:'start'});
  }
  window.scrollTo({top:0});
}

function trovaTesto(frammento){
  const f = frammento.toLowerCase();
  for(const n of contenuto.querySelectorAll('h2,h3,p,li,td,summary'))
    if((n.textContent || '').toLowerCase().includes(f)) return n;
  return null;
}

/* -------------------------------------------------------------- checklist */
function leggiCheck(){
  try { return JSON.parse(localStorage.getItem(CHIAVE_CHECK) || '{}'); }
  catch(e){ return {}; }
}
function salvaCheck(s){
  try { localStorage.setItem(CHIAVE_CHECK, JSON.stringify(s)); } catch(e){}
}
const TOT_CHECK = CAPITOLI.reduce((n,c) =>
  n + ((c.html.match(/<label><input type="checkbox">/g) || []).length), 0);

function aggiornaAvanzamento(){
  const s = leggiCheck();
  let fatte = 0;
  Object.keys(s).forEach(k => fatte += (s[k] || []).filter(Boolean).length);
  document.getElementById('barra').style.width =
    TOT_CHECK ? (fatte / TOT_CHECK * 100) + '%' : '0%';
  document.getElementById('avanzN').textContent = fatte + ' di ' + TOT_CHECK;
}

function ripristinaCheck(){
  const s = leggiCheck();
  contenuto.querySelectorAll('.check').forEach(blocco => {
    const id = blocco.dataset.check;
    const salvate = s[id] || [];
    blocco.querySelectorAll('input[type=checkbox]').forEach((cb,k) => {
      cb.checked = !!salvate[k];
      cb.addEventListener('change', () => {
        const st = leggiCheck();
        const arr = st[id] || [];
        arr[k] = cb.checked; st[id] = arr;
        salvaCheck(st); aggiornaAvanzamento();
      });
    });
  });
  aggiornaAvanzamento();
}

/* ----------------------------------------------------------- ricerca menu */
function spoglia(html){
  const d = document.createElement('div'); d.innerHTML = html;
  return (d.textContent || '').replace(/\s+/g,' ');
}
const INDICE_TESTO = CAPITOLI.map(c => ({
  id:c.id, titolo:c.titolo, testo:spoglia(c.html + ' ' + c.occhiello + ' ' + c.titolo)}));

/* v1.162.0 — la casella del menu cerca negli STRUMENTI (sezioni del menu e funzioni di «Dove lo trovo?»),
   non nel manuale: sul manuale risponde VgdV, con l'ultima riga «Chiedi a VgdV». */
function cerca(q){
  const boxRis = document.getElementById('risultati');
  q = q.trim();
  if(q.length < 2){ boxRis.style.display = 'none'; boxRis.innerHTML = ''; return; }
  const p = Dove.parole(q).length ? Dove.parole(q) : [Dove.norm(q).trim()];
  const esiti = [];
  document.querySelectorAll('#nav a[data-vista], nav a[data-vista], .cap[data-vista]').forEach(a => {
    const v = a.dataset.vista, t = a.textContent.trim();
    if(!VISTE[v] || esiti.some(e => e.vista === v && !e.dove)) return;
    const n = Dove.punti(p, t + ' ' + (VISTE[v].titolo || '') + ' ' + v);
    if(n) esiti.push({n:n + 1, titolo:t, vista:v});
  });
  // v2.48.0: anche le pagine tolte dal menu si trovano cercando
  Object.entries(VISTE).forEach(([v, x]) => {
    if(esiti.some(e => e.vista === v)) return;
    const n = Dove.punti(p, (x.titolo || '') + ' ' + v);
    if(n) esiti.push({n, titolo:x.titolo, vista:v, dove:paginaUnita(v) ? 'scheda di «' + (VISTE[voceDelMenu(v)] || {}).titolo + '»' : 'pagina fuori dal menu'});
  });
  Dove.VOCI.forEach(x => { if(x.vista && !VISTE[x.vista]) return;   // v2.48.1: niente rimandi a pagine tolte
 const n = Dove.punti(p, x.q + ' ' + x.t); if(n) esiti.push({n, titolo:x.t, dove:x.dove, vista:x.vista, azione:x.azione}); });
  esiti.sort((a, b) => b.n - a.n);
  boxRis.innerHTML = '';
  esiti.slice(0, 12).forEach(e => {
    const a = document.createElement('a');
    a.className = 'rr';
    a.innerHTML = '<b>' + U.esc(e.titolo) + '</b>' + (e.dove ? '<br><small>' + U.esc(e.dove) + '</small>' : '');
    a.addEventListener('click', () => {
      if(e.vista) vaiA(e.vista);
      if(e.azione) setTimeout(e.azione, e.vista ? 300 : 0);
      document.getElementById('q').value = ''; boxRis.style.display = 'none';
    });
    boxRis.appendChild(a);
  });
  const v = document.createElement('a');
  v.className = 'rr';
  v.innerHTML = '<b>🤖 Chiedi a VgdV</b><br><small>' + (esiti.length ? 'domande sul manuale e su tutto il resto' : 'nessuno strumento con queste parole') + '</small>';
  v.addEventListener('click', () => {
    document.getElementById('q').value = ''; boxRis.style.display = 'none';
    Assistente.commuta(true);
    setTimeout(() => { const t = document.getElementById('assist-dom'); if(t){ t.value = q; t.focus(); } }, 150);
  });
  boxRis.appendChild(v);
  boxRis.style.display = 'block';
}

/* ------------------------------------------------------------------ avvio */
async function avviaStato(){
  const el = document.getElementById('statoserver');
  try {
    const s = await API.get('/stato');
    STATO.online = true; STATO.chiavi = s.chiavi; STATO.pdf = s.pdf;
    STATO.cartelle = s.cartelle;
    STATO.versione = s.versione; STATO.mansionario = s.mansionario || {};

    const vn = document.getElementById('versione-n');
    const vb = document.getElementById('versione');
    if(vn){
      vn.textContent = 'v' + (s.versione || '0.0.0');
      vb.querySelector('.punto').classList.remove('giu');
      vb.title = 'Versione ' + s.versione + ' — clic per lo storico. Tracciata con ' +
        (s.fonteVersione === 'VgdV_Log' ? 'VgdV_Log' : 'archivio locale') +
        (s.mansionario && s.mansionario.presente ?
          '\nMansionario caricato: ' + s.mansionario.sezioni + ' sezioni' :
          '\nMANSIONARIO.md non generato');
    }

    const c = [];
    if(s.chiavi.gemini) c.push('Gemini');
    if(s.chiavi.nvidia) c.push('NVIDIA');
    if(s.chiavi.apify)  c.push('Apify');
    el.innerHTML = '<span class="pallino on"></span>Backend attivo' +
      (s.mansionario && s.mansionario.presente ?
        '<br><span style="padding-left:13px">mansionario: ' +
        s.mansionario.sezioni + ' sezioni</span>' :
        '<br><span style="padding-left:13px;color:#e0705e">MANSIONARIO.md assente</span>') +
      (c.length ? '<br><span style="padding-left:13px">' + c.join(' · ') + '</span>' :
       '<br><span style="padding-left:13px">nessuna chiave configurata</span>');
  } catch(e){
    STATO.online = false;
    el.innerHTML = '<span class="pallino off"></span>Backend non raggiungibile<br>' +
      '<span style="padding-left:13px">avvia <code>server.py</code></span>';
  }
}

async function caricaDati(){
  if(!STATO.online) return;
  try {
    const [cl, at, pr, cf] = await Promise.all([
      API.get('/clienti'), API.get('/attivita'), API.get('/proposte'), API.get('/config')]);
    STATO.clienti = cl.clienti || [];
    STATO.attivita = at && at.settimane ? at : {settimane:{}, incassi:[]};
    STATO.proposte = pr.proposte || [];
    STATO.config = cf || {profilo:{}};
  } catch(e){ console.warn('Dati non caricati', e); }
}

function costruisciMenu(){
  const m = document.getElementById('menu-capitoli');
  m.innerHTML = '';
  CAPITOLI.forEach((c,i) => {
    const a = document.createElement('a');
    a.className = 'cap'; a.dataset.capitolo = c.id;
    a.innerHTML = '<span class="num">' + (i+1) + '</span><span>' + c.titolo + '</span>';
    a.href = '#' + c.id; apriLink(a, () => vaiA(c.id));
    m.appendChild(a);
  });
  document.querySelectorAll('#sidebar .cap[data-vista]').forEach(a => {
    a.href = '#' + a.dataset.vista; apriLink(a, () => vaiA(a.dataset.vista));
  });
}
/* v3.15.2 — le voci sono veri link (href «#vista»): tasto destro → «Apri in nuova scheda/finestra»;
   ⌘/Ctrl/Maiusc+clic e clic centrale lasciati al browser, il clic normale resta nella pagina */
function apriLink(a, fai){
  a.addEventListener('click', ev => {
    if(ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey || ev.button) return;
    ev.preventDefault(); fai();
  });
}
/* «#vista~sottoscheda» (es. #fidelizzazione~liste): apre direttamente la scheda interna */
const SOTTOSCHEDE = {
  fidelizzazione: s => { if(typeof Fidelizzazione !== 'undefined') Fidelizzazione.scheda = s; },
  guidato: id => { if(typeof Guidato !== 'undefined') Guidato.pendente = id; },   // v3.89.12: #guidato~SP-… apre VinSore sulla pratica
  sopralluoghi: id => setTimeout(() => { if(typeof Sopralluoghi !== 'undefined') Sopralluoghi.apri(id); }, 600),   // v3.64.8: #sopralluoghi~SP-… apre la pratica (anche in una scheda nuova)
};
function leggiHash(){
  const [v, sub] = decodeURIComponent(location.hash.slice(1)).split('~');
  if(sub && SOTTOSCHEDE[v]) SOTTOSCHEDE[v](sub);
  return v;
}

/* Barra a sinistra: gruppi che si chiudono e si aprono con un clic sul titolo.
   Lo stato resta nel browser; il gruppo della voce aperta si apre sempre da solo.
   Da chiuso, il titolo somma i contatori delle sue voci. */
const Menu = {
  CHIAVE: 'vins-menu-chiusi',
  chiusi(){
    let c; try { c = JSON.parse(localStorage.getItem(this.CHIAVE)); } catch(e){}
    if(!c) return ['manuale', 'archivio', 'impostazioni'];
    if(c.includes('altro') && !c.includes('v3193')) c = c.filter(x => x !== 'altro').concat(['archivio', 'impostazioni', 'v3193']);   // v3.19.3: i nuovi gruppi partono chiusi
    return c;
  },
  salva(el){ try { localStorage.setItem(this.CHIAVE, JSON.stringify(el)); } catch(e){} },
  imposta(id, chiuso){
    document.querySelectorAll('#menu [data-gruppo="' + id + '"]').forEach(x => x.classList.toggle('chiuso', chiuso));
  },
  avvia(){
    const ch = this.chiusi();
    document.querySelectorAll('#menu .gruppo.apribile').forEach(h => {
      const id = h.dataset.gruppo;
      this.imposta(id, ch.includes(id));
      h.title = 'Clic per chiudere o aprire il gruppo';
      h.addEventListener('click', () => {
        const el = this.chiusi(), ora = !el.includes(id);
        this.salva(ora ? el.concat(id) : el.filter(x => x !== id));
        this.imposta(id, ora);
      });
    });
  },
  apriAttivo(){
    const a = document.querySelector('#menu .cap.attivo');
    const g = a && a.closest('.gruppo-voci');
    if(g && g.classList.contains('chiuso')){
      this.imposta(g.dataset.gruppo, false);
      this.salva(this.chiusi().filter(x => x !== g.dataset.gruppo));
    }
  },
  riassumi(){
    document.querySelectorAll('#menu .gruppo-voci').forEach(g => {
      const h = document.querySelector('#menu .gruppo[data-gruppo="' + g.dataset.gruppo + '"] .g-badge');
      if(!h) return;
      const tot = [0, 0, 0, 0], col = ['', '', '', ''];
      g.querySelectorAll('.badge-quad').forEach(w => w.querySelectorAll('.bq').forEach((c, i) => {
        tot[i] += +c.textContent || 0; if(c.style.background) col[i] = c.style.background;
      }));
      h.innerHTML = tot.map((n, i) => n ? `<span class="bq" style="background:${col[i]}">${n}</span>` : '').join('');
    });
  }
};

(async function avvio(){
  costruisciMenu();
  Menu.avvia();
  if(typeof MenuOrdine !== 'undefined') MenuOrdine.avvia();   // v3.17.0 ordine del menu
  await avviaStato();
  await caricaDati();
  Agenda.avvia();   // i promemoria girano su qualsiasi schermata

  let t;
  document.getElementById('q').addEventListener('input', function(){
    clearTimeout(t); t = setTimeout(() => cerca(this.value), 180);
  });
  document.getElementById('q').addEventListener('keydown', function(e){
    if(e.key === 'Escape'){ this.value = ''; document.getElementById('risultati').style.display = 'none'; }
  });
  document.getElementById('prec').addEventListener('click',
    () => vaiA(CAPITOLI[Math.max(0, indiceCapitolo - 1)].id));
  document.getElementById('succ').addEventListener('click',
    () => vaiA(CAPITOLI[Math.min(CAPITOLI.length - 1, indiceCapitolo + 1)].id));
  document.getElementById('burger').addEventListener('click',
    () => document.body.classList.toggle('menu'));
  document.getElementById('apri-impostazioni').addEventListener('click',
    () => vaiA('impostazioni'));
  document.getElementById('azzera').addEventListener('click', () => {
    if(!confirm('Azzerare tutte le checklist del manuale?')) return;
    salvaCheck({});
    if(!VISTE[vistaCorrente]) ripristinaCheck(); else aggiornaAvanzamento();
  });
  document.addEventListener('keydown', e => {
    if(e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;
    if(!VISTE[vistaCorrente]){
      if(e.key === 'ArrowLeft')  vaiA(CAPITOLI[Math.max(0, indiceCapitolo - 1)].id);
      if(e.key === 'ArrowRight') vaiA(CAPITOLI[Math.min(CAPITOLI.length - 1, indiceCapitolo + 1)].id);
    }
    if(e.key === '/'){ e.preventDefault(); document.getElementById('q').focus(); }
  });

  Assistente.monta();
  if(typeof Piramide !== "undefined") Piramide.monta();
  Tour.monta();
  Comunicazioni.iniziaInterruttore();

  // l'indirizzo con l'ancora deve portare alla vista giusta anche a pagina gia' aperta
  window.addEventListener('hashchange', () => {
    const sub = location.hash.includes('~'), h = leggiHash();
    if(h && (h !== vistaCorrente || sub) &&
       (VISTE[h] || CAPITOLI.some(c => c.id === h))) vaiA(h);
  });

  aggiornaAvanzamento();
  setTimeout(() => { if(typeof Riporto !== 'undefined') Riporto.avvia(); }, 4000);   // v3.16.0: attività perse → oggi
  const iniziale = leggiHash();
  vaiA(iniziale && (VISTE[iniziale] || CAPITOLI.some(c => c.id === iniziale))
       ? iniziale : 'oggi');   // v2: si parte da «Oggi»
  // badge delle azioni da fare in barra laterale, e aggiornamento periodico
  if(typeof Azioni !== 'undefined'){
    Azioni.aggiornaBadge();
    setInterval(() => Azioni.aggiornaBadge(), 5 * 60 * 1000);
    /* v1.163.0 — se VgdV ha scritto in agenda o nel diario (da Telegram), ricarico i dati: così un salvataggio
       dal browser non cancella quello che è arrivato dal telefono */
    let scrittoVgdv = null;
    setInterval(async () => {
      try {
        const n = await API.get('/voce-vgdv/novita');
        if(scrittoVgdv !== null && n.scritto !== scrittoVgdv){
          if(typeof Agenda !== 'undefined' && Agenda.dati){ const f = await API.get('/agenda'); if(f && f.voci) Agenda.dati = Object.assign({}, Agenda.dati, f); }
          await caricaDati();
          if(['agenda', 'clienti', 'oggi'].includes(vistaCorrente)) vaiA(vistaCorrente);
          avviso('VgdV ha aggiornato agenda o note da Telegram', 'ok');
        }
        scrittoVgdv = n.scritto;
      } catch(e){}
    }, 15000);
  }
})();


/* v3.89.6 — «📂 Finder» sempre in alto: apre la cartella dell'elemento aperto (sopralluogo, offerta di un sopralluogo);
   dove non c'è una cartella il pulsante resta visibile ma spento, e il titolo dice perché */
function cartellaCorrente(vista){
  const sp = typeof Sopralluoghi !== 'undefined' ? Sopralluoghi.sp : null;
  if(!sp || !sp.cartella) return null;
  const base = sp.cartella.replace(/[\\/][^\\/]+$/, '');
  if(vista === 'sopralluoghi') return {percorso:sp.cartella, nome:'sopralluogo ' + sp.id};
  if(vista === 'preventivi' && typeof Offerte !== 'undefined' && Offerte.o && Offerte.o.sopralluogoId === sp.id) return {percorso:base + '/2_Preventivo', nome:'preventivo del sopralluogo ' + sp.id};
  if(vista === 'dimensiona' && typeof Dimensiona !== 'undefined' && Dimensiona.sid === sp.id) return {percorso:sp.cartella, nome:'sopralluogo ' + sp.id};
  return null;
}
function aggiornaFinder(vista){
  const b = document.getElementById('finder-bt'); if(!b) return;
  const c = cartellaCorrente(vista);
  b.disabled = !c; b.style.opacity = c ? '' : '.45';
  b.title = c ? 'Apre nel Finder la cartella: ' + c.nome : 'Apri un sopralluogo o la sua offerta: qui non c’è una cartella da aprire';
}
async function apriFinderCorrente(){
  const c = cartellaCorrente(vistaCorrente); if(!c) return avviso('Qui non c’è una cartella da aprire', 'err');
  const r = await API.post('/apri', {percorso:c.percorso}).catch(() => ({errore:'Server non raggiungibile'}));
  avviso(r.errore ? (r.errore === 'Percorso non ammesso' ? 'La cartella non esiste ancora: ' + c.nome : r.errore) : 'Cartella aperta nel Finder: ' + c.nome, r.errore ? 'err' : 'ok');
}
