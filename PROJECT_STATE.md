# Trạng thái dự án

## README hướng dẫn chạy demo

- Đưa lệnh khởi động, bảng đăng nhập khách và quản trị, cùng kịch bản bình chọn → đặt hàng → xác nhận đơn vào README chính. Bảng đăng nhập chỉ rõ trường lấy mật khẩu trên máy và có bộ ví dụ tự đặt khi cài mới.
- Đã chạy đoạn tạo mật khẩu mẫu trên SQLite mới. Tài khoản khách đọc được giỏ 85.000 đ, quản trị đăng nhập được qua API Android và biểu mẫu web. Các liên kết tài liệu trong README đều có đích trong repo.

## Phân trang bảng xếp hạng bình chọn

- Mỗi trang hiển thị tối đa 5 anime. Nút Trước và Sau nằm ngay dưới tổng phiếu. Thứ hạng và tỷ lệ bình chọn tiếp tục tính trên toàn bộ bảng. Tải lại giữ trang hiện tại nếu trang đó vẫn tồn tại.
- Đã build và cài bản verification trên Pixel 6 `emulator-5554`. Đối chiếu 5 trang với API, đủ 25 anime và đúng thứ hạng đồng hạng qua ranh giới trang. Nút Trước và Sau vô hiệu ở hai đầu. Nút Tải lại giữ trang 4 và anime đang chọn vẫn là Naruto.

## Cuộn bảng xếp hạng bình chọn

- Màn Bình chọn dùng một vùng cuộn cho form và toàn bộ bảng xếp hạng. Giữ ID của các thành phần và khôi phục vị trí cuộn sau khi tải kết quả nếu Activity được tạo lại.
- Đã build và cài bản verification lên Pixel 6 `emulator-5554`. Với Naruto đang được chọn, thao tác vuốt qua đủ 25 anime đến One-Punch Man. Vuốt ngược vẫn thấy Naruto đã chọn, nút Bình chọn bật và tổng 181 phiếu.

## Tài khoản mặc định khi chạy demo

- `Server/start.ps1` khởi động backend BTL ở `5058`. Android debug mặc định kết nối `http://10.0.2.2:5058/`. Dùng `start.ps1 -Main` cho backend chính ở `5000`.
- Lần đầu tạo sẵn `admin-preview@example.test` và `customer-1@example.test`. Trên DB BTL đã có, hai tài khoản được chuyển email và cập nhật mật khẩu theo yêu cầu, giữ ID và dữ liệu đã phát sinh. Cả hai API đăng nhập trả `200`. Tài khoản khách vẫn xem được đơn #41 đã xác nhận. [Thông tin đăng nhập](evidence/demo-btl/README.md)
- Đã thử khởi động với DB hiện có và đăng nhập trên DB tạo mới. Gradle `:app:generateDebugBuildConfig` thành công và sinh đúng URL cổng `5058`.
- Mật khẩu demo nằm trong `Server/instance/animevote-btl-logins.json`. Các giá trị đã cài trên máy hiện tại được giữ trong file cục bộ. Máy mới tạo mật khẩu riêng ở lần khởi động đầu tiên.

## Kế hoạch dữ liệu demo bảo vệ AnimeVote

- Lập [kế hoạch dữ liệu demo bài tập lớn](docs/KE-HOACH-DU-LIEU-DEMO-BTL.md) cho 180 phiếu, giỏ hai sản phẩm và 40 đơn đủ 5 trạng thái trên SQLite BTL riêng. Seed lặp lại được, có lịch sử trạng thái và dashboard theo kỳ. Database đích bị khóa rõ trong `Server/demo_btl.py`.
- Seeded backend BTL trên port `5058`, build Android song song package `com.example.animevote.verification`, rồi chạy đủ luồng trên emulator Pixel 6 `emulator-5554`. Tab bình chọn tự tải dữ liệu khi mở. Đã thêm hai bìa WebP gốc vào APK, ánh xạ cho anime ID 7 và 8.
- Nghiệm thu thực tế: đăng nhập khách; bình chọn Attack on Titan làm tổng tăng **180 → 181** và anime tăng **22 → 23**; checkout hai dòng hàng **85.000 đ** tạo đơn **#41** chờ xác nhận; admin xác nhận qua UI; khách đăng nhập lại thấy đơn #41 **Đã xác nhận**. API ghi phiếu/đơn trả `201`, cập nhật trạng thái admin trả `200`; SQLite lưu `confirmed` và lịch sử đầy đủ.
- Sau lượt nghiệm thu, DB demo hiện có **181 phiếu**, **41 đơn** và đơn #41 đã xác nhận. Chạy lại [lệnh demo](evidence/demo-btl/README.md) sẽ seed lại dữ liệu ban đầu 180 phiếu/40 đơn để diễn tập. Kế hoạch chi tiết và ảnh nằm tại `docs/KE-HOACH-DU-LIEU-DEMO-BTL.md` và `Android/app/src/main/res/drawable-nodpi/`.

