/**
 * Versioned offline cache strictly for PUBLIC reviewed catalogue snapshots
 * and non-sensitive preparation checklists.
 * NEVER stores private citizen facts, session tokens, conversation history, or uploads.
 */

export const PUBLIC_CACHE_VERSION = 1;
export const PUBLIC_CACHE_TTL_MS = 24 * 60 * 60 * 1000; // 24 hours

interface VersionedSnapshot<T> {
  schemaVersion: number;
  cachedAt: string;
  items: T[];
}

export interface SnapshotReadResult<T> {
  items: T[];
  cachedAt: string;
  isExpired: boolean;
}

const KEY_PREFIX = "jansetu.public_cache.v1.";

export function writePublicSnapshot<T>(bucket: "schemes" | "services", items: T[]): void {
  try {
    const payload: VersionedSnapshot<T> = {
      schemaVersion: PUBLIC_CACHE_VERSION,
      cachedAt: new Date().toISOString(),
      items: items.slice(0, 50),
    };
    window.localStorage.setItem(`${KEY_PREFIX}${bucket}`, JSON.stringify(payload));
  } catch {
    // Ignore storage quota errors on low-end devices
  }
}

export function readPublicSnapshot<T>(
  bucket: "schemes" | "services",
  nowMs: number = Date.now()
): SnapshotReadResult<T> | null {
  try {
    const raw = window.localStorage.getItem(`${KEY_PREFIX}${bucket}`);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<VersionedSnapshot<T>>;
    if (
      parsed.schemaVersion !== PUBLIC_CACHE_VERSION ||
      !parsed.cachedAt ||
      !Array.isArray(parsed.items)
    ) {
      return null;
    }
    const ageMs = nowMs - new Date(parsed.cachedAt).getTime();
    if (Number.isNaN(ageMs) || ageMs > PUBLIC_CACHE_TTL_MS) {
      window.localStorage.removeItem(`${KEY_PREFIX}${bucket}`);
      return { items: [], cachedAt: parsed.cachedAt, isExpired: true };
    }
    return { items: parsed.items, cachedAt: parsed.cachedAt, isExpired: false };
  } catch {
    return null;
  }
}
