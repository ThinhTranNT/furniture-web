import { getRequestConfig } from 'next-intl/server';

export const locales = ['vi', 'en', 'km'] as const;
export type Locale = (typeof locales)[number];
export const defaultLocale: Locale = 'vi';

export default getRequestConfig(async ({ locale }) => {
  const targetLocale = locales.includes(locale as any) ? (locale as string) : defaultLocale;
  return {
    locale: targetLocale,
    messages: (await import(`../locales/${targetLocale}.json`)).default
  };
});
