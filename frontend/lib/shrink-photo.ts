import { fitSize, HEIC_HELP, MAX_SIDE, TARGET_BYTES } from './photo-files.mjs';

const UNREADABLE = 'Trình duyệt không mở được ảnh này. File có thể bị hỏng hoặc không phải JPG, PNG, WebP.';

export class PhotoError extends Error {}

async function isHeic(file: File) {
  const head = new TextDecoder('latin1').decode(await file.slice(4, 12).arrayBuffer());
  return /^ftyp(hei[cxms]|hev[cx]|mif1|msf1)/.test(head);
}

function draw(source: CanvasImageSource, width: number, height: number) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext('2d');
  if (!context) throw new PhotoError('Trình duyệt hết bộ nhớ. Hãy đóng bớt tab rồi thử lại.');
  context.imageSmoothingQuality = 'high';
  context.drawImage(source, 0, 0, width, height);
  return { canvas, context };
}

/** A small copy is enough to tell whether anything is see-through. */
function hasTransparency(bitmap: ImageBitmap) {
  const { context } = draw(bitmap, 64, 64);
  const { data } = context.getImageData(0, 0, 64, 64);
  for (let index = 3; index < data.length; index += 4) if (data[index] < 250) return true;
  return false;
}

const encode = (canvas: HTMLCanvasElement, type: string, quality: number) =>
  new Promise<Blob | null>((resolve) => { canvas.toBlob(resolve, type, quality); });

/** Turn the photo upright and shrink it, so that one upload stays well below the server's limit. */
export async function shrinkPhoto(file: File): Promise<Blob> {
  let bitmap: ImageBitmap;
  try {
    if (await isHeic(file)) throw new PhotoError(HEIC_HELP);
    bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' });
  } catch (error) {
    if (error instanceof PhotoError) throw error;
    if (error instanceof DOMException && ['NotReadableError', 'NotFoundError'].includes(error.name)) {
      throw new PhotoError('Không đọc được file. File có thể đã bị đổi tên, di chuyển hoặc sửa sau khi chọn; hãy chọn lại.');
    }
    throw new PhotoError(UNREADABLE);
  }
  try {
    // Already small: the server turns and cleans it, so encoding here would only lose quality.
    if (Math.max(bitmap.width, bitmap.height) <= MAX_SIDE && file.size <= TARGET_BYTES) return file;
    const type = file.type !== 'image/jpeg' && hasTransparency(bitmap) ? 'image/webp' : 'image/jpeg';
    for (const [side, quality] of [[MAX_SIDE, 0.86], [MAX_SIDE, 0.75], [1600, 0.75], [1200, 0.7], [800, 0.7]]) {
      const { width, height } = fitSize(bitmap.width, bitmap.height, side);
      const { canvas } = draw(bitmap, width, height);
      const blob = await encode(canvas, type, quality);
      // Safari keeps canvas memory until the canvas is emptied.
      canvas.width = 0;
      canvas.height = 0;
      if (blob && blob.size <= TARGET_BYTES) return blob;
    }
    throw new PhotoError('Không thu nhỏ được ảnh này. Hãy lưu lại ảnh dưới dạng JPG rồi thử lại.');
  } finally {
    bitmap.close();
  }
}
