"use client";

import React, { createContext, useContext, useState, useEffect } from "react";
import { Language } from "@/types/language";
import viDict from "@/locales/vi.json";
import enDict from "@/locales/en.json";

type Dictionary = Record<string, any>;

const dictionaries: Record<Language, Dictionary> = {
  vi: viDict,
  en: enDict,
};

interface LanguageContextType {
  lang: Language;
  setLang: (lang: Language) => void;
  t: (path: string, params?: Record<string, string | number>) => string;
}

const LanguageContext = createContext<LanguageContextType | undefined>(undefined);

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Language>("vi");

  useEffect(() => {
    const savedLang = localStorage.getItem("app_lang") as Language;
    if (savedLang && (savedLang === "vi" || savedLang === "en")) {
      setLangState(savedLang);
    }
  }, []);

  const setLang = (newLang: Language) => {
    setLangState(newLang);
    localStorage.setItem("app_lang", newLang);
  };

  const t = (path: string, params?: Record<string, string | number>): string => {
    const dict = dictionaries[lang] || dictionaries.vi;
    const keys = path.split(".");
    let current: any = dict;

    for (const key of keys) {
      if (current && typeof current === "object" && key in current) {
        current = current[key];
      } else {
        // Fallback to Vietnamese if key is missing in active language
        let fallback: any = dictionaries.vi;
        for (const k of keys) {
          if (fallback && typeof fallback === "object" && k in fallback) {
            fallback = fallback[k];
          } else {
            return path;
          }
        }
        current = fallback;
        break;
      }
    }

    if (typeof current !== "string") return path;

    if (params) {
      Object.entries(params).forEach(([paramKey, paramVal]) => {
        current = (current as string).replace(new RegExp(`{{\\s*${paramKey}\\s*}}`, "g"), String(paramVal));
      });
    }

    return current;
  };

  return (
    <LanguageContext.Provider value={{ lang, setLang, t }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  const context = useContext(LanguageContext);
  if (!context) {
    throw new Error("useLanguage must be used within a LanguageProvider");
  }
  return context;
}
