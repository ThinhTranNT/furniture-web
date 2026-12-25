/** External sites the shop may show photos from, besides its own media server. */
export const EXTERNAL_IMAGE_HOSTS = ['images.unsplash.com', 'static.wixstatic.com'];

/**
 * Can the website display this photo address?
 * @param {string} value
 * @param {string | undefined} mediaOrigin
 */
export function isDisplayableImage(value, mediaOrigin) {
  if (value.startsWith('/media/products/')) return true;
  try {
    const url = new URL(value);
    if (url.origin === mediaOrigin) return url.pathname.startsWith('/media/products/');
    return url.protocol === 'https:' && EXTERNAL_IMAGE_HOSTS.includes(url.host);
  } catch {
    return false;
  }
}
