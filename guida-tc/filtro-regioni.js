/* VinS Realized v1.0.0 — Filtro regioni e province (21/11/2026): accende e spegne Campania, Basilicata e le singole province.
   Vale per Mappa, 10 vicini, Rubrica Comuni, Pipeline e Monitoraggio. La scelta resta salvata sul dispositivo. */
const FiltroRegioni = {
  REGIONI: [['Campania', [['NA', 'Napoli'], ['CE', 'Caserta'], ['SA', 'Salerno'], ['AV', 'Avellino'], ['BN', 'Benevento']]],
            ['Basilicata', [['PZ', 'Potenza'], ['MT', 'Matera']]],
            ['Molise', [['CB', 'Campobasso'], ['IS', 'Isernia']]],
            ['Calabria', [['CS', 'Cosenza'], ['CZ', 'Catanzaro'], ['RC', 'Reggio Calabria'], ['KR', 'Crotone'], ['VV', 'Vibo Valentia']]],
            ['Puglia', [['BA', 'Bari'], ['BT', 'Barletta-Andria-Trani'], ['BR', 'Brindisi'], ['FG', 'Foggia'], ['LE', 'Lecce'], ['TA', 'Taranto']]],
            ['Lazio', [['RM', 'Roma'], ['LT', 'Latina'], ['FR', 'Frosinone'], ['VT', 'Viterbo'], ['RI', 'Rieti']]],
            ['Abruzzo', [['AQ', 'L’Aquila'], ['TE', 'Teramo'], ['PE', 'Pescara'], ['CH', 'Chieti']]],
            ['Umbria', [['PG', 'Perugia'], ['TR', 'Terni']]],
            ['Marche', [['PU', 'Pesaro e Urbino'], ['AN', 'Ancona'], ['MC', 'Macerata'], ['AP', 'Ascoli Piceno'], ['FM', 'Fermo']]],
            ['Toscana', [['MS', 'Massa-Carrara'], ['LU', 'Lucca'], ['PT', 'Pistoia'], ['FI', 'Firenze'], ['LI', 'Livorno'], ['PI', 'Pisa'], ['AR', 'Arezzo'], ['SI', 'Siena'], ['GR', 'Grosseto'], ['PO', 'Prato']]],
            ['Emilia-Romagna', [['PC', 'Piacenza'], ['PR', 'Parma'], ['RE', 'Reggio Emilia'], ['MO', 'Modena'], ['BO', 'Bologna'], ['FE', 'Ferrara'], ['RA', 'Ravenna'], ['FC', 'Forlì-Cesena'], ['RN', 'Rimini']]],
            ['Piemonte', [['TO', 'Torino'], ['VC', 'Vercelli'], ['NO', 'Novara'], ['CN', 'Cuneo'], ['AT', 'Asti'], ['AL', 'Alessandria'], ['BI', 'Biella'], ['VB', 'Verbano-Cusio-Ossola']]],
            ['Valle d’Aosta', [['AO', 'Aosta']]],
            ['Lombardia', [['VA', 'Varese'], ['CO', 'Como'], ['SO', 'Sondrio'], ['MI', 'Milano'], ['BG', 'Bergamo'], ['BS', 'Brescia'], ['PV', 'Pavia'], ['CR', 'Cremona'], ['MN', 'Mantova'], ['LC', 'Lecco'], ['LO', 'Lodi'], ['MB', 'Monza e Brianza']]],
            ['Trentino-Alto Adige', [['BZ', 'Bolzano'], ['TN', 'Trento']]],
            ['Veneto', [['VR', 'Verona'], ['VI', 'Vicenza'], ['BL', 'Belluno'], ['TV', 'Treviso'], ['VE', 'Venezia'], ['PD', 'Padova'], ['RO', 'Rovigo']]],
            ['Friuli-Venezia Giulia', [['UD', 'Udine'], ['GO', 'Gorizia'], ['TS', 'Trieste'], ['PN', 'Pordenone']]],
            ['Liguria', [['IM', 'Imperia'], ['SV', 'Savona'], ['GE', 'Genova'], ['SP', 'La Spezia']]],
            ['Sicilia', [['TP', 'Trapani'], ['PA', 'Palermo'], ['ME', 'Messina'], ['AG', 'Agrigento'], ['CL', 'Caltanissetta'], ['EN', 'Enna'], ['CT', 'Catania'], ['RG', 'Ragusa'], ['SR', 'Siracusa']]],
            ['Sardegna', [['SS', 'Sassari'], ['OT', 'Gallura Nord-Est Sardegna'], ['NU', 'Nuoro'], ['OR', 'Oristano'], ['OG', 'Ogliastra'], ['VS', 'Medio Campidano'], ['CA', 'Cagliari'], ['CI', 'Sulcis Iglesiente']]]],
  CHIAVE: 'realized-province-spente', hook: null,     // si salvano le province SPENTE: le regioni nuove nascono accese
  tutte(){ return this.REGIONI.flatMap(r => r[1].map(p => p[0])); },
  spente(){ try { const v = JSON.parse(localStorage.getItem(this.CHIAVE)); if(Array.isArray(v)) return v; } catch(e){} return []; },
  attive(){ const sp = this.spente(); return this.tutte().filter(x => !sp.includes(x)); },
  ok(prov){ return !this.spente().includes(prov); },
  nomeProv(p){ for(const r of this.REGIONI) for(const [c, n] of r[1]) if(c === p) return n; return p; },
  regioneDi(p){ const r = this.REGIONI.find(r => r[1].some(x => x[0] === p)); return r ? r[0] : ''; },
  /* province da offrire nei menu: solo quelle accese */
  opzioni(){ return this.REGIONI.flatMap(r => r[1]).filter(([c]) => this.ok(c)); },
  imposta(lista){ localStorage.setItem(this.CHIAVE, JSON.stringify(this.tutte().filter(x => !lista.includes(x)))); this.disegnaBarre(); if(this.hook) this.hook(); },
  toggle(p){ const a = new Set(this.attive()); a.has(p) ? a.delete(p) : a.add(p); this.imposta([...a]); },
  toggleRegione(nome){
    const r = this.REGIONI.find(x => x[0] === nome), cod = r[1].map(p => p[0]), a = new Set(this.attive());
    const tutte = cod.every(c => a.has(c)); cod.forEach(c => tutte ? a.delete(c) : a.add(c)); this.imposta([...a]);
  },
  barra(){
    const a = new Set(this.attive());
    const chip = (testo, acceso, onclick, aiuto) => `<button class="b piccolo ${acceso ? 'primario' : 'fantasma'}" data-aiuto="${aiuto}" style="${acceso ? '' : 'opacity:.55;text-decoration:line-through'}" onclick="${onclick}">${testo}</button>`;
    return `<div class="fr-barra azioni" style="flex-wrap:wrap;gap:6px;align-items:center;margin:4px 0"><b style="font-size:12px">Territorio</b>` + this.REGIONI.map(([nome, prov]) => {
      const n = prov.filter(p => a.has(p[0])).length;
      return `<span style="display:inline-flex;gap:4px;align-items:center;padding:2px 6px;border:1px solid var(--bordo);border-radius:8px">`
        + chip((n === prov.length ? '● ' : n ? '◐ ' : '○ ') + nome, n > 0, `FiltroRegioni.toggleRegione('${nome}')`, `Accende o spegne tutta la regione ${nome}: mappa, rubrica, pipeline e 10 vicini`)
        + prov.map(([c, nm]) => chip(c, a.has(c), `FiltroRegioni.toggle('${c}')`, `Accende o spegne la provincia di ${nm}`)).join('') + `</span>`;
    }).join('') + `</div>`;
  },
  disegnaBarre(){ document.querySelectorAll('.fr-barra').forEach(el => { const t = document.createElement('div'); t.innerHTML = this.barra(); el.replaceWith(t.firstChild); }); }
};
