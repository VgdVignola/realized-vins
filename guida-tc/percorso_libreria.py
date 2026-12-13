"""VinS Realized · dove sta l'archivio della libreria atti (9904).
Sul server Windows (Ubuntu in WSL2) = C:\\Realized\\library  →  /mnt/c/Realized/library (creata se manca).
Sul Mac resta la cartella iCloud Realized/libreria-atti. Si può forzare con la variabile VINS_LIBRERIA."""
import os

ICLOUD_MAC = os.path.expanduser(os.environ.get('VINS_REALIZED', '~/Hermes/Realized - VinS/realized-dati') + '/libreria-atti')
WINDOWS = '/mnt/c/Realized/library'


def libreria_base():
    p = os.environ.get('VINS_LIBRERIA') or (WINDOWS if os.path.isdir('/mnt/c') else ICLOUD_MAC)
    os.makedirs(p, exist_ok=True)
    return p
