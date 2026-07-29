import createMiddleware from 'next-intl/middleware';

export default createMiddleware({
  locales: ['vi', 'en'],
  defaultLocale: 'vi',
  localePrefix: 'always'
});

export const config = {
  // Match all pathnames except for _next, api, static files (images, icons, etc.)
  matcher: ['/((?!api|_next|_vercel|.*\\..*).*)']
};
