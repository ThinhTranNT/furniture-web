import { getRequestConfig } from 'next-intl/server';

export const locales = ['vi', 'en', 'km'] as const;
export type Locale = (typeof locales)[number];
export const defaultLocale: Locale = 'vi';

export function isLocale(value: unknown): value is Locale {
  return locales.includes(value as Locale);
}

export default getRequestConfig(async ({ requestLocale }) => {
  // The language of the page being viewed, or the one passed explicitly to getTranslations().
  const requested = await requestLocale;
  const locale = isLocale(requested) ? requested : defaultLocale;
  return {
    locale,
    messages: (await import(`../locales/${locale}.json`)).default
  };
});
