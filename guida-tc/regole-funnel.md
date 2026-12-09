---
titolo: Regole e istruzioni dei funnel (pagine pubbliche di VinS)
versione: 1.0.0
data: 2026-10-04
fonti: decisioni di Vincenzo (04/10/2026); prenota.py (stile delle pagine pubbliche); AGENTS.md (messaggi ai clienti, dati dei clienti); mansionario (telefonate 9–12:30, mai lo scontro con l'amministratore)
nota: ogni sezione «## chiave» è mostrata nel riquadro del funnel in VinS → 🌐 Funnel e si modifica da lì.
---

## generale
### A chi parlano
- Le pagine pubbliche le aprono **clienti** (amministratori, condòmini, privati) e **famiglia**. Per i clienti valgono il tono e l'immagine di Realized S.r.l.: cortesi, chiari, professionali, con il «lei». Per la famiglia si usa il «tu» (pagina della macchina).
- Ogni pagina ha **uno scopo solo** (scegliere un orario, confermare, segnare un giorno): niente menu, niente link verso altre parti di VinS.

### Interfaccia grafica (uguale per tutte le pagine ai clienti)
- **Colori**: blu Realized S.r.l. `#1D3F8F` per la testata e i titoli; giallo `#F5E84B` solo per l'occhiello e i link sulla testata; sfondo `#f4f6fb`; testo `#1f2a44`.
  - Azione positiva (conferma, salva): verde `#159c62` su bianco.
  - Azione secondaria (sposta): azzurro chiaro `#e8f1fb` con testo blu.
  - Azione negativa (disdici): bianco con testo rosso `#c0392b` e bordo rosa: mai un tasto rosso pieno.
- **Struttura**: testata blu arrotondata (occhiello in maiuscolo, titolo «Buongiorno Nome», una o due frasi su cosa fare) → riquadri bianchi con il titolo del passo → piè di pagina grigio «Arch. Vincenzo Vignola — Tecnico Commerciale Realized S.r.l.».
- **Telefono prima di tutto**: larghezza massima 520 px, margini 16 px, tasti a tutta larghezza alti almeno 44 px, testo almeno 15–16 px, scelte grandi da toccare (riquadri con bordo, non puntini piccoli).
- **Font di sistema** (Apple/Android): niente font esterni, niente script esterni, niente tracciamenti. La pagina deve aprirsi anche con rete debole.
- **Parole**: frasi brevi, verbi chiari («Confermo», «Preferisco un altro giorno», «Non posso più venire»). Date per esteso («martedì 6 ottobre alle 10:00»). Niente sigle interne (Q1, CTA, bozza, token).
- **Dopo l'azione**: sempre una pagina di esito chiara e gentile («Grazie, ho ricevuto la sua conferma») con cosa succede dopo.
- **Errori**: link scaduto o sbagliato → «Pagina non trovata» senza dettagli tecnici, con l'invito a scrivere o chiamare Vincenzo.

### Sicurezza e dati
- Solo pagine con **codice personale** (16–40 caratteri casuali); tutto il resto risponde 404. Funnel aperto solo sulla porta 9960.
- In pagina compaiono **solo** i dati del destinatario (nome, suo appuntamento): mai altri clienti, morosità, note interne, numeri di altri.
- Un link si disattiva da VinS → 🌐 Funnel (✕). Se un link finisce in mani sbagliate: disattivarlo e crearne uno nuovo.
- Ogni azione del cliente arriva a Vincenzo (agenda, Telegram) e resta registrata.

## telefonate
### Scopo
Il cliente sceglie da solo quando essere chiamato, senza scambi di messaggi.

### Regole
- Link **personale** per cliente, creato da VinS (scheda del cliente o 🌐 Funnel → Crea link). Il messaggio con il link **lo invia Vincenzo** (ai clienti serve sempre il suo ok).
- Durata **15 minuti**; solo dentro le **fasce telefoniche** (provvisorio: mar–ven 9:00–12:30; il lunedì escluso come da mansionario); nessun limite giornaliero.
- Sempre **5 minuti di cuscinetto** con qualsiasi altro impegno; prenotabile almeno **2 ore** prima, nei prossimi **10 giorni lavorativi**.
- La telefonata **entra subito in agenda** (Q1), con avvisi 30′ e 5′ prima (Telegram + Google Calendar) e il numero da chiamare.
- Dopo la telefonata: nota obbligatoria + prossimo passo con data; senza date il cliente diventa «da stimolare».

### Interfaccia
- Testata: occhiello «TELEFONATA», titolo «Buongiorno Nome», frase «Scelga quando preferisce che la chiami: la telefonata dura circa 15 minuti».
- Orari raggruppati **per giorno** (data per esteso), riquadri da toccare; sotto: numero da chiamare (già compilato, modificabile) e un campo facoltativo «Di cosa vuole parlare?».
- Esito: «Perfetto, la chiamerò giovedì 8 ottobre alle 10:15».

## appuntamento
### Scopo
Il cliente vede il suo appuntamento e lo conferma, lo sposta o lo disdice.

### Regole
- Link nella **conferma** e nei **solleciti** (solo se la pagina è attiva, beta).
- Conferma = come rispondere «1»: si fermano i solleciti, parte il recap.
- Sposta: si propongono **2 date** entro **7 giorni lavorativi**, compatibili con l'agenda; il cliente può anche indicare lui un giorno. Lo spostamento arriva a Vincenzo, che lo approva.
- Disdici: si chiede (facoltativo) il motivo; Vincenzo viene avvisato e il cliente viene richiamato entro 2 giorni.
- Le persone **in copia** non devono confermare.

### Interfaccia
- Testata con il titolo dell'appuntamento, data per esteso, ora, luogo con link a Google Maps e «Aggiungi al calendario».
- Tre tasti in quest'ordine: **✅ Confermo** (verde) · **🔁 Preferisco un altro giorno** (azzurro) · **Non posso più venire** (bianco, testo rosso).
- Mai mettere fretta o tono di rimprovero, anche dopo i solleciti.

## macchina
### Scopo
Calendario condiviso con Tiziana: chi ha la macchina e i giorni di lavoro di Tiziana (farmacia), fino al 2030.

### Regole
- Base: lunedì, martedì, giovedì, venerdì → Tiziana; mercoledì → Vincenzo; sabato e domenica liberi.
- Si salva solo ciò che differisce dalla base. Tasto «🔓 Libera la macchina» per il singolo giorno, «↩ Ripristina» per tornare alla base.
- Per ogni giorno: indirizzo della farmacia (con Maps) e nota.
- VinS legge la disponibilità: senza macchina niente appuntamenti in provincia.
- Il link è familiare (tono «tu»); se va rifatto, 🌐 Funnel → Nuovo link e va rimandato a Tiziana.

### Interfaccia
- Un mese per volta con le frecce; mini-calendario in alto con colori leggibili a colpo d'occhio: **rosso** Tiziana, **verde** disponibile, **giallo** mezza giornata, 💊 se c'è la farmacia.
- Ogni giorno: tasto in alto a destra, mattina/pomeriggio, farmacia, nota. Invio = salva (non libera giorni).

