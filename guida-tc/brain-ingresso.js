/* v1.154.0 — Companybrain: porta d'ingresso nella colonna blu.
   Si trascinano file (o intere cartelle) sulla barra a sinistra: vanno intatti nell'ingresso unico
   del companybrain (REGOLE.json → companybrain), con la scheda di provenienza accanto.
   Poi si leggono, si classificano e si archiviano con l'OK di Vincenzo: qui non si sposta nulla. */

const BrainIngresso = {
  n:0,

  avvia(){
    const side = document.getElementById('sidebar');
    if(!side || document.getElementById('brain-drop')) return;
    (side.querySelector('.cerca') || side.firstElementChild).insertAdjacentHTML('afterend', `<div id="brain-drop" title="Trascina qui file o cartelle: entrano nel companybrain">
        <b><a href="#" onclick="vaiA('brain');return false" style="color:inherit;text-decoration:none" title="Apri il motore e il grafo">📥 Companybrain ›</a></b><span id="brain-n"></span>
        <small>Trascina qui file o cartelle · <a href="#" id="brain-scegli">scegli</a></small>
        <input type="file" id="brain-file" multiple hidden></div>`);
    const zona = side;
    let dentro = 0;
    zona.addEventListener('dragenter', e => { if(this.haFile(e)){ dentro++; side.classList.add('brain-sopra'); e.preventDefault(); } });
    zona.addEventListener('dragover', e => { if(this.haFile(e)){ e.preventDefault(); e.dataTransfer.dropEffect = 'copy'; } });
    zona.addEventListener('dragleave', () => { if(--dentro <= 0){ dentro = 0; side.classList.remove('brain-sopra'); } });
    zona.addEventListener('drop', async e => {
      if(!this.haFile(e)) return;
      e.preventDefault(); dentro = 0; side.classList.remove('brain-sopra');
      const voci = [...e.dataTransfer.items].map(i => i.webkitGetAsEntry && i.webkitGetAsEntry()).filter(Boolean);
      const file = voci.length ? (await Promise.all(voci.map(v => this.leggiVoce(v, '')))).flat() : [...e.dataTransfer.files].map(f => ({f, cartella:''}));
      this.carica(file);
    });
    document.getElementById('brain-scegli').onclick = ev => { ev.preventDefault(); document.getElementById('brain-file').click(); };
    document.getElementById('brain-file').onchange = ev => this.carica([...ev.target.files].map(f => ({f, cartella:''})));
    this.aggiorna();
  },
  haFile(e){ return e.dataTransfer && [...(e.dataTransfer.types || [])].includes('Files'); },

  // cartelle trascinate: tutti i file dentro, con il percorso di origine
  leggiVoce(v, base){
    return new Promise(ok => {
      if(v.isFile) return v.file(f => ok([{f, cartella:base}]), () => ok([]));
      const r = v.createReader(), tutti = [];
      const giro = () => r.readEntries(async el => {
        if(!el.length) return ok((await Promise.all(tutti.map(x => this.leggiVoce(x, (base ? base + '/' : '') + v.name)))).flat());
        tutti.push(...el); giro();
      }, () => ok([]));
      giro();
    });
  },

  async carica(lista){
    lista = lista.filter(x => x.f && !x.f.name.startsWith('.'));
    if(!lista.length) return;
    let fatti = 0, doppi = 0, err = 0;
    avviso('📥 Carico ' + lista.length + ' file nel companybrain…');
    for(const {f, cartella} of lista){
      try {
        const b64 = await new Promise((ok, ko) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = ko; r.readAsDataURL(f); });
        const r = await API.post('/brain/ingresso', {nome:f.name, base64:b64, cartella});
        if(r.errore){ err++; console.warn('ingresso', f.name, r.errore); }
        else if(r.doppione) doppi++; else fatti++;
      } catch(e){ err++; }
      const el = document.getElementById('brain-n'); if(el) el.textContent = ' · ' + (fatti + doppi + err) + '/' + lista.length;
    }
    avviso('📥 Companybrain: ' + fatti + ' nuovi' + (doppi ? ' · ' + doppi + ' già presenti' : '') + (err ? ' · ' + err + ' non caricati' : ''), err ? 'err' : 'ok');
    this.aggiorna();
  },

  async aggiorna(){
    try {
      const r = await API.get('/brain/ingresso');
      this.n = r.n || 0;
      const el = document.getElementById('brain-n'); if(el) el.textContent = this.n ? ' · ' + this.n + ' da classificare' : '';
    } catch(e){}
  },
};
document.addEventListener('DOMContentLoaded', () => BrainIngresso.avvia());
if(document.readyState !== 'loading') setTimeout(() => BrainIngresso.avvia(), 0);
