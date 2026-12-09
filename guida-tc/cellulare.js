/* Cellulare (dashboard aperta via Tailscale): sulle mappe un dito fa scorrere la pagina
   e due dita spostano e ingrandiscono la mappa, così la pagina non resta «incastrata»
   dentro la mappa. Su computer non cambia nulla (trackpad a due dita e trascinamento). */

function mappaDueDita(m){
  if(!window.matchMedia || !matchMedia('(pointer:coarse)').matches) return;
  m.dragging.disable();                       // un dito: scorre la pagina
  if(m.tap) m.tap.disable();
  const el = m.getContainer();                // due dita: TouchZoom di Leaflet sposta e ingrandisce
  const nota = document.createElement('div');
  nota.className = 'due-dita'; nota.textContent = 'Usa due dita per spostare la mappa';
  el.appendChild(nota);
  let t;
  el.addEventListener('touchmove', e => {
    if(e.touches.length !== 1) return;
    nota.classList.add('vista'); clearTimeout(t); t = setTimeout(() => nota.classList.remove('vista'), 1200);
  }, {passive:true});
}

(function(){
  const st = document.createElement('style');
  st.textContent = `
  .due-dita{position:absolute;inset:0;z-index:1000;display:flex;align-items:center;justify-content:center;
    background:#0006;color:#fff;font-weight:600;font-size:15px;opacity:0;transition:opacity .2s;pointer-events:none}
  .due-dita.vista{opacity:1}`;
  document.head.appendChild(st);
})();
