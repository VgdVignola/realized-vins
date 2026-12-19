/* Ponte WhatsApp per la dashboard Agenda TC.
   Si collega al numero di lavoro dedicato via QR (Dispositivi collegati di
   WhatsApp, protocollo "multi-device" — libreria Baileys, open source).
   Non invia MAI nulla da solo: scrive solo i messaggi in arrivo su un file
   che server.py legge, ed espone un endpoint /invia che risponde solo a una
   richiesta esplicita innescata da un click umano nella dashboard. */

const { default: makeWASocket, DisconnectReason, useMultiFileAuthState, downloadMediaMessage } = require('@whiskeysockets/baileys');
const { Boom } = require('@hapi/boom');
const qrTerminale = require('qrcode-terminal');
const qrcode = require('qrcode');
const pino = require('pino');
const http = require('http');
const fs = require('fs');
const path = require('path');

// Un processo per numero: la dashboard passa porta, cartella di sessione e nome della linea.
const CARTELLA_SESSIONE = path.join(__dirname, process.env.WA_SESSIONE || 'sessione');
const DATI = path.join(__dirname, '..', 'dati');
const FILE_IN = path.join(DATI, 'wa_in.jsonl');
// v1.183.0 — messaggi INVIATI (dal telefono, da WhatsApp Web o da VinS): file a parte, così chi legge wa_in
// non li scambia per messaggi dei clienti. Servono a tenere traccia delle comunicazioni in uscita.
const FILE_OUT = path.join(DATI, 'wa_out.jsonl');
const uscitiVisti = new Set();
const PORTA = parseInt(process.env.WA_PORTA || '9899', 10);
const LINEA = process.env.WA_LINEA || 'principale';

// v3.4.0 — collegamento con il codice di 8 caratteri al posto del QR («Collega con il numero di telefono»)
const NUMERO_ABBINA = (process.env.WA_ABBINA_NUMERO || '').replace(/\D/g, '');

let stato = { connesso: false, numero: '', qr: '', codice: '', scollegato: false, linea: LINEA };
let sock = null;
let codiceChiesto = false;

function log(...a) { console.log('[wa-bridge ' + LINEA + ']', ...a); }

// Foto per il sopralluogo: quelle che mandi nella chat con te stesso finiscono in
// dati/foto-in-arrivo/ e la dashboard chiede a quale fabbricato vanno. Inviate come
// «documento» conservano la posizione GPS e la data di scatto originali.
const CARTELLA_FOTO = path.join(DATI, 'foto-in-arrivo');
const CARTELLA_AUDIO = path.join(DATI, 'wa-audio');            // v2.47.1: vocali dei clienti, trascritti da VinS
const fotoViste = new Set();
const secondi = (t) => (t && typeof t === 'object' && t.toNumber ? t.toNumber() : Number(t)) || Date.now() / 1000;

