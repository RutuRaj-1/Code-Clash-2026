import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { SUPPORTED_LOCALE_LIST } from "../i18n/locales";
import { useSession } from "../state/SessionContext";

export function LanguageSelectionModal() {
  const { t } = useTranslation();
  const { locale, languageModalOpen, setLanguageModalOpen, selectLocale } = useSession();

  useEffect(() => {
    if (!languageModalOpen) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setLanguageModalOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [languageModalOpen, setLanguageModalOpen]);

  if (!languageModalOpen) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#1B365D]/40 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-labelledby="lang-modal-title"
    >
      <div className="w-full max-w-lg rounded-2xl border border-[#CAD9E4] bg-white p-5 shadow-xl sm:p-6">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 id="lang-modal-title" className="text-lg font-bold text-[#1B365D]">
              {t("languageModal.title")}
            </h2>
            <p className="mt-1 text-xs text-[#475569]">{t("languageModal.subtitle")}</p>
          </div>
          <button
            type="button"
            onClick={() => setLanguageModalOpen(false)}
            className="min-h-[44px] min-w-[44px] cursor-pointer rounded-xl border border-[#CAD9E4] px-3 text-xs font-semibold text-[#1B365D] hover:bg-[#F5F9FC]"
          >
            {t("languageModal.close")}
          </button>
        </div>

        <div className="mt-4 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
          {SUPPORTED_LOCALE_LIST.map((item) => {
            const selected = item.code === locale;
            return (
              <button
                key={item.code}
                type="button"
                onClick={() => {
                  selectLocale(item.code);
                  setLanguageModalOpen(false);
                }}
                className={`flex min-h-[56px] cursor-pointer flex-col items-start justify-center rounded-xl border px-4 py-2.5 text-left transition ${
                  selected
                    ? "border-[#075A92] bg-[#E3F2FD] text-[#1B365D]"
                    : "border-[#CAD9E4] bg-[#F5F9FC] text-[#1B365D] hover:border-[#075A92]/60"
                }`}
              >
                <div className="flex w-full items-center justify-between gap-2">
                  <span className="text-base font-bold">{item.nativeLabel}</span>
                  <span className="text-xs font-medium text-[#475569]">
                    {item.englishLabel}
                  </span>
                </div>
                {!item.reviewed && (
                  <span className="mt-1 inline-block rounded bg-[#FFF4B5] px-1.5 py-0.5 text-[11px] font-medium text-[#785300]">
                    {t("languageModal.machineAssistedTag")}
                  </span>
                )}
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
