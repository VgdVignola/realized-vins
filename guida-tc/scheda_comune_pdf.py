"""VinS Realized · compatibilità: genera(ipa) → PDF A4 a colori della scheda dinamica (scheda_comune.py), rifatto solo se i dati sono cambiati.
Usato da Telegram/VgdV, WhatsApp, mappa. La vecchia scheda «formato telefono» è in scheda_comune_pdf_vecchia.py.txt."""
import scheda_comune as SC
def genera(ipa): return SC.pdf(ipa)
def html_scheda(ipa): return SC.html(ipa, stampa=True)
