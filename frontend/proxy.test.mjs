import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';

// Next resolves these extensionless imports itself; plain Node needs the file names.
const files = { 'next/server': 'next/server.js', './i18n/routing': './i18n/routing.ts' };
registerHooks({ resolve: (specifier, context, next) => next(files[specifier] ?? specifier, context) });

const { NextRequest } = await import('next/server');
const { default: proxy } = await import('./proxy.ts');

const visit = (path, headers = {}) => proxy(new NextRequest(`https://shop.example${path}`, { headers }));
const target = (path, headers) => visit(path, headers).headers.get('location')?.replace('https://shop.example', '');

for (const language of ['vi', 'km', 'en', 'vi-VN,vi;q=0.9,en;q=0.5', undefined]) {
  const headers = language ? { 'accept-language': language } : {};
  assert.equal(target('/', headers), '/en', `first visit with ${language}`);
  assert.equal(target('/products?page=2', headers), '/en/products?page=2');
}
for (const locale of ['vi', 'en', 'km']) {
  assert.equal(target('/', { cookie: `NEXT_LOCALE=${locale}`, 'accept-language': 'en' }), `/${locale}`);
  // A link with a language opens as is and does not replace the visitor's own choice.
  const response = visit(`/${locale}/products`, { cookie: 'NEXT_LOCALE=km' });
  assert.equal(response.headers.get('location'), null);
  assert.equal(response.headers.get('set-cookie'), null);
}
assert.equal(target('/', { cookie: 'NEXT_LOCALE=xx', 'accept-language': 'vi' }), '/en');
console.log('default language check passed');
