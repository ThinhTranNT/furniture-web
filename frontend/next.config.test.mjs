import assert from 'node:assert/strict';

delete process.env.MEDIA_PUBLIC_BASE_URL;
const { nextConfig, parseMediaOrigin } = await import('./next.config.mjs');

assert.equal(parseMediaOrigin('https://media.example.com').origin, 'https://media.example.com');
assert.throws(() => parseMediaOrigin('https://media.example.com/path'), /must be an HTTP\(S\) origin/);
assert.throws(() => parseMediaOrigin('https://media.example.com/'), /without a trailing slash/);
assert.equal(nextConfig.images.unoptimized, true);
assert.equal(nextConfig.experimental.serverActions.bodySizeLimit, '2mb');
