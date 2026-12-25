import assert from 'node:assert/strict';
import { applyVariantPrices, variantRows } from './variant-prices.mjs';

const product = {
  specs: {
    variants: [
      { code: 'v1', price: 100, original_price: 120, stock_note: 'kho A' },
      { code: 'v2', price: '200' },
      { code: 'v3' },
    ],
  },
  translations: {
    vi: { specs: { variant_names: { v1: 'Cỡ lớn' } } },
    en: { specs: { variant_names: { v1: 'Large', v2: 'Small' } } },
  },
};
const original = structuredClone(product);
const stored = { variant_price_0: '100', variant_original_price_0: '120', variant_price_1: '200', variant_original_price_1: '', variant_price_2: '', variant_original_price_2: '' };
const apply = (changes) => applyVariantPrices(product, (name) => ({ ...stored, ...changes })[name]);

assert.deepEqual(variantRows(product).map((row) => row.name), ['Cỡ lớn', 'Small', 'v3']);
assert.deepEqual(variantRows({ specs: {} }), []);
assert.deepEqual(variantRows(undefined), []);

// Saving without touching a price changes nothing, not even the stored type.
assert.deepEqual(apply({}), { variants: original.specs.variants, errors: {} });

const edited = apply({ variant_price_0: ' 150 ', variant_original_price_0: '', variant_original_price_1: '250' });
assert.deepEqual(edited.errors, {});
assert.deepEqual(edited.variants, [
  { code: 'v1', price: 150, original_price: null, stock_note: 'kho A' },
  { code: 'v2', price: '200', original_price: 250 },
  { code: 'v3' },
]);
assert.deepEqual(product, original);

for (const [text, message] of [['', /nhập giá/], ['-5', /số âm/], ['1.5', /số nguyên/], ['1.500', /số nguyên/], ['abc', /số nguyên/], ['1e3', /số nguyên/], ['1'.repeat(16), /quá lớn/]]) {
  const { errors } = apply({ variant_price_0: text });
  assert.deepEqual(Object.keys(errors), ['variant_price_0'], text);
  assert.match(errors.variant_price_0, message);
}
assert.deepEqual(apply({ variant_price_0: '0' }).errors, {});
assert.deepEqual(Object.keys(apply({ variant_original_price_1: '-1' }).errors), ['variant_original_price_1']);
console.log('variant prices check passed');
