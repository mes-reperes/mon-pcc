/* Copie les fichiers du site (racine du dépôt) dans app/www, que Capacitor intègre à l'application.
   Le service worker n'est pas copié : dans l'application, tous les fichiers sont déjà sur le téléphone. */
import { cpSync, rmSync, mkdirSync, existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const app = join(dirname(fileURLToPath(import.meta.url)), '..');
const root = join(app, '..');
const www = join(app, 'www');
const ITEMS = ['index.html', 'css', 'js', 'icons', 'manifest.webmanifest', 'manifest-en.webmanifest'];

rmSync(www, { recursive: true, force: true });
mkdirSync(www, { recursive: true });
for (const item of ITEMS) {
  const src = join(root, item);
  if (!existsSync(src)) throw new Error(`Fichier du site introuvable : ${item}`);
  cpSync(src, join(www, item), { recursive: true });
}
// Dans l'application, Ma boussole bien-être n'est plus « sur le même site » : son adresse est ajoutée
// aux cadres autorisés, seulement dans la copie (la politique de sécurité du site ne change pas).
const index = join(www, 'index.html');
const html = readFileSync(index, 'utf8');
const patched = html.replace("frame-src 'self' ", "frame-src 'self' https://mes-reperes.github.io ");
if (patched === html) throw new Error("Politique de sécurité (frame-src) introuvable dans index.html");
writeFileSync(index, patched);
console.log(`Site copié dans ${www}`);
