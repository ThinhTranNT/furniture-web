/** @type {Record<string, string>} */
const FIELDS = {
  sku: 'SKU', slug: 'Slug', name: 'Tên sản phẩm', price: 'Giá bán', original_price: 'Giá trước giảm',
  category_id: 'Danh mục', sub_category: 'Danh mục con', room_ids: 'Phòng phù hợp', images: 'URL ảnh',
  rating: 'Đánh giá', specs: 'Thông số', description: 'Mô tả', short_description: 'Mô tả ngắn',
  dimensions: 'Kích thước', dimensions_text: 'Kích thước', material: 'Chất liệu', color: 'Màu sắc',
  seo_title: 'SEO title', seo_description: 'SEO description',
};

/** @type {Record<string, string>} */
const MESSAGES = {
  'Slug already exists': 'Slug này đã được dùng cho sản phẩm khác.',
  'SKU or slug already exists': 'SKU hoặc slug này đã được dùng cho sản phẩm khác.',
  'Category not found': 'Danh mục không còn tồn tại. Hãy tải lại trang.',
  'Room not found': 'Phòng không còn tồn tại. Hãy tải lại trang.',
  'Product not found': 'Sản phẩm không còn trong danh sách (có thể đã vào Thùng rác). Hãy tải lại trang.',
};

/** @param {{ type?: string, ctx?: Record<string, unknown> }} item */
function reason({ type = '', ctx = {} }) {
  if (type === 'string_too_long') return `quá dài (tối đa ${ctx.max_length} ký tự)`;
  if (type === 'decimal_max_places') return 'phải là số nguyên, không có phần lẻ';
  if (type === 'decimal_max_digits' || type === 'decimal_whole_digits' || type.startsWith('less_than')) return 'quá lớn';
  if (type.startsWith('greater_than')) return 'quá nhỏ';
  if (type === 'string_pattern_mismatch') return 'phải bắt đầu bằng https:// hoặc /media/products/';
  return 'không hợp lệ';
}

/**
 * Explain a failed backend request to the shop owner.
 * @param {number} status
 * @param {any} body
 */
export function describeError(status, body) {
  const detail = body?.detail;
  if (typeof detail === 'string' && MESSAGES[detail]) return MESSAGES[detail];
  // The backend already explains this one for the shop owner.
  if (detail?.code === 'in_trash') return detail.message;
  if (Array.isArray(detail)) {
    const problems = detail.map((item) => {
      const path = (item.loc || []).slice(1);
      const language = path[0] === 'translations' ? ` (${String(path[1]).toUpperCase()})` : '';
      const field = FIELDS[language ? path[2] : path[0]];
      const line = path[0] === 'images' && Number.isInteger(path[1]) ? ` dòng ${path[1] + 1}` : '';
      return field ? `${field}${language}${line} ${reason(item)}` : 'Có dữ liệu không hợp lệ';
    });
    return `${[...new Set(problems)].join('; ')}.`;
  }
  return `Yêu cầu thất bại (${status}). Vui lòng thử lại.`;
}
