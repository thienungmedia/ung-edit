// icons.mjs — 24×24 glyphs for points of interest (most from Material Icons, Apache-2.0).
export const ICONS = {
  school: "M5 13.18v4L12 21l7-3.82v-4L12 17l-7-3.82zM12 3 1 9l11 6 9-4.91V17h2V9L12 3z",
  hospital: "M19 3H5c-1.1 0-1.99.9-1.99 2L3 19c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm-1 11h-4v4h-4v-4H6v-4h4V6h4v4h4v4z",
  market: "M7 18c-1.1 0-1.99.9-1.99 2S5.9 22 7 22s2-.9 2-2-.9-2-2-2zM1 2v2h2l3.6 7.59-1.35 2.45c-.16.28-.25.61-.25.96 0 1.1.9 2 2 2h12v-2H7.42c-.14 0-.25-.11-.25-.25l.03-.12.9-1.63h7.45c.75 0 1.41-.41 1.75-1.03l3.58-6.49A1.003 1.003 0 0 0 20 4H5.21l-.94-2H1zm16 16c-1.1 0-1.99.9-1.99 2s.89 2 1.99 2 2-.9 2-2-.9-2-2-2z",
  mall: "M20 4H4v2h16V4zm1 10v-2l-1-5H4l-1 5v2h1v6h10v-6h4v6h2v-6h1zm-9 4H6v-4h6v4z",
  park: "M12 2 5 12h4l-3 5h5v5h2v-5h5l-3-5h4z",
  road: "M11 4h2v3h-2zm0 6h2v4h-2zm0 7h2v3h-2zM4 4h2L4 20H2zm14 0h2l2 16h-2z",
  admin: "M4 10v7h3v-7H4zm6 0v7h3v-7h-3zM2 22h19v-3H2v3zm14-12v7h3v-7h-3zm-4.5-9L2 6v2h19V6l-9.5-5z",
  airport: "M21 16v-2l-8-5V3.5c0-.83-.67-1.5-1.5-1.5S10 2.67 10 3.5V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5l8 2.5z",
  star: "M12 17.27 18.18 21l-1.64-7.03L22 9.24l-7.19-.61L12 2 9.19 8.63 2 9.24l5.46 4.73L5.82 21z",
  pin: "M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5a2.5 2.5 0 0 1 0-5 2.5 2.5 0 0 1 0 5z",
};

// Vietnamese and English keywords → icon, used when a POI gives no "icon".
const GUESS = [
  ["school", /trường|mầm non|tiểu học|thcs|thpt|đại học|school|university/i],
  ["hospital", /bệnh viện|phòng khám|trạm y tế|hospital|clinic/i],
  ["mall", /trung tâm thương mại|tttm|aeon|vincom|lotte|siêu thị|mall|supermarket/i],
  ["market", /chợ|cửa hàng|market|shop/i],
  ["park", /công viên|hồ|park|lake/i],
  ["road", /cao tốc|quốc lộ|đường|cầu|vành đai|metro|ga |highway|bridge|station/i],
  ["admin", /ubnd|ủy ban|hành chính|công an|ngân hàng|bank/i],
  ["airport", /sân bay|airport/i],
];

export function iconFor(poi) {
  if (poi.icon && ICONS[poi.icon]) return poi.icon;
  for (const [k, re] of GUESS) if (re.test(poi.name || "")) return k;
  return "star";
}
