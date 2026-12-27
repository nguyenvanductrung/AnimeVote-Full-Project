# Kế hoạch dữ liệu demo bài tập lớn AnimeVote

Mục tiêu là demo trong **5–6 phút** với một lượt bình chọn làm đổi hạng, một giỏ hai sản phẩm và một đơn được quản trị viên xác nhận. Khách và quản trị dùng cùng một backend demo để thấy kết quả của cùng một giao dịch.

## 1. Điểm xuất phát

| Môi trường đã kiểm tra | Dữ liệu hiện có |
| --- | --- |
| **AnimeVote Preview**, cổng `5057` | API trả 25 anime, 65 sản phẩm và **0 phiếu**. SQLite Preview có 5 đơn ở 3 trạng thái, 0 giỏ và 0 đơn trong kỳ Hôm nay. |
| **AnimeVote BTL**, cổng `5058` | Seed triển khai có SQLite riêng, 180 phiếu, 40 đơn, 8 khách và 2 sản phẩm trong giỏ Minh Anh. Kỳ Hôm nay bắt đầu với 4 đơn. |
| **Backend chính**, cổng `5000` | API trả 25 anime, 65 sản phẩm và 3 phiếu. |
| **SQLite Admin demo** trong `Server/instance/` | Có 40 đơn, 8 khách giả và đủ 5 trạng thái. Bộ seed này là cơ sở để thiết kế các đơn cho bản bảo vệ. |

Danh mục hiện tại đã có **51 móc khóa và 14 bộ sticker**. Trang chủ hiển thị 8 anime đầu theo thứ tự API và dùng 6 ảnh bìa luân phiên. Cửa hàng dùng 4 ảnh nội bộ theo nhóm sản phẩm. Hai thay đổi đem lại hiệu quả ngay là đưa sticker lên hàng đầu và tạo số liệu rõ ràng cho bảng xếp hạng và dashboard. [Mã Android](../Android/app/src/main/java/com/example/animevote/MainActivity.kt) · [Seed hiện tại](../Server/demo_seed.py) · [Ảnh cửa hàng hiện tại](../evidence/ui/08-shop.png)

## 2. Bộ dữ liệu cần chuẩn bị

| Hạng mục | Mức đủ cho demo | Cách dùng trên màn hình |
| --- | --- | --- |
| Anime và sản phẩm | 25 anime, 65 sản phẩm sẵn có | 8 anime trên Trang chủ, 8 sản phẩm đầu phối xen kẽ sticker và móc khóa. |
| Tài khoản | 8 khách giả, 1 admin | Dùng 1 khách để trình bày, 1 khách để kiểm tra trạng thái trống và quyền xem đơn. 6 khách còn lại tạo dữ liệu nền. |
| Bình chọn | **180 phiếu cho 12 anime** | Có ba hạng đầu khác nhau và một cặp đồng hạng. Khách trình bày có 6 phiếu cũ trên ít nhất 3 ngày. Sau khi bình chọn trực tiếp, tổng là 181 và lịch sử có 7 phiếu. |
| Địa chỉ và giỏ | 1 địa chỉ mặc định, 1 giỏ chứa **2 loại, 3 món**, cùng 40 địa chỉ lưu lúc đặt đơn | Khách chính có thể checkout ngay. Khách phụ bắt đầu với giỏ, lịch sử phiếu và đơn hàng trống. |
| Đơn hàng | **40 đơn**, đủ 5 trạng thái, mỗi đơn có 1–3 dòng hàng và lịch sử | Khách chính thấy 5 đơn, mỗi trạng thái 1 đơn. Có một đơn hoàn thành với 4 mốc lịch sử và một đơn chờ để dùng dự phòng khi trình bày admin. |

### Bình chọn

| Anime | Phiếu ban đầu |
| --- | ---: |
| Naruto | 36 |
| One Piece | 30 |
| Demon Slayer: Kimetsu no Yaiba | 26 |
| Jujutsu Kaisen | 22 |
| Attack on Titan | 22 |
| Haikyu!! | 12 |
| Doraemon | 9 |
| Spirited Away | 7 |
| Detective Conan | 6 |
| My Hero Academia | 5 |
| Pokémon | 3 |
| Sakamoto Days | 2 |
| **Tổng** | **180** |

