/*
 * Mon PCC — adaptations pour les applications Android et iOS (dossier app/, Capacitor).
 * Sur le site, ce fichier ne fait rien : isNative vaut false et aucune fonction du navigateur n'est modifiée.
 *
 * Dans l'application, le site est affiché par la vue web du téléphone, qui ne sait ni télécharger
 * un fichier ni ouvrir le menu de partage. Ce fichier les remplace par les modules natifs
 * Share et Filesystem : le fichier est écrit dans le cache privé de l'application, puis le menu de
 * partage du téléphone s'ouvre (Enregistrer dans Fichiers, Drive, messagerie…). Rien n'est envoyé
 * sans que la personne choisisse elle-même la destination.
 */

const C = window.Capacitor;
export const isNative = !!(C && typeof C.isNativePlatform === 'function' && C.isNativePlatform());
export const nativePlatform = isNative ? C.getPlatform() : 'web';

/** Adresse publique de Mon PCC (le site), utilisée par l'application pour les liens et le QR code. */
export const SITE_URL = 'https://mes-reperes.github.io/mon-pcc/';

/** Dossier du site : adresse de la page sur le web, adresse publique dans l'application. */
export function siteBase() {
  return isNative ? SITE_URL : location.origin + location.pathname.replace(/[^/]*$/, '');
}

const plugins = () => (isNative && C.Plugins) || {};
const TMP = 'partage';

function blobToBase64(blob) {
  return new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(String(r.result).split(',')[1] || '');
    r.onerror = () => reject(r.error);
    r.readAsDataURL(blob);
  });
}

const safeName = (name) => String(name || 'fichier').replace(/[\\/:*?"<>|]+/g, '-').slice(0, 120);

/** Écrit le fichier dans le cache privé de l'application et renvoie son adresse locale. */
async function writeTemp(file, i) {
  const { Filesystem } = plugins();
  const res = await Filesystem.writeFile({
    path: `${TMP}/${Date.now()}-${i}/${safeName(file.name)}`,
    data: await blobToBase64(file),
    directory: 'CACHE',
    recursive: true,
  });
  return res.uri;
}

/** Les fichiers partagés précédemment sont effacés au démarrage : rien ne s'accumule sur le téléphone. */
async function cleanTemp() {
  try { await plugins().Filesystem.rmdir({ path: TMP, directory: 'CACHE', recursive: true }); } catch { /* rien à effacer */ }
}

async function nativeShare(data = {}) {
  const { Share } = plugins();
  try {
    if (data.files && data.files.length) {
      const files = [];
      for (let i = 0; i < data.files.length; i++) files.push(await writeTemp(data.files[i], i));
      await Share.share({ title: data.title, dialogTitle: data.title, files });
    } else {
      await Share.share({ title: data.title, dialogTitle: data.title, text: data.text, url: data.url });
    }
  } catch (e) {
    if (/cancel/i.test(String(e && (e.message || e)))) throw new DOMException('Partage annulé', 'AbortError');
    throw e;
  }
}

/** « Télécharger » dans l'application : ouvre le menu de partage avec le fichier. */
export async function saveFileNative(blob, name) {
  const file = blob instanceof File ? blob : new File([blob], name, { type: blob.type });
  try { await nativeShare({ files: [file], title: name }); } catch (e) { if (e.name !== 'AbortError') throw e; }
}

if (isNative) {
  const define = (k, v) => { try { Object.defineProperty(navigator, k, { value: v, configurable: true, writable: true }); } catch { /* ignoré */ } };
  define('share', nativeShare);
  define('canShare', (d) => !!d && (!!(d.files && d.files.length) || !!d.text || !!d.url || !!d.title));
  document.documentElement.dataset.native = nativePlatform;
  cleanTemp();
}
