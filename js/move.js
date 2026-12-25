/*
 * Mon PCC — changement d'adresse (rodtrip2.github.io → mes-reperes.github.io).
 *
 * Le navigateur range le plan par adresse : la nouvelle ne peut pas lire l'ancienne. Le plan passe donc
 * directement d'une page à l'autre, sur le même appareil (postMessage), sans serveur, quand la personne
 * le demande. Un plan protégé par un code est copié tel quel, chiffré : le code reste le même.
 */
import * as media from './media.js';
import { isNative } from './native.js';

/** Passer à true sur l'ancien site, une fois la nouvelle adresse en ligne et vérifiée. Sans effet ailleurs. */
export const MOVED = false;

const OLD_ORIGIN = 'https://rodtrip2.github.io';
export const NEW_BASE = 'https://mes-reperes.github.io/mon-pcc/';
const NEW_ORIGIN = new URL(NEW_BASE).origin;

export const isOldSite = !isNative && location.origin === OLD_ORIGIN;
export const isNewSite = !isNative && location.origin === NEW_ORIGIN;
export const moving = isOldSite && MOVED;

const DONE = 'monpcc.transfere';
export const TO_CLEAN = 'monpcc.aNettoyer';
const PLAN = 'monpcc.v1';
const SNAP = 'monpcc.crisisSnap';
const KEYS = [PLAN, SNAP, 'monpcc.crisisOpen', 'monpcc.lang', 'monpcc.country', 'monpcc.text', 'monpcc.easy',
  'monpcc.tts', 'monpcc.dictee', 'monpcc.embedOk'];

export const transferred = () => { try { return localStorage.getItem(DONE); } catch { return null; } };
export const markTransferred = () => localStorage.setItem(DONE, new Date().toISOString());
export const clearTransferred = () => localStorage.removeItem(DONE);

/** Ancienne adresse : ouvre la nouvelle et lui remet le plan quand elle est prête. onState('envoi' | 'recu' | 'refus' | 'echec') */
export function sendPlan(onState) {
  const w = window.open(NEW_BASE + '#/recevoir', '_blank');
  if (!w) { onState('echec'); return; }
  const timer = setTimeout(() => onState('echec'), 20000);
  const listen = async (e) => {
    if (e.origin !== NEW_ORIGIN || e.source !== w) return;
    if (e.data?.type === 'pcc-pret') {
      clearTimeout(timer);
      try {
        const local = {};
        for (const k of KEYS) { const v = localStorage.getItem(k); if (v !== null) local[k] = v; }
        w.postMessage({ type: 'pcc-plan', local, media: await media.exportRaw() }, NEW_ORIGIN);
        onState('envoi');
      } catch { onState('echec'); }
    } else if (e.data?.type === 'pcc-recu') {
      window.removeEventListener('message', listen);
      markTransferred();
      onState('recu');
    } else if (e.data?.type === 'pcc-refus') {
      window.removeEventListener('message', listen);
      onState('refus');
    }
  };
  window.addEventListener('message', listen);
}

let waiting = null;
/** Nouvelle adresse : attend le plan. Renvoie false si la page n'a pas été ouverte par l'ancienne. */
export function waitForPlan(onPlan) {
  if (!isNewSite || !window.opener) return false;
  if (waiting) window.removeEventListener('message', waiting);
  waiting = (e) => {
    if (e.origin !== OLD_ORIGIN || e.source !== window.opener || e.data?.type !== 'pcc-plan') return;
    if (typeof e.data.local?.[PLAN] === 'string') onPlan(e.data);
  };
  window.addEventListener('message', waiting);
  window.opener.postMessage({ type: 'pcc-pret' }, OLD_ORIGIN);
  return true;
}

export const answer = (type) => window.opener?.postMessage({ type }, OLD_ORIGIN);

/** Enregistre le plan reçu. Il est nettoyé comme une sauvegarde importée ; s'il est chiffré, au premier déverrouillage. */
export async function storePlan({ local, media: files }, sanitize) {
  const raw = JSON.parse(local[PLAN]);
  if (!raw || (raw.encrypted ? typeof raw.ct !== 'string' : typeof raw.plan?.data !== 'object')) throw new Error('plan illisible');
  const out = { ...local, [PLAN]: raw.encrypted ? local[PLAN] : JSON.stringify({ encrypted: false, plan: sanitize(raw.plan) }) };
  if (local[SNAP]) out[SNAP] = JSON.stringify(sanitize(JSON.parse(local[SNAP])));
  await media.importRaw(Array.isArray(files) ? files : []);
  for (const k of KEYS) {
    if (typeof out[k] === 'string') localStorage.setItem(k, out[k]);
    else if (k === SNAP) localStorage.removeItem(k);
  }
  if (raw.encrypted) localStorage.setItem(TO_CLEAN, '1');
}