Dùng đúng tên trong catalog để tra khóa anime. Sáu phiếu lịch sử của khách chính nằm trong tổng 180. Rải phiếu mẫu trên tối đa 14 ngày và chèn từ cũ đến mới vì API xếp lịch sử theo ID giảm dần. Khi demo, tìm **Attack on Titan** và bình chọn một lần. Anime này tăng từ 22 lên 23 phiếu, tách khỏi hạng `#4` đồng hạng và lên trên Jujutsu Kaisen. [Truy vấn bình chọn](../Server/service.py)

### Cửa hàng và giỏ

- Đưa 8 sản phẩm có sẵn lên đầu Cửa hàng theo thứ tự ID `54, 51, 19, 32, 28, 55, 23, 56` bằng `sort_order` trong SQLite demo. Hai thẻ đầu thuộc hai nhóm, bốn thẻ đầu dùng bốn ảnh minh họa khác nhau theo cách Android chọn ảnh hiện nay. Dùng từ khóa **Naruto** để tìm nhanh cả sticker và móc khóa.
- Giỏ của **Nguyễn Minh Anh** gồm 1 **Bộ 100 sticker Naruto** (`54`, 35.000 đ) và 2 **Móc khóa Naruto & Sasuke** (`51`, 25.000 đ/món). Giá kỳ vọng theo catalog hiện có là **85.000 đ**. Nếu cần trình diễn nút tăng giảm, tăng số lượng rồi đưa về mức ban đầu trước khi xác nhận.
- Dùng tên, số điện thoại và địa chỉ giả phù hợp các trường checkout. Đơn hoàn thành của khách chính nên có hai dòng hàng để thấy số lượng, đơn giá, tổng tiền và địa chỉ được lưu lúc đặt. [Catalog](../Server/data/products_catalog.json) · [Nghiệp vụ đơn và giỏ](../Server/commerce.py)

### Dashboard admin

Dùng ngày chạy seed theo `Asia/Ho_Chi_Minh` làm mốc. Lưu giờ UTC theo định dạng server, xếp ID đơn và sự kiện theo thời gian tăng dần để danh sách mới nhất và timeline đọc đúng thứ tự.

| Khoảng ngày tạo đơn | Chờ xác nhận | Đã xác nhận | Đang giao | Hoàn thành | Đã hủy | Tổng |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Hôm nay | 1 | 1 | 1 | 1 | 0 | 4 |
| 1–6 ngày trước | 3 | 3 | 2 | 3 | 1 | 12 |
| 7–29 ngày trước | 3 | 3 | 3 | 4 | 3 | 16 |
| 30–44 ngày trước | 1 | 1 | 2 | 2 | 2 | 8 |
| **Tất cả** | **8** | **8** | **8** | **10** | **6** | **40** |

Ba kỳ **Hôm nay / 7 ngày / 30 ngày** hiển thị lần lượt **4 / 16 / 32** trước checkout. Mỗi kỳ có ít nhất một đơn hoàn thành nên thẻ giá trị đều có số tiền. Danh sách admin có 20 đơn mỗi trang, vì vậy có thể kiểm tra chuyển trang trong kỳ 30 ngày. Sau khi khách đặt một đơn mới, ba kỳ thành **5 / 17 / 33**. Khi admin xác nhận, tổng đơn trong kỳ giữ nguyên và đơn chuyển từ Chờ xác nhận sang Đã xác nhận. [Truy vấn dashboard và phân trang](../Server/admin_api.py)

## 3. Trình tự thực hiện

| Ưu tiên | Việc thực hiện | Kết quả | Ước lượng |
| --- | --- | --- | --- |
| P0 | Tạo lệnh riêng, dự kiến `python -m demo_btl --database <file>` từ `Server`. Dùng schema, catalog và quy tắc trạng thái hiện có để tạo SQLite BTL theo ngày trong `Server/instance/`. | Đích mới được kiểm tra trước khi khởi tạo. Seed ghi trong transaction, nhận diện bộ BTL đã tạo để lệnh chạy lại không nhân bản. Mật khẩu tài khoản trình bày được nhập khi tạo. | 60–90 phút |
| P0 | Sinh phiếu, địa chỉ, giỏ, đơn và timeline theo bảng trên, sau đó sắp thứ tự sản phẩm trong DB demo. | Một lần seed đủ mở Trang chủ, Bình chọn, Cửa hàng, Đơn hàng và Admin. Lưu một bản SQLite gốc bằng SQLite Backup API trước khi thao tác thử. | 45–60 phút |
| P0 — hoàn tất | Chạy bản Android kiểm thử với `-PverificationInstall -PapiUrl=http://10.0.2.2:5058/`. Hai vai trò dùng chung server thử ở `5058`, độc lập với bản chính `5000` và Preview hiện tại `5057`. | APK song song đã build/cài. Emulator đã chạy khách → admin → khách, gồm bình chọn, checkout và xác nhận đơn #41. | Thực tế: 201 cho bình chọn/đặt hàng, 200 cho admin cập nhật. |
| P1 — hoàn tất | Bổ sung đúng **2 ảnh WebP** minh họa gốc cho anime ID 7 và 8. Ánh xạ theo ID và thử trên Trang chủ cùng xem trước bình chọn. | Hai ảnh đóng gói trong APK, phối tím/hồng và hiển thị trong luồng. | `editorial_cover_btl_0.webp`, `editorial_cover_btl_1.webp`. |

