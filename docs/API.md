# Hợp đồng API
Base URL debug `http://10.0.2.2:5000/`. JSON UTF-8, lỗi `{ "message": "..." }`. GET công khai: health, anime, products, votes/results. Mọi thao tác riêng tư yêu cầu Authorization: Bearer TOKEN. Token phiên 7 ngày; mật khẩu hash PBKDF2-SHA256 600.000 vòng, không lưu plaintext. Không có thanh toán. Đơn hàng mặc định pending.

| Method | Path | Body / kết quả |
|---|---|---|
| GET | /api/health | status |
| POST | /api/auth/register | name,email,password → id (201) |
| POST | /api/auth/login | email,password → token,user |
| POST | /api/auth/logout | {} → message |
| POST | /api/auth/password | current_password,new_password → message |
| GET | /api/profile | user |
| PUT | /api/profile | name,phone,avatar tùy chọn (JPEG base64) → user |
| GET | /api/address | address hoặc null |
| PUT | /api/address | recipient,phone,province,district,ward,detail,is_default → message |
| GET | /api/anime | mảng phim |
| GET | /api/products | mảng sản phẩm |
| POST | /api/votes | anime_id → id,anime_id (201) |
| GET | /api/votes/results | anime_id,title,vote_count |
| GET | /api/votes/history | lịch sử của token |
| POST | /api/orders | product_id,quantity 1–99 → đơn (201) |
| GET | /api/orders | mảng đơn riêng |
| GET | /api/orders/latest | order hoặc null, riêng theo token |

HTTP 400 input, 401 phiên, 403 mật khẩu hiện tại sai, 404 tài nguyên, 409 trùng/ràng buộc, 413 body lớn, 500 lỗi server. Client không quyết định giá. Timestamp SQLite UTC, Android hiển thị UTC+7. Không auto-retry POST khi timeout. GET dữ liệu nghiệp vụ từ server, không dùng SQLite cục bộ.
