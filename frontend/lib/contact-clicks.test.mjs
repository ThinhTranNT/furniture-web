import assert from 'node:assert/strict';

process.env.NEXT_PUBLIC_API_URL = 'https://example.com';
const { countContactClick } = await import('./contact-clicks.mjs');

let now = 0;
let calls = [];
Object.defineProperty(globalThis, 'performance', { value: { now: () => now } });
Object.defineProperty(globalThis, 'navigator', { value: { sendBeacon: (...args) => calls.push(args) } });
globalThis.fetch = (...args) => { calls.push(args); return Promise.resolve(); };
globalThis.Request = class { get keepalive() { return false; } };

const click = { productId: 7, channel: 'zalo', language: 'km' };
assert.equal(countContactClick(click), undefined);
const [url, options] = calls[0];
assert.equal(url, 'https://example.com/api/contact-clicks');
assert.deepEqual(JSON.parse(options.body), { product_id: 7, channel: 'zalo', language: 'km' });
assert.equal(options.keepalive, true);
assert.equal(options.credentials, 'omit');
// Any custom header would bring the CORS preflight back.
assert.equal(options.mode, 'no-cors');
assert.equal(options.headers, undefined);

// A double tap counts once; another channel or a later click counts again.
countContactClick(click);
assert.equal(calls.length, 1);
countContactClick({ ...click, channel: 'whatsapp' });
assert.equal(calls.length, 2);
now = 2000;
countContactClick({ ...click, channel: 'whatsapp' });
assert.equal(calls.length, 3);

// A dead backend or a blocked request stays silent. Node exits with an error on an unhandled rejection.
for (const broken of [() => Promise.reject(new TypeError('offline')), () => { throw new Error('blocked'); }]) {
  now += 5000;
  globalThis.fetch = broken;
  assert.doesNotThrow(() => countContactClick(click));
}

// Browsers without fetch keepalive use sendBeacon.
now += 5000;
calls = [];
globalThis.Request = class {};
countContactClick(click);
assert.deepEqual(calls, [['https://example.com/api/contact-clicks', '{"product_id":7,"channel":"zalo","language":"km"}']]);

await new Promise((resolve) => setTimeout(resolve));
console.log('contact clicks check passed');
