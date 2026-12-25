const REPEAT_MS = 2000;
let last = { key: '', at: -Infinity };

/**
 * Tells the backend that a contact button was clicked. Never waits, never throws, never shows anything:
 * the link must open the chat whether or not the count arrives.
 *
 * text/plain with no-cors needs no preflight request, so one message is enough even while the page is closing.
 * No cookie or login is sent, and the backend is not told which page the visitor was on.
 * @param {{ productId: number, channel: 'whatsapp' | 'telegram' | 'zalo', language: string }} click
 */
export function countContactClick({ productId, channel, language }) {
  try {
    // A double tap is one question to the shop.
    const key = `${productId} ${channel}`;
    const now = performance.now();
    if (key === last.key && now - last.at < REPEAT_MS) return;
    last = { key, at: now };

    const url = `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/contact-clicks`;
    const body = JSON.stringify({ product_id: productId, channel, language });
    if ('keepalive' in Request.prototype) {
      fetch(url, {
        method: 'POST',
        body,
        keepalive: true,
        mode: 'no-cors',
        credentials: 'omit',
        referrerPolicy: 'origin',
      }).catch(() => {});
    } else {
      navigator.sendBeacon(url, body);
    }
  } catch {
    // Counting is optional.
  }
}
