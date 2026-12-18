# Hợp đồng API

Debug dùng `http://10.0.2.2:5000/`. JSON UTF-8. API riêng tư yêu cầu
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
có thể chuyển pending hoặc confirmed sang cancelled. API quản trị yêu cầu
phiên hợp lệ và header `X-Admin-Key` khớp biến môi trường
`ANIMEVOTE_ADMIN_KEY`. Khi chưa cấu hình, API quản trị luôn từ chối.
Chỉ dùng khóa này từ môi trường quản trị qua HTTPS, không nhúng vào APK.

HTTP 400 dữ liệu sai, 401 phiên không hợp lệ, 403 thiếu quyền, 404 không
tìm thấy, 409 xung đột, 413 body quá lớn, 429 quá nhiều yêu cầu nếu được
hạ tầng giới hạn, 500 lỗi máy chủ, 503 dịch vụ tạm ngừng. Flask demo chưa
có bộ giới hạn tốc độ tích hợp. Thời gian SQLite là UTC.
