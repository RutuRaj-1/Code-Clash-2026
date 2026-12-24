import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import bnIN from "./bn-IN.json";
import enIN from "./en-IN.json";
import guIN from "./gu-IN.json";
import hiIN from "./hi-IN.json";
import mrIN from "./mr-IN.json";
import taIN from "./ta-IN.json";
import teIN from "./te-IN.json";
import { readStoredLocale } from "./locales";

const initialLocale = readStoredLocale() ?? "en-IN";

void i18n.use(initReactI18next).init({
  resources: {
    "en-IN": { translation: enIN },
    "hi-IN": { translation: hiIN },
    "mr-IN": { translation: mrIN },
    "bn-IN": { translation: bnIN },
    "ta-IN": { translation: taIN },
    "te-IN": { translation: teIN },
    "gu-IN": { translation: guIN },
  },
  lng: initialLocale,
  fallbackLng: "en-IN",
  interpolation: {
    escapeValue: false,
  },
});

if (typeof document !== "undefined") {
  document.documentElement.lang = initialLocale;
}

export default i18n;
