import assert from 'node:assert/strict';
import { buildContactMessage, requestOrigin, withPrefilledText } from './contact-links.mjs';

const url = 'https://example.com/vi/product/7';
assert.equal(buildContactMessage(['Xin chào', 'Ghế', 'Mã: A-1', url]), `Xin chào\nGhế\nMã: A-1\n${url}`);
assert.equal(buildContactMessage(['Xin chào', 'Ghế', null, url]), `Xin chào\nGhế\n${url}`);

for (const name of ['Ghế sofa "Đẹp" & rẻ #1 100% + quà?', 'សាឡុង & តុ #2', 'A=b/c 🛋️']) {
  const message = buildContactMessage([name, url]);
  for (const chat of ['https://wa.me/84000000000', 'https://t.me/+84000000000']) {
    const link = new URL(withPrefilledText(chat, message));
    assert.equal(link.origin + link.pathname, chat);
    assert.deepEqual([...link.searchParams], [['text', message]]);
    assert.equal(link.hash, '');
  }
}

assert.equal(
  requestOrigin(new Headers({ host: 'frontend:3000', 'x-forwarded-host': 'example.com', 'x-forwarded-proto': 'https' })),
  'https://example.com',
);
assert.equal(requestOrigin(new Headers({ host: 'localhost:3000' })), 'http://localhost:3000');
console.log('contact links check passed');
