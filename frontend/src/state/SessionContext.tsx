import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { useTranslation } from "react-i18next";
import {
  createGuestSession,
  deleteGuestSession,
  fetchGuestSession,
  updateGuestSession,
} from "../api/sessions";
import {
  persistLocale,
  readStoredLocale,
  SUPPORTED_LOCALE_LIST,
} from "../i18n/locales";
import type { CitizenSession, SupportedLocale, WorkflowStage } from "../types";

const SESSION_STORAGE_KEY = "jansetu.session.v1";

interface StoredCredentials {
  session_id: string;
  guest_token: string;
}

interface SessionContextValue {
  locale: SupportedLocale;
  isUnreviewedLocale: boolean;
  session: CitizenSession | null;
  guestToken: string | null;
  initializing: boolean;
  isOffline: boolean;
  languageModalOpen: boolean;
  setLanguageModalOpen: (open: boolean) => void;
  selectLocale: (next: SupportedLocale) => void;
  startSession: (consentAccepted: boolean) => Promise<void>;
  updateStage: (stage: WorkflowStage, needQuery?: string) => Promise<void>;
  clearSession: () => Promise<void>;
}

const SessionContext = createContext<SessionContextValue | null>(null);

function readStoredCredentials(): StoredCredentials | null {
  try {
    const raw = window.localStorage.getItem(SESSION_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<StoredCredentials>;
    if (parsed.session_id && parsed.guest_token) {
      return { session_id: parsed.session_id, guest_token: parsed.guest_token };
    }
    return null;
  } catch {
    return null;
  }
}

export function SessionProvider({ children }: { children: ReactNode }) {
  const { i18n } = useTranslation();
  const storedLocale = readStoredLocale();
  const [locale, setLocale] = useState<SupportedLocale>(storedLocale ?? "en-IN");
  const [session, setSession] = useState<CitizenSession | null>(null);
  const [guestToken, setGuestToken] = useState<string | null>(null);
  const [initializing, setInitializing] = useState<boolean>(true);
  const [languageModalOpen, setLanguageModalOpen] = useState<boolean>(storedLocale === null);
  const [isOffline, setIsOffline] = useState<boolean>(
    typeof navigator !== "undefined" ? !navigator.onLine : false
  );

  useEffect(() => {
    const onOnline = () => setIsOffline(false);
    const onOffline = () => setIsOffline(true);
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, []);

  useEffect(() => {
    let active = true;
    const creds = readStoredCredentials();
    if (!creds) {
      setInitializing(false);
      return;
    }
    fetchGuestSession(creds.session_id, creds.guest_token)
      .then((resumed) => {
        if (!active) return;
        setSession(resumed);
        setGuestToken(creds.guest_token);
        if (resumed.locale && !readStoredLocale()) {
          setLocale(resumed.locale);
          void i18n.changeLanguage(resumed.locale);
        }
      })
      .catch(() => {
        try {
          window.localStorage.removeItem(SESSION_STORAGE_KEY);
        } catch {
          // ignore
        }
      })
      .finally(() => {
        if (active) setInitializing(false);
      });
    return () => {
      active = false;
    };
  }, [i18n]);

  const selectLocale = useCallback(
    (next: SupportedLocale) => {
      setLocale(next);
      persistLocale(next);
      void i18n.changeLanguage(next);
      if (session && guestToken) {
        void updateGuestSession(session.session_id, guestToken, { locale: next })
          .then((updated) => setSession(updated))
          .catch(() => undefined);
      }
    },
    [guestToken, i18n, session]
  );

  const startSession = useCallback(
    async (consentAccepted: boolean) => {
      const created = await createGuestSession(locale, consentAccepted);
      setSession(created.session);
      setGuestToken(created.guest_token);
      try {
        window.localStorage.setItem(
          SESSION_STORAGE_KEY,
          JSON.stringify({
            session_id: created.session.session_id,
            guest_token: created.guest_token,
          })
        );
      } catch {
        // ignore
      }
    },
    [locale]
  );

  const updateStage = useCallback(
    async (stage: WorkflowStage, needQuery?: string) => {
      if (!session || !guestToken) return;
      const updated = await updateGuestSession(session.session_id, guestToken, {
        stage,
        need_query: needQuery,
      });
      setSession(updated);
    },
    [guestToken, session]
  );

  const clearSession = useCallback(async () => {
    if (session && guestToken) {
      await deleteGuestSession(session.session_id, guestToken).catch(() => undefined);
    }
    setSession(null);
    setGuestToken(null);
    try {
      window.localStorage.removeItem(SESSION_STORAGE_KEY);
    } catch {
      // ignore
    }
  }, [guestToken, session]);

  const localeMeta = SUPPORTED_LOCALE_LIST.find((l) => l.code === locale);
  const isUnreviewedLocale = localeMeta ? !localeMeta.reviewed : false;

  return (
    <SessionContext.Provider
      value={{
        locale,
        isUnreviewedLocale,
        session,
        guestToken,
        initializing,
        isOffline,
        languageModalOpen,
        setLanguageModalOpen,
        selectLocale,
        startSession,
        updateStage,
        clearSession,
      }}
    >
      {children}
    </SessionContext.Provider>
  );
}

export function useSession() {
  const ctx = useContext(SessionContext);
  if (!ctx) {
    throw new Error("useSession must be used inside SessionProvider");
  }
  return ctx;
}
