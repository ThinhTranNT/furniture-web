import type { Metadata } from "next";
import { locales } from "@/i18n/request";

/** Canonical and language links for one page; `path` has no locale prefix. */
export function pageLinks(locale: string, path: string): Metadata["alternates"] {
  return {
    canonical: `/${locale}${path}`,
    languages: {
      ...Object.fromEntries(locales.map((code) => [code, `/${code}${path}`])),
      "x-default": `/vi${path}`,
    },
  };
}
