# Kế hoạch khu quản trị trong AnimeVote Android

## Mục tiêu bản đầu

Quản trị viên đăng nhập trong app, xem dashboard, tìm đơn và xử lý đến khi giao xong. Khách hàng thấy trạng thái mới khi tải lại đơn. Trang web `/admin` và Android dùng chung dữ liệu đơn hàng và lịch sử thao tác.

Web hiện có tài khoản quản trị tạo qua CLI, danh sách, chi tiết và cập nhật đơn. API đổi trạng thái hiện yêu cầu `X-Admin-Key` từ môi trường vận hành. Luồng Android sẽ dùng API quản trị riêng với phiên theo tài khoản. [Web quản trị](../Server/admin.py) · [Nghiệp vụ đơn hàng](../Server/commerce.py) · [Hợp đồng hiện tại](API.md)

Bản triển khai thêm API Android tại `/api/admin/v1`, phiên mã hóa trên Android Keystore, dashboard, tìm/lọc/phân trang đơn và chi tiết có cập nhật trạng thái. Lệnh kiểm thử backend và APK xác nhận trong `PROJECT_STATE.md`.

## Luồng trong app

```mermaid
flowchart LR
    A[Đăng nhập quản trị] --> B[Tổng quan]
    B --> C[Đơn hàng]
    C --> D[Chi tiết đơn]
    D --> E[Xác nhận đổi trạng thái]
    E -->|Đã lưu| D
    E -->|Đơn đã thay đổi| F[Tải lại chi tiết]
    F --> D
```

| Màn hình | Nội dung và thao tác |
| --- | --- |
| Đăng nhập quản trị | Lối vào từ màn hình đăng nhập AnimeVote. Dùng email và mật khẩu của tài khoản quản trị hiện có. Thành công mở tab **Tổng quan**. |
| Tổng quan | Việc cần xử lý, chỉ số theo kỳ, năm đơn mới nhất trong kỳ và thời điểm làm mới. Chạm vào chỉ số mở danh sách với bộ lọc tương ứng. |
| Đơn hàng | Tìm theo mã có hoặc không có `#`, lọc theo trạng thái, phân trang và làm mới. Mỗi dòng có mã, tên khách, thời điểm đặt, trạng thái và tổng tiền. |
| Chi tiết đơn | Hiển thị sản phẩm, số lượng, đơn giá, tổng tiền, địa chỉ tại thời điểm đặt và lịch sử gồm thời gian, người thao tác nếu có. Cho chọn bước tiếp theo và xác nhận trước khi lưu. |

Khu quản trị có hai tab **Tổng quan** và **Đơn hàng**, cùng nút đăng xuất. Khi phiên hết hạn hoặc bị thu hồi, app xóa phiên quản trị và mở lại đăng nhập quản trị. Xoay màn hình giữ bộ lọc và mã đơn đang mở.

## Dashboard

- **Cần xác nhận** đếm toàn bộ đơn `pending`, kể cả đơn cũ. **Đang giao** đếm toàn bộ đơn `shipping`. Hai thẻ mở danh sách theo trạng thái cho tất cả các ngày.
- **Theo kỳ** có ba lựa chọn *Hôm nay*, *7 ngày* và *30 ngày*, mặc định *Hôm nay*. Hiển thị số đơn được tạo trong kỳ, số theo từng trạng thái hiện tại và **Giá trị đơn hoàn thành**. Giá trị này là tổng `số lượng × đơn giá đã lưu` của các đơn tạo trong kỳ đang ở `completed`, hiển thị bằng VND.
- **Đơn mới nhất** hiển thị tối đa năm đơn trong kỳ, sắp xếp từ mới đến cũ. Nhấn vào một đơn để mở chi tiết.
- Tính các kỳ theo ngày lịch ở `Asia/Ho_Chi_Minh`, gồm ngày hiện tại. Backend đổi mốc sang UTC để lọc `orders.created_at`, tổng hợp dữ liệu trong cùng lượt đọc và trả mốc kỳ để danh sách dùng lại khi mở từ thẻ.
- Dashboard cập nhật sau khi lưu trạng thái, khi quay về màn hình và khi kéo làm mới. Số liệu hợp lệ có thể là 0. Lỗi tải hiện nút **Thử lại** và giữ thời điểm của lần tải thành công gần nhất nếu có.

## Backend và API đã triển khai

Thêm nhóm JSON tại `/api/admin/v1`. Dùng lại tài khoản `users.role = 'admin'`, lệnh tạo tài khoản đã có và hàm kiểm tra mật khẩu hiện tại.

| Phương thức và đường dẫn tương đối | Hợp đồng chính |
| --- | --- |
| `POST /auth/login` | Nhận `email`, `password`. Trả Bearer token, thời điểm hết hạn và thông tin quản trị viên tối thiểu. |
| `GET /auth/session` | Xác nhận phiên và trả thông tin quản trị viên khi khôi phục app. |
| `POST /auth/logout` | Thu hồi phiên hiện tại trên server. |
| `GET /dashboard` | Nhận `period` (`today`, `last_7_days`, `last_30_days`). Trả số liệu theo kỳ, số việc cần xử lý, đơn mới nhất, mốc UTC của kỳ và thời điểm lấy dữ liệu. |
| `GET /orders` | Nhận `status`, `q`, `page` và cặp mốc kỳ tùy chọn `from_utc`, `to_utc`. Trả danh sách 20 đơn/trang, tổng số và thông tin phân trang. |
| `GET /orders/{id}` | Trả chi tiết, địa chỉ đã lưu, lịch sử và `allowed_transitions`. |
| `PUT /orders/{id}/status` | Nhận `status` và `expected_status`. Trả chi tiết mới sau khi ghi thành công. |