## Đăng nhập bản demo preview

- Mở lại backend preview cục bộ ở cổng 5057 với cơ sở dữ liệu mẫu sẵn có. Hai tài khoản demo khách và quản trị đăng nhập thành công qua API. Giữ backend chính ở cổng 5000.
- Build bản **AnimeVote Preview** với package `com.example.animevote.preview` và URL `http://10.0.2.2:5057/` trong thư mục runtime riêng. Đã cài song song và kiểm tra trên `emulator-5554`. Đăng nhập quản trị và tải dashboard trả HTTP 200. Tài khoản có sẵn được giữ nguyên.

## Tài liệu ôn bảo vệ bài tập lớn

- Vẽ sơ đồ kiến trúc theo mã nguồn hiện tại, gồm Android, web quản trị, các đường dẫn Flask và SQLite phía máy chủ. Đối chiếu manifest, Retrofit, Blueprint và schema. Bản xem trong cuộc trò chuyện đã được kiểm tra ở chiều rộng 320 và 736 px, giao diện sáng và tối.
- Thêm [tài liệu ôn AnimeVote](docs/ON-THI-BTL-ANIMEVOTE.md) đối chiếu nguồn HaUI, mã Android, API và SQLite. Tài liệu có 25 câu luyện vấn đáp và kịch bản demo. Chưa xác minh được yêu cầu chấm riêng của lớp.
- Chạy lại `python -B -m unittest discover -s Server/tests -v` đạt 24/24. `python -B tools/check_project.py` trả 30 layout, 227 ID, 0 lỗi. API cục bộ port 5000 trả health OK, 25 anime và 65 sản phẩm. Bằng chứng emulator dùng các ảnh và biên bản nghiệm thu có sẵn.

## Admin Android — nâng cấp UI/UX và dữ liệu demo — 25/12/2026

- Màn đăng nhập có nhóm trường rõ ràng và nút hiện/ẩn mật khẩu. Dashboard có
  chọn kỳ, thẻ đơn cần xử lý, giá trị đơn hoàn thành, phân bổ trạng thái và
  danh sách đơn gần đây. Danh sách có chip lọc tương phản, tìm mã, thẻ đơn dễ
  quét và phân trang.
- Thêm lệnh `flask --app app demo seed --database ...` với rào chắn database:
  đường dẫn phải trùng `ANIMEVOTE_DB`. Seed có thể chạy lại, chỉ làm mới các
  đơn fixture đã đánh dấu, và không tự chạy khi mở app. Database demo riêng
  `Server/instance/animevote-demo.sqlite3` có 40 đơn, 8 khách hàng giả, đủ 5
  trạng thái, dòng hàng, địa chỉ snapshot và timeline.
- `python -m unittest discover -s Server/tests -v` đạt 24/24; kiểm tra tĩnh
  đạt 30 layout, 227 ID, 0 lỗi. APK debug mặc định build thành công tại
  `Android/app/build/outputs/apk/debug/app-debug.apk`.
- Emulator `emulator-5554` xác nhận đăng nhập, kỳ hôm nay/7 ngày, tìm kiếm,
  lọc, lối tắt đơn chờ, chi tiết sản phẩm/địa chỉ/lịch sử và cập nhật đơn #8
  sang Đã xác nhận. Seed lại khôi phục trạng thái mẫu: 8/8/8/10/6. APK mặc
  định cũng đã cài và mở trong package Android Studio `com.example.animevote`.
  Xem `evidence/admin-android-ui-test.txt` và ảnh trong `evidence/admin-android/`.

## Admin Android — triển khai và kiểm thử hoàn tất

- App có lối vào quản trị riêng, đăng nhập bằng tài khoản `admin`, phiên Bearer
  riêng mã hóa qua Android Keystore, dashboard theo kỳ, tìm/lọc/phân trang đơn,
  chi tiết, lịch sử và xác nhận cập nhật trạng thái.
- API `/api/admin/v1` dùng quyền tài khoản, migration gán session cũ thành `web`,
  kiểm tra xung đột `expected_status`, ghi lịch sử trong transaction và tổng hợp
  ngày theo `Asia/Ho_Chi_Minh`. Web hiện tại tiếp tục dùng phiên cookie riêng.
- `python -m unittest discover -s Server/tests -v` đạt 21/21.
  `python tools/check_project.py` đạt 30 layout, 225 ID, 0 lỗi.
  `:app:assembleDebug` thành công với cấu hình debug mặc định.
