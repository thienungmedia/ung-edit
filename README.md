<p align="center"><img src="app/build/icon.png" width="140" alt=""></p>

# Ưng Edit

Dựng video bằng lời nhắn. Thả clip vào, chọn mẫu chuyển động, nhắn điều bạn muốn; Claude dựng ngầm và trả kết quả ngay trong app.

## Tải về
Vào [trang tải](https://github.com/thienungmedia/ung-edit/releases/latest):
- **Mac** (chip Apple M1 trở lên): file `.dmg`
- **Windows** 10/11 64-bit: file `.exe`

Cần có thêm [Claude Code](https://code.claude.com/docs/en/setup) và một tài khoản Claude dùng được Claude Code. Phần còn lại đã nằm sẵn trong app.

### Mở lần đầu
App chưa có chứng thư của Apple và Microsoft nên máy sẽ cảnh báo.
- **Mac:** kéo "Ung Edit" vào Applications, mở một lần, rồi vào Cài đặt hệ thống → Quyền riêng tư & Bảo mật → "Vẫn mở".
- **Windows:** bấm "More info" → "Run anyway".

Chỉ tải từ trang này. Mã kiểm tra SHA-256 nằm trong ghi chú của từng bản.

## Có gì
- Nhiều dự án, mỗi dự án nhiều video; mỗi lần sửa là một phiên bản, quay lại lúc nào cũng được
- Chưa hiểu ý thì Claude hỏi lại ngay trong khung chat, bấm chọn hoặc tự ghi, rồi mới dựng tiếp
- Người nói, du lịch, bất động sản, sự kiện, cưới, motion logo 2D/3D, hoặc tự ghi thể loại
- 28 mẫu chuyển động xem trước được
- Nhớ gu của bạn, riêng theo từng tài khoản Claude, lưu trên máy bạn
- Chỉnh tay trên timeline
- Thêm cả thư mục source một lần; kéo file vào khung chat để đính kèm theo tin nhắn
- Xuất 720p/1080p/4K; 25/30/60 hình/giây; H.264, H.265, ProRes, ProRes nền trong suốt
- Tự tải bản mới ở nền (vài MB), bấm một nút là app mở lại bằng bản mới; gói cập nhật có chữ ký số

## Quyền riêng tư
Video nằm trên máy bạn. Lời nhắn, lời thoại đã chép ra và ảnh chụp khung hình được Claude Code gửi tới Claude để dựng, theo tài khoản của bạn. Ưng Edit không thấy mật khẩu Claude.

Claude được phép chạy Python và Node trong lúc dựng, nên chỉ thêm những file bạn tin tưởng.

## Tự đóng gói
```bash
node scripts/fetch-vendor.mjs mac-arm64
```
```bash
cd app && npm install && npx electron-builder --mac
```

Ưng Edit không phải sản phẩm của Anthropic. Phần mềm đi kèm: xem [NOTICE.md](NOTICE.md).
