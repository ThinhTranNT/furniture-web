/** The same limits as backend/app/services/photo_file.py and schemas/product_photo.py; Caddy refuses bodies over 2 MB. */
export const MAX_PHOTO_BYTES = 1_800_000;
export const MAX_PRODUCT_PHOTOS = 50;
export const MAX_BATCH_FILES = 500;
export const MAX_SIDE = 2000;
/** What the browser aims for, well below the limit. */
export const TARGET_BYTES = 1_500_000;
const MAX_SOURCE_BYTES = 60_000_000;

/** Leaving HEIC out makes an iPhone offer its photos as JPEG. */
export const PHOTO_ACCEPT = 'image/jpeg,image/png,image/webp';
export const HEIC_HELP = 'Chưa nhận ảnh HEIC của iPhone. Hãy đổi sang JPG rồi chọn lại; để iPhone chụp sẵn JPG: Cài đặt → Camera → Định dạng → Tương thích nhất.';

/**
 * Why this file cannot be used, or '' when it can be tried. The backend checks the content itself.
 * @param {{ name: string, size: number }} file
 */
export function checkPhotoFile({ name, size }) {
  if (/\.(heic|heif)$/i.test(name)) return HEIC_HELP;
  if (!/\.(jpe?g|png|webp)$/i.test(name)) return 'Chỉ nhận ảnh JPG, PNG hoặc WebP.';
  if (!size) return 'File trống.';
  if (size > MAX_SOURCE_BYTES) return 'Ảnh gốc quá lớn (tối đa 60 MB).';
  return '';
}

/**
 * Shrink to fit, never enlarge.
 * @param {number} width
 * @param {number} height
 * @param {number} side
 */
export function fitSize(width, height, side = MAX_SIDE) {
  const scale = Math.min(1, side / Math.max(width, height));
  return { width: Math.max(1, Math.round(width * scale)), height: Math.max(1, Math.round(height * scale)) };
}