- Pixel emulator kiểm tra đăng nhập, dashboard, tìm mã, lọc trạng thái, xem địa
  chỉ và dòng hàng, chuyển đơn qua đủ các bước đến hoàn thành, xem lịch sử, đổi
  kỳ dashboard và đăng xuất. API thử nghiệm xác nhận bốn sự kiện lịch sử, admin
  thao tác và tổng hoàn thành 90.000 VND. Chi tiết xem `evidence/admin-android-e2e.txt`.
- Chạy E2E bằng package và API/SQLite tạm biệt lập. Đã gỡ package kiểm thử và xóa
  database sau khi chạy. API Flask demo chưa có giới hạn tốc độ tích hợp.

## Kế hoạch quản trị trong Android

- Đã lập [kế hoạch Android Admin](docs/ANDROID-ADMIN-PLAN.md) cho đăng nhập,
  dashboard vận hành, tìm và xem đơn, cập nhật trạng thái và kiểm thử
  đồng bộ với web và app khách. API và giao diện quản trị Android ở giai
  đoạn đề xuất.
- Đối chiếu `Server/admin.py`, `Server/commerce.py`, `docs/API.md` và luồng
  đăng nhập, lưu phiên trong Android. Kiểm tra phiên bản hiện tại bằng
  `python -m unittest discover -s Server/tests -v` (17/17 đạt) và
  `python tools/check_project.py` (26 layout, 176 ID, 0 lỗi).

## Bản đầu trang quản trị đơn hàng

- Flask phục vụ `/admin` với tài khoản quản trị tạo qua CLI, phiên web riêng
  và bảo vệ CSRF. Danh sách đơn có lọc trạng thái, tìm mã và phân trang.
  Chi tiết dùng dòng hàng và địa chỉ đã lưu khi đặt, kèm lịch sử thao tác.
- Web dùng chung quy tắc chuyển trạng thái với API. Form cũ nhận 409 nếu đơn
  vừa được cập nhật. SQLite nâng cấp quyền và nhật ký mà vẫn giữ đơn cũ.
  API đổi trạng thái dùng dòng lệnh yêu cầu tài khoản `admin` và khóa môi trường.
- Kiểm thử backend đạt 17/17. Kiểm tra tĩnh Android đạt 26 layout, 176 ID,
  0 lỗi. Lệnh tạo tài khoản và chạy trang web nằm trong `README.md`.
- Kiểm thử Edge và Pixel 6 với database tạm. App đặt đơn hai sản phẩm. Web
  tìm đúng đơn và cập nhật qua Đã xác nhận, Đang giao, Hoàn thành. App hiện
  từng trạng thái ở danh sách và chi tiết sau khi mở lại. Xem
  `evidence/admin-tests.txt`.
- Mở `/admin` trong Chrome trên Pixel 6 ở khung Running Devices của Android
  Studio. Đã chỉnh bảng ở màn hình hẹp và kiểm tra trực tiếp năm đơn mẫu
  hiển thị rõ mã đơn, khách hàng, trạng thái và tổng tiền.

## Rà soát kế hoạch trang quản trị

- Đề xuất web `/admin` dùng Flask Blueprint, Jinja và SQLite. Bản đầu gồm
  đăng nhập quản trị, danh sách và chi tiết đơn, cập nhật trạng thái theo
  quy tắc hiện có và nhật ký ghi nhận người thao tác.
- Hiện API đổi trạng thái dùng phiên người dùng và khóa môi trường. Cần
  quyền quản trị theo tài khoản trước khi mở giao diện. Giai đoạn tiếp theo
  bổ sung quản lý danh mục, xử lý sản phẩm đã ẩn trong giỏ và điều chỉnh
  seed để dữ liệu quản trị tồn tại qua lần khởi động lại.
- Bằng chứng rà soát nằm trong `Server/commerce.py`, `Server/schema.sql`
  và `Server/database.py`. Đã chạy `python -m unittest discover -s Server/tests -v`
  (12/12 đạt) và `python tools/check_project.py` (26 layout, 176 ID, 0 lỗi).

## 25/12/2026 — Kiểm tra mã nguồn server

- Xác định `Server/app.py` là điểm vào Flask, `Server/start.ps1` khởi động
  server ở cổng 5000 và `Android/app/build.gradle.kts` đặt URL mặc định
  cho emulator là `http://10.0.2.2:5000/`. Lần kiểm tra này chỉ đọc mã nguồn.

## 18/12/2026 — Nâng cấp nghiệp vụ và độ ổn định

- Thêm khóa idempotency cho phiếu và đơn, kiểm tra payload khi gửi lại.
  Giỏ hàng theo tài khoản được lưu trên server. Checkout nhiều sản phẩm dùng
  transaction, tính giá từ catalog và lưu địa chỉ tại thời điểm đặt.
