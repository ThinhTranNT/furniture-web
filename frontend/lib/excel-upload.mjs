/** The same limits as backend/app/services/excel_file.py; Caddy refuses bodies over 2 MB. */
export const MAX_EXCEL_BYTES = 1_800_000;
export const MAX_EXCEL_ROWS = 1500;

/**
 * Why this file cannot be uploaded, or '' when it can. The backend checks the content itself.
 * @param {{ name: string, size: number }} file
 */
export function checkExcelFile({ name, size }) {
  if (!/\.xlsx$/i.test(name)) return 'Chỉ nhận file .xlsx (không nhận .xlsm, .xls hay .csv).';
  if (!size) return 'File trống.';
  if (size > MAX_EXCEL_BYTES) return 'File quá lớn (tối đa 1,8 MB). Hãy chia thành nhiều file, hoặc xóa các cột không cần sửa.';
  return '';
}
