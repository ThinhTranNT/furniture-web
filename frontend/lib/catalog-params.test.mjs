import assert from 'node:assert/strict';
import { discountPercent, isProductId, parseCatalogQuery } from './catalog-params.mjs';

const parse = (query) => JSON.parse(JSON.stringify(parseCatalogQuery(query)));
assert.deepEqual(parse({}), { page: 1, limit: 12 });
assert.deepEqual(parse({ page: '1.5', limit: '500', sort: 'bad' }), { page: 1, limit: 100 });
assert.deepEqual(parse({ page: '-3', limit: 'x', sort: 'price_asc' }), { page: 1, limit: 12, sort: 'price_asc' });
assert.deepEqual(parse({ page: '1e99' }), { page: 1000000, limit: 12 });
assert.deepEqual(parse({ room: ['bedroom', 'office'], featured: 'true', in_stock: 'no' }), { page: 1, limit: 12, room: 'bedroom', featured: true });
assert.equal(parse({ search: ` ${'a'.repeat(150)}` }).search.length, 100);

for (const id of ['1', '2147483647']) assert.ok(isProductId(id), id);
for (const id of ['0', '-1', 'abc', '1.5', '2147483648', '99999999999', '']) assert.ok(!isProductId(id), id);

assert.equal(discountPercent(80, 100), 20);
assert.equal(discountPercent(999, 1000), 0);
assert.equal(discountPercent(1, 1000), 99);
assert.equal(discountPercent(0, 100), 0);
assert.equal(discountPercent(100, 100), 0);
console.log('catalog params check passed');
