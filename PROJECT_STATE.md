# Trạng thái dự án

## 18/12/2026 — Nâng cấp giao diện Android

- Đã cài `design-taste-frontend` cho Codex bằng CLI `skills` từ repository chính thức. Skill nằm ở `.agents/skills/design-taste-frontend`. CLI báo cảnh báo bảo mật mức nghiêm trọng cho một số tài nguyên. Chỉ sử dụng hướng dẫn thiết kế đã đọc, không chạy script của skill.
- Giữ Kotlin, XML, RecyclerView, Retrofit và Flask/SQLite. Cập nhật màu sắc, kiểu chữ, nút, trường nhập, điều hướng, màn hình tài khoản, danh sách, hộp thoại và trạng thái. Trang chủ có banner minh họa và danh sách ngang. Cửa hàng có lưới, tìm kiếm và bộ lọc. Bình chọn có tìm kiếm, xem trước, xếp hạng và phản hồi sau khi gửi.
- Minh họa được tạo riêng và lưu trong `Android/app/src/main/res/drawable-nodpi`. Ảnh bìa và ảnh sản phẩm là minh họa chung, chưa phải hình chính thức của từng tựa hoặc sản phẩm. Xem `docs/ART-DIRECTION.md`.
- Gradle `:app:assembleDebug` thành công. APK ở `Android/app/build/outputs/apk/debug/app-debug.apk`. Đã cài và mở trên AVD `Pixel_6`. Giảm heap Gradle sau một lần JVM thiếu bộ nhớ, build lại thành công.
- API `/api/health` trên cổng 5000 trả `ok`. Backend đã chạy sẵn khi kiểm tra. Không thay đổi hợp đồng API.
- 7 nhóm unittest backend đạt. Kiểm tra tĩnh 23 layout và 158 ID đạt. Bằng chứng ở `evidence/backend-tests.txt` và `evidence/static-check.json`.
- Kiểm thử UI trên Pixel 6 đạt với tài khoản giả. Đã đăng ký, đăng nhập, bình chọn, đặt đơn, xem đơn, lưu hồ sơ và địa chỉ, đổi mật khẩu, xem lịch sử, đăng xuất và đăng nhập lại. Tìm kiếm, lọc sản phẩm, xem trước anime và phản hồi bình chọn đã được kiểm tra. Ảnh thực tế ở `evidence/ui/`. Bộ ảnh 01–17 được chụp trước tinh chỉnh bố cục xem trước cuối cùng, ảnh 18–21 được chụp trên APK cuối.
- `tools/ui_smoke.py` chứa quy trình kiểm thử có chủ đích tạo dữ liệu demo. Khi chạy lại, chỉ dùng backend thử nghiệm. Ứng dụng để ở trang chủ với tài khoản thử nghiệm sau kiểm thử.

## Giới hạn

- Chưa kiểm thử chọn ảnh từ thư viện, xoay màn hình, mất mạng hoặc mọi kích thước thiết bị. Đã kiểm tra trạng thái không có kết quả tìm kiếm.
- Đơn hàng là dữ liệu demo, chưa có thanh toán hay vận chuyển thật. Chưa có dịch vụ email khôi phục mật khẩu.
- Cần ảnh được cấp quyền theo từng sản phẩm, HTTPS, bảo vệ token và kiểm tra bảo mật trước khi phát hành công khai.
