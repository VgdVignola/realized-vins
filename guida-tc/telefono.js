/* VinS v2 — fase 4 (punto 8): il telefono per la strada (Pixel 9 in verticale).
   Barra in basso con 5 tasti: Oggi · Chiama · ＋ · Calendario · Messaggi. Le tabelle diventano schede.
   App installabile (manifest + service worker): Chrome → ⋮ → Installa app, a tutto schermo. */
const Telefono = {
  monta(){
    if(document.getElementById('tel-barra')) return;
    const b = document.createElement('nav');
    b.id = 'tel-barra';
    document.body.appendChild(b);
    // altezza reale della barra (cambia con la safe area): le finestre finiscono lì sopra
    new ResizeObserver(() => document.documentElement.style.setProperty('--tel-barra-h', b.offsetHeight + 'px')).observe(b);
    this.disegna();
    setInterval(() => this.segna(), 1500);
  },
  // 4 posti dalla configurazione di Piu.barra(): 2 a sinistra e 2 a destra del ＋
  disegna(){
    const b = document.getElementById('tel-barra'); if(!b) return;
    const f = Piu.FUNZIONI(), ids = Piu.barra();
    const tasto = (id, i) => { const x = f[id]; return `<button class="tel-posto" data-i="${i}" data-id="${id}" data-v="${x[4] || ''}"><span>${x[0]}</span><small>${x[1]}</small></button>`; };
    b.innerHTML = tasto(ids[0], 0) + tasto(ids[1], 1) + `<button class="tel-piu" onclick="Piu.apri()"><span>＋</span></button>` + tasto(ids[2], 2) + tasto(ids[3], 3);
    b.querySelectorAll('.tel-posto').forEach(x => {
      x.onclick = () => { if(!Piu._trascinato) Piu.esegui(x.dataset.id); };
      Piu.trascinabile(x, x.dataset.id, 'barra');
    });
    this.segna();
  },
  segna(){
    document.querySelectorAll('#tel-barra .tel-posto').forEach(x => x.classList.toggle('si', !!x.dataset.v && x.dataset.v === (typeof vistaCorrente !== 'undefined' ? vistaCorrente : '')));   // v3.0.0: telefono.js si carica prima di app.js
  }
};

(function(){
  // manifest e service worker: l'app si può installare (serve https)
  const l = document.createElement('link'); l.rel = 'manifest'; l.href = 'manifest.webmanifest'; document.head.appendChild(l);
  const t = document.createElement('meta'); t.name = 'theme-color'; t.content = '#001F52'; document.head.appendChild(t);
  if('serviceWorker' in navigator && window.isSecureContext) navigator.serviceWorker.register('sw.js').catch(() => {});

  const st = document.createElement('style');
  st.textContent = `
  #tel-barra{display:none}
  @media (max-width:700px){
    #tel-barra{display:flex;position:fixed;left:0;right:0;bottom:0;z-index:880;background:#001F52;
      padding:6px 4px calc(8px + env(safe-area-inset-bottom));box-shadow:0 -4px 16px rgba(0,0,0,.25)}
    #tel-barra button{flex:1;display:flex;flex-direction:column;align-items:center;gap:1px;border:0;background:none;color:#cbd5e1;
      font:inherit;min-height:52px;border-radius:10px}
    #tel-barra button span{font-size:22px;line-height:1.1}
    #tel-barra button small{font-size:11px;font-weight:600}
    #tel-barra button.si{color:#F5E84B}
    #tel-barra .tel-piu span{width:52px;height:52px;border-radius:50%;background:#F5E84B;color:#001F52;display:flex;align-items:center;
      justify-content:center;font-size:32px;margin-top:-18px;box-shadow:0 4px 14px rgba(0,0,0,.35)}
    body{padding-bottom:calc(84px + env(safe-area-inset-bottom))}
    /* le finestre finiscono sopra la barra: niente testo nascosto sotto */
    .velo{bottom:var(--tel-barra-h, 84px);background:var(--bg)}
    .modale{min-height:100%!important}
    .piu-bolla{display:none!important}
    .piu-menu{bottom:96px!important}
    body.cm-aperto #tel-barra{display:none}
    #tel-barra .tel-posto.bersaglio{background:rgba(245,232,75,.25);color:#F5E84B;outline:2px dashed #F5E84B}
    /* barra in alto più leggera: meteo e guide nel menu ☰ */
    #meteo-bt, #aiuto-bt, #wa-switch, #mail-switch{display:none!important}
    /* tabelle → schede */
    #contenuto table.tabdati, #contenuto table.tab{display:block;overflow:visible}
    #contenuto table.tabdati thead, #contenuto table.tab thead{display:none}
    #contenuto table.tabdati tbody, #contenuto table.tab tbody{display:block}
    #contenuto table.tabdati tr, #contenuto table.tab tr{display:block;background:#fff;border:1px solid var(--bordo);border-radius:12px;
      padding:8px 10px;margin:0 0 8px;box-shadow:0 1px 3px rgba(0,0,0,.05)}
    #contenuto table.tabdati td, #contenuto table.tab td{display:block;border:0;padding:3px 0}
    #contenuto table.tabdati td:empty, #contenuto table.tab td:empty{display:none}
    #contenuto .b{min-height:40px}
  }`;
  document.head.appendChild(st);
  Telefono.monta();
})();
