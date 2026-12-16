"""VinS Realized · RECAP dei Comuni → dal 16/12/2026 (v2.30.0) è il file UNICO delle schede dei Comuni (schede_xlsx.py).
Decisione di Vincenzo: un solo Excel al posto di recap, scadenze e priorità. Il vecchio recap (Cruscotto, fogli per regione, OpenCUP, Opere,
Spesa per natura, Pagamenti) resta nella storia del repository (versione v2.29.1) se servisse recuperarlo.
Il nome resta perché lo chiamano aggiorna_tutto.sh e aggiorna_comune.py.
Uso: python3 recap_xlsx.py [cartella]  → dati/schede-xlsx/AAAA-MM-GG_Schede-Comuni.xlsx (+ copia nella cartella, se indicata)"""
import os, sys, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import schede_xlsx as SX

if __name__ == '__main__':
    f = SX.salva()
    if len(sys.argv) > 1:
        os.makedirs(sys.argv[1], exist_ok=True); shutil.copy2(f, os.path.join(sys.argv[1], os.path.basename(f))); print('copia in', sys.argv[1])
