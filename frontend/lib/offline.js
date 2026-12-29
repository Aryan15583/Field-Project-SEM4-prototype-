/**
 * Offline practice: while online, the app keeps a pack of questions from lessons you have finished (your
 * mistakes first). With no connection, the offline page (public/offline.html + offline-practice.js) lets you
 * practise them, checked on the device. Offline answers earn no XP and change nothing on the server.
 */
import { api } from "./api";

export const PACK_KEY = "cg_offline_pack";
const REFRESH_MS = 6 * 60 * 60 * 1000; // a fresh pack at most every 6 hours (and after finishing lessons)

export function offlinePack() {
  try {
    return JSON.parse(localStorage.getItem(PACK_KEY) || "null");
  } catch {
    return null;
  }
}

export function dropOfflinePack() {
  try {
    localStorage.removeItem(PACK_KEY);
  } catch {
    /* ignore */
  }
}

/** Fetch a new pack when the saved one is missing, old, or another account's. Quiet on any failure. */
export async function refreshOfflinePack(user, { force = false } = {}) {
  if (!user || typeof navigator === "undefined" || !navigator.onLine || navigator.connection?.saveData) return null;
  const saved = offlinePack();
  const fresh = saved && saved.user_id === user.id && Date.now() - new Date(saved.made_at).getTime() < REFRESH_MS;
  if (fresh && !force) return saved;
  try {
    const pack = await api("/api/practice/offline-pack");
    if (!pack.questions?.length) {
      dropOfflinePack();
      return null;
    }
    localStorage.setItem(PACK_KEY, JSON.stringify(pack));
    return pack;
  } catch {
    return saved?.user_id === user.id ? saved : null;
  }
}
