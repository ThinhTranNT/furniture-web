/** @typedef {{ index: number, name: string, price: string, originalPrice: string }} VariantRow */

/** @param {unknown} value */
const isObject = (value) => !!value && typeof value === 'object' && !Array.isArray(value);

/** @param {unknown} value */
function priceText(value) {
  const text = String(value ?? '').trim();
  return text && Number.isFinite(Number(text)) ? String(Number(text)) : text;
}

/**
 * List the variants of a product as the admin form shows them.
 * @param {any} product
 * @returns {VariantRow[]}
 */
export function variantRows(product) {
  const variants = product?.specs?.variants;
  if (!Array.isArray(variants)) return [];
  return variants.flatMap((variant, index) => {
    if (!isObject(variant)) return [];
    const names = ['vi', 'en', 'km'].map((code) => product.translations?.[code]?.specs?.variant_names?.[variant.code]);
    const name = [...names, variant.variant_name, variant.name].find((item) => typeof item === 'string' && item.trim());
    return [{
      index,
      name: name || String(variant.code || `Tùy chọn ${index + 1}`),
      price: priceText(variant.price),
      originalPrice: priceText(variant.original_price),
    }];
  });
}

/** @param {string} text @param {boolean} required */
function priceError(text, required) {
  if (!text) return required ? 'Vui lòng nhập giá bán.' : '';
  if (/^-/.test(text)) return 'Giá không được là số âm.';
  if (!/^\d+$/.test(text)) return 'Giá phải là số nguyên, chỉ gồm chữ số (ví dụ 1500).';
  if (text.replace(/^0+/, '').length > 15) return 'Giá quá lớn.';
  return '';
}

/**
 * Put the prices typed in the form into the variants, leaving everything else as stored.
 * @param {any} product
 * @param {(name: string) => unknown} read returns the text of a form field
 * @returns {{ variants: any[], errors: Record<string, string> }} errors by form field name
 */
export function applyVariantPrices(product, read) {
  const variants = [...(product?.specs?.variants || [])];
  /** @type {Record<string, string>} */
  const errors = {};
  for (const row of variantRows(product)) {
    const variant = { ...variants[row.index] };
    for (const [key, before] of [['price', row.price], ['original_price', row.originalPrice]]) {
      const field = `variant_${key}_${row.index}`;
      const text = String(read(field) ?? '').trim();
      const error = priceError(text, key === 'price' && before !== '');
      if (error) errors[field] = error;
      else if (text !== before) variant[key] = text ? Number(text) : null;
    }
    variants[row.index] = variant;
  }
  return { variants, errors };
}
