/* Meteo su Napoli — v1.104.0. Open-Meteo (gratuito, senza chiave): oggi + i 7 giorni successivi,
   con la probabilità massima di pioggia del giorno. Il tasto in alto mostra oggi; il clic apre gli 8 giorni.
   Nessun dato di clienti esce dalla dashboard: si chiedono solo le coordinate di Napoli. */
const Meteo = {
  URL: 'https://api.open-meteo.com/v1/forecast?latitude=40.8518&longitude=14.2681' +
       '&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,precipitation_sum,wind_speed_10m_max' +
       '&hourly=weather_code,temperature_2m,precipitation_probability,precipitation,wind_speed_10m' +
       '&timezone=Europe%2FRome&forecast_days=8',
  dati: null, orari: null, quando: 0,
  CODICI: {0:['☀️','Sereno'],1:['🌤','Poco nuvoloso'],2:['⛅','Parz. nuvoloso'],3:['☁️','Coperto'],45:['🌫','Nebbia'],48:['🌫','Nebbia'],
    51:['🌦','Pioviggine'],53:['🌦','Pioviggine'],55:['🌦','Pioviggine forte'],56:['🌧','Pioviggine gelata'],57:['🌧','Pioviggine gelata'],
    61:['🌧','Pioggia debole'],63:['🌧','Pioggia'],65:['🌧','Pioggia forte'],66:['🌧','Pioggia gelata'],67:['🌧','Pioggia gelata'],
    71:['🌨','Neve debole'],73:['🌨','Neve'],75:['❄️','Neve forte'],77:['🌨','Nevischio'],80:['🌦','Rovesci'],81:['🌧','Rovesci'],
    82:['⛈','Rovesci forti'],85:['🌨','Rovesci di neve'],86:['🌨','Rovesci di neve'],95:['⛈','Temporale'],96:['⛈','Temporale con grandine'],99:['⛈','Temporale con grandine']},

  async carica(forza){
    if(!forza && this.dati && Date.now() - this.quando < 30 * 60000) return this.dati;
    const r = await fetch(this.URL);
    if(!r.ok) throw new Error('servizio meteo non raggiungibile');
    const j = await r.json();
    this.dati = j.daily; this.orari = j.hourly; this.quando = Date.now();
    return this.dati;
  },

  SOGLIA: 30,   // oltre il 30% di probabilità di pioggia il giorno va in allerta
  allerta(p){ return (p || 0) > this.SOGLIA; },
  sigla(t){ return new Date(t + 'T12:00:00').toLocaleDateString('it-IT', {weekday:'short'}).slice(0, 3); },

  cod(c){ return this.CODICI[c] || ['🌡', '—']; },

  async tasto(){
    const b = document.getElementById('meteo-bt');
    if(!b) return;
    try {
      const d = await this.carica();
      const [ico, desc] = this.cod(d.weather_code[0]);
      b.innerHTML = `${ico} Napoli ${Math.round(d.temperature_2m_max[0])}°/${Math.round(d.temperature_2m_min[0])}°` +
                    `<span class="mt-pioggia ${this.allerta(d.precipitation_probability_max[0]) ? 'mt-allerta' : ''}">💧${d.precipitation_probability_max[0] ?? '—'}%</span>` +
                    '<span class="mt-giorni">' + d.time.slice(1).map((t, i) => {
                      const p = d.precipitation_probability_max[i + 1] ?? 0;
                      return `<span class="mt-g ${this.allerta(p) ? 'mt-allerta' : ''}" title="${t.slice(8)}/${t.slice(5, 7)}: pioggia ${p}%"><em class="mt-n">${+t.slice(8)}</em><i>${this.sigla(t)}</i>${p}%</span>`;
                    }).join('') + '</span>';
      const alt = d.time.filter((t, i) => this.allerta(d.precipitation_probability_max[i]));
      b.classList.toggle('meteo-allerta', alt.length > 0);
      b.title = 'Oggi a Napoli: ' + desc + ' · pioggia ' + (d.precipitation_probability_max[0] ?? '—') + '%' +
                (alt.length ? '\n⚠ Allerta pioggia (oltre ' + this.SOGLIA + '%): ' + alt.map(t => t.slice(8) + '/' + t.slice(5, 7)).join(', ') : '') +
                '\nPrevisioni aggiornate alle ' + new Date(this.quando).toLocaleTimeString('it-IT', {hour:'2-digit', minute:'2-digit'}) + ' — clicca per il dettaglio';
    } catch(e){ b.textContent = '☁ Meteo n.d.'; b.title = 'Meteo non disponibile: ' + e.message; }
  },

  async apri(){
    modale('<h2>Meteo · Napoli</h2><p class="tenue">Carico le previsioni…</p>');
    let d;
    try { d = await this.carica(true); } catch(e){ return modale('<h2>Meteo · Napoli</h2><div class="vuoto-msg">' + U.esc(e.message) + '</div>'); }
    this.tasto();
    const giorni = d.time.map((t, i) => {
      const dt = new Date(t + 'T12:00:00');
      const nome = i === 0 ? 'Oggi' : i === 1 ? 'Domani' : dt.toLocaleDateString('it-IT', {weekday:'short', day:'2-digit', month:'2-digit'});
      const [ico, desc] = this.cod(d.weather_code[i]);
      const p = d.precipitation_probability_max[i] ?? 0;
      return `<div role="button" tabindex="0" style="cursor:pointer" title="Previsioni ora per ora" onclick="Meteo.giorno(${i})" onkeydown="if(event.key==='Enter')Meteo.giorno(${i})" class="meteo-g ${i === 0 ? 'oggi' : ''} ${this.allerta(p) ? 'allerta' : ''}">
        <div class="mg-giorno">${nome}</div><div class="mg-ico">${ico}</div><div class="mg-desc">${desc}</div>
        <div class="mg-temp">${Math.round(d.temperature_2m_max[i])}° / ${Math.round(d.temperature_2m_min[i])}°</div>
        <div class="mg-pioggia">${this.allerta(p) ? '⚠' : '💧'} pioggia ${p}%</div><div class="mg-barra"><i style="width:${p}%"></i></div>
        <div class="mg-mm">${(d.precipitation_sum[i] || 0).toFixed(1)} mm · vento ${Math.round(d.wind_speed_10m_max[i])} km/h</div></div>`;
    }).join('');
    modale(`<h2>Meteo · Napoli</h2>
      <p class="tenue">Oggi e i 7 giorni successivi: <b>clicca un giorno per le previsioni ora per ora</b>. La percentuale è la probabilità massima di pioggia nel giorno; oltre il ${this.SOGLIA}% il giorno è in <b style="color:#c0392b">allerta pioggia</b> (fonte Open-Meteo, aggiornata alle ${new Date(this.quando).toLocaleTimeString('it-IT', {hour:'2-digit', minute:'2-digit'})}).</p>
      <div class="meteo-griglia">${giorni}</div>
      <div style="margin-top:14px;text-align:right"><button class="b fantasma" onclick="chiudiModale()">Chiudi</button></div>`);
  },

  /* v3.103.0 — il giorno ora per ora (oltre la soglia la riga è in allerta, l'ora corrente è in grassetto) */
  giorno(i){
    const d = this.dati, h = this.orari, t = d.time[i];
    const adesso = new Date(), ora = t === adesso.toLocaleDateString('sv-SE') ? adesso.getHours() : -1;
    const ore = h.time.map((x, k) => k).filter(k => h.time[k].slice(0, 10) === t);
    const nome = new Date(t + 'T12:00:00').toLocaleDateString('it-IT', {weekday:'long', day:'numeric', month:'long'});
    const [ico, desc] = this.cod(d.weather_code[i]);
    const piove = ore.filter(k => this.allerta(h.precipitation_probability[k]));
    const righe = ore.map(k => {
      const p = h.precipitation_probability[k] ?? 0, [ic, de] = this.cod(h.weather_code[k]), qui = +h.time[k].slice(11, 13) === ora;
      const col = this.allerta(p) ? 'background:#fdecea;' : '';
      const c = 'style="padding:5px 8px;border-bottom:1px solid #e5e7eb;' + col + (qui ? 'font-weight:700;' : '') + '"';
      return `<tr><td ${c}>${h.time[k].slice(11, 16)}</td><td ${c}>${ic} ${de}</td><td ${c}>${Math.round(h.temperature_2m[k])}°</td><td ${c}>${this.allerta(p) ? '⚠' : '💧'} ${p}%</td><td ${c}>${(h.precipitation[k] || 0).toFixed(1)} mm</td><td ${c}>${Math.round(h.wind_speed_10m[k])} km/h</td></tr>`;
    }).join('');
    const th = 'style="padding:5px 8px;text-align:left;position:sticky;top:0;background:#0f2a5f;color:#fff"';
    modale(`<h2>Meteo · Napoli · ${nome}</h2>
      <p class="tenue">${ico} ${desc} · ${Math.round(d.temperature_2m_max[i])}° / ${Math.round(d.temperature_2m_min[i])}° · ${(d.precipitation_sum[i] || 0).toFixed(1)} mm · ${piove.length ? '<b style="color:#c0392b">' + piove.length + ' ore oltre il ' + this.SOGLIA + '% di pioggia</b> (' + h.time[piove[0]].slice(11, 16) + '–' + h.time[piove[piove.length - 1]].slice(11, 16) + ')' : 'nessuna ora oltre il ' + this.SOGLIA + '% di pioggia'}</p>
      <div style="max-height:60vh;overflow:auto"><table style="width:100%;border-collapse:collapse">
        <thead><tr><th ${th}>Ora</th><th ${th}>Cielo</th><th ${th}>Temp.</th><th ${th}>Pioggia</th><th ${th}>Quantità</th><th ${th}>Vento</th></tr></thead><tbody>${righe}</tbody></table></div>
      <div style="margin-top:14px;display:flex;justify-content:space-between"><button class="b" onclick="Meteo.apri()">← Tutti i giorni</button><button class="b fantasma" onclick="chiudiModale()">Chiudi</button></div>`);
  }
};
document.addEventListener('DOMContentLoaded', () => { Meteo.tasto(); setInterval(() => Meteo.tasto(), 30 * 60000); });
document.addEventListener('visibilitychange', () => { if(!document.hidden && Date.now() - Meteo.quando > 30 * 60000) Meteo.tasto(); });
if(document.readyState !== 'loading') Meteo.tasto();
