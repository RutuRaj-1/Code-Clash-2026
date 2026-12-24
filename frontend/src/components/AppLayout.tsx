import { useEffect, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { NavLink } from "react-router-dom";
import { SUPPORTED_LOCALE_LIST } from "../i18n/locales";
import { useSession } from "../state/SessionContext";
import { CopilotDrawer } from "./CopilotDrawer";
import { LanguageSelectionModal } from "./LanguageSelectionModal";

const NAV_ITEMS = [
  { to: "/", labelKey: "nav.need", end: true },
  { to: "/schemes", labelKey: "nav.schemes", end: false },
  { to: "/services", labelKey: "nav.services", end: false },
  { to: "/eligibility", labelKey: "nav.eligibility", end: false },
  { to: "/documents", labelKey: "nav.documents", end: false },
  { to: "/apply", labelKey: "nav.apply", end: false },
  { to: "/follow-up", labelKey: "nav.followUp", end: false },
] as const;

export function AppLayout({ children }: { children: ReactNode }) {
  const { t } = useTranslation();
  const {
    locale,
    isUnreviewedLocale,
    session,
    isOffline,
    setLanguageModalOpen,
    clearSession,
  } = useSession();

  const currentLocaleLabel =
    SUPPORTED_LOCALE_LIST.find((l) => l.code === locale)?.nativeLabel ?? locale;
  const [updateReg, setUpdateReg] = useState<ServiceWorkerRegistration | null>(null);

  useEffect(() => {
    const onUpdate = (e: Event) => {
      const detail = (e as CustomEvent<ServiceWorkerRegistration>).detail;
      setUpdateReg(detail ?? null);
    };
    window.addEventListener("jansetu:sw-update", onUpdate);
    return () => window.removeEventListener("jansetu:sw-update", onUpdate);
  }, []);

  const applySwUpdate = () => {
    if (updateReg?.waiting) {
      updateReg.waiting.postMessage({ type: "SKIP_WAITING" });
      window.location.reload();
    }
  };

  return (
    <div className="flex min-h-dvh flex-col bg-white text-[#1B365D]">
      <header className="sticky top-0 z-20 border-b border-[#CAD9E4] bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-[960px] items-center justify-between gap-2 px-3 py-2.5 sm:px-4">
          <div className="min-w-0">
            <span className="block truncate text-base font-bold text-[#1B365D] sm:text-lg">
              {t("app.name")}
            </span>
            <span className="block truncate text-[11px] text-[#475569]">
              {t("app.tagline")}
            </span>
          </div>

          <div className="flex shrink-0 items-center gap-2">
            {session && (
              <button
                type="button"
                onClick={() => void clearSession()}
                className="min-h-[44px] cursor-pointer rounded-xl border border-[#CAD9E4] bg-white px-3 text-xs font-semibold text-[#B91C1C] hover:bg-[#FEE2E2]"
              >
                {t("session.deleteSession")}
              </button>
            )}
            <button
              type="button"
              onClick={() => setLanguageModalOpen(true)}
              data-testid="open-language-modal"
              className="min-h-[44px] cursor-pointer rounded-xl border border-[#CAD9E4] bg-[#F5F9FC] px-3 text-xs font-semibold text-[#075A92] hover:bg-[#E3F2FD]"
            >
              {t("app.changeLanguage")}: {currentLocaleLabel}
            </button>
          </div>
        </div>

        <nav
          aria-label="Primary Citizen Journey"
          className="border-t border-[#CAD9E4]/70 bg-[#F5F9FC]"
        >
          <div className="mx-auto flex max-w-[960px] gap-1.5 overflow-x-auto px-3 py-2 sm:px-4">
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `inline-flex min-h-[44px] shrink-0 items-center rounded-xl px-3.5 text-xs font-semibold whitespace-nowrap transition ${
                    isActive
                      ? "bg-[#075A92] text-white"
                      : "bg-white text-[#1B365D] border border-[#CAD9E4] hover:bg-[#E3F2FD]"
                  }`
                }
              >
                {t(item.labelKey)}
              </NavLink>
            ))}
          </div>
        </nav>
      </header>

      {updateReg && (
        <div
          role="status"
          className="flex items-center justify-center gap-3 border-b border-[#075A92]/20 bg-[#E3F2FD] px-4 py-2 text-xs font-medium text-[#1B365D]"
        >
          <span>A new version of JANSETU AI is ready.</span>
          <button
            type="button"
            onClick={applySwUpdate}
            className="min-h-[32px] cursor-pointer rounded-lg bg-[#075A92] px-3 font-semibold text-white"
          >
            Update App
          </button>
        </div>
      )}

      {isOffline && (
        <div
          role="status"
          className="border-b border-[#785300]/30 bg-[#FFF4B5] px-4 py-2 text-center text-xs font-medium text-[#785300]"
        >
          {t("app.offlineBanner")}
        </div>
      )}

      {isUnreviewedLocale && (
        <div
          role="note"
          data-testid="unreviewed-locale-banner"
          className="border-b border-[#785300]/20 bg-[#FFF4B5]/70 px-4 py-1.5 text-center text-xs font-medium text-[#785300]"
        >
          {t("app.unreviewedLocaleNotice")}
        </div>
      )}

      <main className="mx-auto w-full max-w-[840px] flex-1 px-3 py-5 sm:px-4 sm:py-7">
        {children}
      </main>

      <footer className="border-t border-[#CAD9E4] bg-[#F5F9FC] px-4 py-3 text-center text-xs text-[#475569]">
        {t("app.disclaimer")}
      </footer>

      <LanguageSelectionModal />
      <CopilotDrawer />
    </div>
  );
}
