import createMiddleware from 'next-intl/middleware';
import { NextRequest, NextResponse } from 'next/server';
import { LOCALE_COOKIE, defaultLocale, isLocale, locales } from './i18n/routing';
import { AdminAuthError, requireAdmin } from './lib/admin-auth.mjs';

/** Addresses without a language open the one picked with the switcher, or English; the browser's language is ignored. */
function intl(request: NextRequest) {
  const picked = request.cookies.get(LOCALE_COOKIE)?.value;
  return createMiddleware({
    locales,
    defaultLocale: isLocale(picked) ? picked : defaultLocale,
    localePrefix: 'always',
    localeDetection: false,
    localeCookie: false,
    // Pages and the sitemap carry the language links; a second set in the headers would disagree on x-default.
    alternateLinks: false
  })(request);
}

export default function proxy(request: NextRequest) {
  if (/^\/(vi|en|km)\/admin(?:\/|$)/.test(request.nextUrl.pathname)) {
    try {
      requireAdmin(request.headers.get('authorization'));
    } catch (error) {
      const status = error instanceof AdminAuthError ? error.status : 503;
      const message = error instanceof AdminAuthError ? error.message : 'Admin authentication is not configured';
      const headers = status === 401 ? { 'WWW-Authenticate': 'Basic realm="Admin"' } : undefined;
      return new NextResponse(message, { status, headers });
    }
  }
  return intl(request);
}

export const config = {
  // Match all pathnames except for _next, api, static files (images, icons, etc.)
  matcher: ['/((?!api|_next|_vercel|.*\\..*).*)']
};
