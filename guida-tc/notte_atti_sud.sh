#!/bin/bash
# Notte 27→28/11/2026: atti su energia per Basilicata, Puglia, Calabria (solo Python), poi archivio iCloud.
cd "$(dirname "$0")"
LOG=/tmp/notte_atti_sud.log
echo "inizio $(date)" > $LOG
for REG in "PZ MT" "BA BT BR FG LE TA" "CS CZ KR RC VV"; do
  echo "=== $REG $(date)" >> $LOG
  python3 estrai_atti_energia.py $REG >> $LOG 2>&1
  python3 archivia_atti_energia.py $REG >> $LOG 2>&1
done
python3 -c "
import server
server.registra_versione('aggiunto','Notte 27-28/11/2026: estrazione approfondita atti energia/gas (solo Python) per Basilicata, Puglia, Calabria con gli adattatori Halley/ISTAT, OpenWeb, jcityGov, SmartPA, VenereWeb, Tinnvision; archiviati in iCloud 02_Energia/albo-pretorio.','estrai_atti_energia.py, archivia_atti_energia.py, notte_atti_sud.sh')
" >> $LOG 2>&1
echo "fine $(date)" >> $LOG
