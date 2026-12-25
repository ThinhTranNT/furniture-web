import assert from 'node:assert/strict';
import { checkPhotoFile, fitSize, MAX_PHOTO_BYTES, TARGET_BYTES } from './photo-files.mjs';
import { countPhotos, groupByProduct, runBatch } from './photo-batch.mjs';

for (const name of ['a.jpg', 'A.JPEG', 'a.b.png', 'a.webp']) assert.equal(checkPhotoFile({ name, size: 10 }), '', name);
for (const name of ['a.heic', 'IMG_1.HEIF']) assert.match(checkPhotoFile({ name, size: 10 }), /HEIC/, name);
for (const name of ['a.gif', 'a.svg', 'a.jpg.exe', 'jpg']) assert.match(checkPhotoFile({ name, size: 10 }), /JPG, PNG/, name);
assert.match(checkPhotoFile({ name: 'a.jpg', size: 0 }), /trống/);
assert.match(checkPhotoFile({ name: 'a.jpg', size: 1e9 }), /quá lớn/);
assert.ok(TARGET_BYTES < MAX_PHOTO_BYTES);
assert.deepEqual(fitSize(4000, 3000), { width: 2000, height: 1500 });
assert.deepEqual(fitSize(3000, 4000), { width: 1500, height: 2000 });
assert.deepEqual(fitSize(800, 600), { width: 800, height: 600 });
assert.deepEqual(fitSize(9000, 1), { width: 2000, height: 1 });

const match = (product_id, order) => ({ status: 'matched', sku: `S${product_id}`, order, product_id, product_name: 'x', image_count: 0 });
const file = (name) => /** @type {any} */ ({ name });
const batch = () => groupByProduct(
  ['1-2', '2', '1', 'none', '1-10', '3'].map(file),
  [match(1, 2), match(2, -1), match(1, -1), { ...match(0, 0), status: 'unmatched', product_id: null }, match(1, 10), match(3, -1)],
);
const names = (product) => product.photos.map((photo) => photo.file.name);
assert.deepEqual(batch().map(names), [['1', '1-2', '1-10'], ['2'], ['3']]);

/** A server that refuses the files in `broken` and remembers what it saved. */
function server(broken, stop = false) {
  const uploads = [];
  const saved = {};
  return {
    uploads, saved, broken,
    upload: async ({ name }) => {
      uploads.push(name);
      return broken.has(name) ? { ok: false, error: 'hỏng', stop } : { ok: true, data: { url: name } };
    },
    attach: async (product, urls) => {
      if (broken.has(`save ${product.id}`)) return { ok: false, error: 'bận' };
      saved[product.id] = urls;
      return { ok: true, data: null };
    },
    onChange() {},
  };
}

// Adding: one bad file holds nothing else back, and a retry sends only that file but the whole order.
let products = batch();
let shop = server(new Set(['1-2']));
await runBatch(products, { mode: 'add', ...shop });
assert.deepEqual(shop.saved, { 1: ['1', '1-10'], 2: ['2'], 3: ['3'] });
assert.deepEqual(countPhotos(products), { total: 5, saved: 4, failed: 1 });
shop.broken.clear();
shop.uploads.length = 0;
await runBatch(products, { mode: 'add', ...shop });
assert.deepEqual(shop.uploads, ['1-2']);
assert.deepEqual(shop.saved[1], ['1', '1-2', '1-10']);
assert.equal(countPhotos(products).saved, 5);

// Replacing: old photos stay until every new one is up, or the owner goes on without the bad file.
products = batch();
shop = server(new Set(['1-2']));
await runBatch(products, { mode: 'replace', ...shop });
assert.deepEqual(shop.saved, { 2: ['2'], 3: ['3'] });
await runBatch(products, { mode: 'replace', skipFailed: true, ...shop });
assert.deepEqual(shop.saved[1], ['1', '1-10']);
assert.deepEqual(countPhotos(products), { total: 5, saved: 4, failed: 1 });

// Saving a product fails: its files are not uploaded twice.
products = batch();
shop = server(new Set(['save 1']));
await runBatch(products, { mode: 'add', ...shop });
assert.deepEqual(countPhotos(products), { total: 5, saved: 2, failed: 3 });
shop.broken.clear();
shop.uploads.length = 0;
await runBatch(products, { mode: 'add', ...shop });
assert.deepEqual(shop.uploads, []);
assert.equal(countPhotos(products).saved, 5);

// No storage: stop at once instead of failing every file.
products = batch();
shop = server(new Set(['1']), true);
assert.equal(await runBatch(products, { mode: 'add', ...shop }), 'hỏng');
assert.deepEqual(shop.uploads, ['1']);
assert.deepEqual(shop.saved, {});
console.log('photo upload check passed');