Tổng P0 khoảng **2 giờ 30 phút đến 3 giờ 30 phút**. Lệnh seed và hướng dẫn đã có tại [Server/demo_btl.py](../Server/demo_btl.py) và [evidence/demo-btl/README.md](../evidence/demo-btl/README.md). SQLite nằm tại `Server/instance/animevote-btl-demo.sqlite3`; backend chạy cổng `5058`; APK thử có package riêng. Seed được thiết kế để khôi phục thứ hạng, giỏ và trạng thái 40 đơn theo ngày khi cần. [Cấu hình build Android](../Android/app/build.gradle.kts) · [Hướng minh họa](ART-DIRECTION.md)

## 4. Kịch bản trình bày và nghiệm thu

| Thời gian | Thao tác | Dấu hiệu để chỉ trên màn hình |
| --- | --- | --- |
| 0:00–0:40 | Mở Trang chủ bằng tài khoản Minh Anh. | Banner, tên khách và danh sách anime. |
| 0:40–1:50 | Tìm **Attack on Titan**, bình chọn, mở Lịch sử bình chọn. | Tổng **180 → 181**, Attack on Titan **22 → 23**, lịch sử riêng có 7 mục. |
| 1:50–3:15 | Vào Cửa hàng, chọn bộ lọc Sticker, mở giỏ, xem địa chỉ và xác nhận. | Hai dòng hàng, tổng **85.000 đ**, đơn mới có mã và trạng thái Chờ xác nhận. |
| 3:15–4:50 | Đăng nhập Admin Android, đổi kỳ dashboard, tìm đúng mã đơn và xác nhận. | Dashboard 3 kỳ có dữ liệu. Chi tiết hiển thị sản phẩm, địa chỉ, trạng thái và mốc xác nhận. |
| 4:50–5:40 | Quay lại khách, mở lại chi tiết đơn. | Cùng mã đơn hiển thị **Đã xác nhận**. |

**Đạt trước khi demo**

- Trên DB thử, chạy lệnh seed hai lần và đối chiếu số dòng, ID và giá trị ban đầu. Kiểm tra quan hệ khóa ngoại, đúng 180 phiếu, 40 đơn, 5 trạng thái và số đơn theo 3 kỳ. Dùng thời gian cố định trong test để kiểm tra ranh giới ngày Việt Nam.
- Kiểm tra API với khách chính và khách phụ. Khách chính thấy 6 phiếu cũ, 5 đơn và giỏ 85.000 đ. Khách phụ mở được màn trống và bị từ chối khi truy cập chi tiết đơn của khách chính. Thử một lần khôi phục bản làm việc từ bản gốc sau checkout.
- Trên emulator, kiểm tra hàng đầu có đủ sticker và móc khóa, ảnh tải được từ APK, tên dài vẫn dễ đọc, tiền hiển thị đúng. Chụp 5 ảnh từ chính bản BTL gồm Trang chủ, bảng xếp hạng, giỏ, dashboard và chi tiết đơn sau xác nhận. Nếu cần rút demo còn 3 phút, trình bày lượt phiếu và thao tác xác nhận một đơn chờ có sẵn.

Đã nghiệm thu trên emulator: tổng phiếu **180 → 181**, Attack on Titan **22 → 23**, lịch sử khách có 7 phiếu; giỏ hai dòng tổng **85.000 đ** tạo đơn #41; admin xác nhận; khách đăng nhập lại thấy **Đã xác nhận**. Database demo sau lượt thử có 181 phiếu và 41 đơn. Chạy lại seed phục hồi bộ trình bày ban đầu 180 phiếu/40 đơn. Hai ảnh bìa được đóng gói trong APK. Hướng dẫn tài khoản, lệnh và trạng thái hiện tại nằm tại [evidence/demo-btl/README.md](../evidence/demo-btl/README.md).
