import { checkPhotoFile } from '@/lib/photo-files.mjs';
import { PhotoError, shrinkPhoto } from '@/lib/shrink-photo';
import { PhotoResult, uploadPhoto } from './photo-actions';

export const LOST = 'Không kết nối được tới máy chủ. Hãy kiểm tra mạng rồi thử lại.';

/** Shrink one photo in the browser and store it. No product changes. */
export async function shrinkAndUpload(file: File): Promise<PhotoResult<{ url: string }>> {
  const problem = checkPhotoFile(file);
  if (problem) return { ok: false, error: problem };
  let small: Blob;
  try {
    small = await shrinkPhoto(file);
  } catch (error) {
    return { ok: false, error: error instanceof PhotoError ? error.message : 'Không xử lý được ảnh này.' };
  }
  const form = new FormData();
  form.set('file', small, 'photo');
  try {
    return await uploadPhoto(form);
  } catch {
    return { ok: false, error: LOST };
  }
}
