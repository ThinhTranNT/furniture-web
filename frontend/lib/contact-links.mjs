/** Public origin of the current request. Caddy sets the x-forwarded-* headers. */
export function requestOrigin(headers) {
  const first = (name) => headers.get(name)?.split(',')[0].trim();
  return `${first('x-forwarded-proto') || 'http'}://${first('x-forwarded-host') || first('host')}`;
}

/** @param {(string | null | undefined)[]} lines */
export function buildContactMessage(lines) {
  return lines.map((line) => line?.trim()).filter(Boolean).join('\n');
}

/**
 * `text` is the documented prefill parameter for both wa.me and t.me/+<phone>:
 * https://faq.whatsapp.com/5913398998672934 and https://core.telegram.org/api/links#phone-number-links
 * Zalo documents no equivalent for zalo.me links, so do not use this for ZALO_URL.
 * @param {string} chatUrl
 * @param {string} message
 */
export function withPrefilledText(chatUrl, message) {
  return `${chatUrl}?text=${encodeURIComponent(message)}`;
}
