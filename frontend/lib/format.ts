export function formatVND(
  price: number | string | null | undefined,
  contactText: string = "Liên hệ"
): string {
  if (price === null || price === undefined || price === "") return contactText;
  const numericPrice = typeof price === "string" ? parseFloat(price) : price;
  if (isNaN(numericPrice) || numericPrice <= 0) return contactText;
  return new Intl.NumberFormat("vi-VN", {
    style: "currency",
    currency: "VND",
  }).format(numericPrice);
}

export const ROOM_MAP: Record<string, string> = {
  "living-room": "Phòng Khách",
  "dining-room": "Phòng Ăn",
  "bedroom": "Phòng Ngủ",
  "office": "Không Gian Làm Việc",
  "outdoor": "Ngoài Trời",
};

export const SUB_CATEGORY_MAP: Record<string, string> = {
  accessories: "Phụ kiện",
  lighting: "Đèn trang trí",
  decoration: "Đồ trang trí",
};

export function getRoomLabel(roomKey: string): string {
  return ROOM_MAP[roomKey] || roomKey;
}

export function getSubCategoryLabel(subKey: string): string {
  return SUB_CATEGORY_MAP[subKey] || subKey;
}
