/* VinS — service worker minimo: serve solo a rendere l'app installabile; i dati arrivano sempre dal server */
self.addEventListener('install', e => self.skipWaiting());
self.addEventListener('activate', e => self.clients.claim());
self.addEventListener('fetch', () => {});
