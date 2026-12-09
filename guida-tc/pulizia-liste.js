/* v3.32.0 (16/10/2026, decisione di Vincenzo) — 🧹 PULIZIA LISTE, per tenere pulite le liste di lavoro:
   1. dalle note: salvando un appunto con «numero inesistente», «deceduto», «non più amministratore»… propone il cestino;
   2. controllo periodico: cerca in tutte le schede e mostra i candidati «sicuri» e «da vedere», da spuntare;
   3. elenco per gestionale: dal cestino si scarica il file (codice, nome, motivo) da girare al back office, poi «✓ disattivato su gestionale»;
   4. recupero: per i numeri errati cerca un altro numero (nelle note e nelle schede gemelle) e propone di aggiornarlo invece di cestinare;
   5. contatto girato: se un ex amministratore passa un collega, la scheda va nel cestino e il nuovo contatto nasce collegato. */
const Pulizia = {
  REGOLE: {
    numero: {rx:/numero (inesistente|errato|sbagliato|non (esiste|attivo|valido)|disattivat|staccat)|\binesistente\b|non esiste (il|più) (numero|telefono)/i, motivo:'Numero inesistente / disattivato'},
    deceduto: {rx:/decedut|defunt|\bè morto\b|\be morto\b/i, motivo:'Deceduto'},
    non_amm: {rx:/non (è|e|sono|fa) (più )?(l')?amministrat|non pi[uù] amministrat|non amministra|cessat[oa] l'attivit|chiuso lo studio|non gestisce più/i, motivo:'Non è (più) amministratore'},
  },
  TEL: /(?:\+?39[\s.]?)?(?:3\d{2}|0\d{1,3})[\s./-]?\d{3}[\s./-]?\d{3,4}/g,
  cifre(n){ return (n || '').replace(/\D/g, '').replace(/^39(?=\d{9,})/, '').slice(-10); },
  /* trova il motivo in un testo (idea 1) */
  motivoDa(testo, esito){
    if(esito === 'numero_errato') return 'numero';
    return Object.keys(this.REGOLE).find(k => this.REGOLE[k].rx.test(testo || '')) || '';
  },
  /* altri numeri possibili per un contatto (idea 4): nei testi e nelle schede gemelle */
  altriNumeri(c, testo){
    const mio = new Set([c.telefono, ...((c.telefoni || []).map(t => t.numero))].map(n => this.cifre(n)).filter(Boolean));
    const da = [];
    ((testo || '').match(this.TEL) || []).forEach(n => da.push({n:n.trim(), da:'nota'}));
    (Clienti.gemelli(c) || []).forEach(g => [g.telefono, ...((g.telefoni || []).map(t => t.numero))].forEach(n => n && da.push({n, da:'scheda «' + g.nome + '»'})));
    const visti = new Set();
    return da.filter(x => { const k = this.cifre(x.n); if(k.length < 9 || mio.has(k) || visti.has(k)) return false; visti.add(k); return true; });
  },
  /* candidati in tutte le schede (idea 2) */
  candidati(){
    const out = [];
    STATO.clienti.forEach(c => {
      if(c.cestino || c.disattivato || (c.pulizia || {}).ignora) return;
      const voci = (c.seguiti || []).map(s => ({data:s.data, testo:[s.testo, ...((s.azioni || []).filter(a => !a.fatto).map(a => a.testo))].filter(Boolean).join(' · '), esito:s.esito}));
      const sp = c.spuntaLista || {}; if(sp.nota) voci.push({data:sp.il || '', testo:sp.nota});
      for(const v of voci.sort((a, b) => (b.data || '').localeCompare(a.data || ''))){
        const k = this.motivoDa(v.testo, v.esito); if(!k) continue;
        // numero già sistemato: il telefono attuale è quello scritto nella nota (es. «memorizzare 344 222 7937»)
        if(k === 'numero' && (c.pulizia || {}).numeroAggiornato) break;
        if(k === 'numero' && this.cifre(c.telefono).length >= 9 && (v.testo || '').replace(/\D/g, '').includes(this.cifre(c.telefono).slice(-9))) break;
        const alt = k === 'numero' ? this.altriNumeri(c, v.testo) : [];
        const dubbio = alt.length > 0 || /pensione a breve|disponibil|girare|amico|collega|mailing|cercare|nuovo (numero|contatto)/i.test(v.testo);
        out.push({c, k, v, alt, dubbio}); break;
      }
    });
    return out.sort((a, b) => a.dubbio - b.dubbio || a.k.localeCompare(b.k));
  },
  apri(){
    const L = this.candidati(); this._L = L;
    const riga = (x, i) => `<tr>
      <td><input type="checkbox" class="pz-sel" data-i="${i}" ${x.dubbio ? '' : 'checked'}></td>
      <td><b>${U.esc(x.c.nome)}</b><br><small>${U.esc(x.c.telefono || '')} · ${U.esc((x.c.listeLavoro || []).join(', ') || 'nessuna lista')}</small></td>
      <td>${U.esc(this.REGOLE[x.k].motivo)}<br><small class="cl-origine">${U.esc(x.v.data || '')} · «${U.esc((x.v.testo || '').slice(0, 120))}»</small></td>
      <td style="white-space:nowrap">${x.alt.map(a => `<button class="b piccolo" onclick="Pulizia.usaNumero('${x.c.id}','${U.esc(a.n)}',this)" title="da ${U.esc(a.da)}">📞 usa ${U.esc(a.n)}</button>`).join('<br>')}
        ${x.k === 'non_amm' ? `<button class="b piccolo fantasma" onclick="Pulizia.girato('${x.c.id}')">➕ contatto girato</button>` : ''}
        <button class="b piccolo fantasma" onclick="Pulizia.ignora('${x.c.id}',this)" title="Non proporlo più">✕ non è da pulire</button></td></tr>`;
    const sic = L.filter(x => !x.dubbio).length;
    modale(`<h3>🧹 Pulizia liste</h3>
      <p class="cl-origine">Cerco nelle note, nelle spunte e negli esiti di tutte le schede: numeri inesistenti, deceduti, non più amministratori.
        <b>${sic} sicuri</b> (già spuntati) e <b>${L.length - sic} da vedere</b> (c'è un altro numero, o la nota lascia una porta aperta).
        Le schede spuntate vanno nel 🗑 Cestino insieme alle loro schede gemelle (stesso telefono/mail/nome).</p>
      ${L.length ? `<div class="tab-scroll" style="max-height:55vh"><table class="tabdati" style="font-size:12px"><thead><tr><th></th><th>Contatto</th><th>Motivo e nota</th><th>Alternative</th></tr></thead>
        <tbody>${L.map(riga).join('')}</tbody></table></div>` : '<p>✓ Niente da pulire.</p>'}
      <div class="azioni">${L.length ? '<button class="b primario" onclick="Pulizia.applica()">🗑 Metti nel cestino gli spuntati</button>' : ''}
        <button class="b" onclick="Pulizia.esporta()">⬇ Elenco del cestino per gestionale (.csv)</button>
        <button class="b fantasma" onclick="chiudiModale()">Chiudi</button></div>`);
  },
  async applica(){
    const sel = [...document.querySelectorAll('.pz-sel:checked')].map(x => this._L[+x.dataset.i]);
    if(!sel.length) return avviso('Nessuna scheda spuntata', 'err');
    let n = 0;
    for(const x of sel){
      if(x.c.cestino) continue;
      const tutti = [x.c, ...Clienti.gemelli(x.c)], mot = this.REGOLE[x.k].motivo + ' (nota del ' + (x.v.data || '—') + ': «' + (x.v.testo || '').slice(0, 60) + '»)';
      tutti.forEach(y => {
        const pr = (y.listeLavoro || []).filter(l => l !== Clienti.LISTA_DISATTIVATI);
        y.cestino = {data:U.oggi(), motivo:mot, dalleListe:pr, numero:y.telefono || '', insiemeA:tutti.filter(z => z !== y).map(z => z.id)};
        y.listeLavoro = [Clienti.LISTA_DISATTIVATI]; y.modificato = new Date().toISOString();
        (y.seguiti = y.seguiti || []).push({id:U.id(), data:U.oggi(), ora:new Date().toTimeString().slice(0, 5), tipo:'nota', testo:'🗑 Nel cestino (pulizia liste): ' + mot + (y !== x.c ? ' (stessa persona di «' + x.c.nome + '»)' : '')});
        n++;
      });
    }
    await API.post('/clienti', {clienti:STATO.clienti});
    avviso('🗑 ' + n + ' schede nel cestino', 'ok'); chiudiModale(); vaiA('clienti', true);
  },
  async usaNumero(id, numero, bt){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    if(!confirm('Aggiorno il telefono di ' + c.nome + ' da ' + (c.telefono || '—') + ' a ' + numero + '?')) return;
    const vecchio = c.telefono;
    c.telefoni = [...(c.telefoni || []), ...(vecchio ? [{numero:vecchio, nota:'vecchio, errato'}] : [])];
    c.telefono = numero; c.pulizia = {numeroAggiornato:U.oggi()}; c.modificato = new Date().toISOString();
    (c.seguiti = c.seguiti || []).push({id:U.id(), data:U.oggi(), ora:new Date().toTimeString().slice(0, 5), tipo:'nota',
      testo:'📞 Numero aggiornato: ' + numero + ' (il vecchio ' + (vecchio || '—') + ' risultava errato). Aggiornare anche su Albert.'});
    await API.post('/clienti', {clienti:STATO.clienti});
    avviso('📞 ' + c.nome + ': numero aggiornato · ricordati di aggiornarlo su gestionale', 'ok');
    const tr = bt.closest('tr'); if(tr) tr.remove();
  },
  async ignora(id, bt){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    c.pulizia = Object.assign({}, c.pulizia, {ignora:U.oggi()}); await API.post('/clienti', {clienti:STATO.clienti});
    const tr = bt.closest('tr'); if(tr) tr.remove();
  },
  /* idea 5: l'ex amministratore presenta un collega → nuova scheda collegata, la sua nel cestino */
  async girato(id){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    const nome = prompt('➕ Contatto girato da ' + c.nome + ': nome del collega?', ''); if(!nome) return;
    const tel = prompt('Telefono di ' + nome + '?', '') || '';
    const n = {id:'cl-' + U.id(), nome:nome.trim(), telefono:tel.trim(), email:'', ruolo:'amministratore', indirizzo:'', citta:'', note:'',
      delibere:[], creato:new Date().toISOString(), origine:{base:'Presentato da ' + c.nome}, fonte:'Referral da amministratori',
      listeLavoro:(c.listeLavoro || []).filter(l => l !== Clienti.LISTA_DISATTIVATI), presentatoDa:c.id,
      seguiti:[{id:U.id(), data:U.oggi(), ora:new Date().toTimeString().slice(0, 5), tipo:'nota', testo:'Contatto presentato da ' + c.nome + ' (ex amministratore): chiamare citandolo.'}]};
    STATO.clienti.push(n);
    await API.post('/clienti', {clienti:STATO.clienti});
    await Clienti.cestina(c.id, 'Non è più amministratore · ha presentato ' + n.nome);
  },
  /* idea 3: elenco del cestino per gestionale / back office */
  esporta(){
    const L = STATO.clienti.filter(c => c.cestino || c.disattivato);
    const q = s => '"' + String(s || '').replace(/"/g, '""') + '"';
    const righe = [['Codice gestionale', 'Nome', 'Telefono', 'Email', 'Indirizzo', 'Motivo', 'Nel cestino dal', 'Liste di provenienza', 'Disattivato su gestionale'].map(q).join(';')]
      .concat(L.map(c => { const k = c.cestino || c.disattivato; return [c.codiceCliente, c.nome, k.numero || c.telefono, c.email, c.indirizzo, k.motivo || 'Numero errato', k.data, (k.dalleListe || []).join(', '), k.albert || ''].map(q).join(';'); }));
    const b = new Blob(['﻿' + righe.join('\n')], {type:'text/csv;charset=utf-8'});
    const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'Cestino-da-disattivare-su-Albert_' + U.oggi() + '.csv'; a.click();
    avviso('⬇ ' + L.length + ' contatti nel file per gestionale', 'ok');
  },
  async albertFatto(id){
    const c = STATO.clienti.find(x => x.id === id); const k = c && (c.cestino || c.disattivato); if(!k) return;
    k.albert = k.albert ? '' : U.oggi(); c.modificato = new Date().toISOString();
    await API.post('/clienti', {clienti:STATO.clienti}); Clienti.apri(id);
  },
};
