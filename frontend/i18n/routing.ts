export const locales = ['vi', 'en', 'km'] as const;
export type Locale = (typeof locales)[number];
export const defaultLocale: Locale = 'en';

/** Holds the language a visitor picked with the switcher; nothing else writes it. */
export const LOCALE_COOKIE = 'NEXT_LOCALE';

export function isLocale(value: unknown): value is Locale {
  return locales.includes(value as Locale);
}
