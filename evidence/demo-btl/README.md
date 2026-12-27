# Demo BTL AnimeVote

Database demo riêng: `Server/instance/animevote-btl-demo.sqlite3`.

## Khởi động demo

Mở PowerShell ở thư mục dự án rồi chạy:

```powershell
powershell -ExecutionPolicy Bypass -File .\Server\start.ps1
```

Lần đầu lệnh tạo dữ liệu mẫu. Những lần sau lệnh áp dụng tài khoản mặc định và giữ giỏ, phiếu, đơn đã phát sinh. Chạy app từ Android Studio với cấu hình debug mặc định để dùng `http://10.0.2.2:5058/`.

Để nạp lại dữ liệu mẫu và cài bản song song `com.example.animevote.verification`, chạy:

```powershell
powershell -ExecutionPolicy Bypass -File .\Server\run_btl_demo.ps1 -BuildAndInstall
```

Khách bảo vệ là **Nguyễn Minh Anh**.

| Tài khoản | Email | Trường mật khẩu trong file cục bộ |
| --- | --- | --- |
| Khách trình bày | `customer-1@example.test` | `customer_password` |
| Khách thử màn hình trống | `demo.btl.customer08@example.test` | `sample_customer_password` |
| Quản trị | `admin-preview@example.test` | `admin_password` |

Lệnh khởi động tạo mật khẩu ngẫu nhiên trong `Server/instance/animevote-btl-logins.json` nếu máy chưa có file này. Các lần chạy sau dùng lại mật khẩu trong file. Git bỏ qua thư mục `Server/instance/`.

## Kiểm tra demo

1. Đăng nhập Minh Anh, mở Bình chọn, tìm `Attack on Titan` và bình chọn một lần. Số phiếu tăng từ 22 lên 23. Lịch sử tài khoản có 7 phiếu.
2. Vào Cửa hàng. Chọn Sticker rồi Móc khóa, hoặc mở Giỏ hàng từ lối tắt đang thấy. Giỏ khởi điểm có 1 sticker `35.000 đ` và 2 móc khóa `50.000 đ`, tổng `85.000 đ`.
3. Mở địa chỉ đã lưu và xác nhận đơn. Đơn mới có tổng `85.000 đ`.
4. Đăng nhập Admin trên bản cài song song. Lọc **Hôm nay**, mở đơn mới, xác nhận. Khách mở lại chi tiết để kiểm tra trạng thái.
5. Seed lại khi cần khôi phục phiếu, giỏ, trạng thái đơn và dữ liệu theo ngày.

## Kết quả emulator

Đã chạy trên Pixel 6 `emulator-5554` bằng package `com.example.animevote.verification`:

- Khách đăng nhập, gửi bình chọn Attack on Titan: API `201`, tổng phiếu **180 → 181** và anime **22 → 23**.
- Checkout hai dòng hàng: API `201`, đơn **#41** có tổng **85.000 đ**, trạng thái ban đầu **Chờ xác nhận**.
- Admin mở đơn #41 và xác nhận trong UI: API `200`; lịch sử chuyển `pending → confirmed`.
- Khách đăng nhập lại: `GET /api/orders` trả đơn #41 trạng thái **Đã xác nhận**.

DB đang để nguyên trạng thái sau kiểm tra (181 phiếu, 41 đơn; đơn #41 đã xác nhận). Chạy lại seed trước buổi trình bày để trở về mốc 180 phiếu, 40 đơn và giỏ 85.000 đ.

Database gốc sẽ thay đổi sau thao tác demo. Muốn chụp hoặc diễn tập nhiều lần mà cần bản gốc riêng, dùng SQLite Backup API tạo bản sao **trước lần checkout đầu** rồi mở một bản làm việc khác. Tránh xóa SQLite trong khi Flask đang chạy.

Log khởi động được giữ cục bộ tại `evidence/demo-btl/`. Hai ảnh bìa mới nằm trong `Android/app/src/main/res/drawable-nodpi/`.
