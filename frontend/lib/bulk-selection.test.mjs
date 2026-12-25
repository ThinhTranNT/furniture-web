import assert from 'node:assert/strict';
import { isSelected, NOTHING, readPercent, selectedCount, selectionRequest, shopTime, toggleOne, togglePage } from './bulk-selection.mjs';

let selection = toggleOne(NOTHING, 5, [5, 6]);
assert.deepEqual(selection.ids, [5]);
selection = togglePage(selection, [7, 8]);
assert.deepEqual(selection.ids, [5, 7, 8]);
selection = togglePage(selection, [8, 9]); // partly ticked: tick the rest
assert.deepEqual(selection.ids, [5, 7, 8, 9]);
selection = togglePage(selection, [8, 9]);
assert.deepEqual(selection.ids, [5, 7]);
assert.deepEqual(selectionRequest(selection, { search: 'x' }), { ids: [5, 7] });
assert.equal(selectedCount(selection, 300), 2);

const all = { all: true, ids: [] };
assert.ok(isSelected(all, 123) && !isSelected(NOTHING, 123));
assert.equal(selectedCount(all, 300), 300);
assert.deepEqual(selectionRequest(all, { search: 'ghế', category: '', room: '', status: 'hidden' }), { filter: { search: 'ghế', status: 'hidden' } });
assert.deepEqual(selectionRequest(all, { search: '' }), { filter: {} });
assert.deepEqual(toggleOne(all, 1, [1, 2, 3]), { all: false, ids: [2, 3] });
assert.deepEqual(togglePage(all, [1, 2]), NOTHING);

for (const [text, value] of [['10', 10], [' 15% ', 15], ['05', 5], ['99', 99], ['1', 1]]) assert.equal(readPercent(text), value);
for (const text of ['', '0', '100', '-5', '12.5', '12,5', '1e1', 'mười']) assert.equal(readPercent(text), null, text);

assert.equal(shopTime('2026-12-31T17:05:00Z'), '01/01/2027 00:05');
assert.equal(shopTime('2026-12-31T17:05:00.123456+00:00'), '01/01/2027 00:05');
assert.equal(shopTime('2026-12-31T16:59:00.1'), '31/12/2026 23:59');
console.log('bulk selection check passed');