async function fotoPerMe(m) {
  if (!m.message || !m.key.fromMe || !sock || !sock.user) return;
  const doc = m.message.documentMessage || (m.message.documentWithCaptionMessage &&
    m.message.documentWithCaptionMessage.message && m.message.documentWithCaptionMessage.message.documentMessage);
  const img = m.message.imageMessage || (doc && /^image\//.test(doc.mimetype || '') ? doc : null);
  if (!img) return;
  const io = [sock.user.id, sock.user.lid].filter(Boolean).map((x) => x.split(':')[0].split('@')[0]);
  if (!io.includes((m.key.remoteJid || '').split('@')[0])) return; // solo la chat con me stesso
  if (fotoViste.has(m.key.id)) return;
  fotoViste.add(m.key.id);
  const buf = await downloadMediaMessage(m, 'buffer', {}, { logger: pino({ level: 'silent' }), reuploadRequest: sock.updateMediaMessage });
  fs.mkdirSync(CARTELLA_FOTO, { recursive: true });
  const est = /png/.test(img.mimetype || '') ? '.png' : /heic|heif/.test(img.mimetype || '') ? '.heic' : '.jpg';
  const file = m.key.id.replace(/[^A-Za-z0-9]/g, '') + est;
  fs.writeFileSync(path.join(CARTELLA_FOTO, file), buf);
  fs.appendFileSync(path.join(CARTELLA_FOTO, 'arrivi.jsonl'), JSON.stringify({
    id: m.key.id, file, linea: LINEA, didascalia: img.caption || '', nomeFile: img.fileName || '',
    documento: img === doc, quando: new Date(secondi(m.messageTimestamp) * 1000).toISOString(),
  }) + '\n', 'utf-8');
  log('Foto per il sopralluogo salvata:', file);
}

// v3.5.0 — messaggi inviati da VinS (endpoint /invia): servono a distinguere «automatico/VinS» da «a mano dal telefono»
const inviatiDaVins = new Set();
const STORICO_GIORNI = parseInt(process.env.WA_STORICO_GIORNI || '60', 10);

function testoDi(msg) {
  const x = msg || {};
  return x.conversation || (x.extendedTextMessage && x.extendedTextMessage.text) ||
    (x.imageMessage && (x.imageMessage.caption || '[immagine]')) ||
    (x.videoMessage && (x.videoMessage.caption || '[video]')) ||
    (x.documentMessage && ('[documento] ' + (x.documentMessage.fileName || ''))) ||
    (x.documentWithCaptionMessage && x.documentWithCaptionMessage.message && testoDi(x.documentWithCaptionMessage.message)) ||
    (x.contactMessage && ('[contatto] ' + (x.contactMessage.displayName || ''))) ||
    (x.audioMessage && '[audio]') || (x.stickerMessage && '[sticker]') ||
    (x.locationMessage && '[posizione]') || '';
}

function chatValida(jid) {
  return jid && !jid.endsWith('@g.us') && jid !== 'status@broadcast' && !jid.endsWith('@newsletter') && !jid.endsWith('@broadcast');
}

/* v2.44.0 — LISTE: il numero è anche privato. Se in VinS è acceso «Leggi solo le liste», nei file
   wa_in/wa_out finiscono SOLO le chat con le etichette di WhatsApp Business scelte (es. «Realized»)
   o con i numeri scritti a mano. Il resto non tocca mai il disco. Il filtro lo scrive server.py in
   dati/wa_filtro.json; le etichette arrivano dal telefono e si salvano in dati/wa_etichette_<linea>.json. */
const FILE_FILTRO = path.join(DATI, 'wa_filtro.json');
const FILE_ETICHETTE = path.join(DATI, 'wa_etichette_' + LINEA + '.json');
let etichette = { etichette: {}, chat: {} };
try { etichette = Object.assign(etichette, JSON.parse(fs.readFileSync(FILE_ETICHETTE, 'utf-8'))); } catch (e) { /* prima volta */ }
const FILE_DA_FRASE = path.join(DATI, 'wa_ammessi_qr_' + LINEA + '.json');
let daFrase = new Set();
try { daFrase = new Set(JSON.parse(fs.readFileSync(FILE_DA_FRASE, 'utf-8'))); } catch (e) { /* nessuno ancora */ }
let filtroCache = { letto: 0, dati: null };
let ammessiCache = { chiave: '', set: new Set() };
const utente = (jid) => String(jid || '').split('@')[0].split(':')[0];
const cifre = (n) => String(n || '').replace(/\D/g, '');

function leggiFiltro() {
  if (Date.now() - filtroCache.letto > 5000) {
    try { filtroCache.dati = JSON.parse(fs.readFileSync(FILE_FILTRO, 'utf-8')); } catch (e) { filtroCache.dati = null; }
    filtroCache.letto = Date.now();
  }
  return (filtroCache.dati && filtroCache.dati.leggi) || { attivo: false };
}

let salvaTimer = null;
function salvaEtichette() {
  clearTimeout(salvaTimer);
  salvaTimer = setTimeout(async () => {
    etichette.aggiornato = new Date().toISOString();
    // per ogni chat in @lid si aggiunge il numero vero (e viceversa), così il filtro riconosce
    // il contatto comunque WhatsApp lo indichi nel messaggio
    try {
      const lm = sock && sock.signalRepository && sock.signalRepository.lidMapping;
      etichette.alias = etichette.alias || {};
      for (const lista of Object.values(etichette.chat)) {
        for (const jid of lista) {
          if (etichette.alias[jid] || !lm) continue;
          try {
            const altro = jid.endsWith('@lid') ? await lm.getPNForLID(jid) : await lm.getLIDForPN(jid);
            if (altro) etichette.alias[jid] = altro;
          } catch (e) { /* mappa non ancora nota */ }
        }
      }
    } catch (e) { /* niente alias: si confrontano solo gli identificativi così come arrivano */ }
    try {
      fs.mkdirSync(DATI, { recursive: true });
      fs.writeFileSync(FILE_ETICHETTE + '.tmp', JSON.stringify(etichette, null, 1), 'utf-8');
      fs.renameSync(FILE_ETICHETTE + '.tmp', FILE_ETICHETTE);
    } catch (e) { log('Etichette non salvate:', String(e)); }
    ammessiCache.chiave = '';
  }, 1500);
}

function ammessi(f) {
  const chiave = JSON.stringify([f, etichette.aggiornato || '']);
  if (ammessiCache.chiave === chiave) return ammessiCache.set;
  const nomi = new Set((f.etichette || []).map((x) => String(x).trim().toLowerCase()).filter(Boolean));
  const set = new Set();
  for (const [id, e] of Object.entries(etichette.etichette || {})) {
    if (e.eliminata || !nomi.has(String(e.nome || '').trim().toLowerCase())) continue;
    for (const jid of (etichette.chat[id] || [])) {
      set.add(utente(jid));
      const alias = (etichette.alias || {})[jid];
      if (alias) set.add(utente(alias));
    }
  }
  for (const u of daFrase) set.add(u);
  for (const n of f.numeri || []) {
    const c = cifre(n);
    if (!c) continue;
    set.add(c);
    if (c.length <= 10) set.add('39' + c);          // numero italiano scritto senza prefisso
  }
  ammessiCache = { chiave, set };
  return set;
}

/* true se il messaggio può entrare nei file di VinS */
function chatAmmessa(m) {
  const f = leggiFiltro();
  if (!f.attivo) return true;
  const set = ammessi(f);
  const k = m.key || {};
  if ([k.remoteJid, k.remoteJidAlt, k.senderPn, k.participantPn].some((j) => j && set.has(utente(j)))) return true;
  // chi scrive la frase del QR stampato (nuovo contatto, non ancora in lista) entra comunque,
  // e da quel momento resta ammesso (le risposte «scheda 1», «SÌ»... devono arrivare a VinS)
  const t = String(testoDi(m.message) || '').toLowerCase();
  if (!t || !(f.frasiSempre || []).some((x) => x && t.includes(String(x).toLowerCase()))) return false;
  for (const j of [k.remoteJid, k.remoteJidAlt, k.senderPn]) if (j) daFrase.add(utente(j));
  try { fs.writeFileSync(FILE_DA_FRASE, JSON.stringify([...daFrase]), 'utf-8'); } catch (e) { /* resta in memoria */ }
  ammessiCache.chiave = '';
  return true;
}

function mioNumero() {
  return sock && sock.user ? [sock.user.id, sock.user.lid].filter(Boolean).map((x) => x.split(':')[0].split('@')[0]) : [];
}

/* un messaggio (in entrata o in uscita) nei file letti da server.py; storico = recuperato al collegamento */
function registra(m, storico) {
  if (!m || !m.message || !m.key) return false;
  const jid = m.key.remoteJid || '';
  if (!chatValida(jid)) return false;
  if (mioNumero().includes(jid.split('@')[0])) return false;      // chat con me stesso (foto del sopralluogo)
  if (!chatAmmessa(m)) return false;                               // v2.44.0: chat privata, fuori dalle liste
  const testo = testoDi(m.message);
  if (!testo) return false;
  const quando = new Date(secondi(m.messageTimestamp) * 1000);
  if (storico && Date.now() - quando.getTime() > STORICO_GIORNI * 86400000) return false;
  const alt = [m.key.remoteJidAlt, m.key.senderPn, m.key.participantPn].find(x => x && x.endsWith('@s.whatsapp.net')) || '';
  const base = { id: m.key.id, linea: LINEA, numero: (alt || jid).split('@')[0], lid: jid.endsWith('@lid') ? jid.split('@')[0] : '',
                 testo, quando: quando.toISOString() };
  if (storico) base.storico = true;
  fs.mkdirSync(DATI, { recursive: true });
  if (m.key.fromMe) {
    if (uscitiVisti.has(m.key.id)) return false;
    uscitiVisti.add(m.key.id);
    fs.appendFileSync(FILE_OUT, JSON.stringify(Object.assign(base, { direzione: 'uscita',
      origine: inviatiDaVins.has(m.key.id) ? 'vins' : 'telefono' })) + '\n', 'utf-8');
  } else {
    if (entratiVisti.has(m.key.id)) return false;
    entratiVisti.add(m.key.id);
    scriviMessaggioInArrivo(Object.assign(base, { nome: m.pushName || '' }));
  }
  return true;
}
const entratiVisti = new Set();

function scriviMessaggioInArrivo(msg) {
  fs.mkdirSync(DATI, { recursive: true });
  fs.appendFileSync(FILE_IN, JSON.stringify(msg) + '\n', 'utf-8');
}

async function chiediEtichette() {
  if (!sock || !stato.connesso) return { errore: 'Bridge non connesso' };
  try {
    await sock.resyncAppState(['regular', 'regular_low', 'regular_high'], true);
    log('Etichette richieste al telefono:', Object.keys(etichette.etichette).length, 'note finora');
    return { ok: true };
  } catch (e) {
    log('Etichette non ricevute:', String(e));
    return { errore: String(e) };
  }
}

async function avvia() {
  fs.mkdirSync(CARTELLA_SESSIONE, { recursive: true });
  const { state, saveCreds } = await useMultiFileAuthState(CARTELLA_SESSIONE);

  sock = makeWASocket({
    auth: state,
    logger: pino({ level: 'silent' }),
    printQRInTerminal: false,
  });

  sock.ev.on('creds.update', saveCreds);

  sock.ev.on('connection.update', (upd) => {
    const { connection, lastDisconnect, qr } = upd;
    if (qr && NUMERO_ABBINA) {
      if (!codiceChiesto) {
        codiceChiesto = true;
        sock.requestPairingCode(NUMERO_ABBINA)
          .then((c) => { stato.codice = c; log('Codice di collegamento pronto per +' + NUMERO_ABBINA); })
          .catch((e) => { codiceChiesto = false; log('Codice di collegamento non ottenuto:', String(e)); });
      }
    } else if (qr) {
      log('QR pronto: aprilo dalla dashboard (Impostazioni) oppure scansiona qui sotto.');
      qrTerminale.generate(qr, { small: true });
      qrcode.toDataURL(qr, { margin: 1, scale: 6 }, (err, url) => {
        if (!err) stato.qr = url;
      });
    }
    if (connection === 'open') {
      stato.connesso = true;
      stato.scollegato = false;
      stato.qr = '';
      stato.codice = '';
      stato.numero = (sock.user && sock.user.id || '').split(':')[0];
      log('Connesso. Numero:', stato.numero);
      // v2.44.0: senza etichette salvate (prima volta, o sessione vecchia) si chiede al telefono di rimandarle
      if (!Object.keys(etichette.etichette || {}).length) setTimeout(chiediEtichette, 15000);
    }
    if (connection === 'close') {
      stato.connesso = false;
      const codice = new Boom(lastDisconnect && lastDisconnect.error).output?.statusCode;
      const riprova = codice !== DisconnectReason.loggedOut;
      log('Connessione chiusa (codice ' + codice + ').', riprova ? 'Riprovo...' : 'Sessione disconnessa: dalla dashboard «Ricollega con nuovo QR».');
      if (riprova) setTimeout(avvia, 3000);
      else { stato.scollegato = true; stato.qr = ''; stato.codice = ''; }
    }
  });

  // v2.44.0 — etichette di WhatsApp Business (liste): nomi e chat associate, per il filtro
  sock.ev.on('labels.edit', (l) => {
    if (!l || !l.id) return;
    etichette.etichette[l.id] = { nome: l.name || '', colore: l.color, eliminata: !!l.deleted };
    salvaEtichette();
  });
  sock.ev.on('labels.association', ({ association, type }) => {
    if (!association || association.type !== 'label_jid' || !association.labelId || !association.chatId) return;
    const lista = new Set(etichette.chat[association.labelId] || []);
    if (type === 'remove') lista.delete(association.chatId); else lista.add(association.chatId);
    etichette.chat[association.labelId] = [...lista];
    salvaEtichette();
  });

  // v3.5.0 — al collegamento WhatsApp manda lo storico recente: entra in VinS (ultimi STORICO_GIORNI giorni),
  // marcato «storico», così il server lo archivia senza risposte automatiche né bozze
  sock.ev.on('messaging-history.set', ({ messages, syncType }) => {
    let n = 0;
    for (const m of messages || []) {
      try { if (registra(m, true)) n++; } catch (e) { /* un messaggio illeggibile non ferma lo storico */ }
    }
    log('Storico ricevuto (tipo ' + syncType + '):', n, 'messaggi registrati');
  });

  sock.ev.on('messages.upsert', async ({ messages, type }) => {
    for (const m of messages) {
      try { await fotoPerMe(m); } catch (e) { log('Foto non salvata:', String(e)); }
    }
    if (type !== 'notify') {                          // v3.5.0: messaggi recuperati dopo una disconnessione
      for (const m of messages) {                     // in uscita ci pensa il giro qui sotto
        try { if (m.key && !m.key.fromMe) registra(m, true); } catch (e) { /* ignora */ }
      }
    }
    for (const m of messages) {                       // v1.183.0: traccia dei messaggi inviati
      try {
        if (!m.message || !m.key.fromMe || uscitiVisti.has(m.key.id)) continue;
        const jid = m.key.remoteJid || '';
        if (jid.endsWith('@g.us') || jid === 'status@broadcast') continue;
        const io = sock && sock.user ? [sock.user.id, sock.user.lid].filter(Boolean).map((x) => x.split(':')[0].split('@')[0]) : [];
        if (io.includes(jid.split('@')[0])) continue;   // chat con me stesso (foto del sopralluogo)
        if (!chatAmmessa(m)) continue;                  // v2.44.0: chat privata, fuori dalle liste
        const testo = m.message.conversation || (m.message.extendedTextMessage && m.message.extendedTextMessage.text) ||
          (m.message.imageMessage && (m.message.imageMessage.caption || '[immagine]')) ||
          (m.message.videoMessage && (m.message.videoMessage.caption || '[video]')) ||
          (m.message.documentMessage && ('[documento] ' + (m.message.documentMessage.fileName || ''))) ||
          (m.message.contactMessage && ('[contatto] ' + (m.message.contactMessage.displayName || ''))) ||
          (m.message.audioMessage && '[audio]') || '';
        if (!testo) continue;
        uscitiVisti.add(m.key.id);
        const alt = [m.key.remoteJidAlt, m.key.senderPn].find(x => x && x.endsWith('@s.whatsapp.net')) || '';
        fs.mkdirSync(DATI, { recursive: true });
        fs.appendFileSync(FILE_OUT, JSON.stringify({ id: m.key.id, linea: LINEA, numero: (alt || jid).split('@')[0],
          lid: jid.endsWith('@lid') ? jid.split('@')[0] : '', testo, direzione: 'uscita',
          origine: inviatiDaVins.has(m.key.id) ? 'vins' : 'telefono',
          quando: new Date(secondi(m.messageTimestamp) * 1000).toISOString() }) + '\n', 'utf-8');
      } catch (e) { log('Messaggio inviato non tracciato:', String(e)); }
    }
    if (type !== 'notify') return;
    for (const m of messages) {
      if (!m.message || m.key.fromMe) continue;
      const jid = m.key.remoteJid || '';
      if (jid.endsWith('@g.us') || jid === 'status@broadcast') continue; // niente gruppi/status
      if (!chatAmmessa(m)) continue;                    // v2.44.0: chat privata, fuori dalle liste
      const testo = m.message.conversation ||
        (m.message.extendedTextMessage && m.message.extendedTextMessage.text) ||
        (m.message.imageMessage && m.message.imageMessage.caption) ||
        (m.message.videoMessage && m.message.videoMessage.caption) ||
        (m.message.contactMessage && ('[contatto] ' + (m.message.contactMessage.displayName || ''))) ||
        (m.message.contactsArrayMessage && ('[contatto] ' + ((m.message.contactsArrayMessage.contacts || [])[0] || {}).displayName)) || '';
      // v3.59.0: scheda contatto ricevuta (QR): si passa la vCard intera a VinS, che completa la scheda del cliente
      const vcard = (m.message.contactMessage && m.message.contactMessage.vcard) ||
        (m.message.contactsArrayMessage && ((m.message.contactsArrayMessage.contacts || [])[0] || {}).vcard) || '';
      // v2.47.1: messaggio vocale → si salva in dati/wa-audio/ e VinS lo trascrive (immagini e video restano nell'app)
      let audio = '', testoA = testo;
      if (!testo && m.message.audioMessage && !entratiVisti.has(m.key.id)) {
        try {
          const buf = await downloadMediaMessage(m, 'buffer', {}, { logger: pino({ level: 'silent' }), reuploadRequest: sock.updateMediaMessage });
          if (buf && buf.length <= 15 * 1024 * 1024) {
            fs.mkdirSync(CARTELLA_AUDIO, { recursive: true });
            audio = m.key.id.replace(/[^A-Za-z0-9]/g, '') + '.ogg';
            fs.writeFileSync(path.join(CARTELLA_AUDIO, audio), buf);
          }
        } catch (e) { log('Vocale non scaricato:', String(e)); }
        testoA = '🎤 Messaggio vocale' + (m.message.audioMessage.seconds ? ' (' + m.message.audioMessage.seconds + ' s)' : '') +
          (audio ? ': trascrizione in corso…' : ': non scaricato, ascoltalo sul telefono');
      }
      if (!testoA) continue; // testo, contatti e vocali; immagini e video restano nell'app
      if (entratiVisti.has(m.key.id)) continue;
      entratiVisti.add(m.key.id);
      // WhatsApp puo' indicare il mittente con un identificativo anonimo (@lid): quando c'e',
      // il numero vero arriva in remoteJidAlt / senderPn e si usa quello per riconoscere il cliente
      const alt = [m.key.remoteJidAlt, m.key.senderPn, m.key.participantPn].find(x => x && x.endsWith('@s.whatsapp.net')) || '';
      scriviMessaggioInArrivo({
        id: m.key.id,
        linea: LINEA,
        numero: (alt || jid).split('@')[0],
        lid: jid.endsWith('@lid') ? jid.split('@')[0] : '',
        nome: m.pushName || '',
        testo: testoA,
        vcard,
        audio,
        quando: new Date((m.messageTimestamp || Date.now() / 1000) * 1000).toISOString(),
      });
      log('Nuovo messaggio da', jid.split('@')[0]);
    }
  });
}

/* piccolo server locale: SOLO stato e invio manuale, nessuna automazione qui */
http.createServer((req, res) => {
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  if (req.method === 'GET' && req.url === '/stato') {
    res.end(JSON.stringify(stato));
    return;
  }
  if (req.method === 'GET' && req.url === '/etichette') {          // v2.44.0
    res.end(JSON.stringify(etichette));
    return;
  }
  if (req.method === 'POST' && req.url === '/etichette/aggiorna') { // v2.44.0: «Rileggi le etichette dal telefono»
    chiediEtichette().then((r) => res.end(JSON.stringify(r)));
    return;
  }
  if (req.method === 'POST' && req.url === '/etichetta') {          // v2.46.0: mette un'etichetta (es. «Realized») su una chat
    let corpo = '';
    req.on('data', (c) => (corpo += c));
    req.on('end', async () => {
      try {
        const { numero, etichetta } = JSON.parse(corpo || '{}');
        if (!sock || !stato.connesso) { res.statusCode = 503; res.end(JSON.stringify({ errore: 'Bridge non connesso' })); return; }
        const nomeE = String(etichetta || '').trim().toLowerCase();
        const voce = Object.entries(etichette.etichette || {}).find(([, e]) => !e.eliminata && String(e.nome || '').trim().toLowerCase() === nomeE);
        if (!voce) { res.statusCode = 404; res.end(JSON.stringify({ errore: 'Etichetta «' + etichetta + '» non trovata sul telefono' })); return; }
        const jid = String(numero || '').includes('@') ? numero : String(numero || '').replace(/\D/g, '') + '@s.whatsapp.net';
        await sock.addChatLabel(jid, voce[0]);
        const lista = new Set(etichette.chat[voce[0]] || []); lista.add(jid); etichette.chat[voce[0]] = [...lista];
        salvaEtichette();
        res.end(JSON.stringify({ ok: true, etichetta: voce[1].nome }));
      } catch (e) { res.statusCode = 500; res.end(JSON.stringify({ errore: String(e) })); }
    });
    return;
  }
  if (req.method === 'POST' && req.url === '/invia') {
    let corpo = '';
    req.on('data', (c) => (corpo += c));
    req.on('end', async () => {
      try {
        const { numero, testo, vcard, nome, immagine, mime, documento, nomeFile, evento, scrivi } = JSON.parse(corpo || '{}');
        if (!sock || !stato.connesso) { res.statusCode = 503; res.end(JSON.stringify({ errore: 'Bridge non connesso' })); return; }
        if (!numero || (!testo && !vcard && !immagine && !documento && !evento)) { res.statusCode = 400; res.end(JSON.stringify({ errore: 'numero e testo (o vcard, o immagine) richiesti' })); return; }
        const jid = numero.includes('@') ? numero : numero.replace(/\D/g, '') + '@s.whatsapp.net';
        // v2.46.0: «sta scrivendo…» per qualche secondo prima dell'invio (scrivi = millisecondi, max 30 s).
        // Baileys non batte i caratteri uno a uno: mostra solo lo stato e poi manda il messaggio intero.
        const ms = Math.min(Math.max(parseInt(scrivi, 10) || 0, 0), 30000);
        if (ms) {
          try {
            await sock.presenceSubscribe(jid).catch(() => {});
            await sock.sendPresenceUpdate('composing', jid);
            await new Promise((r) => setTimeout(r, ms));
            await sock.sendPresenceUpdate('paused', jid);
          } catch (e) { log('Stato «sta scrivendo» non inviato:', String(e)); }
        }
        // scheda contatto: sul telefono compare «Salva contatto»
        let inviato;
        // v3.61.0: evento di WhatsApp (come «📎 → Evento» sul telefono): nome, descrizione, inizio/fine, luogo
        if (evento) inviato = await sock.sendMessage(jid, { event: { name: evento.nome || 'Appuntamento', description: evento.descrizione || '',
          startDate: new Date(evento.inizio), endDate: evento.fine ? new Date(evento.fine) : undefined,
          location: evento.luogo ? { name: evento.luogo } : undefined, extraGuestsAllowed: false } });
        else if (vcard) inviato = await sock.sendMessage(jid, { contacts: { displayName: nome || 'Contatto', contacts: [{ displayName: nome || 'Contatto', vcard }] } });
        // immagine (base64) con il testo come didascalia: biglietti di fidelizzazione
        // documento (PDF, Word…) con didascalia: condivisione dei documenti da VinS (v3.5)
        else if (documento) inviato = await sock.sendMessage(jid, { document: Buffer.from(documento, 'base64'), mimetype: mime || 'application/pdf', fileName: nomeFile || 'documento.pdf', caption: testo || '' });
        else if (immagine) inviato = await sock.sendMessage(jid, { image: Buffer.from(immagine, 'base64'), mimetype: mime || 'image/png', caption: testo || '' });
        else inviato = await sock.sendMessage(jid, { text: testo });
        if (inviato && inviato.key) inviatiDaVins.add(inviato.key.id);
        res.end(JSON.stringify({ ok: true, id: inviato && inviato.key ? inviato.key.id : '' }));
      } catch (e) {
        res.statusCode = 500; res.end(JSON.stringify({ errore: String(e) }));
      }
    });
    return;
  }
  res.statusCode = 404; res.end(JSON.stringify({ errore: 'endpoint sconosciuto' }));
}).listen(PORTA, '127.0.0.1', () => log('In ascolto su http://127.0.0.1:' + PORTA));

avvia().catch((e) => log('Errore fatale:', e));
