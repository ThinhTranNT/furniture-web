import createMiddleware from 'next-intl/middleware';
import { NextRequest, NextResponse } from 'next/server';

const intl = createMiddleware({
  locales: ['vi', 'en', 'km'],
  defaultLocale: 'vi',
  localePrefix: 'always'
});

export default function middleware(request: NextRequest) {
  if (/^\/(vi|en|km)\/admin(?:\/|$)/.test(request.nextUrl.pathname)) {
    const auth = request.headers.get('authorization');
    const username = process.env.ADMIN_USERNAME;
    const password = process.env.ADMIN_PASSWORD;
    if (!username || !password) {
      return new NextResponse('Admin authentication is not configured', { status: 503 });
    }
    const expected = `Basic ${btoa(`${username}:${password}`)}`;
    if (auth !== expected) {
      return new NextResponse('Authentication required', { status: 401, headers: { 'WWW-Authenticate': 'Basic realm="Admin"' } });
    }
  }
  return intl(request);
}

export const config = {
  // Match all pathnames except for _next, api, static files (images, icons, etc.)
  matcher: ['/((?!api|_next|_vercel|.*\\..*).*)']
};
