# Trạng thái dự án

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
