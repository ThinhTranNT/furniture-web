/**
 * What is ticked in the admin list: single products, or everything that matches the filter.
 * @typedef {{ all: boolean, ids: number[] }} Selection
 */

/** @type {Selection} */
export const NOTHING = { all: false, ids: [] };

/** @param {Selection} selection @param {number} id */
export const isSelected = (selection, id) => selection.all || selection.ids.includes(id);

/** @param {Selection} selection @param {number} total products matching the filter */
export const selectedCount = (selection, total) => (selection.all ? total : selection.ids.length);

/**
 * Tick or untick one product. Unticking while everything is selected keeps the rest of this page only.
 * @param {Selection} selection @param {number} id @param {number[]} pageIds
 * @returns {Selection}
 */
export function toggleOne(selection, id, pageIds) {
  const ids = selection.all ? pageIds : selection.ids;
  return { all: false, ids: ids.includes(id) ? ids.filter((item) => item !== id) : [...ids, id] };
}

/**
 * Tick the whole page, or untick it when every product on it is ticked. Other pages keep their ticks.
 * @param {Selection} selection @param {number[]} pageIds
 * @returns {Selection}
 */
export function togglePage(selection, pageIds) {
  if (selection.all) return NOTHING;
  const others = selection.ids.filter((id) => !pageIds.includes(id));
  const full = pageIds.every((id) => selection.ids.includes(id));
  return { all: false, ids: full ? others : [...others, ...pageIds] };
}

/**
 * The part of a bulk request that says which products.
 * @param {Selection} selection @param {Record<string, string>} filter
 * @returns {{ ids: number[] } | { filter: Record<string, string> }}
 */
export function selectionRequest(selection, filter) {
  if (!selection.all) return { ids: selection.ids };
  return { filter: Object.fromEntries(Object.entries(filter).filter(([, value]) => value)) };
}

/**
 * Read a discount typed by the owner.
 * @param {string} text
 * @returns {number | null} a whole percent from 1 to 99, or null
 */
export function readPercent(text) {
  const match = /^0*([1-9]\d?)\s*%?$/.exec(text.trim());
  return match ? Number(match[1]) : null;
}

/**
 * A stored time as the shop's own clock shows it (Cambodia, always UTC+7), the same on server and browser.
 * @param {string} iso
 */
export function shopTime(iso) {
  // SQLite, used in development, returns UTC times without saying so.
  const moment = Date.parse(/(Z|[+-]\d\d:\d\d)$/.test(iso) ? iso : `${iso}Z`);
  const [date, time] = new Date(moment + 7 * 3600 * 1000).toISOString().split('T');
  return `${date.split('-').reverse().join('/')} ${time.slice(0, 5)}`;
}
