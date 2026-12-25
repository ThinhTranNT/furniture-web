import assert from 'node:assert/strict';
import { describeError } from './admin-errors.mjs';
import { isDisplayableImage } from './image-hosts.mjs';

const invalid = (...detail) => describeError(422, { detail });
assert.equal(invalid({ loc: ['body', 'images', 1, 'image_url'], type: 'string_pattern_mismatch' }), 'URL ảnh dòng 2 phải bắt đầu bằng https:// hoặc /media/products/.');
assert.equal(invalid({ loc: ['body', 'translations', 'km', 'color'], type: 'string_too_long', ctx: { max_length: 100 } }), 'Màu sắc (KM) quá dài (tối đa 100 ký tự).');
assert.equal(invalid({ loc: ['body', 'price'], type: 'decimal_max_digits' }), 'Giá bán quá lớn.');
assert.equal(invalid({ loc: ['body'], type: 'value_error' }), 'Có dữ liệu không hợp lệ.');
assert.match(describeError(409, { detail: 'SKU or slug already exists' }), /đã được dùng/);
assert.equal(describeError(409, { detail: { code: 'in_trash', message: 'SKU “A” đang ở Thùng rác.', products: [] } }), 'SKU “A” đang ở Thùng rác.');
assert.match(describeError(500, null), /500/);

const media = 'https://media.example.com';
for (const url of ['/media/products/a.jpg', `${media}/media/products/a.jpg`, 'https://images.unsplash.com/x?w=1']) assert.ok(isDisplayableImage(url, media), url);
for (const url of ['https://cdn.shop.vn/a.jpg', 'http://images.unsplash.com/x', `${media}/other/a.jpg`, 'javascript:alert(1)', 'a.jpg']) assert.ok(!isDisplayableImage(url, media), url);
console.log('admin errors check passed');