- Mở rộng `admin_sessions` với loại phiên web hoặc Android, gán phiên hiện có là web khi migration. Web xác thực qua cookie và CSRF. Android xác thực qua Bearer token riêng, đề xuất hết hạn sau 8 giờ. Server kiểm tra hạn, loại phiên và quyền trên từng yêu cầu. Đổi mật khẩu thu hồi toàn bộ phiên quản trị của tài khoản. API `/api/admin/orders/{id}/status` phục vụ luồng vận hành hiện tại tiếp tục theo hợp đồng cũ.
- Dùng lại truy vấn danh sách và chi tiết của web ở tầng nghiệp vụ. Thông tin khách trên danh sách giới hạn ở tên. Chi tiết hiển thị địa chỉ và số điện thoại giao hàng đã lưu, có hỗ trợ trường `legacy_address` của đơn cũ.
- Dùng lại `ORDER_TRANSITIONS` và transaction đổi trạng thái trong `Server/commerce.py`. Kiểm tra phiên quản trị cùng lúc với thao tác ghi, so sánh `expected_status` và ghi lịch sử có `actor_user_id` trong cùng transaction. Xung đột trả `409` để app tải lại và quản trị viên quyết định theo trạng thái hiện tại.
- Dùng HTTPS cho bản phát hành, lưu hash token trên server và đặt `Cache-Control: no-store` cho API quản trị. Giới hạn thử đăng nhập ở môi trường phát hành. APK chỉ giữ token phiên cấp cho tài khoản.

## Quy tắc xử lý đơn

| Hiện tại | Có thể chuyển sang |
| --- | --- |
| Chờ xác nhận | Đã xác nhận, Đã hủy |
| Đã xác nhận | Đang giao, Đã hủy |
| Đang giao | Hoàn thành |
| Hoàn thành hoặc Đã hủy | Trạng thái cuối |

App hiển thị lựa chọn do server trả về và khóa nút xác nhận trong lúc gửi. Khi nhận thành công, cập nhật chi tiết ngay và làm mới danh sách cùng dashboard. Nếu mất phản hồi, tải lại chi tiết trước khi cho thao tác tiếp. Với `401` hoặc phiên bị mất quyền, quay về đăng nhập. Với `404`, quay lại danh sách và báo đơn không còn mở được.

## Thứ tự triển khai

1. **Backend xác thực.** Thêm API phiên Android, migration và test phân quyền. Cập nhật `docs/API.md` khi chốt hợp đồng.
2. **Backend đơn hàng và dashboard.** Dùng chung truy vấn với web, thêm chỉ số theo kỳ và kiểm thử cập nhật đồng thời.
3. **Android quản trị.** Tạo `AdminActivity` nội bộ và gói `admin` dùng Kotlin, XML, ViewBinding và ViewModel/StateFlow. Dùng lại Retrofit và cơ chế Android Keystore, với vùng lưu phiên riêng. Nối đăng nhập, Tổng quan, Đơn hàng và Chi tiết đơn. Chỉ lưu bộ lọc và mã đơn khi cần khôi phục màn hình.
4. **Kiểm thử tích hợp.** Chạy backend test, kiểm tra XML, build APK debug và chạy hai luồng quản trị/khách hàng trên Pixel 6 với database thử nghiệm.

## Tiêu chí nghiệm thu

| Tình huống | Kết quả cần thấy |
| --- | --- |
| Quyền và phiên | Admin đăng nhập được. Tài khoản khách, phiên web và token khách không truy cập API Android quản trị. Token đã đăng xuất, hết hạn hoặc mất quyền bị từ chối. |
| Dashboard và danh sách | Số liệu khớp dữ liệu mẫu có đơn cũ, đơn sát nửa đêm theo giờ Việt Nam và đơn nhiều mặt hàng. Chạm thẻ mở đúng danh sách. Lọc, tìm theo mã, phân trang, làm mới và dữ liệu rỗng hiển thị đúng. |
| Luồng thực tế | Khách đặt đơn hai sản phẩm. Admin tìm đơn, xác nhận, chuyển đang giao và hoàn thành ngay trong Android. Web và app khách thấy từng trạng thái sau khi tải lại. Lịch sử ghi đúng người thao tác. |
| Xung đột | Android và web cùng mở một đơn. Sau khi một bên lưu, bên còn lại nhận `409`, thấy trạng thái mới và lịch sử chỉ có một lần cập nhật cho bước đó. Kiểm tra tương tự khi khách hủy đơn. |
| Lỗi mạng và vòng đời | Mất phản hồi sau khi ghi, nhấn lưu nhiều lần hoặc xoay màn hình trong lúc gửi đều giữ lịch sử nhất quán. Đăng xuất xóa dữ liệu quản trị đang hiển thị. |

Phạm vi bản đầu tập trung vào xử lý đơn và dashboard vận hành. Quản lý sản phẩm, tồn kho, phân quyền chi tiết và thông báo đẩy để các đợt sau.
