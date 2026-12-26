/* Mon PCC — service worker : fonctionnement hors connexion.
   Il ne met en cache que les fichiers de l'application, jamais les données du plan. */
const CACHE = 'mon-pcc-v2.30.0';
// Le stockage du navigateur est commun à tous les sites de la même adresse (dont Ma boussole bien-être) :
// à la mise à jour, on ne supprime que les anciennes versions de Mon PCC.
const BOUSSOLE = new URL('../ma-boussole-bien-etre/', location.href).pathname;
const isOldCache = (k) => k.startsWith('mon-pcc-') && k !== CACHE;
const FILES = [
  './', './index.html', './css/style.css',
  './js/app.js', './js/i18n.js', './js/data.js', './js/data-ado.js', './js/data-en.js', './js/data-ado-en.js', './js/storage.js', './js/export.js', './js/media.js', './js/share.js', './js/pdf.js', './js/planpdf.js', './js/summary.js', './js/voice.js', './js/crisiscard.js', './js/lockscreen.js', './js/resources.js', './js/embed.js', './js/exercises.js', './js/early.js', './js/native.js', './js/move.js', './js/vendor/qrcode.js',
  './manifest.webmanifest', './manifest-en.webmanifest', './icons/icon.svg', './icons/icon-192.png', './icons/shortcut-crise-192.png', './icons/icon-512.png',
  './icons/icon-maskable-512.png', './icons/apple-touch-icon.png', './icons/cc-by-nc-sa.svg',
];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(FILES)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter(isOldCache).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;
  // Ma boussole a ses propres caches : ne pas y toucher, sinon ses sons sont gardés en double
  // et la liste des sons, gardée ici, ne signale plus les nouveautés
  if (new URL(req.url).pathname.startsWith(BOUSSOLE)) return;
  e.respondWith(
    caches.match(req, { ignoreSearch: true }).then((hit) => hit || fetch(req).then((res) => {
      if (res.ok) { const copy = res.clone(); caches.open(CACHE).then((c) => c.put(req, copy)); }
      return res;
    }).catch(() => caches.match('./index.html'))),
  );
});
