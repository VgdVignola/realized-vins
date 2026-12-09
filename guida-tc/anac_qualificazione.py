"""VinS Realized · Qualificazione ANAC delle stazioni appaltanti (D.Lgs. 36/2023 art. 62-63, All. II.4).
Legge l'Excel pubblico «Download Elenco SA Qualificate» (portale-servizi.anticorruzione.it/qualificazione,
endpoint /qualificazione-api//api/public/classifica/download-excel) e scrive dati/anac-qualificazione.json per codice fiscale.
Uso: python3 anac_qualificazione.py <file.xlsx>"""
import json, os, sys, datetime, openpyxl
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'dati')
FOGLI = {'Prog&Aff - Lavori': 'affLavori', 'Prog&Aff - Servizi e Forniture': 'affSF', 'Esec - Lavori': 'esecLavori', 'Esec - Servizi e Forniture': 'esecSF', 'Qualificate di Diritto': 'diritto'}
def leggi(p):
    out = {}
    for ws in openpyxl.load_workbook(p, read_only=True):
        k = FOGLI.get(ws.title)
        if not k: continue
        R = list(ws.iter_rows(values_only=True)); H = R[1]
        for r in R[2:]:
            if not r or not r[0]: continue
            d = dict(zip(H, r)); cf = str(d['Codice Fiscale']).strip().zfill(11)
            out.setdefault(cf, {'denominazione': d.get('Denominazione', '')})[k] = True if k == 'diritto' else {
                'livello': d.get('Livello di Qualificazione'), 'data': d.get('Data Qualificazione'), 'cuc': d.get('Centrale di committenza'),
                'riserva': d.get('Qualificazione con riserva'), 'perTerzi': d.get('Disponibile per terzi')}
    return out
if __name__ == '__main__':
    q = leggi(sys.argv[1])
    json.dump({'letto': datetime.date.today().isoformat(), 'fonte': 'ANAC · Elenco SA qualificate (Excel pubblico)', 'url': 'https://portale-servizi.anticorruzione.it/qualificazione',
               'file': os.path.abspath(sys.argv[1]), 'sa': q}, open(os.path.join(DATI, 'anac-qualificazione.json'), 'w'), ensure_ascii=False)
    print(len(q), 'stazioni appaltanti')
