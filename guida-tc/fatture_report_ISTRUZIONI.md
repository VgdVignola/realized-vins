# Report PDF di comparazione energia (9003) — come è fatto

Il report è un **fascicolo A4 da stampare fronte-retro**. Si crea da solo accanto a ogni file
`Comparazione_<Comune>_<gestore>_<data fattura>_pod<N>.xlsx`, con lo stesso nome e l'estensione `.pdf`.
Lo trovi nella 9003, sezione «Archivio delle attività», link **Report PDF**.

## Da dove vengono i numeri
Il PDF **non fa calcoli suoi**. Legge l'xlsx già ricalcolato da LibreOffice (copia in `uscita/.calcolati/`):

| Foglio xlsx | Cosa prende il report |
|---|---|
| CONFRONTO | spesa di oggi e stimata per ogni POD, totale, mese per mese |
| MIGLIORIE | potenza impegnata e usata, minore spesa stimata da taratura e reattiva |
| LEGENDA | PUN per fascia (F1, F2, F3, F0) mese per mese |
| ECONENERGIA (riga 5) | parametri dell'offerta: moltiplicatore, alfa, componenti, quota fissa |

Criticità e interventi vengono da `fatture_analisi.py` (`anomalie_pod`, `interventi`).
Per cambiare un numero nel PDF si cambia l'xlsx (PUN, offerte, parametri) e si rigenera la Comparazione.

## Aggiornamento mese per mese
1. Nella pagina **Offerte e PUN** della 9003 aggiungi il PUN del mese. Se servono, aggiorna i prezzi delle offerte.
2. Sul Comune premi **Crea**: nascono un nuovo xlsx e un nuovo PDF. I vecchi file restano.

## Le pagine (aperto il fascicolo: SINISTRA = oggi, DESTRA = con l'offerta)
| Pagina | Contenuto |
|---|---|
| 1 | copertina, introduzione e inquadramento del Comune (provincia, POD, fornitore, periodo, kWh, spese, differenza, ottimizzazioni) |
| 2 · 3 | **tabella dei contatori**, fino a 12 per coppia di pagine. Le righe di sinistra e di destra sono allineate. Con più contatori si aggiungono altre coppie |
| poi | tutto il Comune: oggi e con l'offerta, mese per mese, con la stessa scala |
| poi | il PUN per fascia (24 mesi) e «Dove conviene l'offerta»: prezzo dell'offerta e del fornitore di oggi ricalcolati con lo STESSO PUN mese per mese (parametri dai fogli ATTUALE ed ECONENERGIA, pesati sui kWh), PUN al quale si equivalgono, mesi favorevoli |
| ultima | «E adesso?» con i passi da fare. Se le pagine sono dispari si aggiunge una pagina bianca |

## Colori (sempre chiari, il testo resta scuro)
Le sfumature vanno dal bianco al colore pieno: **più è scuro, più il valore è grande**.
- **Verde**: differenza a favore del Comune (€ e %).
- **Rosso**: si spenderebbe di più, oppure prezzo al kWh di oggi alto rispetto agli altri contatori.
- **Blu**: minore spesa stimata sistemando il contatore (potenza, rifasamento).
- **Giallo**: qualcosa da controllare. Più note ci sono, più è scuro.

La funzione è `sfuma(t, tono)` in `fatture_report.py`. `t` va da 0 a 1, i toni sono nel dizionario `COLORI`.

## Regole del testo
- Linguaggio da ragazzi: frasi corte, paragoni come «quanto N famiglie» e «€ al mese / al giorno».
- **Mai promettere risparmi** (regola 5 del CLAUDE.md): si scrive «differenza stimata» e «minore spesa stimata».
  Ogni pagina ha a piè di pagina «Simulazione… Non è una promessa di risparmio».
- La **filigrana SIMULAZIONE – prezzi da confermare** sulle pagine di destra resta finché l'offerta non ha
  `"confermata": true` nel suo JSON (`offerte.json` o `fornitori_riferimento.json`).

## Dove mettere le mani nel codice
- `fatture_report.py`, in `crea_report()`: l'ordine delle pagine.
  - `Report.pagina(lato, titolo)`: intestazione, fascia colorata, piè di pagina.
  - `tabella()`, `sfuma()`, `legenda()`: le tabelle dei contatori.
  - `barre()`, `linee()`, `barra_doppia()`, `numerone()`: i grafici e i numeri grandi.
- `fatture_archivio.py`, in `compila_xlsx()`: crea il PDF dopo il ricalcolo. Se qualcosa va storto, l'xlsx si crea lo stesso.
- Prova senza server: `python3 fatture_report.py <xlsx calcolato> <Comune> prova.pdf`.

## Requisiti sul server
`reportlab` (è in `server-windows/requirements.txt`) e LibreOffice (`attiva_9003.sh`). Senza LibreOffice niente PDF.
