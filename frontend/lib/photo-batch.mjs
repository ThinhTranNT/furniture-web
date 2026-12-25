/**
 * @typedef {{ ok: true, data: any } | { ok: false, error: string, stop?: boolean }} Result
 * @typedef {{ file: File, order: number, url?: string, state: 'waiting' | 'working' | 'uploaded' | 'saved' | 'failed', error?: string }} BatchPhoto
 * @typedef {{ id: number, sku: string, name: string, imageCount: number, photos: BatchPhoto[] }} BatchProduct
 */

/**
 * Gather matched files under their products, in the order their names ask for.
 * @param {File[]} files
 * @param {{ status: string, sku: string | null, order: number, product_id: number | null, product_name: string, image_count: number }[]} matches
 * @returns {BatchProduct[]}
 */
export function groupByProduct(files, matches) {
  /** @type {Map<number, BatchProduct>} */
  const products = new Map();
  matches.forEach((match, index) => {
    if (match.status !== 'matched' || !match.product_id) return;
    const product = products.get(match.product_id)
      || { id: match.product_id, sku: match.sku || '', name: match.product_name, imageCount: match.image_count, photos: [] };
    product.photos.push({ file: files[index], order: match.order, state: 'waiting' });
    products.set(product.id, product);
  });
  for (const product of products.values()) product.photos.sort((a, b) => a.order - b.order);
  return [...products.values()];
}

/** @param {BatchProduct[]} products */
export function countPhotos(products) {
  const photos = products.flatMap((product) => product.photos);
  return {
    total: photos.length,
    saved: photos.filter((photo) => photo.state === 'saved').length,
    failed: photos.filter((photo) => photo.state === 'failed').length,
  };
}

/**
 * Upload every photo that is not saved yet, and save each product as soon as its own photos are up.
 * Running it again continues where it stopped: finished uploads are not sent twice.
 * "replace" waits until all photos of a product are up, so a failure never leaves it with fewer photos,
 * unless skipFailed says to go on without the failed ones.
 * @param {BatchProduct[]} products changed in place; onChange is called after every change
 * @param {{ mode: 'add' | 'replace', skipFailed?: boolean, upload: (file: File) => Promise<Result>,
 *   attach: (product: BatchProduct, urls: string[]) => Promise<Result>, onChange: () => void, cancelled?: () => boolean }} options
 * @returns {Promise<string>} why everything stopped early, or ''
 */
export async function runBatch(products, { mode, skipFailed = false, upload, attach, onChange, cancelled = () => false }) {
  for (const product of products) {
    if (product.photos.every((photo) => photo.state === 'saved')) continue;

    for (const photo of product.photos) {
      if (cancelled()) return '';
      if (photo.url || (skipFailed && photo.state === 'failed')) continue;
      photo.state = 'working';
      photo.error = undefined;
      onChange();
      const result = await upload(photo.file);
      if (result.ok) {
        photo.url = result.data.url;
        photo.state = 'uploaded';
      } else {
        photo.state = 'failed';
        photo.error = result.error;
      }
      onChange();
      if (!result.ok && result.stop) return result.error;
    }

    const ready = product.photos.filter((photo) => photo.url);
    if (!ready.length || cancelled()) continue;
    if (ready.every((photo) => photo.state === 'saved')) continue;
    if (mode === 'replace' && ready.length < product.photos.length && !skipFailed) continue;
    const result = await attach(product, ready.map((photo) => /** @type {string} */ (photo.url)));
    for (const photo of ready) {
      photo.state = result.ok ? 'saved' : 'failed';
      photo.error = result.ok ? undefined : result.error;
    }
    onChange();
  }
  return '';
}