- Migration SQLite giữ đơn cũ, bổ sung dòng hàng và lịch sử trạng thái.
  API chi tiết, hủy đơn và chuyển trạng thái có kiểm tra quyền và quy tắc.
- Android bổ sung ViewModel/StateFlow cho sản phẩm, kết quả bình chọn, giỏ và
  đơn hàng. Thêm ViewBinding cho giỏ và chi tiết đơn, lưu trạng thái màn hình
  bằng SavedStateHandle, mã hóa token bằng Android Keystore.
- Sửa cập nhật tỷ lệ và thứ hạng khi tổng phiếu thay đổi. Yêu cầu chưa xác
  nhận được lưu để gửi lại cùng khóa. Màn hình tài khoản và điều hướng cũ
  vẫn nằm trong MainActivity, cần tiếp tục tách khi mở rộng.
- Gradle `:app:assembleDebug` thành công. APK mặc định tại
  `Android/app/build/outputs/apk/debug/app-debug.apk`. Có cảnh báo API Android
  cũ và cảnh báo quyền ghi analytics của SDK trong môi trường build.
- Backend unittest, kiểm tra XML và HTTP smoke đã chạy. Kiểm thử gồm migration,
  phân quyền hai tài khoản, gửi lại đồng thời, phiếu đồng hạng, địa chỉ sai và
  chuyển trạng thái. Xem `evidence/commerce-tests.txt`.
- Pixel 6 đã chạy đăng nhập, giỏ hai sản phẩm, lưu địa chỉ, checkout và chi tiết
  đơn. Đã kiểm tra xoay giỏ, tìm kiếm và lựa chọn anime sau xoay. Backend thử
  làm mất kết nối sau khi ghi đơn, gửi lại chỉ tạo một đơn với hai dòng hàng.
  Ảnh ở `evidence/commerce-ui/`.

### Giới hạn hiện tại

- Kiểm thử dùng dữ liệu và database riêng. Chưa kiểm tra mọi thiết bị, mọi
  trường hợp mất mạng hoặc khôi phục sau khi hệ điều hành dừng tiến trình.
- Chưa có thanh toán, vận chuyển thật, trang quản trị hoặc giới hạn tốc độ
  tích hợp. Trước phát hành cần HTTPS, quản lý khóa, backup và rà soát bảo mật.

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

## Rà soát mã nguồn và ưu tiên tiếp theo — 18/12/2026

- Chạy lại `python -m unittest discover -s Server/tests -v` và `python tools/check_project.py`: 7/7 nhóm test đạt, 23 layout và 158 ID không có lỗi tĩnh.
- Thử qua Flask test client với DB tạm: hai yêu cầu đặt hàng giống nhau tạo hai đơn `pending` độc lập; cả hai đơn được chấp nhận khi chưa có địa chỉ. Hai yêu cầu bình chọn giống nhau tạo hai phiếu, phù hợp với quy tắc demo cho phép nhiều phiếu. Cần khóa idempotency cho từng thao tác để xử lý gửi lại do mất mạng.
- Đọc mã Android phát hiện hai điểm ưu tiên: màn hình và dữ liệu nhập chưa được phục hồi khi Activity bị tạo lại; thanh tỷ lệ bình chọn có thể giữ giá trị cũ khi mẫu số tổng phiếu thay đổi nhưng số phiếu của anime đó không đổi. Hai trường hợp này chưa được tái hiện trên emulator trong lần rà soát.
- Tiếp theo: xử lý vòng đời và lỗi mạng, bổ sung kiểm thử cho tỷ lệ bình chọn và đơn trùng; tách dần nghiệp vụ khỏi `MainActivity` và định kiểu DTO/API. Sau đó hoàn thiện luồng đơn hàng theo mục đích demo hoặc cửa hàng thực tế, ảnh đúng theo từng mục, CI và cấu hình phát hành.

## 25/12/2026 — Khởi động local backend cho Pixel 6

- AnimeVote đặt API mặc định tại `http://10.0.2.2:5000/`. Lỗi tải dữ liệu do Flask local không chạy; `127.0.0.1:5000/api/health` từ chối kết nối trước khi khởi động.
- Khởi động Flask bằng Python 3.12.7 có sẵn và giữ server chạy nền tại cổng 5000. Health trả `ok`; `/api/anime` trả 25 mục, `/api/products` trả 65 mục.
- Nhấn Thử lại trên Pixel 6 đã đóng hộp thoại lỗi kết nối và trang chủ hiển thị. Kết quả endpoint được ghi ở `evidence/local-api-check.txt`.
