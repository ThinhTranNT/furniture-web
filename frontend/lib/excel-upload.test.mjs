import assert from 'node:assert/strict';
import { checkExcelFile, MAX_EXCEL_BYTES } from './excel-upload.mjs';

assert.equal(checkExcelFile({ name: 'San pham.XLSX', size: MAX_EXCEL_BYTES }), '');
for (const name of ['a.xls', 'a.xlsm', 'a.csv', 'a.xlsx.exe', 'xlsx']) assert.match(checkExcelFile({ name, size: 10 }), /\.xlsx/, name);
assert.match(checkExcelFile({ name: 'a.xlsx', size: MAX_EXCEL_BYTES + 1 }), /quá lớn/);
assert.match(checkExcelFile({ name: 'a.xlsx', size: 0 }), /trống/);
console.log('excel upload check passed');
