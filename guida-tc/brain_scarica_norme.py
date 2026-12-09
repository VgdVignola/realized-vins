"""VinS Realized · scarica in PDF le norme dello Stato citate nel second brain (Normattiva → PDF della Gazzetta Ufficiale). 03/12/2026
Uso: python3 brain_scarica_norme.py      (salta i file già presenti; esito in fonti-ufficiali/_esito-scarico.json)"""
import os, re, json, time, urllib.request

QUI = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.abspath(os.path.join(QUI, '..', 'companybrain', '11_Appalti', 'fonti-ufficiali'))
UA = {'User-Agent': 'Mozilla/5.0'}
# (gruppo, urn senza data, nome del file)
NORME = [
 ('A_appalti', 'legge:2025;16', 'L-16-2025_modifica-codice'), ('A_appalti', 'legge:2025;40', 'L-40-2025_modifica-codice'),
 ('A_appalti', 'legge:2025;42', 'L-42-2025_modifica-codice'), ('A_appalti', 'legge:2025;69', 'L-69-2025_modifica-codice'),
 ('A_appalti', 'decreto.legge:2025;73', 'DL-73-2025'), ('A_appalti', 'legge:2025;105', 'L-105-2025_conversione-DL-73'),
 ('A_appalti', 'decreto.legge:2025;127', 'DL-127-2025'), ('A_appalti', 'legge:2025;164', 'L-164-2025_conversione-DL-127'),
 ('A_appalti', 'legge:2025;199', 'L-199-2025'), ('A_appalti', 'legge:2026;34', 'L-34-2026'), ('A_appalti', 'decreto.legge:2026;220', 'DL-220-2026'),
 ('A_appalti', 'legge:2010;136', 'L-136-2010_tracciabilita-flussi'), ('A_appalti', 'decreto.legislativo:2011;159', 'DLgs-159-2011_codice-antimafia'),
 ('B_energia', 'decreto.legge:2026;144', 'DL-144-2026_decreto-PA-2026'), ('B_energia', 'legge:2026;174', 'L-174-2026_conversione-DL-144'),
 ('B_energia', 'decreto.legislativo:2014;102', 'DLgs-102-2014_efficienza-energetica'), ('B_energia', 'decreto.legislativo:2008;115', 'DLgs-115-2008_ESCo-EPC'),
 ('B_energia', 'legge:1991;10', 'L-10-1991_energy-manager'), ('B_energia', 'decreto.legislativo:2021;199', 'DLgs-199-2021_rinnovabili-CER'),
 ('B_energia', 'legge:1989;39', 'L-39-1989'), ('B_energia', 'decreto.legge:2014;34', 'DL-34-2014'),
 ('C_enti-locali', 'decreto.legislativo:2000;267', 'DLgs-267-2000_TUEL'), ('C_enti-locali', 'decreto.legislativo:2011;118', 'DLgs-118-2011_bilanci-armonizzati'),
 ('C_enti-locali', 'decreto.legislativo:2013;33', 'DLgs-33-2013_trasparenza'), ('C_enti-locali', 'legge:1990;241', 'L-241-1990_procedimento-accesso'),
 ('C_enti-locali', 'decreto.legislativo:2001;165', 'DLgs-165-2001_pubblico-impiego'), ('C_enti-locali', 'decreto.del.presidente.della.repubblica:2000;445', 'DPR-445-2000_autocertificazioni'),
 ('C_enti-locali', 'decreto.legislativo:2005;206', 'DLgs-206-2005_codice-consumo'),
 ('D_fisco', 'decreto.del.presidente.della.repubblica:1972;633', 'DPR-633-1972_IVA'), ('D_fisco', 'decreto.legislativo:1995;504', 'DLgs-504-1995_testo-unico-accise'),
 ('D_fisco', 'decreto.legge:2018;119', 'DL-119-2018'), ('D_fisco', 'legge:2018;136', 'L-136-2018_conversione-DL-119'),
 ('D_fisco', 'legge:2012;16', 'L-16-2012'), ('D_fisco', 'legge:2004;311', 'L-311-2004_finanziaria-2005'),
 ('D_fisco', 'decreto.del.presidente.della.repubblica:1998;322', 'DPR-322-1998_dichiarazioni'), ('D_fisco', 'legge:2014;80', 'L-80-2014_art5-immobili'),
 ('D_fisco', 'decreto.del.presidente.della.repubblica:2001;380', 'DPR-380-2001_testo-unico-edilizia'),
]

def get(url, t=180):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t).read()

def main():
    esito = []
    for gr, urn, nome in NORME:
        d = os.path.join(DEST, gr); os.makedirs(d, exist_ok=True)
        if any(f.endswith('_' + nome + '.pdf') for f in os.listdir(d)): esito.append({'norma': nome, 'esito': 'già presente'}); continue
        try:
            h = get('https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:' + urn, 60).decode('utf-8', 'ignore')
            m = re.search(r'href="(https://www\.gazzettaufficiale\.it/eli/gu/(\d{4})/(\d\d)/(\d\d)/[^"]*pdf)"', h)
            if not m: esito.append({'norma': nome, 'esito': 'PDF GU non trovato su Normattiva'}); print('✗', nome); continue
            pdf = get(m.group(1))
            if not pdf.startswith(b'%PDF') or len(pdf) < 2000: esito.append({'norma': nome, 'esito': 'file non valido'}); print('✗', nome); continue
            f = '%s-%s-%s_GU_%s.pdf' % (m.group(2), m.group(3), m.group(4), nome)
            open(os.path.join(d, f), 'wb').write(pdf)
            esito.append({'norma': nome, 'esito': 'scaricato', 'file': gr + '/' + f, 'mb': round(len(pdf) / 1e6, 1), 'fonte': m.group(1)}); print('✓', f, round(len(pdf) / 1e6, 1), 'MB')
        except Exception as e:
            esito.append({'norma': nome, 'esito': 'errore: %s' % e}); print('✗', nome, e)
        time.sleep(1.5)
    json.dump(esito, open(os.path.join(DEST, '_esito-scarico.json'), 'w'), ensure_ascii=False, indent=1)

if __name__ == '__main__': main()
