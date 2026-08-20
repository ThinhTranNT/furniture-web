import createMiddleware from 'next-intl/middleware';
import { NextRequest, NextResponse } from 'next/server';
import { AdminAuthError, requireAdmin } from './lib/admin-auth.mjs';

const intl = createMiddleware({
  locales: ['vi', 'en', 'km'],
  defaultLocale: 'vi',
  localePrefix: 'always'
});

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
