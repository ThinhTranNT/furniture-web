"use client";

import { useLanguage } from "@/context/LanguageContext";
import { LANGUAGES, Language } from "@/types/language";
import { Globe } from "lucide-react";

export default function LanguageSwitcher() {
  const { lang, setLang } = useLanguage();

  return (
    <div className="flex items-center gap-1 bg-neutral-100/90 p-1 rounded-xl border border-neutral-200/80">
      <Globe className="w-3.5 h-3.5 text-neutral-400 ml-1.5 hidden sm:inline-block" />
      <div className="flex items-center gap-0.5">
        {LANGUAGES.map((item) => {
          const isActive = lang === item.code;
          return (
            <button
              key={item.code}
              type="button"
              onClick={() => setLang(item.code as Language)}
              className={`px-2 py-1 text-xs font-semibold rounded-lg transition-all flex items-center gap-1 ${
                isActive
                  ? "bg-white text-neutral-900 shadow-sm"
                  : "text-neutral-500 hover:text-neutral-900 hover:bg-neutral-200/50"
              }`}
            >
              <span>{item.flag}</span>
              <span className="uppercase text-[11px] font-bold">{item.code}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
