"use client";

import { useLocale } from "next-intl";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Globe } from "lucide-react";
import { LOCALE_COOKIE } from "@/i18n/routing";

const LANGUAGES = [
  { code: "vi", label: "Tiếng Việt", flag: "🇻🇳" },
  { code: "en", label: "English", flag: "🇬🇧" },
  { code: "km", label: "ភាសាខ្មែរ", flag: "🇰🇭" }
];

export default function LanguageSwitcher() {
  const currentLocale = useLocale();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const router = useRouter();

  const handleLanguageChange = (newLocale: string) => {
    // Remembered for a year, so addresses without a language open this one next time.
    document.cookie = `${LOCALE_COOKIE}=${newLocale}; path=/; max-age=31536000; samesite=lax`;
    if (newLocale === currentLocale) return;

    // Replace locale prefix in current pathname
    const segments = pathname.split("/");
    if (["vi", "en", "km"].includes(segments[1])) {
      segments[1] = newLocale;
    } else {
      segments.unshift("", newLocale);
    }

    const search = searchParams.toString();
    const query = search ? `?${search}` : "";
    const newPath = (segments.join("/") || `/${newLocale}`) + query;

    router.push(newPath);
  };

  return (
    <div className="flex items-center gap-1 bg-neutral-100/90 p-1 rounded-xl border border-neutral-200/80">
      <Globe className="w-3.5 h-3.5 text-neutral-400 ml-1.5 hidden sm:inline-block" />
      <div className="flex items-center gap-0.5">
        {LANGUAGES.map((item) => {
          const isActive = currentLocale === item.code;
          return (
            <button
              key={item.code}
              type="button"
              onClick={() => handleLanguageChange(item.code)}
              className={`px-1.5 sm:px-2 py-1 text-xs font-semibold rounded-lg transition-all flex items-center gap-1 ${
                isActive
                  ? "bg-white text-neutral-900 shadow-sm"
                  : "text-neutral-500 hover:text-neutral-900 hover:bg-neutral-200/50"
              }`}
            >
              <span className="hidden sm:inline xl:hidden">{item.flag}</span>
              <span className="uppercase text-[11px] font-bold">{item.code}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
