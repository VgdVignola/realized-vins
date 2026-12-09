"""Itinerari: ordine migliore delle tappe di un giro a partire da una matrice dei
tempi di percorrenza (secondi). Modulo puro: la matrice la prepara server.py con
Google Route Matrix (via Composio) o, se non disponibile, con una stima in linea d'aria."""

import itertools
import math

MODI_GOOGLE = {'DRIVE': 'driving', 'TWO_WHEELER': 'two-wheeler', 'WALK': 'walking',
               'TRANSIT': 'transit', 'BICYCLE': 'bicycling'}
VELOCITA_STIMA = {'DRIVE': 22, 'TWO_WHEELER': 26, 'WALK': 4.5, 'TRANSIT': 15, 'BICYCLE': 13}  # km/h in citta'


def km_linea_aria(a, b):
    r = 6371.0
    la1, lo1, la2, lo2 = map(math.radians, (a['lat'], a['lng'], b['lat'], b['lng']))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def matrice_stimata(punti, modo='DRIVE'):
    """Tempi e km stimati: distanza in linea d'aria x 1,35 (strade non dritte)."""
    v = VELOCITA_STIMA.get(modo, 22)
    km = [[round(km_linea_aria(a, b) * 1.35, 2) for b in punti] for a in punti]
    sec = [[int(k / v * 3600) for k in riga] for riga in km]
    return sec, km


def costo(ordine, m, ritorno=False):
    t = sum(m[ordine[i]][ordine[i + 1]] for i in range(len(ordine) - 1))
    return t + (m[ordine[-1]][ordine[0]] if ritorno and len(ordine) > 1 else 0)


def ottimizza(m, ritorno=False):
    """Ordine delle tappe (indici) che parte sempre da 0 e minimizza il tempo totale.
    Fino a 8 tappe prova tutte le combinazioni; oltre, vicino piu' prossimo + 2-opt."""
    n = len(m)
    if n <= 2:
        return list(range(n))
    resto = list(range(1, n))
    if len(resto) <= 8:
        return min(([0] + list(p) for p in itertools.permutations(resto)),
                   key=lambda o: costo(o, m, ritorno))
    ordine, liberi = [0], set(resto)
    while liberi:
        ultimo = ordine[-1]
        prossimo = min(liberi, key=lambda j: m[ultimo][j])
        ordine.append(prossimo)
        liberi.remove(prossimo)
    migliorato = True
    while migliorato:
        migliorato = False
        for i in range(1, n - 1):
            for j in range(i + 1, n):
                prova = ordine[:i] + ordine[i:j + 1][::-1] + ordine[j + 1:]
                if costo(prova, m, ritorno) < costo(ordine, m, ritorno):
                    ordine, migliorato = prova, True
    return ordine


def link_google(punti, modo='DRIVE', ritorno=False):
    """Link che apre il giro in Google Maps con tutte le tappe (fino a 9 intermedie)."""
    coord = ['%s,%s' % (p['lat'], p['lng']) for p in punti]
    if ritorno:
        coord.append(coord[0])
    if len(coord) < 2:
        return ''
    url = 'https://www.google.com/maps/dir/?api=1&origin=%s&destination=%s&travelmode=%s' % (
        coord[0], coord[-1], MODI_GOOGLE.get(modo, 'driving'))
    if len(coord) > 2:
        url += '&waypoints=' + '%7C'.join(coord[1:-1][:9])
    return url
