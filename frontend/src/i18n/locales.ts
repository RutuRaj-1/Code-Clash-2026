import type { SupportedLocale } from "../types/catalogue";

export interface LocaleMeta {
  code: SupportedLocale;
  nativeLabel: string;
  englishLabel: string;
  reviewed: boolean;
}

export const LOCALE_STORAGE_KEY = "jansetu.locale.v1";

export const SUPPORTED_LOCALE_LIST: LocaleMeta[] = [
  { code: "en-IN", nativeLabel: "English", englishLabel: "English (India)", reviewed: true },
  { code: "hi-IN", nativeLabel: "हिन्दी", englishLabel: "Hindi", reviewed: true },
  { code: "mr-IN", nativeLabel: "मराठी", englishLabel: "Marathi", reviewed: true },
  { code: "bn-IN", nativeLabel: "বাংলা", englishLabel: "Bengali", reviewed: false },
  { code: "ta-IN", nativeLabel: "தமிழ்", englishLabel: "Tamil", reviewed: false },
  { code: "te-IN", nativeLabel: "తెలుగు", englishLabel: "Telugu", reviewed: false },
  { code: "gu-IN", nativeLabel: "ગુજરાતી", englishLabel: "Gujarati", reviewed: false },
];

export function isSupportedLocale(value: string | null | undefined): value is SupportedLocale {
  return SUPPORTED_LOCALE_LIST.some((l) => l.code === value);
}

export function readStoredLocale(): SupportedLocale | null {
  try {
    const val = window.localStorage.getItem(LOCALE_STORAGE_KEY);
    return isSupportedLocale(val) ? val : null;
  } catch {
    return null;
  }
}

export function persistLocale(locale: SupportedLocale): void {
  try {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, locale);
  } catch {
    // Ignore storage errors in restricted environments
  }
  if (typeof document !== "undefined") {
    document.documentElement.lang = locale;
  }
}
