# Ưng Edit - thiết kế (2026-12-29)

**Mục đích:** ai cũng dựng được phim ngắn bằng AI. Chỉ cần cài Claude Code (đăng nhập tài khoản của chính họ) và app này. Mac và Windows.

## App làm gì
1. **Dự án → nhiều video.** Mỗi video có thư mục, thể loại, clip gốc, khung chat và các phiên bản riêng.
2. **Thể loại:** Người nói, Du lịch, Bất động sản, Sự kiện, Cưới, hoặc tự ghi. Mỗi thể loại có thư viện **mẫu motion** chạy ngay trên màn hình chọn; chọn mẫu nào thì AI theo kiểu chữ và chuyển động của mẫu đó.
3. **Claude chạy ngầm.** Lệnh sửa gửi tới `claude -p` không mở cửa sổ. App hiện từng bước, có nút dừng, câu hỏi của Claude hiện trong chat. Mỗi lần sửa thành một phiên bản, quay lại được.
4. **Học thêm theo tài khoản.** Góp ý thành quy tắc, lưu trên máy theo mã băm của tài khoản Claude đang đăng nhập. Xem, sửa, tắt, xoá được.
5. **Xuất file:** 720p / 1080p / 4K; 25 / 30 / 60 fps; H.264 / H.265 / ProRes; nhẹ / chuẩn / cao; âm thanh -14 LUFS.
6. **Timeline chỉnh tay** của skill cũ nằm ngay trong app.
7. **Kèm sẵn:** skill, ffmpeg, Node, Python, bộ dựng HyperFrames, trình duyệt dựng hình, công cụ nghe tiếng Việt, tách nền, font, hiệu ứng âm thanh.

8. **Motion logo** là một thể loại riêng: thả logo (SVG/PNG) vào, chọn mẫu 2D hoặc 3D hoặc tự mô tả. Hướng dẫn nghề nằm trong `styles/logo/`; Claude được tìm trên mạng để học thêm kiểu mới. Xuất được nền trong suốt (ProRes 4444) để chèn vào phim khác.
9. **Logo app** là logo chim ưng đuôi phim của Thiên Ưng Media, màu chính #06452F; cũng là logo mẫu trong các mẫu motion logo.

10. **Cập nhật.** App của mọi người giống hệt nhau, kể cả chủ app. Chủ app nhắn yêu cầu trong Claude; `scripts/publish.mjs` làm sạch skill, quét dữ liệu riêng, ký số (Ed25519, khoá chỉ ở máy chủ app) rồi đăng gói gồm skill, mẫu và giao diện. App tự kiểm tra, xác minh chữ ký, cài và báo có gì mới; gói sai chữ ký hoặc cũ hơn bị từ chối. Điều đã học của từng người không bị đụng tới. Thay đổi phần lõi cần bản cài mới.

## Ràng buộc
- App không bao giờ đụng tới mật khẩu hay token Claude. Người dùng đăng nhập qua Claude Code nguyên bản. App không nhận là của Anthropic.
- Bản phát hành không có dữ liệu khách, số điện thoại, LUT hay bài học riêng của tác giả; việc đóng gói dừng nếu phát hiện.
- Claude chỉ được chạy các công cụ dựng phim trong danh sách, chỉ tự ghi file trong thư mục video.
- Không file nào của người dùng bị ghi đè: clip gốc được chép vào, file xuất luôn mang tên mới.

## Cách đã cân nhắc
Electron (chọn: timeline và bộ dựng hình vốn là web, hiển thị giống nhau trên hai hệ) · Tauri (nhẹ hơn, dễ lệch hiển thị) · viết riêng từng hệ (làm hai lần).

# Kế hoạch
| Bước | File | Xong khi |
| --- | --- | --- |
| Skill sạch, script bash đổi sang Python | `scripts/build-skill.py`, `skill/` | quét dữ liệu riêng = 0, script chạy với đường dẫn có dấu và khoảng trắng |
| Lõi dữ liệu | `app/lib/store.js`, `versions.js` | test tạo, đổi tên, xoá, khôi phục phiên bản |
| Claude ngầm | `app/lib/claude.js`, `learn.js`, `prompt.js` | test đọc luồng sự kiện, dừng, tách quy tắc theo tài khoản; một lượt thật |
| Xuất, xem trước, timeline | `app/lib/render.js`, `timeline.js` | file ra đúng cỡ, fps, codec theo ffprobe |
| Giao diện | `app/renderer/` | chạy thật, chụp màn hình |
| Mẫu motion | `templates/` | mỗi thể loại nhiều mẫu, nhìn từng mẫu |
| Đóng gói | `scripts/fetch-vendor.mjs`, `electron-builder.yml` | app Mac đóng gói tự chạy không cần đồ trên máy; Windows đóng gói, chưa chạy thử được ở đây |

**Dễ hỏng, phải thử:** tên có dấu / khoảng trắng · clip ngang, clip không tiếng · chưa cài hoặc chưa đăng nhập Claude · hết hạn mức giữa chừng · tắt app khi đang dựng.
