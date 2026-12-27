# Hợp đồng API

Debug dùng `http://10.0.2.2:5058/` với backend demo mặc định. JSON UTF-8. API riêng tư yêu cầu
`Authorization: Bearer TOKEN`. Phiên hết hạn sau 7 ngày. Lỗi trả
`{"message":"..."}` cùng mã HTTP.

| Method | Path | Dữ liệu |
|---|---|---|
| GET | /api/health | status |
| POST | /api/auth/register | name, email, password → id |
| POST | /api/auth/login | email, password → token, user |
| POST | /api/auth/logout | {} |
| POST | /api/auth/password | current_password, new_password |
| GET, PUT | /api/profile | user hoặc name, phone, avatar JPEG base64 tùy chọn |
| GET, PUT | /api/address | address hoặc null; cập nhật recipient, phone, province, district, ward, detail, is_default |
| GET | /api/anime | danh sách anime |
| GET | /api/products | danh sách sản phẩm và giá VND |
| POST | /api/votes | anime_id → id, anime_id |
| GET | /api/votes/results | anime_id, title, vote_count |
| GET | /api/votes/history | lịch sử riêng |
| GET | /api/cart | items, total_price_vnd |
| PUT | /api/cart | product_id, quantity từ 0–99; 0 xóa mục |
| POST | /api/orders | items gồm product_id, quantity từ 1–99 → chi tiết đơn |
| GET | /api/orders | danh sách đơn của phiên |
| GET | /api/orders/latest | order hoặc null |
| GET | /api/orders/{id} | đơn, items, address_snapshot, status_history, total_price_vnd |
| POST | /api/orders/{id}/cancel | {} → đơn đã hủy |
| PUT | /api/admin/orders/{id}/status | status → đơn cập nhật |
| POST | /api/admin/v1/auth/login | admin email, password → token, expires_at, user |
| GET | /api/admin/v1/auth/session | kiểm tra phiên Android admin, trả user |
| POST | /api/admin/v1/auth/logout | thu hồi phiên Android admin hiện tại |
| GET | /api/admin/v1/dashboard?period=today | tổng hợp các trạng thái, đơn cần xử lý và 5 đơn mới nhất |
| GET | /api/admin/v1/orders?status=pending&q=123&page=1 | danh sách và thông tin phân trang, 20 đơn mỗi trang |
| GET | /api/admin/v1/orders/{id} | chi tiết, địa chỉ đã lưu, lịch sử có người thao tác và allowed_transitions |
| PUT | /api/admin/v1/orders/{id}/status | status, expected_status → đơn đã cập nhật |

## Gửi lại và checkout

POST votes và orders yêu cầu `Idempotency-Key` gồm 16–128 ký tự chữ,
số, gạch ngang hoặc gạch dưới. Tạo UUID cho mỗi thao tác mới. Khi chưa
nhận được kết quả, gửi lại cùng khóa và cùng JSON. Server trả lại kết quả
đã lưu. Dùng khóa cũ với JSON khác trả 409. Khóa được lưu theo tài khoản
và loại thao tác, hiện chưa có thời hạn xóa.

Đơn yêu cầu địa chỉ hợp lệ. Giá và tên được đọc từ catalog trên server.
Đơn, dòng hàng, lịch sử và cập nhật giỏ được ghi trong cùng transaction.
Các mục đã đặt được trừ khỏi giỏ sau khi ghi đơn. Đơn cũ giữ giá và địa chỉ
đã lưu. Địa chỉ cũ dạng văn bản nằm trong `legacy_address`.

## Trạng thái và quyền

Trạng thái đi theo pending → confirmed → shipping → completed.
Người mua có thể hủy đơn pending hoặc confirmed của mình. Quản trị viên
có thể chuyển pending hoặc confirmed sang cancelled. API
`PUT /api/admin/orders/{id}/status` yêu cầu Bearer token hợp lệ của tài khoản
có quyền `admin` và header `X-Admin-Key` khớp biến môi trường
`ANIMEVOTE_ADMIN_KEY`. Khi chưa cấu hình khóa, API này luôn từ chối.
Chỉ dùng khóa từ môi trường quản trị qua HTTPS và giữ khóa ngoài APK.

Web `/admin` dùng biểu mẫu HTML, cookie phiên riêng và CSRF. Quản trị viên
đăng nhập bằng tài khoản được tạo qua `flask --app app admin create-user`.
Android dùng phiên Bearer riêng, hết hạn sau 8 giờ, lưu token đã mã hóa bằng
Android Keystore và thu hồi phiên khi đăng xuất. Phiên web cũ mặc định mang
loại `web` và không dùng được với API Android. Tài khoản khách và phiên khách
cũng không được truy cập API Android quản trị. Phản hồi API `/api/admin/v1/`
đặt `Cache-Control: no-store`.

`GET /api/admin/v1/dashboard` nhận `period=today`, `last_7_days` hoặc
`last_30_days`. Mốc bắt đầu là nửa đêm ngày địa phương đầu kỳ theo
`Asia/Ho_Chi_Minh`, mốc kết thúc là nửa đêm ngày sau ngày hiện tại và không
được tính vào kỳ. Cả hai mốc được trả về UTC để dùng làm cặp
`from_utc`/`to_utc` khi lọc danh sách đơn. `needs_confirmation` và
`shipping_orders` đếm các đơn hiện ở trạng thái tương ứng bất kể ngày đặt.
`completed_value_vnd` cộng dòng hàng đã lưu cho các đơn hoàn thành được tạo
trong kỳ. Giá trị này dùng giá lúc đặt đơn. Hệ thống demo không ghi nhận tiền
thực thu.

`PUT /api/admin/v1/orders/{id}/status` dùng chung các bước chuyển trạng thái
với trang web. Bắt buộc khớp `expected_status` hiện tại. Nếu web, khách hoặc
thiết bị khác đã cập nhật trước đó, API trả 409 để Android tải chi tiết mới.
Ghi trạng thái và lịch sử người thao tác trong cùng transaction.
Trang chi tiết gửi kèm trạng thái lúc mở đơn. Nếu đơn đã đổi trạng thái,
server trả 409 và hiển thị thông tin mới để người thao tác kiểm tra lại.
Thay đổi đơn và lịch sử ghi nhận người thao tác trong cùng transaction.
API đơn hàng của Android tiếp tục trả `status` và `status_history` theo
cấu trúc trên.

HTTP 400 dữ liệu sai, 401 phiên không hợp lệ, 403 thiếu quyền, 404 không
tìm thấy, 409 xung đột, 413 body quá lớn, 429 quá nhiều yêu cầu nếu được
hạ tầng giới hạn, 500 lỗi máy chủ, 503 dịch vụ tạm ngừng. Flask demo chưa
có bộ giới hạn tốc độ tích hợp. Thời gian SQLite là UTC.
